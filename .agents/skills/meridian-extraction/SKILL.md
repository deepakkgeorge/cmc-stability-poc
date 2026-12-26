---
name: meridian-extraction
description: Dry-run the Meridian Word protocol, Word report and Meridian rows in the sponsor workbook. Also extract, verify, standardize, or load the original two-claim pilot.
---

# Ingest Meridian evidence

Run from the CMC repository root. The Python tool reads both raw claims and checks each cited cell before emitting evidence JSON. Standardization uses RDFLib from the repository requirements and re-verifies saved evidence before applying the mapping.

Use the offline dry run for the full Meridian intake. The count arguments below verify the repository's current three source files. Omit `--summary` to emit the graph batch, stable result IDs, and raw evidence keyed by source and locator. For a supported revision, pass `--protocol`, `--report`, or `--workbook` before `dry-run` and choose the expected counts for that source set.

```bash
python3 .agents/skills/meridian-extraction/scripts/meridian.py dry-run \
  --expect-results 207 --expect-claims 208 --summary
```

The dry run has no database connection. For authorized full intake, save its complete JSON, then use `load-intake` and `verify-intake` with the saved file. Rerun `load-intake` with `--expect-replay` to require zero graph changes. See the [full intake load and checks](../../../docs/meridian-ingestion-contract.md#publish-and-audit-the-full-batch). The `load` command below is scoped to the original two-claim pilot.

## Original pilot

```bash
meridian_output=$(mktemp -d)
python3 .agents/skills/meridian-extraction/scripts/meridian.py extract > "$meridian_output/evidence.json" &&
python3 .agents/skills/meridian-extraction/scripts/meridian.py standardize "$meridian_output/evidence.json" > "$meridian_output/standardized.json"
```

Use `verify` in place of `standardize` for a source verification report. Use `--report`, `--workbook`, and `--tracker-row` before the subcommand for revisions of the pilot sources. Use the same inputs for both commands. The default selection is the pilot case `CHECK-02`.

Report the mapped ontology term, both verified values and source locators, and the reconciliation status. Differing values on the same scale are valid evidence when both check out. Preserve both. If the tool exits with an error, report the failed source or mapping and resolve it before using the output.

For an authorized Neo4j load, use `load` in place of `standardize` with the same verified evidence file. Read the [Aura load instructions](../../../docs/meridian-ingestion-contract.md#aura-load-and-replay) for connection settings and expected replay behavior. The command re-verifies and standardizes the evidence before writing, then reports the graph read-back and replay counts.

Read [Meridian source layout and references](references/meridian-sources.md) when investigating a source layout, mapping, or contract mismatch.
