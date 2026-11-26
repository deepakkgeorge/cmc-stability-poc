# CMC stability POC

A small document-to-knowledge-graph demonstration for cross-CDMO stability questions.

See the [process flow](process_flow/README.md), [conceptual data model](conceptual_data_model/conceptual_data_model.mmd), and Gold [logical ERD](logical_data_model/logical_data_model.mmd) and [PostgreSQL DBML](logical_data_model/logical_data_model.dbml).

Start with [the dataset guide and story](data/README.md). Six synthetic Word documents in [data/cdmo_documents](data/cdmo_documents) provide three protocols and three reports covering four batches and 384 result slots. An independent Excel workbook in `data/excel_sources/` adds two studies and 30 result slots, plus duplicate/conflicting transcriptions for reconciliation. Separate extraction answer keys, candidate term mappings and 21 demo questions are in `data/extraction_reference/`.

Public research measurements and regulatory/reference PDFs are grouped in `data/reference_sources/` for separate evidence and context questions. They are not mixed into the fictional product's stability history. Governance and validated GxP execution are outside the POC.

Regenerate the synthetic documents and their checked answer keys with `python3 scripts/generate_cdmo_documents.py`. Generate the workbook with `python3 scripts/generate_excel_source.py`. No intermediate CSV pools are needed.

[CMC_Stability_POC_Source_of_Truth.md](CMC_Stability_POC_Source_of_Truth.md) records the objective and current dataset scope. Document preparation is complete; extraction, ontology implementation and graph question answering remain to be built.
