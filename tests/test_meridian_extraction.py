import json
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / ".agents/skills/meridian-extraction/scripts/meridian.py"
WORKBOOK = ROOT / "data/raw/excel_sources/LNP101_supplemental_hold_tracker.xlsx"
SHEET_PATH = "xl/worksheets/sheet5.xml"
SHEET_NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def run_tool(*args, check=True):
    return subprocess.run(
        [sys.executable, str(TOOL), *args],
        cwd=ROOT,
        check=check,
        capture_output=True,
        text=True,
    )


def revised_workbook(destination, address, value):
    with ZipFile(WORKBOOK) as original, ZipFile(destination, "w") as revised:
        for name in original.namelist():
            contents = original.read(name)
            if name == SHEET_PATH:
                sheet = ET.fromstring(contents)
                cell = sheet.find(f".//s:c[@r='{address}']", SHEET_NS)
                next(node for node in cell.iter() if node.tag.endswith(("}t", "}v"))).text = value
                contents = ET.tostring(sheet)
            revised.writestr(name, contents)
    return destination


def test_both_source_claims_are_extracted_and_verified(tmp_path):
    result = run_tool("extract")
    report, workbook = json.loads(result.stdout)
    assert run_tool("extract").stdout == result.stdout
    assert report["sourceLocator"] == "word/document.xml; table 5; row 6; column 6"
    assert workbook["sourceLocator"] == "Report_reconciliation!G3"
    assert [report["reportedValueText"], workbook["reportedValueText"]] == ["87.2", "88.2"]
    assert report["sourceSha256"] != workbook["sourceSha256"]
    assert report["sourceKey"] == workbook["relatedReportCode"]
    for field in ("batchCode", "studyCode", "nominalAge", "nominalAgeUnit", "methodCode",
                  "reportedAttribute", "reportedUnit"):
        assert report[field] == workbook[field]

    saved = tmp_path / "evidence.json"
    saved.write_text(result.stdout, encoding="utf-8")
    verification = json.loads(run_tool("verify", str(saved)).stdout)
    assert verification["status"] == "verified"
    assert verification["reportedValueTextsDiffer"] is True
    assert [claim["reportedValueText"] for claim in verification["claims"]] == ["87.2", "88.2"]


@pytest.mark.parametrize(
    ("field", "revised", "message"),
    [
        ("reportedValueText", "99.9", "reportedValueText differs"),
        ("sourceLocator", "Report_reconciliation!G2", "sourceLocator differs"),
        ("unapprovedField", "extra", "undeclared evidence fields"),
    ],
)
def test_verification_rejects_edited_evidence(tmp_path, field, revised, message):
    records = json.loads(run_tool("extract").stdout)
    records[1][field] = revised
    saved = tmp_path / "edited.json"
    saved.write_text(json.dumps(records), encoding="utf-8")
    result = run_tool("verify", str(saved), check=False)
    assert result.returncode == 1
    assert not result.stdout
    assert message in result.stderr


def test_extract_reads_a_revised_value_and_detects_stale_evidence(tmp_path):
    saved = tmp_path / "evidence.json"
    saved.write_text(run_tool("extract").stdout, encoding="utf-8")
    workbook = revised_workbook(tmp_path / "revised.xlsx", "G3", "88.7")
    report, changed = json.loads(run_tool("--workbook", str(workbook), "extract").stdout)
    assert report["reportedValueText"] == "87.2"
    assert changed["reportedValueText"] == "88.7"
    assert changed["sourceLocator"] == "Report_reconciliation!G3"
    result = run_tool("--workbook", str(workbook), "verify", str(saved), check=False)
    assert result.returncode == 1
    assert "sourceSha256 differs" in result.stderr


def test_extract_rejects_a_workbook_row_for_the_wrong_batch(tmp_path):
    workbook = revised_workbook(tmp_path / "wrong-batch.xlsx", "C3", "MF-B2412")
    result = run_tool("--workbook", str(workbook), "extract", check=False)
    assert result.returncode == 1
    assert not result.stdout
    assert "batchCode differs from workbook" in result.stderr
