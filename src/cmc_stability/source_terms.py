"""Inventory the labels, units, methods and status words printed in the source files.

This is a source-term profile, not a mapping. It records what each provider
wrote, with one example location and a count. Later mapping work reads this
list. Every column heading is collected from the file layout. Attribute,
unit and method values are taken from the column names the current reports
already use. A new layout still contributes its headings, so a missing
label is visible. The script never reads the archived answer keys.
"""

from __future__ import annotations

import csv
import re
from collections import OrderedDict
from xml.etree import ElementTree as ET
from zipfile import ZipFile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
NS_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"

PROVIDER_BY_PREFIX = {"NS": "Northstar", "MF": "Meridian", "SB": "Summit"}
DOCX_HEADING = re.compile(r"^(?P<label>.+?)\s*\[(?P<unit>.+)\]$")
DOCX_PAREN = re.compile(r"^(?P<label>.+?)\s*\((?P<unit>.+)\)$")
ALIAS = re.compile(r"\bMB-71\b")
CENSORED = re.compile(r"^<\s*\d")

FIELDNAMES = [
    "provider",
    "term_kind",
    "term_text",
    "paired_unit",
    "source_file",
    "source_location",
    "occurrence_count",
]


def _text(node):
    return "".join(part.text or "" for part in node.iter(f"{W}t")).strip()


def _provider_from_docx(path):
    prefix = path.name.split("-", 1)[0]
    if prefix not in PROVIDER_BY_PREFIX:
        raise ValueError(f"cannot tell the provider from {path.name}")
    return PROVIDER_BY_PREFIX[prefix]


class Inventory:
    def __init__(self):
        self.rows = OrderedDict()

    def add(self, provider, term_kind, term_text, source_file, source_location, paired_unit=""):
        text = (term_text or "").strip()
        if not text:
            return
        key = (provider, term_kind, text, paired_unit or "")
        if key not in self.rows:
            self.rows[key] = {
                "provider": provider,
                "term_kind": term_kind,
                "term_text": text,
                "paired_unit": paired_unit or "",
                "source_file": source_file,
                "source_location": source_location,
                "occurrence_count": 1,
            }
            return
        self.rows[key]["occurrence_count"] += 1

    def as_rows(self):
        return sorted(
            self.rows.values(),
            key=lambda row: (row["provider"], row["term_kind"], row["term_text"], row["paired_unit"]),
        )


def _docx_tables(root):
    body = root.find(f"{W}body")
    tables = []
    paragraphs = []
    table_index = 0
    paragraph_index = 0
    for child in list(body):
        if child.tag == f"{W}p":
            paragraph_index += 1
            paragraphs.append((paragraph_index, _text(child)))
        elif child.tag == f"{W}tbl":
            table_index += 1
            rows = []
            for row_index, tr in enumerate(child.findall(f"{W}tr"), start=1):
                cells = [_text(tc) for tc in tr.findall(f"{W}tc")]
                rows.append((row_index, cells))
            tables.append((table_index, rows))
    return tables, paragraphs


def _docx_location(table, row, column):
    return f"word/document.xml; table {table}; row {row}; column {column}"


def _split_heading(text, pattern):
    match = pattern.match(text)
    if not match:
        return text, ""
    return match.group("label").strip(), match.group("unit").strip()


def _add_status(inventory, provider, text, source_file, location):
    value = (text or "").strip()
    if value in {"NE*", "pending", "not_due", "pulled", "reported"}:
        inventory.add(provider, "status_word", value, source_file, location)
    elif CENSORED.match(value):
        inventory.add(provider, "status_word", value, source_file, location)


