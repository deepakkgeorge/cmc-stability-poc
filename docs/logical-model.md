# Logical data model v1 (PostgreSQL)

**Status:** Draft for review. Physical SQL waits for approval of this model.  
**Date:** 26 December 2026  
**Ontology:** `ontology/cmc-stability-ontology.ttl` version `0.5.0`  
**Sources inspected:** six Word files in `data/raw/cdmo_documents/`, the workbook `data/raw/excel_sources/LNP101_supplemental_hold_tracker.xlsx`, and `mappings/source_terms.csv`  
**Reference only:** `sql/001_gold_schema.sql`. Table names and the `gold` schema name remain open.  
**Archive keys:** `archive/data/gold/` is outside the source of truth for this model.

This document is the logical model for one PostgreSQL database. It names entities, keys, attributes, relationships, ontology traces, and the source cases the tables must keep. After this model is approved, the next step is the physical PostgreSQL DDL.

All product names, batches, studies, and numbers in the raw files are synthetic.

## 1. Purpose and design rules

The database keeps every printed claim with the file and cell it came from, then lines those claims up under the ontology terms.

Rules that shape the tables:

1. A **result** is a slot: study pull, quality attribute, method, and status. The number, text, or qualifier lives on the **source assertion** that reports that slot.
2. Several assertions may report one result. A matching copy stays beside the original. A conflict such as 87.2% versus 88.2% stays as two assertions, with both values kept.
3. The original printed label, value, and unit stay on the assertion. Standardized attribute code, value, unit, conversion multiplier, and mapping status sit beside them on the same row.
4. A unit conversion is a change of scale. Assay equivalence is a separate claim and stays unasserted.
5. An unconfirmed alias, an unresolved label/unit clash, and a broad-group-only mapping stay flagged for review.
6. Nominal age, scheduled pull date, actual pull date, and test date are separate facts. The report issue date is its own document date.
7. A supplemental hold study on an existing batch is a new study. When the workbook says criteria were not supplied, that study keeps `criteria_status` = `not_supplied`.
8. Re-reading the same cell with a new extraction-rule version adds a new assertion beside the old one.

Proposed PostgreSQL schema name: `cmc`. See open decision D1.

## 2. Entity-relationship overview

Two diagrams are used so the study chain and the claim/provenance chain stay readable. Crow's-foot notation: `||` exactly one, `o|` zero or one, `|{` one or more, `o{` zero or more.

### 2.1 Domain chain

```mermaid
erDiagram
    ORGANIZATION ||--o{ LOCATION : operates_at
    ORGANIZATION ||--o{ BATCH : manufactures
    PRODUCT ||--o{ FORMULATION : described_by
    PRODUCT ||--o{ BATCH : has_batch
    FORMULATION ||--o{ BATCH : produced_to
    CONTAINER ||--o{ BATCH : configured_as
    LOCATION ||--o{ BATCH : manufactured_at
    BATCH ||--o{ BATCH_ALIAS : printed_as
    BATCH ||--o{ STUDY : participates_in
    STUDY_PROTOCOL ||--o{ STUDY : governs
    STUDY_PROTOCOL ||--o{ STUDY : product_context_for
    CONDITION ||--o{ STUDY : stored_under
    LOCATION ||--o{ STUDY : chamber
    SPECIFICATION ||--o{ CRITERION : states
    SPECIFICATION ||--o{ STUDY : prescribed_for
    QUALITY_ATTRIBUTE ||--o{ CRITERION : limited_by
    ANALYTICAL_METHOD ||--o{ CRITERION : cited_by
    STUDY ||--|{ SAMPLING_EVENT : schedules
    SAMPLING_EVENT ||--o| SAMPLE : yields
    BATCH ||--o{ SAMPLE : collected_from
    SAMPLE ||--o{ TEST : input_to
    ANALYTICAL_METHOD ||--o{ TEST : prescribed_by
    QUALITY_ATTRIBUTE ||--o{ TEST : aimed_at
    TEST ||--|| RESULT : produces
    QUALITY_ATTRIBUTE ||--o{ RESULT : about
    CRITERION ||--o{ RESULT : applies_to
    RESULT ||--o{ RESULT : baseline_for
    UNIT ||--o{ SOURCE_ASSERTION : reported_unit
    UNIT ||--o{ SOURCE_ASSERTION : normalized_unit
```

### 2.2 Provenance and claims

