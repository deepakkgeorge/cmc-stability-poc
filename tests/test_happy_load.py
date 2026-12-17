"""The happy-flow seed matches the Northstar answer-key cells."""

import csv
from pathlib import Path

from rdflib import Graph

ROOT = Path(__file__).resolve().parents[1]


def test_happy_seed_matches_answer_key():
    load = (ROOT / "sql" / "002_happy_load.sql").read_text(encoding="utf-8")
    with (ROOT / "data" / "extraction_reference" / "expected_results.csv").open(
        newline="", encoding="utf-8"
    ) as handle:
        rows = {row["record_id"]: row for row in csv.DictReader(handle)}
    for record_id in ("SYN-NS-1-LT-0-4", "SYN-NS-1-LT-12-4"):
        source = rows[record_id]
        assert source["source_attribute"] == "RNA integrity"
        assert source["source_batch_id"] == "NS-B2401"
        assert source["study_arm"] == "Long-term frozen"
        assert source["source_value"] in load
        assert source["source_location"] in load
        assert record_id in load
    assert "97.0" in load and "95.0" in load
    assert load.count("INSERT INTO gold.source_assertion") == 1


def test_literals_file_parses():
    graph = Graph()
    graph.parse(ROOT / "ontology" / "cmc_stability_literals.ttl")
    assert len(graph) > 0


def test_question_names_the_same_cells():
    query = (ROOT / "ontop" / "happy_question.rq").read_text(encoding="utf-8")
    script = (ROOT / "scripts" / "ask_happy_question.py").read_text(encoding="utf-8")
    assert 'cmc:batchCode "NS-B2401"' in query
    assert 'cmc:studyCode "NS-LT-2411"' in query
    assert 'cmc:attributeCode "integrity"' in query
    assert "97.0" in script and "95.0" in script
    assert "word/document.xml; table 1; row 2; column 6" in script
    assert "word/document.xml; table 1; row 6; column 6" in script
