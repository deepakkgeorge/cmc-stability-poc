# Meridian source layout and references

| Source | Evidence layout |
|---|---|
| [Meridian Word report](../../../../data/raw/cdmo_documents/MF-STR-101-02.docx) | Section paragraphs identify the printed report, batch, and study. The table uses `Readout / local unit`, `Method`, and nominal pull headers such as `3 month`. Word locators count tables, rows, and cells from 1. |
| [Sponsor Excel workbook](../../../../data/raw/excel_sources/LNP101_supplemental_hold_tracker.xlsx) | `Report_reconciliation` identifies the transcription by `tracker_row_id`. Its columns supply the study, batch, nominal pull, readout, method and related report. The locator points to the actual `copied_value` cell. |

The workbook row selects a Word measurement by study, nominal pull, reported attribute and method. The extractor checks that the Word section independently confirms the related report and batch and that both sources print the same unit. The two value texts can differ. The tool reopens each cited value cell and checks both file hashes, and the verification command also compares every field in the saved JSON with the evidence fetched again. A missing or ambiguous match fails the run.

- The [Meridian ingestion contract](../../../../docs/meridian-ingestion-contract.md) defines the evidence fields, provenance keys, and downstream graph representation.
- The [CMC ontology](../../../../ontology/cmc-stability-ontology.ttl) defines what a result, a source assertion, and a source mean. Use it when checking graph terminology or a later standardization rule.
- The [source-term inventory](../../../../mappings/source_terms.csv) is a reference for how providers print labels and units. The raw files supply the values, context and locators used for verification.