def _scan_docx(path, inventory, source_file):
    provider = _provider_from_docx(path)
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    tables, paragraphs = _docx_tables(root)

    for table_index, rows in tables:
        if not rows:
            continue
        header_row, headers = rows[0]
        for column, heading in enumerate(headers, start=1):
            inventory.add(
                provider,
                "column_heading",
                heading,
                source_file,
                _docx_location(table_index, header_row, column),
            )
            label, unit = _split_heading(heading, DOCX_HEADING)
            if unit:
                inventory.add(provider, "attribute_label", label, source_file,
                              _docx_location(table_index, header_row, column), unit)
                inventory.add(provider, "unit", unit, source_file,
                              _docx_location(table_index, header_row, column))

        header_map = {name: index for index, name in enumerate(headers)}
        for row_index, cells in rows[1:]:
            for column, value in enumerate(cells, start=1):
                location = _docx_location(table_index, row_index, column)
                if ALIAS.search(value):
                    inventory.add(provider, "batch_alias", "MB-71", source_file, location)
                _add_status(inventory, provider, value, source_file, location)

            if {"Test as supplied", "Unit", "Local method"} <= set(headers):
                label = cells[header_map["Test as supplied"]]
                unit = cells[header_map["Unit"]]
                method = cells[header_map["Local method"]]
                inventory.add(provider, "attribute_label", label, source_file,
                              _docx_location(table_index, row_index, header_map["Test as supplied"] + 1), unit)
                inventory.add(provider, "unit", unit, source_file,
                              _docx_location(table_index, row_index, header_map["Unit"] + 1))
                inventory.add(provider, "method_code", method, source_file,
                              _docx_location(table_index, row_index, header_map["Local method"] + 1))
            elif headers[:2] == ["Test", "Method"] and len(cells) >= 2:
                inventory.add(provider, "attribute_label", cells[0], source_file,
                              _docx_location(table_index, row_index, 1))
                inventory.add(provider, "method_code", cells[1], source_file,
                              _docx_location(table_index, row_index, 2))
            elif "Readout / local unit" in header_map and "Method" in header_map:
                readout = cells[header_map["Readout / local unit"]]
                if readout and readout != "Applicable specification":
                    label, unit = _split_heading(readout, DOCX_PAREN)
                    inventory.add(provider, "attribute_label", label, source_file,
                                  _docx_location(table_index, row_index, header_map["Readout / local unit"] + 1),
                                  unit)
                    if unit:
                        inventory.add(provider, "unit", unit, source_file,
                                      _docx_location(table_index, row_index, header_map["Readout / local unit"] + 1))
                method = cells[header_map["Method"]]
                if method:
                    inventory.add(provider, "method_code", method, source_file,
                                  _docx_location(table_index, row_index, header_map["Method"] + 1))
            elif {"Determination", "Unit", "Procedure"} <= set(headers):
                label = cells[header_map["Determination"]]
                unit = cells[header_map["Unit"]]
                method = cells[header_map["Procedure"]]
                inventory.add(provider, "attribute_label", label, source_file,
                              _docx_location(table_index, row_index, header_map["Determination"] + 1), unit)
                inventory.add(provider, "unit", unit, source_file,
                              _docx_location(table_index, row_index, header_map["Unit"] + 1))
                inventory.add(provider, "method_code", method, source_file,
                              _docx_location(table_index, row_index, header_map["Procedure"] + 1))

    for paragraph_index, text in paragraphs:
        location = f"word/document.xml; paragraph {paragraph_index}"
        if ALIAS.search(text):
            inventory.add(provider, "batch_alias", "MB-71", source_file, location)
        if "NE*" in text:
            inventory.add(provider, "status_word", "NE*", source_file, location)


def _xlsx_target(target):
    target = target.lstrip("/")
    if target.startswith("xl/"):
        return target
    return "xl/" + target


def _shared_strings(archive):
    if "xl/sharedStrings.xml" not in archive.namelist():
        return []
    root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
    return ["".join(item.itertext()) for item in root.findall(f"{S}si")]


def _xlsx_cell_value(cell, shared):
    kind = cell.attrib.get("t")
    if kind == "s":
        node = cell.find(f"{S}v")
        if node is None or node.text is None:
            return ""
        return shared[int(node.text)]
    if kind == "inlineStr":
        return "".join(cell.itertext()).strip()
    node = cell.find(f"{S}v")
    if node is not None and node.text is not None:
        return node.text
    return "".join(cell.itertext()).strip()


def _xlsx_sheets(path):
    with ZipFile(path) as archive:
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        shared = _shared_strings(archive)
        targets = {
            rel.attrib["Id"]: rel.attrib["Target"]
            for rel in rels.findall(f"{NS_REL}Relationship")
        }
        sheets = []
        for sheet in workbook.findall(f"{S}sheets/{S}sheet"):
            name = sheet.attrib["name"]
            target = targets[sheet.attrib[R_ID]]
            xml = ET.fromstring(archive.read(_xlsx_target(target)))
            rows = []
            for row in xml.findall(f"{S}sheetData/{S}row"):
                cells = {}
                for cell in row.findall(f"{S}c"):
                    cells[cell.attrib["r"]] = _xlsx_cell_value(cell, shared)
                rows.append(cells)
            sheets.append((name, rows))
    return sheets


def _col_letter(address):
    return "".join(ch for ch in address if ch.isalpha())