```mermaid
erDiagram
    LOAD_RUN ||--o{ SOURCE_DOCUMENT : registers
    LOAD_RUN ||--o{ SOURCE_ASSERTION : loaded_in
    SOURCE_DOCUMENT ||--o{ SOURCE_ASSERTION : contains
    SOURCE_DOCUMENT ||--o{ STUDY_PROTOCOL : prints
    SOURCE_DOCUMENT ||--o{ SPECIFICATION : prints
    SOURCE_DOCUMENT ||--o{ BATCH : context_from
    SOURCE_DOCUMENT ||--o{ STUDY : design_from
    RESULT ||--o{ SOURCE_ASSERTION : reported_by
    TERM_MAPPING ||--o{ SOURCE_ASSERTION : applied_to
    QUALITY_ATTRIBUTE ||--o{ TERM_MAPPING : target_of
    UNIT ||--o{ TERM_MAPPING : from_unit
    UNIT ||--o{ TERM_MAPPING : to_unit
    LOAD_RUN ||--o{ TERM_MAPPING : mapping_version_used
```

`SOURCE_DOCUMENT` is the ontology class Source. `SAMPLING_EVENT` is the specimen collection process (a pull). `SAMPLE` is the specimen. `TEST` is the assay. `RESULT` is the result slot. `SOURCE_ASSERTION` is the only place a reported value lives.

## 3. Logical entities

Surrogate keys are UUIDs unless noted. Natural keys are the business identifiers used to match rows across files. Every extracted domain row also carries `source_document_id`, `source_locator`, and `load_run_id` so the printed fact can be walked back to a file hash, a cell or paragraph, and a load.

### 3.1 Entity catalogue

