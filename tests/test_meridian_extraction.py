import json
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pytest

from cmc_stability.meridian_load import _batch_parameters, _verify_readback, connection_settings
from cmc_stability.meridian_standardization import standardize_verified_pair

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / ".agents/skills/meridian-extraction/scripts/meridian.py"
REPORT = ROOT / "data/raw/cdmo_documents/MF-STR-101-02.docx"
WORKBOOK = ROOT / "data/raw/excel_sources/LNP101_supplemental_hold_tracker.xlsx"
MAPPING = ROOT / "mappings/meridian-pilot.json"
ONTOLOGY = ROOT / "ontology/cmc-stability-ontology.ttl"
CMC = "https://w3id.org/cmc-stability#"
PERCENT = "http://qudt.org/vocab/unit/PERCENT"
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


def standardize_from_sources(tmp_path, *options):
    saved = tmp_path / "evidence.json"
    saved.write_text(run_tool(*options, "extract").stdout, encoding="utf-8")
    return json.loads(run_tool(*options, "standardize", str(saved)).stdout)


def test_standardize_preserves_both_claims_under_one_ontology_linked_result(tmp_path):
    batch = standardize_from_sources(tmp_path)
    assert standardize_from_sources(tmp_path) == batch
    assert batch["mappingVersion"] == "meridian-pilot-v1"
    assert batch["ontologyVersion"] == "0.5.0"
    assert batch["qualityAttribute"] == {
        "ontologyIri": f"{CMC}rnaIntegrity",
        "code": "rna_integrity",
        "name": "RNA integrity",
    }
    result = batch["result"]
    assert result["ontologyIri"] == f"{CMC}Result"
    assert result["qualityAttributeIri"] == batch["qualityAttribute"]["ontologyIri"]
    assert result["reconciliationStatus"] == "unresolved_conflict"
    assert "normalizedValueText" not in result

    report, workbook = batch["assertions"]
    assert [report["reportedValueText"], workbook["reportedValueText"]] == ["87.2", "88.2"]
    assert [report["normalizedValueText"], workbook["normalizedValueText"]] == ["87.2", "88.2"]
    assert report["normalizedUnitIri"] == workbook["normalizedUnitIri"] == PERCENT
    assert report["sourceLocator"] == "word/document.xml; table 5; row 6; column 6"
    assert workbook["sourceLocator"] == "Report_reconciliation!G3"
    assert report["id"] != workbook["id"]
    assert report["ontologyIri"] == workbook["ontologyIri"] == f"{CMC}SourceAssertion"
    assert report["resultId"] == workbook["resultId"] == result["id"]
    assert [report["sourceId"], workbook["sourceId"]] == [source["id"] for source in batch["sources"]]
    assert [source["filename"] for source in batch["sources"]] == [REPORT.name, WORKBOOK.name]
    assert all(source["ontologyIri"] == f"{CMC}Source" for source in batch["sources"])
    assert workbook["relatedReportCode"] == batch["sources"][0]["sourceKey"]


def test_revised_workbook_with_equal_decimal_preserves_two_claims(tmp_path):
    original = standardize_from_sources(tmp_path)
    workbook = revised_workbook(tmp_path / "matching.xlsx", "G3", "87.20")
    revised = standardize_from_sources(tmp_path, "--workbook", str(workbook))
    assert revised["result"]["id"] == original["result"]["id"]
    assert revised["result"]["reconciliationStatus"] == "duplicate_match"
    assert revised["assertions"][0] == original["assertions"][0]
    assert revised["assertions"][1]["id"] != original["assertions"][1]["id"]
    assert revised["assertions"][1]["reportedValueText"] == "87.20"
    assert revised["assertions"][1]["normalizedValueText"] == "87.20"


def test_standardize_rejects_unverified_evidence(tmp_path):
    records = json.loads(run_tool("extract").stdout)
    records[1]["sourceLocator"] = "Report_reconciliation!G2"
    saved = tmp_path / "edited.json"
    saved.write_text(json.dumps(records), encoding="utf-8")
    result = run_tool("standardize", str(saved), check=False)
    assert result.returncode == 1
    assert not result.stdout
    assert "sourceLocator differs from source evidence" in result.stderr


def test_verified_nonnumeric_claim_is_rejected_by_the_decimal_mapping(tmp_path):
    workbook = revised_workbook(tmp_path / "nonnumeric.xlsx", "G3", "NaN")
    options = ("--workbook", str(workbook))
    saved = tmp_path / "evidence.json"
    saved.write_text(run_tool(*options, "extract").stdout, encoding="utf-8")
    result = run_tool(*options, "standardize", str(saved), check=False)
    assert result.returncode == 1
    assert not result.stdout
    assert "expected a decimal value at Report_reconciliation!G3" in result.stderr


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("ontologyVersion", "0.4.0", "requires CMC ontology version 0.4.0"),
        ("attributeIri", f"{CMC}unknownAttribute", "missing the declaration"),
        ("attributeIri", f"{CMC}rnaEncapsulation", "Full length RNA is not an ontology label"),
        ("unitIri", "http://qudt.org/vocab/unit/UNITLESS", "missing the declaration"),
    ],
)
def test_standardize_rejects_incompatible_ontology_mapping(tmp_path, field, value, message):
    records = json.loads(run_tool("extract").stdout)
    mapping = json.loads(MAPPING.read_text(encoding="utf-8"))
    mapping[field] = value
    candidate = tmp_path / "mapping.json"
    candidate.write_text(json.dumps(mapping), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        standardize_verified_pair(records, (REPORT, WORKBOOK), mapping_path=candidate, ontology_path=ONTOLOGY)


def test_neo4j_readback_checks_both_claims_and_their_relationships(tmp_path):
    batch = standardize_from_sources(tmp_path)
    expected = _batch_parameters(batch)
    claims = [
        {
            "assertion": dict(row["assertion"]),
            "sources": [dict(row["source"])],
            "resultIds": [batch["result"]["id"]],
        }
        for row in expected["claims"]
    ]
    readback = {"result": expected["result"], "attributes": [expected["attribute"]], "claims": claims[::-1]}
    assert _verify_readback(readback, expected) == claims

    claims[1]["assertion"]["reportedValueText"] = "87.2"
    with pytest.raises(ValueError, match="source assertion differs"):
        _verify_readback(readback, expected)
    claims[1]["assertion"]["reportedValueText"] = "88.2"
    claims[1]["resultIds"].append("another-result")
    with pytest.raises(ValueError, match="exactly one result"):
        _verify_readback(readback, expected)


def test_loader_uses_only_the_selected_env_file(tmp_path, monkeypatch):
    monkeypatch.setenv("NEO4J_PASSWORD", "other-project-password")
    env = tmp_path / ".env"
    env.write_text("NEO4J_URI=neo4j+s://example.invalid\nNEO4J_USERNAME=neo4j\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing settings in .env: NEO4J_PASSWORD"):
        connection_settings(env)

    with env.open("a", encoding="utf-8") as file:
        file.write("NEO4J_PASSWORD='${this-is-literal}'\n")
    assert connection_settings(env) == ("neo4j+s://example.invalid", ("neo4j", "${this-is-literal}"), "neo4j")
