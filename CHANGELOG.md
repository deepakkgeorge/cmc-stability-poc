# Changelog

## 2026-12-26

Unit conversion follows QUDT. Each unit keeps `qudt:conversionMultiplier`, which converts that unit to SI. The project `Unit Conversion` class and its conversion individuals are removed. The ontology version IRI is `https://w3id.org/cmc-stability/0.5.0`. See [docs/decisions/005-units-values-and-iris.md](docs/decisions/005-units-values-and-iris.md).

## 2026-12-25

The ontology reuses QUDT units, records conversion factors, and adds normalized value, normalized unit, comparator, scheduled pull date and actual pull date. The ontology IRI is `https://w3id.org/cmc-stability`, with version IRI `https://w3id.org/cmc-stability/0.4.0`. See [docs/decisions/005-units-values-and-iris.md](docs/decisions/005-units-values-and-iris.md). Step 2 mappings are not written yet.

The ontology is scoped to ten competency questions. Alignment terms stay as `rdfs:seeAlso` and are not declared as classes. `cmc:Condition` is the only condition class. See [docs/decisions/004-competency-scope.md](docs/decisions/004-competency-scope.md).

The ontology now declares an ontology IRI, a version IRI and the other FAIR metadata. Reused classes and properties carry the source label, definition and synonyms. Generic relations reuse public IRIs from IAO, OBI, RO, BFO, IOF, Allotrope, ENVO and IDMP-O. Domain and range are omitted on those generic relations. Datatype properties are in the ontology. See [docs/decisions/003-ontology-review.md](docs/decisions/003-ontology-review.md).

The ontology file is `ontology/cmc-stability-ontology.ttl`.

Step 1 of [docs/build-plan.md](docs/build-plan.md): CMCP-O v1.1.1 and IDMP-O 1.5.0 are copied into `ontology/external/`. The conceptual model reuses IDMP-O analytical method, places Study Protocol under plan specification, and records close matches as `rdfs:seeAlso`. The glossary names each Step 0 quality attribute, with provider labels as SKOS synonyms. Alignments are proposed for review in [docs/decisions/002-cmcp-idmp-alignment.md](docs/decisions/002-cmcp-idmp-alignment.md).

Step 0 of [docs/build-plan.md](docs/build-plan.md): `make list-terms` writes `mappings/source_terms.csv` from the six Word files and the workbook. The list records each printed label, unit, method code, column heading, status word and the MB-71 alias, with one source location. It does not map those terms.

Repository cleanup so the next build can follow the build plan. Extraction, Postgres loading, and Neo4j are not built yet.

- The previous `main` is bookmarked as the annotated tag `before-cleanup-2026-12-25`.
- Early answer keys, including the 21 demo questions, moved to `archive/data/gold/`. They are a reference, not a target the new work must match.
- BioPortal client, scripts, preferences, test, notes, env example, and `ontology/review/` moved to `archive/`.
- Synthetic source generators moved to `tools/`. They still rebuild the Word files and workbook, and they write answer keys to the archive.
- Ontop, GraphDB, Docker, the single-question demo, `docs/process_flow.md`, `docs/source_of_truth.md`, and `db/` were removed.

## 2026-12-02

Foundations, then one happy-flow question. Extraction of the documents, SHACL shapes, and mappings for the other questions are not built. Postgres does load one chain, and Ontop answers one SPARQL question from those rows.

- The repository is a small Python project: `pyproject.toml`, `requirements.txt`, `Makefile`, root `.gitignore`, EditorConfig, a Ruff config, pre-commit hooks, GitHub Actions, and an MIT licence. Third-party reference PDFs keep their own terms; the README lists them.
- The conceptual model is an RDFS Turtle file. Accepted external classes are used by their original IRIs. A project class exists only where no IRI was accepted. The Mermaid diagram is generated from the Turtle file.
- Generic `dct:relation` edges are now named properties. ENVO "derives from part of" and RO "causal agent in process" are no longer asserted; see [docs/decisions/001-conceptual-model.md](docs/decisions/001-conceptual-model.md).
- R24, R31 and R33–R36 are restored as project properties. Harmonised numbers stay on the source assertion. A batch alias is a candidate match, never a merge.
- Synthetic results use seeded degradation kinetics, measurement noise and three replicates, with test dates, one ICH-style stress set on NS-B2401, two out-of-specification sentinels and two out-of-trend sentinels. The 87.2 versus 88.2 conflict, the unresolved alias, the method change, the missing `NE*` result and the two criterion versions are unchanged in kind.
- `docker-compose.yml` starts Postgres, a Python dev container, Ontop, and GraphDB 11.4.1 Free. The first Postgres start loads only the Northstar frozen RNA-integrity happy flow. GraphDB repository `cmc-stability` stays empty. The happy-flow notes lived in `docs/happy-flow.md`, which this later cleanup removed.