| Entity | Kind | Primary key | Natural key | Core attributes | Relationships and cardinalities |
|---|---|---|---|---|---|
| `load_run` | Operational | `load_run_id` | `(started_at, extractor_name, extraction_rule_version)` | `started_at`, `finished_at`, `extractor_name`, `extraction_rule_version`, `mapping_version`, `ontology_version`, `status`, `notes` | One load run registers many source documents and many assertions. |
| `source_document` | Domain (`cmc:Source`) plus file identity | `source_document_id` | `(filename, file_sha256)` | `document_code`, `filename`, `file_sha256`, `document_type`, `provider_code`, `issued_date`, `snapshot_date`, `media_type` | One document contains many assertions. One document may print one protocol, many studies, and many specifications. A new hash of the same filename is a new document row. |
| `organization` | Domain (`obi:0000245`) | `organization_id` | `organization_code` | `organization_code`, `organization_name`, `role_label` | One organization manufactures many batches, performs many studies, and operates at one or more locations. |
| `location` | Domain (`cmc:Location`) | `location_id` | `(location_kind, location_name)` | `location_kind` (`manufacturing_site` or `chamber`), `location_name` | One manufacturing site is used by many batches. One chamber is used by many studies. |
| `product` | Domain (`cmc:Product`) | `product_id` | `product_code` | `product_code`, `product_name` | One product has many formulations and many batches. Current sources use `LNP-101`. |
| `formulation` | Domain (`cmc:Formulation`) | `formulation_id` | `(product_id, formulation_text)` | `formulation_text`, `strength_value`, `strength_unit` | One formulation describes one product. Many batches may share one formulation. Current text: `0.10 mg RNA/mL`. |
| `container` | Domain (`cmc:Container`) | `container_id` | `container_text` | `container_text`, `fill_volume`, `fill_volume_unit`, `light_protection_text` | One container configuration is recorded for many batches. Current text: `1.0 mL fill in 2 mL Type I glass vial with bromobutyl stopper; protected from light`. |
| `batch` | Domain (`ncit:C171258`) | `batch_id` | `(manufacturer_code, batch_code)` | `batch_code`, `manufacturer_code`, `fill_volume`, `fill_volume_unit` | One batch belongs to one product, one formulation, one container, one manufacturer, and one manufacturing site. One batch participates in many studies. |
| `batch_alias` | Domain property table for `cmc:reportedAlias` / `cmc:aliasStatus` | `batch_alias_id` | `(batch_id, alias_text, source_document_id, source_locator)` | `alias_text`, `alias_status`, `source_document_id`, `source_locator` | One batch may have many printed aliases. An unconfirmed alias stays a string on the documented batch. |
| `study_protocol` | Domain (`cmc:StudyProtocol`) | `study_protocol_id` | `(provider_code, protocol_code, version_label)` | `protocol_code`, `version_label`, `issued_date`, `source_locator` | One protocol governs many Word studies. The same protocol may be cited as product context only for a supplemental hold study. |
| `condition` | Domain (`cmc:Condition`) | `condition_id` | `condition_text` plus parsed fields | `condition_text`, `temperature_value`, `temperature_tolerance`, `temperature_unit`, `humidity_percent`, `humidity_tolerance`, `humidity_text`, `light_text` | One condition is reused by many studies that print the same storage statement. Absent humidity stays absent. |
| `study` | Domain (`cmc:Study`) | `study_id` | `(provider_code, study_code)` | `study_code`, `study_type`, `arm_label`, `start_date`, `snapshot_date`, `prior_storage_text`, `criteria_status`, `governing_protocol_id`, `product_context_protocol_id` | One study is one batch under one condition schedule. One study has many sampling events. A study has zero or one governing protocol and zero or one product-context protocol. |
| `specification` | Domain (`ncit:C134021`) | `specification_id` | `(provider_code, version_code)` | `version_code` (`DEMO-1`, `DEMO-2`), `source_locator` | One specification states many criteria. Many studies may use the same provider specification versions. |
| `criterion` | Domain (`cmc:Criterion`) | `criterion_id` | `(specification_id, local_attribute_label)` | `local_attribute_label`, `attribute_code`, `mapping_status`, `method_code`, `limit_unit`, `lower_limit`, `lower_operator`, `upper_limit`, `upper_operator`, `accepted_text`, `source_locator` | One criterion belongs to one specification and sets a rule for one quality attribute when mapping allows it. One criterion may apply to many results. |
| `quality_attribute` | Domain glossary (`cmc:QualityAttribute`) | `quality_attribute_id` | `attribute_code` | `attribute_code`, `pref_label`, `ontology_iri` | One attribute is the target of many tests, results, criteria, and mappings. Seeded from the ontology glossary. |
| `analytical_method` | Domain (`idmps:AnalyticalMethod`) | `analytical_method_id` | `(provider_code, method_code)` | `method_code`, `provider_code`, `method_version_label` | One method is used by many tests. Method codes are provider-local. Assay equivalence across providers stays a separate review. |
| `unit` | Domain (`qudt:Unit`) | `unit_id` | `unit_iri` | `unit_iri`, `symbol`, `printed_aliases`, `conversion_multiplier`, `conversion_allowed` | One unit is referenced by many assertions, mappings, and criteria. Seeded from the ontology unit individuals, including QUDT SI multipliers. |
| `sampling_event` | Domain (`obi:0000659`) | `sampling_event_id` | `(study_id, nominal_age, nominal_age_unit)` | `nominal_age`, `nominal_age_unit`, `scheduled_pull_date`, `actual_pull_date`, `pull_status`, `sample_reference`, `applicable_specification_id` | One study has many sampling events. One sampling event yields zero or one sample. A not-due pull has a scheduled date and no actual date. |
| `sample` | Domain (`obi:0100051`) | `sample_id` | printed `sample_code`, or `(batch_id, study_id, nominal_age, nominal_age_unit)` when the Word files print only the convention | `sample_code`, `sample_status` | One sample is collected from one batch and is the input to many tests. Workbook day-28 rows keep a planned sample identity with no results. |
| `test` | Domain (`obi:0000070`) | `test_id` | `(sample_id, method_code, attribute_code_or_local_label)` | `method_code`, `test_date`, `method_locator` | One test takes one sample as input and produces one result. Summit Z-average uses `ZAVG-5` or `ZAVG-5R` on the test that was actually run. |
| `result` | Domain (`cmc:Result`) | `result_id` | `(sampling_event_id, local_or_standard_attribute_key, method_code)` | `attribute_code`, `local_attribute_label`, `result_status`, `reconciliation_status`, `criterion_id`, `baseline_result_id`, `test_date` | One result belongs to one test and one pull. One result is reported by one or more assertions. A `% of T0` result may reference the same study arm's time-zero result. |
| `source_assertion` | Domain (`cmc:SourceAssertion`) | `source_assertion_id` | `(file_sha256, source_locator, extraction_rule_version)` | See section 3.2 | Many assertions may report one result. Each assertion is recorded in one source document and one load run. |
| `term_mapping` | Operational | `term_mapping_id` | `(mapping_version, provider_code, term_kind, local_label, local_unit)` | `local_label`, `local_unit`, `attribute_code`, `target_unit`, `conversion_multiplier`, `mapping_status`, `mapping_note` | One mapping row is applied to many assertions. Step 2 will write the mapping file; this table is the loaded copy. |

`data_interpretation` (`obi:0000338`) is in the ontology and is omitted from v1 tables. Conformance against a criterion can be computed from the assertion, the result, and the criterion. See open decision D8.

### 3.2 Source assertion attributes

The assertion keeps the printed claim and the standardized reading side by side.

