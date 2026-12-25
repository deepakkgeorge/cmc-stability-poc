"""The source-term inventory is generated from the raw files and points at real cells."""

import csv
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from cmc_stability.source_terms import _docx_tables, _xlsx_sheets, collect, read_location

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "mappings" / "source_terms.csv"
SCRIPT = ROOT / "scripts" / "list_source_terms.py"
RAW = ROOT / "data" / "raw"


def rows():
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_inventory_is_regenerated_from_the_raw_files():
    before = CSV_PATH.read_text(encoding="utf-8")
    subprocess.check_call([sys.executable, str(SCRIPT)], cwd=ROOT)
    assert CSV_PATH.read_text(encoding="utf-8") == before
    generated = collect(ROOT)
    committed = rows()
    assert committed == [
        {key: str(row[key]) for key in committed[0]}
        for row in generated
    ]


def test_expected_attribute_pairs_and_hard_cases_are_listed():
    listed = rows()
    attributes = [row for row in listed if row["term_kind"] == "attribute_label"]
    word_pairs = {
        (row["provider"], row["term_text"], row["paired_unit"])
        for row in attributes
        if row["source_file"].endswith(".docx") and row["paired_unit"]
    }
    assert len(word_pairs) == 24
    assert ("Northstar", "Appearance", "text") in {
        (row["provider"], row["term_text"], row["paired_unit"]) for row in attributes
    }
    assert ("Meridian", "Appearance", "text") in {
        (row["provider"], row["term_text"], row["paired_unit"]) for row in attributes
    }
    texts = {(row["term_kind"], row["term_text"]) for row in listed}
    assert ("batch_alias", "MB-71") in texts
    assert ("status_word", "NE*") in texts
    assert ("status_word", "pending") in texts
    assert ("status_word", "<0.10") in texts
    assert ("method_code", "ZAVG-5R") in texts
    assert ("attribute_label", "Osmolarity") in texts
    assert ("unit", "Å") in texts


def test_every_row_points_to_a_real_source_location():
    for row in rows():
        found = read_location(ROOT, row["source_file"], row["source_location"])
        assert row["term_text"] in found or found == row["term_text"]
        assert "archive" not in row["source_file"]
        assert int(row["occurrence_count"]) >= 1


def test_every_source_heading_is_listed():
    listed = {
        (row["provider"], row["term_text"])
        for row in rows()
        if row["term_kind"] == "column_heading"
    }
    prefixes = {"NS": "Northstar", "MF": "Meridian", "SB": "Summit"}
    for path in sorted((RAW / "cdmo_documents").glob("*.docx")):
        provider = prefixes[path.name.split("-", 1)[0]]
        with ZipFile(path) as package:
            root = ET.fromstring(package.read("word/document.xml"))
        tables, _paragraphs = _docx_tables(root)
        for _table_index, table_rows in tables:
            if not table_rows:
                continue
            _header_row, headers = table_rows[0]
            for heading in headers:
                if heading:
                    assert (provider, heading) in listed
    workbook = next((RAW / "excel_sources").glob("*.xlsx"))
    for _sheet_name, sheet_rows in _xlsx_sheets(workbook):
        if not sheet_rows:
            continue
        for heading in sheet_rows[0].values():
            if heading:
                assert ("Workbook", heading) in listed


def test_ne_star_points_at_the_missing_result_cell():
    ne_rows = [row for row in rows() if row["term_text"] == "NE*"]
    assert len(ne_rows) == 1
    assert "table" in ne_rows[0]["source_location"]
    found = read_location(ROOT, ne_rows[0]["source_file"], ne_rows[0]["source_location"])
    assert found == "NE*"


def test_excel_reader_resolves_shared_strings(tmp_path):
    workbook = tmp_path / "shared.xlsx"
    with ZipFile(workbook, "w") as package:
        package.writestr(
            "xl/sharedStrings.xml",
            """<?xml version="1.0" encoding="UTF-8"?>
            <sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
              <si><t>Appearance</t></si>
            </sst>""",
        )
        package.writestr(
            "xl/worksheets/sheet1.xml",
            """<?xml version="1.0" encoding="UTF-8"?>
            <worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
              <sheetData>
                <row r="1"><c r="A1" t="s"><v>0</v></c></row>
              </sheetData>
            </worksheet>""",
        )
        package.writestr(
            "xl/workbook.xml",
            """<?xml version="1.0" encoding="UTF-8"?>
            <workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
                      xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
              <sheets><sheet name="Results" sheetId="1" r:id="rId1"/></sheets>
            </workbook>""",
        )
        package.writestr(
            "xl/_rels/workbook.xml.rels",
            """<?xml version="1.0" encoding="UTF-8"?>
            <Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
              <Relationship Id="rId1"
                Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"
                Target="worksheets/sheet1.xml"/>
            </Relationships>""",
        )
    sheets = dict(_xlsx_sheets(workbook))
    assert sheets["Results"][0]["A1"] == "Appearance"


def test_script_does_not_read_the_archive():
    source = (ROOT / "src" / "cmc_stability" / "source_terms.py").read_text(encoding="utf-8")
    script = SCRIPT.read_text(encoding="utf-8")
    assert "archive/" not in source
    assert "archive/" not in script
    assert "data/gold" not in source
    assert "data/gold" not in script
