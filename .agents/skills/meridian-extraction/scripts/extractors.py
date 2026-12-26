"""Read the Meridian pilot's evidence from the source DOCX and XLSX."""

import re
from hashlib import sha256

from cmc_stability.source_terms import (
    DOCX_PAREN,
    W,
    _col_letter,
    _docx_location,
    _docx_root,
    _docx_table_rows,
    _split_heading,
    _text,
    _xlsx_sheets,
)

SHEET = "Report_reconciliation"
WORKBOOK_KEY = "LNP101_supplemental_hold_tracker"
WORKBOOK_FIELDS = {
    "study_id": "studyCode",
    "batch_id": "batchCode",
    "nominal_age": "nominalAge",
    "age_unit": "nominalAgeUnit",
    "source_attribute": "reportedAttribute",
    "copied_value": "reportedValueText",
    "source_unit": "reportedUnit",
    "method_id": "methodCode",
    "related_report": "relatedReportCode",
}
REPORT_HEADING = re.compile(r"(MF-STR-[0-9-]+)\s*\|\s*Revision\b")
BATCH_HEADING = re.compile(r"(MF-B[0-9]+)(?:\s*/[^|]+)?\s*\|")
STUDY_HEADING = re.compile(r"(?:^|\|\s*)Study:\s*([^|]+)")


def file_digest(path):
    return sha256(path.read_bytes()).hexdigest()


def only_match(matches, description):
    if len(matches) != 1:
        raise ValueError(f"expected one {description}, found {len(matches)}")
    return matches[0]


def extract_workbook(path, tracker_id):
    source_digest = file_digest(path)
    rows = dict(_xlsx_sheets(path)).get(SHEET)
    if not rows:
        raise ValueError(f"{path.name}: missing or empty {SHEET} sheet")

    columns = {
        field: only_match(
            [_col_letter(address) for address, text in rows[0].items() if text == field],
            f"{SHEET} column named {field}",
        )
        for field in ("tracker_row_id", *WORKBOOK_FIELDS)
    }
    tracker_column = columns["tracker_row_id"]
    data_rows = [
        {_col_letter(address): (address, value) for address, value in row.items()}
        for row in rows[1:]
    ]
    row = only_match(
        [cells for cells in data_rows if cells.get(tracker_column, ("", ""))[1] == tracker_id],
        f"{SHEET} row with tracker ID {tracker_id}",
    )
    fields = {}
    for field, key in WORKBOOK_FIELDS.items():
        cell = row.get(columns[field])
        if cell is None or not cell[1].strip():
            raise ValueError(f"{SHEET} row {tracker_id}: missing {field}")
        fields[key] = cell[1]

    if not re.fullmatch(r"MF-STR-[0-9-]+", fields["relatedReportCode"]):
        raise ValueError(f"{SHEET} row {tracker_id}: expected a Meridian report reference")
    if not re.fullmatch(r"[0-9]+", fields["nominalAge"]):
        raise ValueError(f"{SHEET} row {tracker_id}: expected a nonnegative integer nominal age")
    fields["nominalAge"] = int(fields["nominalAge"])
    return {
        "sourceKey": WORKBOOK_KEY,
        "sourceSha256": source_digest,
        "sourceLocator": f"{SHEET}!{row[columns['copied_value']][0]}",
        "measurementProviderCode": "MF",
        **fields,
    }


def _study_tables(path, study):
    body = _docx_root(path).find(f"{W}body")
    if body is None:
        raise ValueError(f"{path.name}: missing Word document body")
    table_number = 0
    report_code = batch_code = study_code = None
    for block in body:
        if block.tag == f"{W}p":
            text = _text(block)
            report = REPORT_HEADING.match(text)
            batch = BATCH_HEADING.match(text)
            section = STUDY_HEADING.search(text)
            if report:
                report_code, batch_code, study_code = report[1], None, None
            elif batch:
                batch_code, study_code = batch[1], None
            elif section:
                study_code = section[1].strip()
        elif block.tag == f"{W}tbl":
            table_number += 1
            if study_code == study:
                yield report_code, batch_code, table_number, _docx_table_rows(block)


def _report_cells(path, selector):
    study = selector["studyCode"]
    pull = f"{selector['nominalAge']} {selector['nominalAgeUnit']}"
    for report_code, batch_code, table_number, rows in _study_tables(path, study):
        if not rows:
            continue
        headers = rows[0][1]
        if not {"Readout / local unit", "Method"}.issubset(headers):
            continue
        indexes = [
            only_match([i for i, name in enumerate(headers) if name == column], f"{study} column {column}")
            for column in ("Readout / local unit", "Method", pull)
        ]
        label_index, method_index, value_index = indexes
        for row_number, cells in rows[1:]:
            if len(cells) <= max(indexes):
                raise ValueError(f"{study} table {table_number} row {row_number}: incomplete Word row")
            label, unit = _split_heading(cells[label_index], DOCX_PAREN)
            if (label, cells[method_index]) != (selector["reportedAttribute"], selector["methodCode"]):
                continue
            yield {
                "sourceKey": report_code,
                "sourceLocator": _docx_location(table_number, row_number, value_index + 1),
                "measurementProviderCode": "MF",
                "studyCode": study,
                "batchCode": batch_code,
                "nominalAge": selector["nominalAge"],
                "nominalAgeUnit": selector["nominalAgeUnit"],
                "methodCode": cells[method_index],
                "reportedAttribute": label,
                "reportedUnit": unit,
                "reportedValueText": cells[value_index],
            }


def extract_report(path, selector):
    source_digest = file_digest(path)
    record = only_match(
        list(_report_cells(path, selector)),
        f"Meridian report cell for {selector['studyCode']}, {selector['nominalAge']} "
        f"{selector['nominalAgeUnit']}, {selector['reportedAttribute']}, {selector['methodCode']}",
    )
    if not record["reportedValueText"]:
        raise ValueError(f"{path.name}: empty result cell at {record['sourceLocator']}")
    for report_key, workbook_key in (
        ("sourceKey", "relatedReportCode"),
        ("batchCode", "batchCode"),
        ("reportedUnit", "reportedUnit"),
    ):
        if record[report_key] != selector[workbook_key]:
            raise ValueError(
                f"{path.name}: {report_key} differs from workbook {workbook_key} at {selector['sourceLocator']}"
            )
    return {**record, "sourceSha256": source_digest}
