# Meridian ingestion contract

## Full Meridian dry run

Run the offline intake from the repository root. The count checks are for the current Meridian protocol, Meridian report and Meridian rows in the shared sponsor workbook.

```bash
python3 .agents/skills/meridian-extraction/scripts/meridian.py dry-run \
  --expect-results 207 --expect-claims 208 --summary
```

Omit `--summary` for the full JSON batch. It contains the graph nodes and relationships, affected result IDs, and the exact text read from the source locations. Each claim is checked against its original Word cell or Excel address, and the source fingerprints are checked again after verification. Count mismatches stop the command before it emits a batch.

| Input | Result slots | Result claims | Other records |
|---|---:|---:|---|
| Meridian protocol | 0 | 0 | 6 study plans, 8 readouts and 16 criteria across two specifications |
| Meridian report | 192 | 192 | 24 pulls and their applicable specifications |
| Sponsor workbook, Meridian rows | 15 | 16 | 1 supplemental study and 4 scheduled pulls, including day 28 `not_due` |
| Total | **207** | **208** | 7 studies and 28 pulls |

The workbook's 16 claims include one pending slot and one transcription of a report measurement. The day-28 workbook entry is a `Pull`; a `Sample` represents a collected specimen with a printed identifier. The supplemental study cites the protocol as product context and records its criteria as `unsupplied`.

### Neo4j migration

Apply [001](../cypher/schema/001_meridian_constraints.cypher) before [002](../cypher/schema/002_meridian_intake.cypher) on a new database. Existing pilot databases already have the four constraints in 001. Migration 002 adds uniqueness constraints for product, batch, protocol, study, pull, collected sample, method, specification and criterion, plus lookup indexes for result study and source key. All statements are safe to rerun.

The batch retains the existing `Result`, `SourceAssertion`, `Source`, and `QualityAttribute` keys and relationships. A source version is keyed by document code and file fingerprint, and its claim by that version and the exact cell locator. The same result key continues to identify the two conflicting RNA integrity claims. `SourceAssertion` uses `RECORDED_IN` for evidence. `Pull`, `StudyProtocol` and `Criterion` use `DOCUMENTED_IN` for context. The source evidence map is keyed by source ID and locator.

Review output includes the unresolved `MB-71` alias, the 24 results printed as `Osmolarity` in `mOsm/kg`, and the 87.2% versus 88.2% conflict. An input with a new fingerprint produces a new source version and new IDs for its claims. Selecting an effective revision remains a separate operation.

### Publish and audit the full batch

Save the full dry-run JSON, with `--summary` omitted, before publishing. `load-intake` re-extracts the three sources and checks the saved batch against the fresh run before opening the configured Aura connection. It applies the migrations, then merges and verifies the graph in one data transaction. Incompatible stored properties or claim links roll back that transaction. Raw source evidence is stored as a JSON property on each `Source`.

```bash
python3 .agents/skills/meridian-extraction/scripts/meridian.py load-intake meridian-dry-run.json \
  --expect-results 207 --expect-claims 208
python3 .agents/skills/meridian-extraction/scripts/meridian.py verify-intake meridian-dry-run.json \
  --expect-results 207 --expect-claims 208
python3 .agents/skills/meridian-extraction/scripts/meridian.py load-intake meridian-dry-run.json \
  --expect-results 207 --expect-claims 208 --expect-replay
```

Use `--expect-database` with the intended Aura database name to check the connection before a load or audit. `verify-intake` uses the Neo4j CLI to read all Meridian results and claims, compare their properties and linked IDs with the batch, and check both lookup indexes. Replay checks the existing schema and rolls back if the data transaction would create nodes or relationships or set properties.

## Step 1 · One result with two source claims

The first implementation covers one Meridian stability result and the sponsor's transcription of it. CMC ontology v0.5.0 supplies the concepts and terms. This document maps that slice to Neo4j and defines what the two Python extractors will return.

The implementation order is graph mapping and keys, then the Word and Excel extractors, then Python standardization and validation, then a direct Neo4j load and replay check. The ingestion skill will run the tested Python tools and summarize the evidence and review items.