| Group | Attributes | Notes |
|---|---|---|
| Identity | `source_assertion_id`, `result_id`, `source_document_id`, `load_run_id`, `extraction_rule_version` | `result_id` is required once the claim is attached to a slot. Copied workbook claims attach to the existing Word result. |
| Provenance | `filename`, `file_sha256`, `source_locator`, `source_record_id`, `test_date_locator`, `method_locator`, `label_locator`, `unit_locator` | Word locator example: `word/document.xml; table 5; row 6; column 6`. Excel locator example: `Report_reconciliation!G3`. Paragraph facts use `word/document.xml; paragraph 19`. |
| Original claim | `reported_attribute`, `reported_value_text`, `reported_unit`, `reported_status`, `reported_method_code` | `reported_value_text` is the cell text exactly as printed: `97.0`, `NE*`, `<0.10`, `pending`, `Clear, no visible particles`, or blank. |
| Parsed claim | `value_kind`, `comparator`, `parsed_number`, `parsed_text` | `value_kind` is one of `numeric`, `censored`, `qualitative`, `not_evaluated`, `pending`, `blank`. |
| Standardized claim | `attribute_code`, `normalized_number`, `normalized_text`, `normalized_unit`, `conversion_multiplier`, `reported_unit_iri`, `normalized_unit_iri` | Left empty when mapping status is unresolved. Qualitative appearance keeps `normalized_text` and has no numeric conversion. |
| Mapping | `mapping_rule_id`, `mapping_version`, `mapping_status` | Status values reserved for Step 2: `candidate`, `broad_readout_group_only`, `unresolved_label_unit_conflict`, `unmapped`. |
| Load | `extraction_status` | Records whether the cell was read cleanly. |

The ontology datatype `cmc:reportedValue` is a decimal. The logical model also keeps `reported_value_text`, so `NE*`, `pending`, appearance text, and `<0.10` remain readable as printed. The parsed decimal, when one exists, is stored beside that text.

### 3.3 Result versus assertion

| Object | Holds |
|---|---|
| `result` | Pull, attribute, method, result status, reconciliation status, applicable criterion, optional baseline result |
| `source_assertion` | Printed label, value, unit, locator, parsed value, standardized value, mapping status. A workbook copy of a report cell is another assertion on the same result. |

Reconciliation status on the result:

| Status | Meaning |
|---|---|
| `single_claim` | One assertion reports the slot |
| `duplicate_match` | Two or more assertions report the same value, as with workbook `COPY-01` (`118.54` nm) |
| `unresolved_conflict` | Two assertions disagree, as with Meridian `MF-REF-2423` month 3 Full length RNA: report `87.2` and workbook `88.2` |

## 4. Trace to the ontology

Project namespace: `https://w3id.org/cmc-stability#`. Reused classes keep their original IRIs.

| Logical entity | Ontology class or term | IRI | Notes |
|---|---|---|---|
| `product` | Product | `cmc:Product` | Close match to IDMP-O physical medicinal product; project IRI kept. |
| `formulation` | Formulation | `cmc:Formulation` | Composition description: strength and formulation text. |
| `container` | Container | `cmc:Container` | Container-closure configuration recorded for the batch. |
| `batch` | Batch Product | `ncit:C171258` | `cmc:batchCode`, `cmc:isBatchOf`, `cmc:hasFormulation`, `cmc:hasContainerConfiguration`, `cmc:manufacturedAt`. |
| `batch_alias` | reported alias / alias status | `cmc:reportedAlias`, `cmc:aliasStatus`, `cmc:candidateAliasOf` | `MB-71` is an unconfirmed string on `MF-B2412`. No alias edge to a second batch is created. |
| `organization` | organization | `obi:0000245` | Northstar, Meridian, Summit. Manufacturer is a role the organization plays. |
| `location` | Location | `cmc:Location` | Manufacturing sites and chambers. |
| `study` | Study | `cmc:Study` | One batch under one stated condition schedule. ICH stress arms and supplemental holds are studies. |
| `study_protocol` | Study Protocol | `cmc:StudyProtocol` | Subclass of IOF plan specification. |
| `condition` | Condition | `cmc:Condition` | `cmc:conditionText`. The row records the source-stated storage statement. |
| `specification` | Drug Product Specification | `ncit:C134021` | `DEMO-1` and `DEMO-2` per provider. |
| `criterion` | Criterion | `cmc:Criterion` | Limits, operators, accepted text, `cmc:setsCriterionFor`. |
| `quality_attribute` | Quality Attribute individuals | `cmc:particleSize` … `cmc:appearance` | Codes: `particle_size`, `particle_dispersity`, `rna_encapsulation`, `rna_integrity`, `relative_potency`, `ph`, `osmolality`, `lipid_oxidation`, `appearance`. |
| `analytical_method` | analytical method | `idmps:AnalyticalMethod` | `cmc:methodCode`. |
| `unit` | Unit | `qudt:Unit` | QUDT individuals plus `cmc:percentOfTimeZero`. Appearance uses the printed token `text` as a qualitative marker. |
| `sampling_event` | specimen collection process | `obi:0000659` | `cmc:nominalAge`, `cmc:nominalAgeUnit`, `cmc:scheduledPullDate`, `cmc:actualPullDate`. |
| `sample` | specimen | `obi:0100051` | Collected from the batch. Workbook prints `sample_id`. |
| `test` | assay | `obi:0000070` | Evaluates an attribute; prescribed by a method; specified output is the result. |
| `result` | Result | `cmc:Result` | Slot only. `cmc:resultStatus`, `cmc:reconciliationStatus`, `cmc:testDate`. |
| `source_document` | Source | `cmc:Source` | `cmc:documentCode`. File hash is operational metadata on the same row. |
| `source_assertion` | Source Assertion | `cmc:SourceAssertion` | `cmc:recordedIn`, `cmc:localAttributeLabel`, `cmc:reportedUnit`, `cmc:comparator`, `cmc:normalizedValue`, `cmc:normalizedUnit`, `cmc:sourceLocator`. |
| `load_run` | none | — | Operational. Extraction and load provenance. |
| `term_mapping` | none as a class | — | Operational. Uses glossary codes, SKOS synonyms, and unit IRIs. |

