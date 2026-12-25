# Archive

These files are kept for reference. They are not part of the current build.

New extraction, mapping, loading, or checking code must never read this folder.

The tests here are not run by `make test`.

## `data/gold/`

Early answer keys, manifests, validation summaries, 24 candidate term mappings, and 21 demo questions. They were generated with the synthetic Word files and workbook. They are useful to compare with later. The new work does not have to match them.

The generators in `tools/` still write these files here, so a later revision of the report can refresh the keys without putting them back on the build path.

## BioPortal

The BioPortal client, command-line scripts, preferences file, offline test, setup note, example environment file, and `ontology/review/` notes. They were used to look up candidate ontology terms. They are archived, not deleted.

| Path | What it is |
|---|---|
| `src/cmc_stability/bioportal/` | Read-only BioPortal client and `ontology_preferences.json` |
| `scripts/bioportal.py` | Command-line wrapper for that client |
| `scripts/retrieve_review.py` | Script that saved the November 2026 lookup evidence |
| `tests/test_bioportal_client.py` | Offline checks for the client |
| `docs/bioportal.md` | How the client was set up and run |
| `.env.example` | Placeholder for a BioPortal API key |
| `ontology/review/` | Alignment notes, lookup summary, evidence JSON, and relationship decisions |