def _scan_xlsx(path, inventory, source_file):
    sheets = dict(_xlsx_sheets(path))
    for sheet_name, rows in sheets.items():
        if not rows:
            continue
        headers = rows[0]
        header_by_col = {_col_letter(address): value for address, value in headers.items()}
        for address, heading in headers.items():
            inventory.add("Workbook", "column_heading", heading, source_file, f"{sheet_name}!{address}")

        if sheet_name == "Results":
            for cells in rows[1:]:
                by_header = {header_by_col.get(_col_letter(address), ""): (address, value)
                             for address, value in cells.items()}
                provider = by_header.get("source_cdmo", ("", ""))[1] or "Workbook"
                for field, kind in (
                    ("source_attribute", "attribute_label"),
                    ("source_unit", "unit"),
                    ("method_id", "method_code"),
                ):
                    if field in by_header:
                        address, value = by_header[field]
                        unit = by_header.get("source_unit", ("", ""))[1] if kind == "attribute_label" else ""
                        inventory.add(provider, kind, value, source_file, f"{sheet_name}!{address}",
                                      unit if kind == "attribute_label" else "")
                if "source_value" in by_header:
                    address, value = by_header["source_value"]
                    _add_status(inventory, provider, value, source_file, f"{sheet_name}!{address}")
                if "result_state" in by_header:
                    address, value = by_header["result_state"]
                    _add_status(inventory, provider, value, source_file, f"{sheet_name}!{address}")
        elif sheet_name == "Samples":
            for cells in rows[1:]:
                by_header = {header_by_col.get(_col_letter(address), ""): (address, value)
                             for address, value in cells.items()}
                if "sample_state" in by_header:
                    address, value = by_header["sample_state"]
                    _add_status(inventory, "Workbook", value, source_file, f"{sheet_name}!{address}")
        elif sheet_name == "Report_reconciliation":
            for cells in rows[1:]:
                by_header = {header_by_col.get(_col_letter(address), ""): (address, value)
                             for address, value in cells.items()}
                related = by_header.get("related_report", ("", ""))[1]
                provider = PROVIDER_BY_PREFIX.get(related.split("-", 1)[0], "Workbook")
                for field, kind in (
                    ("source_attribute", "attribute_label"),
                    ("source_unit", "unit"),
                    ("method_id", "method_code"),
                ):
                    if field in by_header:
                        address, value = by_header[field]
                        unit = by_header.get("source_unit", ("", ""))[1] if kind == "attribute_label" else ""
                        inventory.add(provider, kind, value, source_file, f"{sheet_name}!{address}",
                                      unit if kind == "attribute_label" else "")


def collect(repo_root):
    inventory = Inventory()
    raw_root = repo_root / "data" / "raw"
    documents = sorted((raw_root / "cdmo_documents").glob("*.docx"))
    workbooks = sorted((raw_root / "excel_sources").glob("*.xlsx"))
    if len(documents) != 6 or len(workbooks) != 1:
        raise SystemExit(
            f"expected 6 Word files and 1 workbook, found {len(documents)} and {len(workbooks)}"
        )
    for path in documents:
        _scan_docx(path, inventory, str(path.relative_to(repo_root)))
    for path in workbooks:
        _scan_xlsx(path, inventory, str(path.relative_to(repo_root)))
    return inventory.as_rows()


def write_csv(rows, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_location(repo_root, source_file, source_location):
    path = repo_root / source_file
    if path.suffix == ".docx":
        with ZipFile(path) as archive:
            root = ET.fromstring(archive.read("word/document.xml"))
        tables, paragraphs = _docx_tables(root)
        paragraph = re.fullmatch(r"word/document.xml; paragraph (\d+)", source_location)
        if paragraph:
            index = int(paragraph.group(1))
            for paragraph_index, text in paragraphs:
                if paragraph_index == index:
                    return text
            raise KeyError(source_location)
        cell = re.fullmatch(
            r"word/document.xml; table (\d+); row (\d+); column (\d+)",
            source_location,
        )
        if not cell:
            raise KeyError(source_location)
        table_index, row_index, column_index = (int(part) for part in cell.groups())
        for current_table, rows in tables:
            if current_table != table_index:
                continue
            for current_row, cells in rows:
                if current_row == row_index:
                    return cells[column_index - 1]
        raise KeyError(source_location)
    if path.suffix == ".xlsx":
        sheet_name, address = source_location.split("!", 1)
        for name, rows in _xlsx_sheets(path):
            if name != sheet_name:
                continue
            for cells in rows:
                if address in cells:
                    return cells[address]
        raise KeyError(source_location)
    raise ValueError(source_file)