Ontology classes kept for alignment or later interpretation, with no v1 table: Substance (`ncit:C45306`), drawing a conclusion based on data (`obi:0000338`), plan specification (`iof:PlanSpecification`, parent of Study Protocol).

External alignments stay on the ontology classes. PostgreSQL stores the project or reused class IRI on reference rows so a later Neo4j load can label nodes without re-deciding the alignment.

## 5. Coverage of the source cases

### 5.1 Provenance

Every loaded claim can answer: which file, which SHA-256, which cell or paragraph, which extraction rule, which load run.

| Source | Filename | SHA-256 of the current raw file |
|---|---|---|
| Northstar protocol | `NS-STP-101-02.docx` | `4ab5da45dd846c187e6d4f7ac736434a003c48d0ef2b44ed5105e1bfad2089c5` |
| Northstar report | `NS-STR-101-02.docx` | `b1a7edcea88ce415a6cb5f9e5d9f8dbaeddc4a00b513e00c70239b2762d2a7db` |
| Meridian protocol | `MF-STP-101-02.docx` | `d05318783eb03a2291b13d35e60cefbca6aef12ffcd1893468eb2acf5b6eb41c` |
| Meridian report | `MF-STR-101-02.docx` | `fe94f268fb6e9841194d175cbc6a980b7b7921e0e4f768281fde58b53449c824` |
| Summit protocol | `SB-STP-101-02.docx` | `af57bf7680d5eb7e50a3a746a813bad67ad629faaca01b2e84e889d8279f0775` |
| Summit report | `SB-STR-101-02.docx` | `f0af008e1df8a327028c08d320d47afcd900c68a337b397bc47b007dc2d02876` |
| Supplemental workbook | `LNP101_supplemental_hold_tracker.xlsx` | `c171881b1ff964f4fdebca6f07396b9670b5cedac59586b25f7f95c7d47535bc` |

Locator rules:

- Word table cell: `word/document.xml; table {n}; row {r}; column {c}` with 1-based table, row, and column indexes in document order.
- Word paragraph: `word/document.xml; paragraph {n}` counting non-empty body paragraphs in document order, matching `mappings/source_terms.csv`.
- Excel cell: `{Sheet}!{A1}`.

Worked example. Northstar long-term month 0 RNA integrity `97.0` is `NS-STR-101-02.docx`, hash `b1a7edce…`, locator `word/document.xml; table 1; row 2; column 6`. The assertion stores that locator, the load run, and the extraction-rule version. A later extractor that reads the same cell with a new rule version inserts a second assertion with a new natural key.

Study design, protocol criteria, batch context, pull dates, and aliases also keep `source_document_id` and `source_locator`.

### 5.2 Original claim beside standardized claim

Example: Meridian particle size `1107.5` Å at `MF-LT-2422` month 0, locator `word/document.xml; table 1; row 3; column 3` in `MF-STR-101-02.docx`.

| Field | Stored value |
|---|---|
| `reported_attribute` | `Particle size` |
| `reported_value_text` | `1107.5` |
| `reported_unit` | `Å` |
| `attribute_code` | `particle_size` |
| `normalized_number` | `110.75` |
| `normalized_unit` | `nm` |
| `conversion_multiplier` | `0.1` |
| `mapping_status` | `broad_readout_group_only` |

