# CMC stability proof of concept

This project is a small demonstration of how stability results from three fictional contract manufacturers can be kept with the document cell they came from, then lined up under one shared model.

All product names, batches, studies, and numbers in `data/raw/` are synthetic. They are not real company or regulatory data.

The next build follows [docs/build-plan.md](docs/build-plan.md): ontology, mappings, Python extraction, one local Postgres schema, then a Neo4j graph rebuilt from Postgres.

Extraction, loading, and Neo4j are not built yet.

## Where things live

| Path | What it holds |
|---|---|
| `data/raw/` | Six synthetic Word files and one Excel workbook. These are the source documents. |
| `data/processed/` | Empty folder reserved for extracted rows. |
| `data/reference/` | Public papers and guidance PDFs. They are separate from the fictional batch history. |
| `ontology/` | The conceptual model, a generated diagram, and a small literals file. |
| `sql/001_gold_schema.sql` | Starting table definitions for Postgres. |
| `docs/build-plan.md` | The step-by-step plan for the new build. |
| `docs/decisions/001-conceptual-model.md` | Why the conceptual model looks the way it does. |
| `tools/` | Scripts that can rebuild the synthetic Word files, workbook, and archived answer keys. |
| `archive/` | Early answer keys and the BioPortal lookup work. Reference only. New extraction code must not read it. |
| `tests/` | Checks for the ontology and the synthetic dataset. |

## Set up and run the tests

You need Python 3.9 or newer.

```sh
python3 -m pip install -r requirements.txt
make test
```

`make test` checks that the ontology file parses, that the diagram matches the ontology, and that the synthetic sources still match the archived answer keys. It does not need a database or a network.

| Command | What it does |
|---|---|
| `make setup` | Install the Python packages in `requirements.txt` |
| `make test` | Run the tests |
| `make lint` | Check the Python code style |
| `make check` | Lint, then test |
| `make render-model` | Rebuild `ontology/diagrams/conceptual.mmd` from the Turtle file |
| `make generate-data` | Rebuild the synthetic Word files, workbook, and archived answer keys |

Do not hand-edit the result values in the Word files or workbook. If a revised report is needed later, change `tools/sources/mock_records.py` and run `make generate-data`.

## Licence

Code in this repository is under the [MIT licence](LICENSE).

That licence does not replace the terms of the bundled third-party reference PDFs. Those files are public documents kept for context. Cite them when you use them.

| File | Terms recorded for this project |
|---|---|
| `ich_q1a_r2.pdf`, `ich_q1b.pdf`, `ich_q1d.pdf`, `ich_q1e.pdf`, `ich_q5c.pdf`, `ich_q6a.pdf`, `ich_q6b.pdf` | ICH guidelines. Public guidance documents; cite the source. Not a software licence, and not permission to present the text as project content. |
| `pmda_moderna_review.pdf` | PMDA public review report. Cite the source and the page or table. |
| `kamiya_2022_mrna_lnp_stability.pdf` | Open-access paper, CC BY 4.0, as recorded in [the source register](data/reference/source_register.csv). Keep attribution with any copied values. |

The register's `license_or_usage` column is the project note for each source. It is not a substitute for the publisher's own terms.
