---
name: meridian-extraction
description: Extract, verify, and standardize the Meridian stability pilot's matching Word report and Excel reconciliation claims against the CMC ontology. Use for the Meridian report and sponsor workbook's Report_reconciliation row CHECK-02, or a revision with the same layout.
---

# Extract and standardize Meridian evidence

Run from the CMC repository root. The Python tool reads both raw claims and checks each cited cell before emitting evidence JSON. Standardization uses RDFLib from the repository requirements and re-verifies saved evidence before applying the mapping.

```bash
meridian_output=$(mktemp -d)
python3 .agents/skills/meridian-extraction/scripts/meridian.py extract > "$meridian_output/evidence.json" &&
python3 .agents/skills/meridian-extraction/scripts/meridian.py standardize "$meridian_output/evidence.json" > "$meridian_output/standardized.json"
```

Use `verify` in place of `standardize` for a source verification report. Use `--report`, `--workbook`, and `--tracker-row` before the subcommand for revisions of the pilot sources. Use the same inputs for both commands. The default selection is the pilot case `CHECK-02`.

Report the mapped ontology term, both verified values and source locators, and the reconciliation status. Differing values on the same scale are valid evidence when both check out. Preserve both. If the tool exits with an error, report the failed source or mapping and resolve it before using the output.

Read [Meridian source layout and references](references/meridian-sources.md) when investigating a source layout, mapping, or contract mismatch. The standardized batch is the input to the later Neo4j loading step.