QUDT conversion uses the multipliers on the unit rows: multiply by the source multiplier and divide by the target multiplier. Å `0.0000000001` to nm `0.000000001` gives `0.1`. mg/L and ug/mL both have multiplier `0.001`, so that factor is `1.0`. `% of T0` stays `% of T0`. pH stays pH; QUDT records multiplier `0.0` because pH is logarithmic, and `unit.conversion_allowed` is false.

Northstar month 0 RNA integrity stays in `%` with multiplier `1`. Appearance keeps the printed text and has no unit conversion.

### 5.3 Conflicting and duplicate claims

Workbook `Report_reconciliation` holds two copied claims about existing Word results. Each copy is an extra assertion on the existing result slot.

| Tracker row | Word result | Word value | Workbook cell | Workbook value | Result reconciliation |
|---|---|---|---|---|---|
| `COPY-01` | `NS-LT-2411`, month 6, Mean particle diameter, `NS-STR-101-02.docx` table 1 row 4 column 3 | `118.54` nm | `Report_reconciliation!G2` | `118.54` nm | `duplicate_match` |
| `CHECK-02` | `MF-REF-2423`, month 3, Full length RNA, `MF-STR-101-02.docx` table 5 row 6 column 6 | `87.2` % | `Report_reconciliation!G3` | `88.2` % | `unresolved_conflict` |

Both assertions remain queryable. The result row keeps reconciliation status `unresolved_conflict` or `duplicate_match`. The workbook note on each copy says the row is a sponsor transcription of an existing report value.

### 5.4 Non-numeric, censored, pending, and qualitative values

| Printed case | Where it appears | `value_kind` | Result status | Stored reading |
|---|---|---|---|---|
| `NE*` | `SB-STR-101-02.docx` table 1 row 4 column 3, RNA EE, LT month 0 | `not_evaluated` | `not_evaluated` | Text `NE*`. Numeric fields stay empty. Test date stays empty. The protocol says a missing result is retained as not evaluated. |
| `<0.10` | Workbook `Results!H6`, `H11`, `H16`, `H21`, `H26`, `H31` | `censored` | `reported` | Original text `<0.10`. Comparator `<`. Parsed bound `0.10`. Note on the row: below quantitation limit. |
| `pending` | Workbook `Results!L29`, blank value in `H29` | `pending` | `pending` | Blank value with status `pending`. Test date stays empty. |
| Appearance text | Workbook `Results!G5` and related rows, unit printed as `text` | `qualitative` | `reported` | `Clear, no visible particles` or `Slightly opalescent`. The printed token `text` marks a qualitative readout. |
| `not_due` | Workbook `Samples!G5` and `G9` | no result row | pull status `not_due` | Day 28 is planned. The workbook says no fabricated result rows. |
| `reported` | Word numbers and workbook numeric or text results | `numeric` or `qualitative` | `reported` | Ordinary reported slot. |

Censored Meridian oxidized-lipid bounds stay in `mg/L` on the original claim. After a justified unit conversion they may also carry a bound in `ug/mL`, with the comparator kept.

### 5.5 Unresolved mappings, broad groups, and the MB-71 alias

These cases stay flagged. `mappings/source_terms.csv` lists the printed terms. Step 2 will write `mappings/term_mappings.csv`; the statuses below are the ones the build plan and ontology already require.

| Case | Printed evidence | Logical handling |
|---|---|---|
| Meridian Osmolarity with `mOsm/kg` | Protocol table 2 row 8; report tables, for example `MF-STR-101-02.docx` table 1 row 9; protocol paragraph 19 | Keep label `Osmolarity` and unit `mOsm/kg`. `mapping_status` = `unresolved_label_unit_conflict`. `attribute_code` stays empty until review. The matching criterion keeps the local label and the same unresolved status. |
| Broad particle-size group | Meridian `Particle size` in Å; Summit `Z-average` in nm; Northstar `Mean particle diameter` in nm | Synonyms support lookup. Mapping status `broad_readout_group_only` for the labels the build plan names as broad groups. Unit conversion may still run. Method codes stay provider-local (`PS-7`, `ZAVG-5`, `ZAVG-5R`, `DLS-22`). |
| Broad lipid-oxidation group | Northstar `Lipid oxidation marker` `ug/mL`; Meridian `Oxidized lipid` `mg/L`; Summit `Lipid peroxide index` `ug/mL` | Same broad-group status. mg/L to ug/mL is a unit conversion only. |
| Unconfirmed alias `MB-71` | `MF-STP-101-02.docx` paragraph 19; `MF-STR-101-02.docx` paragraphs such as paragraph 6, printed as `MF-B2412 / MB-71` | `batch_alias.alias_text` = `MB-71`, `alias_status` = `unconfirmed`, with document and locator. The batch remains `MF-B2412`. |
| Summit method change | Protocol paragraph 19; LT month 6 onward Z-average uses `ZAVG-5R` | The test and result store the method actually printed. Comparability of `ZAVG-5` and `ZAVG-5R` stays open. |

