"""Extract, verify, standardize, and load the Meridian pilot's two source claims."""

import argparse
import json
import sys
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))

from extractors import extract_report, extract_workbook, file_digest  # noqa: E402

from cmc_stability.source_terms import read_location  # noqa: E402

REPORT = ROOT / "data/raw/cdmo_documents/MF-STR-101-02.docx"
WORKBOOK = ROOT / "data/raw/excel_sources/LNP101_supplemental_hold_tracker.xlsx"
MAPPING = ROOT / "mappings/meridian-pilot.json"
ONTOLOGY = ROOT / "ontology/cmc-stability-ontology.ttl"


def _verify_records(records, expected):
    if not isinstance(records, list) or len(records) != len(expected):
        raise ValueError("expected an array with one report claim and one workbook claim")
    for number, (actual, source) in enumerate(zip(records, expected), start=1):
        if not isinstance(actual, dict) or actual.keys() != source.keys():
            raise ValueError(f"record {number}: missing or undeclared evidence fields")
        for key, value in source.items():
            if type(actual[key]) is not type(value) or actual[key] != value:
                raise ValueError(f"record {number}: {key} differs from source evidence at {source['sourceLocator']}")


def _verify_locators(records, paths):
    for record, path in zip(records, paths):
        location = record["sourceLocator"]
        if read_location(path.parent, path.name, location) != record["reportedValueText"]:
            raise ValueError(f"{path.name}: value differs from the cited cell at {location}")
        if file_digest(path) != record["sourceSha256"]:
            raise ValueError(f"{path.name}: source bytes changed during extraction")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=REPORT)
    parser.add_argument("--workbook", type=Path, default=WORKBOOK)
    parser.add_argument("--tracker-row", default="CHECK-02")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("extract", help="print the two verified evidence records as JSON")
    verify = commands.add_parser("verify", help="compare saved evidence records with the source files")
    verify.add_argument("records", type=Path)
    standardize = commands.add_parser("standardize", help="verify saved evidence and build an ontology-checked batch")
    standardize.add_argument("records", type=Path)
    load = commands.add_parser("load", help="load the verified batch into Neo4j and check replay")
    load.add_argument("records", type=Path)
    args = parser.parse_args()

    try:
        paths = (args.report, args.workbook)
        inputs = paths if args.command == "extract" else (*paths, args.records)
        if any(path.resolve().is_relative_to(ROOT / "archive") for path in inputs):
            raise ValueError("choose input files outside the archive")
        workbook = extract_workbook(args.workbook, args.tracker_row)
        report = extract_report(args.report, workbook)
        records = [report, workbook]
        _verify_locators(records, paths)
        if args.command != "extract":
            _verify_records(json.loads(args.records.read_text(encoding="utf-8")), records)
        if args.command in ("standardize", "load"):
            from cmc_stability.meridian_standardization import standardize_verified_pair

            result = standardize_verified_pair(records, paths, mapping_path=MAPPING, ontology_path=ONTOLOGY)
            if args.command == "load":
                from cmc_stability.meridian_load import load_meridian_batch

                result = load_meridian_batch(result, env_path=ROOT / ".env", cypher_dir=ROOT / "cypher")
        elif args.command == "verify":
            result = {
                "status": "verified",
                "claims": [
                    {key: record[key] for key in ("sourceKey", "sourceLocator", "reportedValueText")}
                    for record in records
                ],
                "reportedValueTextsDiffer": report["reportedValueText"] != workbook["reportedValueText"],
            }
        else:
            result = records
    except (OSError, ValueError, KeyError, IndexError, ParseError, BadZipFile) as error:
        parser.exit(1, f"Meridian extraction: {error}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
