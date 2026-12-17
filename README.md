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
  gdb["GraphDB cmc-stability"]

  sources --> keys
  keys --> sql
  sql --> pg
  ttl --> map
  pg --> map
  map --> sparql
  gdb
```

Postgres holds the rows. Ontop reads those rows through a mapping file and answers SPARQL. It does not write triples by hand. GraphDB is started empty. The repository `cmc-stability` does not receive the happy-flow answer yet.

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

Do not hand-edit result values. Change `src/cmc_stability/sources/mock_records.py` and run `make generate-data`.

A live BioPortal lookup needs `BIOPORTAL_API_KEY`. Copy [.env.example](.env.example) to `.env`. See [docs/bioportal.md](docs/bioportal.md).

## Repository layout

| Path | What it holds |
|---|---|
| `src/cmc_stability/` | Library code: BioPortal client, source generators, diagram renderer, happy-flow question |
| `scripts/` | Thin command-line wrappers around that library |
| `ontology/conceptual.ttl` | RDFS conceptual model |
| `ontology/literals.ttl` | Fields the happy-flow question returns, such as the reported value and cell locator |
| `ontology/diagrams/` | Mermaid diagram generated from the Turtle file |
| `ontology/review/` | Which external terms were accepted and which were only aligned |
| `ontology/shapes/` | Reserved for SHACL shapes. Empty today |
| `mappings/` | Ontop mapping and the SPARQL question |
| `sql/` | Gold `CREATE TABLE` statements and the happy-flow `INSERT`s |
| `db/` | Gold model as DBML and an ERD |
| `data/raw/` | Six synthetic DOCX files and one Excel workbook |
| `data/gold/` | Answer keys, manifests, and 21 demo questions |
| `data/processed/` | Reserved for extracted rows. Empty today |
| `data/reference/` | Public PDFs and notes. Not part of the fictional batch history |
| `docs/` | Source of truth, process flow, happy flow, Docker lesson, and decisions |
| `tests/` | Ontology, dataset, happy-load, and BioPortal checks |
| `docker-compose.yml` | Postgres, Ontop, GraphDB, and a Python dev container |

## Status

| In the repository now | Not built yet |
|---|---|
| RDFS conceptual model and generated diagram | Extraction from the DOCX and Excel files |
| Gold table definitions | Loading the other studies into Postgres |
| Synthetic sources: 448 Word slots, 30 Excel slots, 478 unique slots, and 21 demo questions | Copying the Ontop answer into GraphDB |
| Happy-flow SQL for one Northstar chain | SHACL shapes |
| Ontop mapping that answers that one question | Mappings for the other 20 questions |
| Empty GraphDB 11.4.1 Free repository `cmc-stability` | A validated GxP system |

Governance and regulatory decisions stay out of scope. Fictional criteria are illustrative.

## Next steps

1. Load more of the synthetic studies into Postgres, still keeping each value on its source cell.
2. Extend the Ontop mapping one question at a time.
3. Save the answered graph in the `cmc-stability` GraphDB repository when that is useful.
4. Add SHACL checks after the happy path is trusted.

Read next: [the dataset guide](data/README.md), [the process flow](docs/process_flow.md), [the source of truth](docs/source_of_truth.md), and [the decision record](docs/decisions/001-conceptual-model.md).

## Licence

Code in this repository is under the [MIT licence](LICENSE).

That licence does not replace the terms of the bundled third-party reference PDFs. Those files are public documents kept for context. Cite them when you use them.

| File | Terms recorded for this project |
|---|---|
| `ich_q1a_r2.pdf`, `ich_q1b.pdf`, `ich_q1d.pdf`, `ich_q1e.pdf`, `ich_q5c.pdf`, `ich_q6a.pdf`, `ich_q6b.pdf` | ICH guidelines. Public guidance documents; cite the source. Not a software licence, and not permission to present the text as project content. |
| `pmda_moderna_review.pdf` | PMDA public review report. Cite the source and the page or table. |
| `kamiya_2022_mrna_lnp_stability.pdf` | Open-access paper, CC BY 4.0, as recorded in [the source register](data/reference/source_register.csv). Keep attribution with any copied values. |

The register's `license_or_usage` column is the project note for each source. It is not a substitute for the publisher's own terms.
