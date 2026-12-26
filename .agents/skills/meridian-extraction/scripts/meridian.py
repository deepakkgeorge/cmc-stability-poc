"""Dry-run all Meridian inputs or run the original two-claim pilot."""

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
PROTOCOL = ROOT / "data/raw/cdmo_documents/MF-STP-101-02.docx"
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
    parser.add_argument("--protocol", type=Path, default=PROTOCOL)
    parser.add_argument("--report", type=Path, default=REPORT)
    parser.add_argument("--workbook", type=Path, default=WORKBOOK)
    parser.add_argument("--tracker-row", default="CHECK-02")
    commands = parser.add_subparsers(dest="command", required=True)
    dry_run = commands.add_parser("dry-run", help="verify the Meridian documents and print an offline graph batch")
    dry_run.add_argument("--expect-results", type=int)
    dry_run.add_argument("--expect-claims", type=int)
    dry_run.add_argument("--summary", action="store_true", help="print verification counts and review items only")
    load_intake = commands.add_parser("load-intake", help="revalidate and load a full Meridian dry-run batch")
    verify_intake = commands.add_parser("verify-intake", help="verify a full Meridian snapshot with the Neo4j CLI")
    for command in (load_intake, verify_intake):
        command.add_argument("batch", type=Path)
        command.add_argument("--expect-database", help="require the project connection to target this database")
        command.add_argument("--expect-results", type=int)
        command.add_argument("--expect-claims", type=int)
    load_intake.add_argument("--expect-replay", action="store_true", help="roll back if a replay would change the graph")
    commands.add_parser("extract", help="print the two verified evidence records as JSON")
    verify = commands.add_parser("verify", help="compare saved evidence records with the source files")
    verify.add_argument("records", type=Path)
    standardize = commands.add_parser("standardize", help="verify saved evidence and build an ontology-checked batch")
    standardize.add_argument("records", type=Path)
    load = commands.add_parser("load", help="load the verified batch into Neo4j and check replay")
    load.add_argument("records", type=Path)
    args = parser.parse_args()

    try:
        if args.command in ("dry-run", "load-intake", "verify-intake"):
            from cmc_stability.meridian_intake import build_dry_run

            paths = (args.protocol, args.report, args.workbook)
            inputs = paths if args.command == "dry-run" else (*paths, args.batch)
            if any(path.resolve().is_relative_to(ROOT / "archive") for path in inputs):
                raise ValueError("choose input files outside the archive")
            batch = build_dry_run(paths, ontology_path=ONTOLOGY, pilot_mapping_path=MAPPING,
                                  expected_results=args.expect_results, expected_claims=args.expect_claims)
            if args.command == "dry-run":
                result = {"status": batch["status"], **batch["summary"]} if args.summary else batch
            else:
                from cmc_stability.meridian_publish import audit_intake, publish_intake

                if json.loads(args.batch.read_text(encoding="utf-8")) != batch:
                    raise ValueError("saved intake differs from the fresh dry run of the selected sources")
                target = {"env_path": ROOT / ".env", "expected_database": args.expect_database}
                if args.command == "load-intake":
                    result = publish_intake(batch, schema_dir=ROOT / "cypher/schema", replay=args.expect_replay, **target)
                else:
                    result = audit_intake(batch, audit_query=ROOT / "cypher/meridian/audit_intake.cypher", **target)
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return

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
