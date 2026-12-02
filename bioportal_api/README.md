# BioPortal API access

Read-only ontology term searches and concept lookups for the CMC stability conceptual model. Uses Python 3.9+ and its standard library; no package installation, MCP server or model provider is required.

## Local setup

1. Open `.env` in this folder and enter your BioPortal key after `BIOPORTAL_API_KEY=`. An empty file has already been created. For a fresh checkout, copy `.env.example` to `.env` first.
2. Keep the real key in `.env` only, or supply it through the process environment. A process environment variable takes precedence over the file.
3. Run the commands below from the `cmc-stability-poc` directory.

`.gitignore` excludes `.env` and other `.env.*` files while allowing the empty `.env.example` template. The local file is plain text, not encrypted. Do not paste keys into commands, output files or source code. For hosted execution, supply the environment variable through the platform's secret manager.

## Source preferences and strategies

[ontology_preferences.json](ontology_preferences.json) stores editable source tiers and the C01–C19 assignments from the conceptual model review. See the [current conceptual diagram](../conceptual_data_model/conceptual_data_model.mmd). These are retrieval preferences, not approved ontology bindings.

| Strategy | Behavior |
|---|---|
| `preferred` (default) | Search only the selected profile's first tier. |
| `tiered` | Search each tier in order. Finish the whole tier, then stop if the unique exact-label/synonym count meets `--min-exact` (default 1). Broad hits alone do not stop retrieval. |
| `grouped` | Search all configured tiers and return separate source groups in preference order. |

Every ontology is queried separately so one source cannot crowd another out of its first page. Within a group, BioPortal's ranking is retained. Exact lexical matching is a stopping heuristic, not evidence of semantic suitability. Tiered search can miss better concepts in later tiers; use `grouped` for comparison or increase `--min-exact`. No strategy selects a term automatically or searches all of BioPortal implicitly.

| Profile | First tier | Later tier | Intended searches |
|---|---|---|---|
| `general` | OBI, AFO, IAO | NCIT, PATO, CHEBI | Broad conceptual investigation |
| `product` | NCIT | CHEBI, OBI, AFO | Product, formulation, batch, packaging, organization, location |
| `substance` | CHEBI | NCIT, OBI | Substance identity |
| `study` | OBI | NCIT, AFO, IAO | Study and protocol |
| `condition` | OBI, PATO | NCIT, AFO | Conditions |
| `sampling` | OBI, AFO | NCIT | Sample and sampling |
| `analytical` | AFO, OBI | IAO, NCIT | Procedure, test, analytical relationships |
| `characteristic` | PATO, AFO | NCIT, OBI | Product characteristics; C15 remains under review |
| `information` | IAO, AFO | OBI, NCIT | Result, specification and source |
| `interpretation` | OBI | AFO, IAO, NCIT | Interpretation activity; C18 remains under review |
| `units` | UO | NCIT, AFO | Later unit lookup |
| `provenance` | PROVO | IAO, OBI | Later provenance lookup |

IDMP-O remains a separate local GraphDB route. IOF Biopharma remains a direct ontology/browser route; its BioPortal indexing is not assumed. Pistoia CMC remains unavailable as an ontology artifact. The client reports relevant external sources as **not searched** and does not connect to them. NCIT in the product profile is a BioPortal starting point, not a replacement for IDMP. Do not invent filter acronyms for these external sources.

## Commands

Run from `cmc-stability-poc`:

```sh
python3 bioportal_api/client.py profiles
python3 bioportal_api/client.py ontologies

python3 bioportal_api/client.py search "specimen" --concept C11 --strategy preferred --limit 5
python3 bioportal_api/client.py search "specimen" --concept C11 --strategy tiered --limit 5
python3 bioportal_api/client.py search "specimen" --concept C11 --strategy grouped --limit 5

python3 bioportal_api/client.py search "quality attribute" --profile characteristic --strategy grouped
python3 bioportal_api/client.py search "has specified input" --kind properties --profile analytical --strategy grouped
```

`profiles` is offline. `ontologies` checks configured acronyms against the live catalog and reports any not listed; `--all` shows the complete catalog. Catalog presence does not establish term coverage or the loaded submission's version. Search does not repeat the catalog request on every invocation; errors are surfaced, not silently treated as no matches.

For an explicit source list, use `--ontologies OBI,NCIT` (one ordered tier). For custom tiers, repeat `--tier`:

```sh
python3 bioportal_api/client.py search "specimen" --ontologies OBI,NCIT --strategy grouped
python3 bioportal_api/client.py search "specimen" --tier OBI,AFO --tier NCIT --strategy tiered
```

`--ontologies` and `--tier` override the profile's BioPortal sources. Neither changes external routes. Use either `--concept` or `--profile`; the default profile is `general`. Use a custom preferences file with the global option before the command: `python3 bioportal_api/client.py --config path/to/preferences.json profiles`.

Optional search controls:

- `--exact`: request BioPortal exact matching. Default search remains broad.
- `--allow-missing-definitions`: explicitly relax the default definition requirement.
- `--limit 5`: page size **per ontology**, not a combined result cap (default 10; maximum 100).
- `--max-pages 2`: maximum pages **per ontology** (default 1). Incomplete retrieval is marked `truncated`.
- `--min-exact 2`: distinct exact label/synonym matches required to stop a tiered search.
- `--kind properties`: search object properties through `/property_search`; class search uses `/search` and excludes obsolete terms. Object properties need separate lifecycle/axiom review; the class obsolete filter is not sent to property search.

Search now returns a structured JSON envelope containing the profile, query, filters, budgets, stop reason, unsearched sources and ordered `groups`. Each group contains its raw BioPortal `collection`, total count, page count fetched and truncation status. **This changes CLI search output from the original raw response.** Imported terms are retained in every source group, so returned counts are not unique-concept counts. Exact-match counts deduplicate full URIs across groups. Results are printed only; no files are saved.

Use a candidate's ontology acronym and full `@id` URI to inspect its complete record:

```sh
python3 bioportal_api/client.py concept OBI 'http://purl.obolibrary.org/obo/OBI_0000070'
```

The concept command illustrates lookup syntax, not an approved project mapping. Inspect returned hierarchy links and ontology submission metadata when assessing meaning and recording the source version. Search ranking is not a semantic recommendation. Keep the published definition separate from the project's intended meaning and scope notes; record rejected alternatives and unresolved matches.

## Authentication and errors

Requests go to `https://data.bioontology.org` with the key in an `Authorization` header, never in the URL. Only GET requests are used. The client has a 30-second network timeout and reports authentication, access, rate-limit and connection failures without printing headers or response bodies. It does not automatically retry failed requests.

Live access was previously verified with a specimen search. Re-run `ontologies` when checking source availability. Never include your key when sharing an error report. A failure aborts the search rather than returning misleading empty fallback results.

## Offline verification

```sh
make test
```

`make test` runs these checks from the repository root together with the ontology and dataset tests. The same file can still be run on its own with `python3 -m unittest discover -s bioportal_api -p 'test_*.py' -v`.

These checks mock network access and cover strategy boundaries, lexical stopping, imported duplicates, pagination, property queries, configuration overrides and secret handling.

API reference: https://data.bioontology.org/documentation