Glossary codes used when mapping is allowed:

| Code | Standard label | Provider labels on the Step 0 list |
|---|---|---|
| `particle_size` | particle size | Mean particle diameter; Particle size; Z-average |
| `particle_dispersity` | particle dispersity | PDI; Dispersity; Polydispersity index |
| `rna_encapsulation` | RNA encapsulation | Encap. efficiency; RNA encapsulation; RNA EE |
| `rna_integrity` | RNA integrity | RNA integrity; Full length RNA; Intact transcript |
| `relative_potency` | relative potency | Relative potency; Cell expression vs initial; Relative expression |
| `ph` | pH | pH; Acidity; pH value |
| `osmolality` | osmolality | Osmolality; Osmolality result |
| `lipid_oxidation` | lipid oxidation | Lipid oxidation marker; Oxidized lipid; Lipid peroxide index |
| `appearance` | appearance | Appearance |

Meridian `Osmolarity` is on the Step 0 list and stays outside the osmolality synonym list.

### 5.6 Study types, storage conditions, protocols, specifications, and methods

**Study types printed in the sources**

| Study type / arm | Where | Condition text | Pull unit |
|---|---|---|---|
| Long-term frozen | Word protocols | `-20 ± 5 °C` | month |
| Refrigerated hold | Word protocols | `5 ± 3 °C` | month |
| Temperature excursion | Word protocols | `25 °C` | day |
| ICH long-term 25/60 | Northstar only | `25 ± 2 °C / 60 ± 5 %RH` | month |
| ICH intermediate 30/65 | Northstar only | `30 ± 2 °C / 65 ± 5 %RH` | month |
| ICH accelerated 40/75 | Northstar only | `40 ± 2 °C / 75 ± 5 %RH` | month |
| Supplemental refrigerated hold | Workbook `Study_design` | `5 ± 3 °C` | day |

Word studies: Northstar six arms on `NS-B2401`; Meridian three arms on each of `MF-B2412` and `MF-B2413`; Summit three arms on `SB-B2423`. Workbook studies: `NS-HOLD-2501` on `NS-B2401` and `MF-HOLD-2501` on `MF-B2413`. Each study code is its own study, including two studies that share a batch.

ICH arms are studies. The Northstar protocol says they sit outside the proposed storage condition. Frozen and refrigerated Word arms print ambient humidity, uncontrolled. Numeric RH stays empty when the source omits it. Excursion containers remain closed and protected from light.

**Protocols**

| Protocol | Role |
|---|---|
| `NS-STP-101-02`, `MF-STP-101-02`, `SB-STP-101-02`, revision 02 | Governing protocol for the Word studies of that provider |
| Workbook `related_product_context_protocol` | Product context only for the hold studies. Relationship text: new study, same batch; a separate study from the document refrigerated arm |

**Specifications and criteria**

Each Word protocol prints a local panel with units, method codes, and two fictional criterion versions, `DEMO-1` and `DEMO-2`. `DEMO-1` applies to the first two planned pulls of an arm. `DEMO-2` applies from the third planned pull onward. Reports print the applicable version on each pull.

Criteria keep the local label, method code, unit, operators, and limits. Range criteria such as pH `6.8 to 7.6` store both bounds. Supplemental hold studies print `Not supplied for this supplemental study; do not inherit DEMO-1/2`. Those studies have `criteria_status` = `not_supplied` and no criterion links.

Relative potency / expression is calculated against the same study arm at time zero, set to 100%. The workbook says T0 resets for a supplemental hold. `result.baseline_result_id` points at that arm's time-zero result.

**Method codes on the Step 0 list**

Northstar: `DLS-22`, `ENCAP-4`, `CE-RNA-3`, `CELL-8`, `PH-2`, `OSM-1`, `LIPID-PX-1`, `NS-VIS-1`.  
Meridian: `PS-7`, `QC-RNA-12`, `CE-11`, `BIO-3`, `PH-MB`, `OSM-MB`, `OX-LIP-2`, `MF-VIS-1`.  
Summit: `ZAVG-5`, `ZAVG-5R`, `EE-9`, `RNA-CE-4`, `TRANS-6`, `PH-9`, `OSM-3`, `PEROX-7`.

Northstar reports print methods in a separate methods table. Meridian and Summit print the method on the result row. The assertion keeps `method_locator` for the cell that supplied the code.

