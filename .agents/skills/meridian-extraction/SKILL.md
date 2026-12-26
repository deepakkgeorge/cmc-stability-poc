---
name: meridian-extraction
description: Extract and verify the Meridian stability pilot's matching Word report and Excel reconciliation claims. Use for the raw Meridian report and the sponsor workbook's Report_reconciliation row CHECK-02, or a revision with the same layout.
---

# Extract Meridian evidence

Run from the CMC repository root. The Python tool reads the raw files, extracts both claims, and checks each cited cell before emitting the evidence JSON. Verify saved JSON against the source files before reporting it as verified.

```bash
meridian_output=$(mktemp -d)
python3 .agents/skills/meridian-extraction/scripts/meridian.py extract > "$meridian_output/evidence.json" &&
python3 .agents/skills/meridian-extraction/scripts/meridian.py verify "$meridian_output/evidence.json"
```

Use `--report`, `--workbook`, and `--tracker-row` before the subcommand when the user provides revisions or another Meridian reconciliation row with this layout. Use the same inputs for extraction and verification. The default selection is the pilot case `CHECK-02`.

Report each verified value and source locator. Differing values are valid evidence when both check out. Preserve both. If the tool exits with an error, report the failed source or field and resolve it against the raw inputs before using the output.

Read [Meridian source layout and references](references/meridian-sources.md) when investigating a source layout, provenance, or contract mismatch. The current skill produces evidence for the next ingestion step. Standardization and graph writes belong to the later pipeline stages.
