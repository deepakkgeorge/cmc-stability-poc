# CMC stability POC

A small demonstration of a cross-CDMO stability knowledge graph. Three fictional contract manufacturers report stability results for one product, LNP-101, in different layouts and words. The project keeps each source value attached to the document cell it came from, and uses a shared model so a question can be asked across those sources.

The first working slice answers one question: how frozen RNA integrity for batch NS-B2401 changed from month 0 to month 12. The answer is 97.0% to 95.0%, with the two Northstar report cells named. The other studies are in the synthetic files and answer keys, and are not loaded into the database yet.

## Architecture

```mermaid
flowchart LR
  sources["DOCX and Excel sources"]
  keys["Answer keys"]
  sql["SQL schema and happy-flow load"]
  pg["Postgres gold tables"]
  ttl["RDFS ontology"]
  map["Ontop mapping"]
  sparql["SPARQL answer"]
  gdb["GraphDB gene-kg"]

  sources --> keys
  keys --> sql
  sql --> pg
  ttl --> map
  pg --> map
  map --> sparql
  gdb
```

Postgres holds the rows. Ontop reads those rows through a mapping file and answers SPARQL. It does not write triples by hand. GraphDB is started empty. The repository `gene-kg` does not receive the happy-flow answer yet.

## Five-minute quickstart

Python 3.9 or newer, and Docker Desktop if you want the question answered live. Tests do not need Docker.

```sh
python3 -m pip install -r requirements.txt
make test
```

`make test` checks the ontology, the synthetic answer keys, and the BioPortal client. It does not call the network.

To ask the happy-flow question, start Docker Desktop, then from this folder:

```sh
docker compose down -v
docker compose up -d postgres ontop
python3 scripts/ask_happy_question.py
```

`down -v` clears an older empty database so Postgres runs the SQL files on the next start. The first `up` downloads images. When the script succeeds it prints the 97.0% and 95.0% line. Details are in [docs/happy-flow.md](docs/happy-flow.md). A longer Docker explanation is in [docs/docker-lesson.md](docs/docker-lesson.md).

| Command | What it does |
|---|---|
| `make setup` | Install `requirements.txt` |
| `make test` | Run the tests from the repository root |
| `make generate-data` | Rebuild the DOCX, XLSX, and answer keys. Seed `20261202` |
| `make render-model` | Rebuild the Mermaid diagram from the Turtle file |
| `make lint` | Run Ruff on the current lint set |
| `make check` | Lint, then test |

Do not hand-edit result values. Change `scripts/generate_mock_source_records.py` and run `make generate-data`.

A live BioPortal lookup needs `BIOPORTAL_API_KEY`. Copy [bioportal_api/.env.example](bioportal_api/.env.example) to `bioportal_api/.env`. See [bioportal_api/README.md](bioportal_api/README.md).

## Repository layout

| Path | What it holds |
|---|---|
| `ontology/` | RDFS conceptual model and the literal fields the happy-flow question returns |
| `conceptual_data_model/` | Generated Mermaid diagram and the ontology review |
| `logical_data_model/` | Gold Postgres model as DBML and an ERD |
| `sql/` | `CREATE TABLE` statements and the happy-flow `INSERT`s |
| `ontop/` | Ontop mapping and the SPARQL question |
| `data/cdmo_documents/` | Six synthetic DOCX protocols and reports |
| `data/excel_sources/` | One synthetic workbook |
| `data/extraction_reference/` | Answer keys, manifests, and 21 demo questions |
| `data/reference_sources/` | Public PDFs and notes. Not part of the fictional batch history |
| `scripts/` | Generators, diagram renderer, BioPortal review, happy-flow question |
| `bioportal_api/` | Read-only BioPortal client |
| `docs/` | Happy flow, Docker lesson, and design decisions |
| `process_flow/` | How a stability question is read |
| `tests/` | Ontology, dataset, and happy-load checks |
| `docker-compose.yml` | Postgres, Ontop, GraphDB, and a Python dev container |

## Status

| In the repository now | Not built yet |
|---|---|
| RDFS conceptual model and generated diagram | Extraction from the DOCX and Excel files |
| Gold table definitions | Loading the other studies into Postgres |
| Synthetic sources, answer keys, 21 demo questions | Copying the Ontop answer into GraphDB |
| Happy-flow SQL for one Northstar chain | SHACL shapes |
| Ontop mapping that answers that one question | Mappings for the other 20 questions |
| Empty GraphDB 11.4.1 Free repository `gene-kg` | A validated GxP system |

Governance and regulatory decisions stay out of scope. Fictional criteria are illustrative.

## Next steps

1. Load more of the synthetic studies into Postgres, still keeping each value on its source cell.
2. Extend the Ontop mapping one question at a time.
3. Save the answered graph in `gene-kg` when that is useful.
4. Add SHACL checks after the happy path is trusted.

Read next: [the dataset guide](data/README.md), [the process flow](process_flow/README.md), [the source of truth](CMC_Stability_POC_Source_of_Truth.md), and [the decision record](docs/decisions/001-conceptual-model.md).

## Licence

Code in this repository is under the [MIT licence](LICENSE).

That licence does not replace the terms of the bundled third-party reference PDFs. Those files are public documents kept for context. Cite them when you use them.

| File | Terms recorded for this project |
|---|---|
| `ich_q1a_r2.pdf`, `ich_q1b.pdf`, `ich_q1d.pdf`, `ich_q1e.pdf`, `ich_q5c.pdf`, `ich_q6a.pdf`, `ich_q6b.pdf` | ICH guidelines. Public guidance documents; cite the source. Not a software licence, and not permission to present the text as project content. |
| `pmda_moderna_review.pdf` | PMDA public review report. Cite the source and the page or table. |
| `kamiya_2022_mrna_lnp_stability.pdf` | Open-access paper, CC BY 4.0, as recorded in [the source register](data/reference_sources/source_register.csv). Keep attribution with any copied values. |

The register's `license_or_usage` column is the project note for each source. It is not a substitute for the publisher's own terms.