**Dates the model keeps apart**

| Fact | Example |
|---|---|
| Study start | Word studies start `2024-02-01`. Hold studies start `2025-03-01`. |
| Nominal age | `3` month or `7` day |
| Scheduled pull date | Hold day 7 scheduled `2025-03-08` |
| Actual pull date | Meridian hold day 7 pulled `2025-03-09` |
| Test date | Word protocols: two days after the pull. Hold workbook: printed `actual_test_date`, which can differ from pull date |
| Report issue / snapshot | Word reports issue `2025-02-15`. Workbook snapshot `2025-03-16` |

### 5.7 Expected load grain from the current sources

These counts are a check on the model, taken from the raw files and `data/README.md`.

| Grain | Count |
|---|---|
| Source files | 7 |
| Documented batches | 4 |
| Studies | 17 |
| Word result slots | 448, including one `NE*` |
| Workbook result slots | 30, including six `<0.10`, six appearance, one pending |
| Copied workbook assertions | 2 |
| Unique result slots | 478 |
| Assertions after a first load of current files | 480 |

Day-28 hold pulls add sampling events with status `not_due`. Result slots wait until a source prints a result.

## 6. What the starting SQL already covers, and what this model adds

`sql/001_gold_schema.sql` already separates source documents, products, formulations, batches, protocols, studies, pulls, specifications, criteria, observations, and source assertions. It already keeps reported fields beside normalized fields, and it already stores a file hash on the document.

This logical model keeps that split of result slot versus claim, and it adds the pieces the current ontology and sources need:

- `load_run` and extraction-rule version, with claim identity from file hash, locator, and rule version
- first-class organization, location, container, condition, quality attribute, unit, method, sample, and test
- `batch_alias` as its own row, with document and locator for `MB-71`
- `term_mapping` as the loaded mapping table
- original `reported_value_text` beside parsed and standardized fields
- governing protocol versus product-context protocol
- criterion mapping status for the Osmolarity clash
- QUDT unit IRIs and conversion multipliers

The starting SQL remains a reference. Table names, the `gold` schema name, and collapsed context columns on `batch` and `study` are open for replacement.

## 7. Open design decisions

Please approve or amend these before physical DDL.

| Id | Decision | Recommendation | Trade-off |
|---|---|---|---|
| D1 | PostgreSQL schema name | Use `cmc` | A single schema is enough. `gold` can stay unused. |
| D2 | Sample and test as tables | Keep `sample` and `test` as tables, matching the ontology and the workbook `sample_id` | More joins than the starting SQL, which folded pull and observation together. |
| D3 | Organization, location, container, condition as tables | Keep them as tables | Clearer study-context queries. The starting SQL stored some of these as text on batch or study. |
| D4 | Claim natural key | `(file_sha256, source_locator, extraction_rule_version)` | A new reading of the same cell is added beside the old one. The surrogate UUID remains the primary key. |
| D5 | Original value storage | Always store `reported_value_text`; parse number, comparator, or qualitative text beside it | Slightly wider than the ontology decimal `reportedValue`, and it can round-trip `NE*`, `<0.10`, `pending`, and appearance. |
| D6 | Unresolved Osmolarity | Leave `attribute_code` empty and set `unresolved_label_unit_conflict` | Osmolality queries stay limited to rows mapped to `osmolality`. |
| D7 | Broad-group rows | Assign the glossary `attribute_code`, keep `broad_readout_group_only`, and still allow unit conversion | Supports grouping by readout family and keeps the method-equivalence warning on the mapping status. |
| D8 | Interpretation table | Omit `data_interpretation` in v1; compute criterion comparison in queries | Smaller first schema. A later decision record can store accepted conflict resolutions without overwrite. |
| D9 | Target units | Convert Å to nm and mg/L to ug/mL; leave `%`, `% of T0`, pH, mOsm/kg, nm, and ug/mL in the printed scale | Matches QUDT multipliers and the current source units. |
| D10 | Northstar particle-size and other close labels | Treat lookup synonyms as `candidate` unless Step 2 marks them broad-group-only | The build plan currently names Meridian Particle size, Summit Z-average, and the lipid-oxidation labels as the broad groups. |
| D11 | Not-due pulls | Store the sampling event and planned sample; wait for a printed result before creating a result slot | Matches the workbook note that day 28 has no result rows. |
| D12 | Mapping file | Load Step 2 mappings into `term_mapping`; assertions store the rule id, version, and status used | The mapping file stays reviewable in Git. The database keeps the status that was applied at load time. |

I will stop here until you approve this logical model. After that, the next change is the physical PostgreSQL DDL.
