# Changelog

## 2026-12-02

Foundations, then one happy-flow question. Extraction of the documents, SHACL shapes, and mappings for the other questions are not built. Postgres does load one chain, and Ontop answers one SPARQL question from those rows.

- The repository is a small Python project: `pyproject.toml`, `requirements.txt`, `Makefile`, root `.gitignore`, EditorConfig, a Ruff config, pre-commit hooks, GitHub Actions, and an MIT licence. Third-party reference PDFs keep their own terms; the README lists them.
- The conceptual model is an RDFS Turtle file. Accepted external classes are used by their original IRIs. A project class exists only where no IRI was accepted. The Mermaid diagram is generated from the Turtle file.
- Generic `dct:relation` edges are now named properties. ENVO "derives from part of" and RO "causal agent in process" are no longer asserted; see [docs/decisions/001-conceptual-model.md](docs/decisions/001-conceptual-model.md).
- R24, R31 and R33–R36 are restored as project properties. Harmonised numbers stay on the source assertion. A batch alias is a candidate match, never a merge.
- Synthetic results use seeded degradation kinetics, measurement noise and three replicates, with test dates, one ICH-style stress set on NS-B2401, two out-of-specification sentinels and two out-of-trend sentinels. The 87.2 versus 88.2 conflict, the unresolved alias, the method change, the missing `NE*` result and the two criterion versions are unchanged in kind.
- `docker-compose.yml` starts Postgres, a Python dev container, Ontop, and GraphDB 11.4.1 Free. The first Postgres start loads only the Northstar frozen RNA-integrity happy flow. GraphDB repository `cmc-stability` stays empty. See [docs/happy-flow.md](docs/happy-flow.md).