| Evidence | Source locator | What it says |
|---|---|---|
| [Meridian report](../data/raw/cdmo_documents/MF-STR-101-02.docx) | `word/document.xml; table 5; row 6; column 6` | `87.2` `%` for Full length RNA, study `MF-REF-2423`, month 3, method `CE-11`. The method is in column 2 of the same row. |
| [Sponsor workbook](../data/raw/excel_sources/LNP101_supplemental_hold_tracker.xlsx) | `Report_reconciliation!G3` | `88.2` `%` in row `CHECK-02`. The row identifies the same study, batch `MF-B2413`, month, readout, method and related Meridian report. The note identifies it as a transcription. |

## What the extractors hand to Python

Both adapters return a record with these fields. `sourceKey` identifies a registered source and stays stable across file revisions. `sourceSha256` identifies the bytes read. The load run records the filename for each source version. The adapters get the batch, study and pull from the source context and preserve the reported fields and locator. The workbook alone supplies the optional `relatedReportCode`.

```json
[
  {
    "sourceKey": "MF-STR-101-02",
    "sourceSha256": "fe94f268fb6e9841194d175cbc6a980b7b7921e0e4f768281fde58b53449c824",
    "sourceLocator": "word/document.xml; table 5; row 6; column 6",
    "measurementProviderCode": "MF",
    "batchCode": "MF-B2413",
    "studyCode": "MF-REF-2423",
    "nominalAge": 3,
    "nominalAgeUnit": "month",
    "methodCode": "CE-11",
    "reportedAttribute": "Full length RNA",
    "reportedValueText": "87.2",
    "reportedUnit": "%"
  },
  {
    "sourceKey": "LNP101_supplemental_hold_tracker",
    "sourceSha256": "c171881b1ff964f4fdebca6f07396b9670b5cedac59586b25f7f95c7d47535bc",
    "sourceLocator": "Report_reconciliation!G3",
    "measurementProviderCode": "MF",
    "batchCode": "MF-B2413",
    "studyCode": "MF-REF-2423",
    "nominalAge": 3,
    "nominalAgeUnit": "month",
    "methodCode": "CE-11",
    "reportedAttribute": "Full length RNA",
    "reportedValueText": "88.2",
    "reportedUnit": "%",
    "relatedReportCode": "MF-STR-101-02"
  }
]
```

## How the two claims get the same meaning and result

1. **Map the terms.** The [versioned mapping](../mappings/meridian-pilot.json) takes Meridian's `Full length RNA` in `%` to the provider readout key `full_length_rna`, the ontology term `cmc:rnaIntegrity` with code `rna_integrity`, and QUDT `unit:PERCENT`. Keep the numeric scale in percent. Parse with `Decimal` for comparison and preserve the original value text on each assertion.
2. **Identify the measurement.** The result key for this slice is `(measurementProviderCode, studyCode, nominalAge, nominalAgeUnit, methodCode, providerReadoutKey)`. The worked example is `(MF, MF-REF-2423, 3, month, CE-11, full_length_rna)`. The workbook must also cite the matching report and agree with its batch before being attached. Its publisher is the sponsor and its measurement provider is Meridian. The reported value plays no role in matching.
3. **Identify each claim.** Use `(sourceKey, sourceSha256)` for the source version and `(sourceKey, sourceSha256, sourceLocator)` for the assertion. The standardizer encodes each tuple as a compact UTF-8 JSON array and uses its SHA-256 digest with a node-kind prefix as the graph ID. An identical file and locator give the same assertion ID on replay. A different document version or locator gives a different ID. If saved evidence disagrees with what the source cell contains, verification stops before standardizing it.
4. **Compare the claims.** Compare the two decimals on the percent scale. Set `reconciliationStatus` to `unresolved_conflict` for differing values or `duplicate_match` for equal values. Keep both assertions with their source links in either case. The workbook claim represents a transcription and counts as evidence about the same measurement.

## Neo4j representation

```mermaid
flowchart LR
  W["Source · Meridian report"]
  X["Source · sponsor workbook"]
  A["SourceAssertion · 87.2%"]
  B["SourceAssertion · 88.2%"]
  R["Result · MF-REF-2423 · month 3 · CE-11<br/>unresolved_conflict"]
  Q["QualityAttribute · RNA integrity"]
  A -->|RECORDED_IN| W
  B -->|RECORDED_IN| X
  A -->|REPORTS_RESULT| R
  B -->|REPORTS_RESULT| R
  R -->|RESULT_ABOUT_ATTRIBUTE| Q
```

