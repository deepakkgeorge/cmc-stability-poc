"""Synthetic sources, answer keys and demo questions stay in one generation."""

import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REF = DATA / "extraction_reference"


def read_csv(name):
    with (REF / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def data_digest():
    digest = hashlib.sha256()
    for path in sorted(DATA.rglob("*")):
        if path.is_file():
            digest.update(str(path.relative_to(DATA)).encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def test_documented_counts_and_question_total():
    summary = json.loads((REF / "validation_summary.json").read_text(encoding="utf-8"))
    excel = json.loads((REF / "excel_validation_summary.json").read_text(encoding="utf-8"))
    questions = read_csv("demo_questions.csv")
    assert summary["result_slots"] == 448
    assert summary["linked_studies"] == 15
    assert summary["missing_results"] == 1
    assert summary["out_of_specification"] == 2
    assert summary["out_of_trend"] == 2
    assert summary["ich_studies"] == 3
    assert summary["seed"] == 20261202
    assert excel["result_slots"] == 30
    assert excel["new_studies"] == 2
    assert len(questions) == 21
    assert len(read_csv("expected_term_mappings.csv")) == 24
    readme = (DATA / "README.md").read_text(encoding="utf-8")
    source = (ROOT / "CMC_Stability_POC_Source_of_Truth.md").read_text(encoding="utf-8")
    assert "fourteen demo" not in readme.lower()
    assert "fourteen question" not in readme.lower()
    for text in (readme, source, (ROOT / "README.md").read_text(encoding="utf-8")):
        assert "448" in text
        assert "478" in text
        assert "21" in text


def test_hard_cases_and_realistic_flags():
    rows = read_csv("expected_results.csv")
    conflict = next(
        row for row in rows
        if row["source_batch_id"] == "MF-B2413"
        and row["study_arm"] == "Refrigerated hold"
        and row["pull_value"] == "3"
        and row["attribute_code"] == "integrity"
    )
    assert conflict["source_value"] == "87.2"
    cross = read_csv("expected_cross_source_cases.csv")
    unresolved = next(row for row in cross if row["case_id"] == "XLS-CONFLICT-01")
    assert unresolved["report_value"] == "87.2"
    assert unresolved["tracker_value"] == "88.2"
    missing = [row for row in rows if row["source_value"] == ""]
    assert len(missing) == 1
    assert missing[0]["source_text"] == "NE*"
    assert missing[0]["test_date"] == ""
    assert any("MB-71" in row["source_batch_alias"] for row in rows)
    assert any(row["source_method"] == "ZAVG-5R" for row in rows)
    origins = [row for row in rows if row["attribute_code"] == "potency" and row["pull_value"] == "0"]
    assert origins and all(float(row["source_value"]) == 100.0 for row in origins)
    assert all(row["test_date"] for row in rows if row["source_value"])
    assert any(row["study_arm"] == "ICH accelerated 40/75" for row in rows)
    assert sum("outside_demo_spec" in row["synthetic_case_tags"] for row in rows) == 2
    assert sum("borderline_out_of_trend" in row["synthetic_case_tags"] for row in rows) == 2
    questions = {row["case_id"]: row for row in read_csv("demo_questions.csv")}
    assert "87.2" in questions["Q03"]["expected_answer"]
    assert "88.2" in questions["XLS-Q05"]["expected_answer"]
    assert "2025-02-03" in questions["Q12"]["expected_answer"]
    assert "NE*" in questions["Q04"]["expected_answer"]


def test_reported_value_is_the_replicate_mean():
    for row in read_csv("expected_results.csv"):
        if not row["source_value"]:
            assert row["replicate_1"] == ""
            continue
        replicates = [float(row[f"replicate_{index}"]) for index in (1, 2, 3)]
        digits = int(row["value_decimals"])
        assert round(sum(replicates) / 3, digits) == float(row["source_value"])


def test_regenerating_sources_matches_the_answer_keys():
    before = data_digest()
    subprocess.check_call([sys.executable, "scripts/generate_cdmo_documents.py"], cwd=ROOT)
    subprocess.check_call([sys.executable, "scripts/generate_excel_source.py"], cwd=ROOT)
    assert data_digest() == before
