"""Read and cross-check the Meridian protocol, report and sponsor workbook."""

import re
from datetime import date, datetime
from hashlib import sha256

from cmc_stability.source_terms import (
    DOCX_PAREN,
    W,
    _col_letter,
    _docx_location,
    _docx_table_rows,
    _docx_tables,
    _split_heading,
    _text,
    _xlsx_sheets,
)

WORD_HEADER = re.compile(r"(MF-ST[PR]-[0-9-]+) \| Revision (\S+) \| Section sheet \d+")
WORD_AGE = re.compile(r"(\d+) (days?|months?)")
PULL_DATES = re.compile(r"(\d+ (?:day|month)): pull (\d{4}-\d{2}-\d{2}), test (\d{4}-\d{2}-\d{2})")
WORKBOOK_KEY = "LNP101_supplemental_hold_tracker"


def unique(items, description):
    items = list(items)
    if len(items) != 1:
        raise ValueError(f"expected one {description}, found {len(items)}")
    return items[0]


def checked(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def age(text):
    match = WORD_AGE.fullmatch(text)
    checked(match is not None, f"invalid nominal age {text!r}")
    return int(match[1]), match[2].rstrip("s")


def date_text(value):
    return date.fromisoformat(value).isoformat() if value else None


def word_date(value):
    return datetime.strptime(value, "%d %B %Y").date().isoformat()


def word_source(root, document_type):
    tables, paragraphs = _docx_tables(root)
    identifiers = {match.groups() for _, text in paragraphs if (match := WORD_HEADER.fullmatch(text))}
    code, revision = unique(identifiers, f"{document_type} document code and revision")
    expected_prefix = "MF-STP-" if document_type == "protocol" else "MF-STR-"
    checked(code.startswith(expected_prefix), f"expected a Meridian {document_type}, found {code}")
    evidence = {f"word/document.xml; paragraph {i}": text for i, text in paragraphs}
    evidence.update({
        _docx_location(table, row, column): value
        for table, rows in tables for row, values in rows for column, value in enumerate(values, start=1)
    })
    return {"sourceKey": code, "printedRevision": revision, "documentType": document_type}, evidence, tables


def table_records(rows, fields, description):
    checked(rows and tuple(rows[0][1]) == fields, f"unexpected columns in {description}")
    for row, values in rows[1:]:
        checked(len(values) == len(fields), f"incomplete row {row} in {description}")
        yield row, dict(zip(fields, values))


def protocol_records(root):
    source, evidence, tables = word_source(root, "protocol")
    paragraphs = {key: value for key, value in evidence.items() if "; paragraph " in key}
    context_locator, context = unique(
        ((key, text) for key, text in paragraphs.items() if "drug product;" in text), "protocol product context"
    )
    site_locator, site = unique(
        ((key, text) for key, text in paragraphs.items() if text.startswith("Fictional manufacturing site:")),
        "protocol manufacturing site",
    )
    date_locator, date_fields = unique(
        ((key, re.match(r"Protocol issue: ([^.]+)\. Report snapshot: ([^.]+)\. Study start: ([^.]+)\.", text))
         for key, text in paragraphs.items() if text.startswith("Protocol issue:")), "protocol date paragraph"
    )
    checked(date_fields is not None, f"invalid protocol dates at {date_locator}")
    rule_locator, rule = unique(
        ((key, text) for key, text in paragraphs.items() if text.startswith("DEMO-1 applies")),
        "protocol specification applicability rule",
    )
    checked(
        rule.startswith("DEMO-1 applies to the first two planned pulls of an arm. "
                        "DEMO-2 applies from the third planned pull onward."),
        f"unsupported specification rule at {rule_locator}",
    )
    study_table, study_rows = unique((item for item in tables if item[1][0][1][0] == "Batch"), "protocol schedule")
    studies = []
    for row, record in table_records(
        study_rows, ("Batch", "Study ID", "Arm", "Storage", "Planned pulls", "Chamber"), "protocol schedule"
    ):
        ages, unit = record["Planned pulls"].rsplit(" ", 1)
        pulls = [age(f"{n.strip()} {unit}") for n in ages.split(",")]
        checked(len(set(pulls)) == len(pulls), f"duplicate planned pull for {record['Study ID']}")
        studies.append({
            "batchCode": record["Batch"], "studyCode": record["Study ID"], "studyType": record["Arm"],
            "conditionText": record["Storage"], "chamberCode": record["Chamber"], "pulls": pulls,
            "sourceLocator": _docx_location(study_table, row, 2), "startDate": word_date(date_fields[3]),
        })
    panel_table, panel = unique(
        (item for item in tables if item[1][0][1][0] == "Test as supplied"), "protocol analytical panel"
    )
    criteria = []
    for row, record in table_records(
        panel, ("Test as supplied", "Unit", "Local method", "DEMO-1", "DEMO-2"), "protocol analytical panel"
    ):
        for column, specification in enumerate(("DEMO-1", "DEMO-2"), start=4):
            criteria.append({
                "specificationCode": specification, "reportedAttribute": record["Test as supplied"],
                "reportedUnit": record["Unit"], "methodCode": record["Local method"],
                "criterionText": record[specification], "sourceLocator": _docx_location(panel_table, row, column),
            })
    protocol = {
        "protocolCode": source["sourceKey"], "issueDate": word_date(date_fields[1]),
        "snapshotDate": word_date(date_fields[2]), "productCode": context.split()[0],
        "productContextText": context, "manufacturingContextText": site,
        "specificationRuleText": rule, "evidenceLocators": [date_locator, context_locator, site_locator, rule_locator],
    }
    return source, evidence, protocol, studies, criteria


def report_records(root):
    source, evidence, _ = word_source(root, "report")
    claims, pulls, contexts = [], [], []
    paragraphs = table = 0
    context = dates = batch = arm = None
    for block in root.find(f"{W}body"):
        if block.tag == f"{W}p":
            paragraphs += 1
            text = _text(block)
            if WORD_HEADER.fullmatch(text):
                context = dates = batch = arm = None
            elif match := re.fullmatch(r"(MF-B\d+)(?:\s*/[^|]+)?\s*\|\s*(.+)", text):
                batch, arm = match.groups()
            elif text.startswith("Protocol:"):
                context = {key: value for key, value in (part.split(": ", 1) for part in text.split(" | "))}
                context["locator"] = f"word/document.xml; paragraph {paragraphs}"
            elif text.startswith("Report issue:"):
                issues = re.match(r"Report issue: ([^.]+)\.", text)
                checked(issues is not None, f"invalid Meridian report issue at paragraph {paragraphs}")
                dates = {age(pull): (date_text(pulled), date_text(tested))
                         for pull, pulled, tested in PULL_DATES.findall(text)}
                date_locator = f"word/document.xml; paragraph {paragraphs}"
                issue_date = word_date(issues[1])
            continue
        if block.tag != f"{W}tbl":
            continue
        table += 1
        rows = _docx_table_rows(block)
        checked(batch and context and dates, f"missing report context for table {table}")
        checked(rows and rows[0][1][:2] == ["Readout / local unit", "Method"], f"unexpected report table {table}")
        nominal_pulls = [age(value) for value in rows[0][1][2:]]
        checked(len(nominal_pulls) == len(dates) and set(nominal_pulls) == set(dates),
                f"report dates and pull headers differ in table {table}")
        checked(len(rows) > 2 and rows[1][1][:2] == ["Applicable specification", ""] and
                all(len(cells) == len(rows[0][1]) for _, cells in rows), f"incomplete report table {table}")
        study = context["Study"]
        contexts.append({
            "studyCode": study, "batchCode": batch, "studyType": arm, "conditionText": context["Storage"],
            "chamberCode": context["Chamber"], "protocolCode": context["Protocol"],
            "productCode": context["Product"], "sourceLocator": context["locator"], "issueDate": issue_date,
        })
        for column, (nominal_age, unit) in enumerate(nominal_pulls, start=3):
            actual_pull, test_date = dates[nominal_age, unit]
            pull = {
                "studyCode": study, "batchCode": batch, "nominalAge": nominal_age, "nominalAgeUnit": unit,
                "actualPullDate": actual_pull, "sampleState": "pulled", "specificationCode": rows[1][1][column-1],
                "specificationLocator": _docx_location(table, 2, column), "dateLocator": date_locator,
            }
            pulls.append(pull)
            for row, cells in rows[2:]:
                attribute, reported_unit = _split_heading(cells[0], DOCX_PAREN)
                locator = _docx_location(table, row, column)
                value = cells[column-1]
                checked(bool(attribute and reported_unit and cells[1] and value), f"incomplete result at {locator}")
                state = "not_evaluated" if value == "NE*" else "reported"
                claims.append({
                    "studyCode": study, "batchCode": batch, "nominalAge": nominal_age, "nominalAgeUnit": unit,
                    "reportedAttribute": attribute, "reportedUnit": reported_unit, "methodCode": cells[1],
                    "reportedValueText": value, "sourceLocator": locator, "resultStatus": state,
                    "testDate": test_date if state == "reported" else None, "testDateLocator": date_locator,
                })
    checked(bool(claims), "Meridian report has no result cells")
    source["issueDate"] = unique({context["issueDate"] for context in contexts}, "Meridian report issue date")
    return source, evidence, contexts, pulls, claims


def sheet_records(name, rows):
    checked(bool(rows), f"missing rows in {name}")
    columns = {_col_letter(address): label for address, label in rows[0].items()}
    checked(len(set(columns.values())) == len(columns), f"duplicate workbook column in {name}")
    for cells in rows[1:]:
        fields = {columns[_col_letter(address)]: (f"{name}!{address}", value) for address, value in cells.items()}
        yield fields, cells


def workbook_records(path):
    sheets = dict(_xlsx_sheets(path))
    selection = {
        "Readme": None, "Study_design": "source_cdmo", "Samples": "study_id",
        "Results": "source_cdmo", "Report_reconciliation": "related_report",
    }
    checked(set(sheets) == set(selection), "unexpected Meridian workbook sheets")
    studies = set()
    evidence, data = {}, {}
    for sheet, selector in selection.items():
        rows = sheets[sheet]
        evidence.update({f"{sheet}!{address}": value for address, value in rows[0].items()})
        data[sheet] = []
        for fields, cells in sheet_records(sheet, rows):
            value = fields[selector][1] if selector else None
            selected = {
                "source_cdmo": value == "Meridian" or fields.get("study_id", (None, ""))[1].startswith("MF-"),
                "study_id": value in studies or (value or "").startswith("MF-"),
                "related_report": (value or "").startswith("MF-STR-")
                or (fields.get("study_id", (None, ""))[1]).startswith("MF-"),
                None: True,
            }[selector]
            if selected:
                evidence.update({f"{sheet}!{address}": value for address, value in cells.items()})
                data[sheet].append(fields)
                if sheet == "Study_design":
                    checked(value == "Meridian", f"provider is not Meridian at {fields['source_cdmo'][0]}")
                    studies.add(fields["study_id"][1])
    checked(bool(studies), "workbook has no Meridian study design")
    return {"sourceKey": WORKBOOK_KEY, "documentType": "workbook"}, evidence, data