| Neo4j label | `ontologyIri` property | Unique key and data |
|---|---|---|
| `Source` | `https://w3id.org/cmc-stability#Source` | `id` from the source version key. Keep `sourceKey`, `fileSha256`, and `filename`. |
| `SourceAssertion` | `https://w3id.org/cmc-stability#SourceAssertion` | `id` from the assertion key. Keep the locator, original label, value text and unit. Store `normalizedValueText` as an exact decimal string and `normalizedUnitIri` as `http://qudt.org/vocab/unit/PERCENT` for this slice. |
| `Result` | `https://w3id.org/cmc-stability#Result` | `id` from the result key. Keep the study, batch, pull, method, provider readout key, and reconciliation status. Measurements live on the assertions. |
| `QualityAttribute` | `https://w3id.org/cmc-stability#rnaIntegrity` | `ontologyIri` identifies this glossary individual. Keep `code` and `name` from the ontology. |

The class IRI repeats on instances. The instance `id` distinguishes one result or claim from another. The quality attribute carries the IRI of the glossary individual. `RECORDED_IN` maps to `cmc:recordedIn`. `REPORTS_RESULT` and `RESULT_ABOUT_ATTRIBUTE` both map to `iao:0000136` (is about), with distinct allowed endpoints. Each assertion has exactly one source version and one result. Each result in this slice links to one quality attribute and can have multiple assertions.

The [Cypher schema](../cypher/schema/001_meridian_constraints.cypher) enforces uniqueness for the four graph identities above. The Python validator checks required fields, declared IRIs and relationship endpoints before the writer loads the records.

## Standardized batch

The `standardize` command in the [Meridian extraction skill](../.agents/skills/meridian-extraction/SKILL.md) re-verifies the supplied evidence JSON against both source files. It checks the mapping against the pinned ontology release, derives the standard glossary code and label, and emits one JSON batch with `mappingVersion`, `ontologyVersion`, `result`, `qualityAttribute`, `sources`, and `assertions`.

Each assertion's `sourceId` names its document version and its `resultId` names the shared result. The result's `qualityAttributeIri` names the glossary individual in the batch. These fields supply the endpoints for the graph relationships. The workbook assertion also retains its printed `relatedReportCode`. Both reported values and their original locators remain available for review.

## Checks for the first implementation

- The adapters recover the two values from the exact locators above. They report an unsupported layout or missing evidence before passing data to the writer.
- The Python validator rejects undeclared fields and unapproved mappings, and sends a workbook claim with an ambiguous or mismatched result reference to review. It checks that the ontology IRIs exist in the pinned version and that all required links can be written.
- Neo4j enforces uniqueness on the three `id` keys and the quality attribute IRI. After writing, one query returns the single result, both values, both source locations, and `unresolved_conflict`. Replaying the input keeps the same result and assertion IDs.
- The skill invokes the extraction, validation, and load tools and reports conflicts and validation failures. The same Python validation runs when the tools are called directly.

## Aura load and replay

Install the dependencies with `make setup` in the Python environment you use for the repo. Save the connection settings in the Git-ignored `.env` at the repository root.

```dotenv
NEO4J_URI=neo4j+s://your-instance.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your-password
NEO4J_DATABASE=neo4j
```

`NEO4J_DATABASE` defaults to `neo4j` when omitted. Use the database name provided for your Aura instance. The loader uses the settings from this file.

```bash
meridian_output=$(mktemp -d)
python3 .agents/skills/meridian-extraction/scripts/meridian.py extract > "$meridian_output/evidence.json" &&
python3 .agents/skills/meridian-extraction/scripts/meridian.py load "$meridian_output/evidence.json"
```

The command re-verifies and standardizes the evidence, checks the target connection, and ensures the four uniqueness constraints. The write is a single transaction that also verifies the stored result, attribute, source versions, and claims. If the stored result is linked to different claims or any existing pilot record disagrees, the transaction rolls back for review. The command then replays the same batch and reports how many nodes and relationships each run created. Replay should create zero of each.

The [read-back query](../cypher/meridian/readback.cypher) can be run independently with the `resultId` from the loader output as `$result_id`.

To view the evidence graph in Aura Query, set the `result_id` parameter to the `resultId` from the loader output. Run the [visualization query](../cypher/meridian/visualize.cypher) and select **Graph**. It shows the result, every linked source claim, and each claim's source document. Use the same query for another result by changing the parameter.

[CMC ontology v0.5.0](../ontology/cmc-stability-ontology.ttl) · [Reconciliation case](../data/README.md#independent-excel-source)
