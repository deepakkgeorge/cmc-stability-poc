# CMC stability POC

A small document-to-knowledge-graph demonstration for cross-CDMO stability questions. The path is extraction, then an ontology and knowledge graph, then OBDA later. This repository holds the foundations: the conceptual model, the gold logical model, synthetic source documents, and a BioPortal lookup client. It does not yet extract documents, load a database, or answer questions from a graph.

## What exists

- **Conceptual model.** [ontology/cmc_stability_conceptual.ttl](ontology/cmc_stability_conceptual.ttl) is an RDFS model (classes, properties, labels, comments, domain, range, and alignment links). The [Mermaid diagram](conceptual_data_model/conceptual_data_model.mmd) is generated from that file. The [ontology review](conceptual_data_model/ontology_review/README.md) records which external terms were reused and which were only aligned.
- **Gold logical model.** [logical_data_model/logical_data_model.dbml](logical_data_model/logical_data_model.dbml) and the [ERD](logical_data_model/logical_data_model.mmd). Nothing is loaded into Postgres.
- **Synthetic sources.** Six DOCX files from three fictional CDMOs (four batches, 15 studies, 448 result slots) and one Excel workbook (2 studies, 30 result slots). Together that is **478 unique result slots**, plus two copied assertions. Answer keys and **21 demo questions** are in [data/extraction_reference/](data/extraction_reference/).
- **BioPortal client.** [bioportal_api/](bioportal_api/) with offline unit tests.
- **Reference PDFs.** Public ICH, PMDA and research PDFs in `data/reference_sources/`. They are not mixed into the fictional product history, and they keep their own terms. See the licence section below.
- **Happy-flow load.** Postgres, on first start, creates the gold tables and loads only the Northstar frozen RNA-integrity chain for NS-B2401. Ontop answers that one question from those tables. See [docs/happy-flow.md](docs/happy-flow.md). GraphDB 11.4.1 Free still starts an empty `gene-kg` repository on port 7200, with security off and no password. See the [Docker lesson](docs/docker-lesson.md).

## What is planned

Extraction from the DOCX and Excel sources, SHACL shapes, loading the gold model, a triple store, Ontop or another OBDA mapping layer, and graph questions over the 21 demo cases. None of that is in this repository yet. Governance and validated GxP execution stay out of scope.

Start with the [dataset guide](data/README.md), the [process flow](process_flow/README.md), and [CMC_Stability_POC_Source_of_Truth.md](CMC_Stability_POC_Source_of_Truth.md). Decisions for this revision are in [docs/decisions/001-conceptual-model.md](docs/decisions/001-conceptual-model.md).

## Developer setup

Python 3.9 or newer. Generation of the Word and Excel sources uses only the standard library. Parsing the conceptual model needs `rdflib`, and the test run needs `pytest`.

```sh
python3 -m pip install -r requirements.txt
make test
```

| Command | What it does |
|---|---|
| `make setup` | Install `requirements.txt` |
| `make test` | Run the ontology, dataset and BioPortal tests from the repository root |
| `make generate-data` | Rebuild the DOCX, XLSX and answer keys. The seed is `20261202` |
| `make render-model` | Rebuild the Mermaid diagram from the Turtle file |
| `make lint` | Run Ruff on the tests and the model/data modules that are in the lint set |
| `make check` | Lint, then test |

`make test` includes a check that regenerating the sources does not change the committed answer keys. Edit `scripts/generate_mock_source_records.py` and run `make generate-data` together; do not hand-edit result values.

The BioPortal tests do not call the network. A live lookup still needs `BIOPORTAL_API_KEY`. See [bioportal_api/README.md](bioportal_api/README.md).

Docker is optional and is not required to run the tests. The lesson is [docs/docker-lesson.md](docs/docker-lesson.md).

## Licence

Code in this repository is under the [MIT licence](LICENSE).

That licence does not replace the terms of the bundled third-party reference PDFs. Those files are public documents kept for context. Do not treat them as project code, and cite them when you use them.

| File | Terms recorded for this project |
|---|---|
| `ich_q1a_r2.pdf`, `ich_q1b.pdf`, `ich_q1d.pdf`, `ich_q1e.pdf`, `ich_q5c.pdf`, `ich_q6a.pdf`, `ich_q6b.pdf` | ICH guidelines. Public guidance documents; cite the source. Not a software licence, and not permission to present the text as project content. |
| `pmda_moderna_review.pdf` | PMDA public review report. Cite the source and the page or table. |
| `kamiya_2022_mrna_lnp_stability.pdf` | Open-access paper, CC BY 4.0, as recorded in [the source register](data/reference_sources/source_register.csv). Keep attribution with any copied values. |

The register's `license_or_usage` column is the project note for each source. It is not a substitute for the publisher's own terms.
