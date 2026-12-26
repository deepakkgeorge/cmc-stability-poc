# CMC stability PoC: step-by-step build plan

How to go from the seven source files to Neo4j in this order: ontology, mappings, extraction, Postgres, Neo4j, with a checking skill along the way. This plan replaces the 23 December plan page.

This cleanup already retired the Ontop mapping and query files, the GraphDB and Docker setup, and the single-question happy-flow load. Extraction, mappings, Postgres loading, the checking skill, and Neo4j are not built yet.

## Contents

- [The whole flow](#the-whole-flow)
- [Step 0: List the terms the sources use](#step-0-list-the-terms-the-sources-use)
- [Step 1: Update the ontology](#step-1-update-the-ontology)
- [Proposed alignments](#proposed-alignments)
- [Step 2: Write the mappings](#step-2-write-the-mappings)
- [Step 3: Extract with Python](#step-3-extract-with-python)
- [Step 4: Standardize and load Postgres](#step-4-standardize-and-load-postgres)
- [Step 5: Checking skill](#step-5-checking-skill)
- [Step 6: Load Neo4j](#step-6-load-neo4j)
- [One value, from Word cell to Neo4j](#one-value-from-word-cell-to-neo4j)
- [What comes later](#what-comes-later)
- [Decisions](#decisions)

## The whole flow

```mermaid
flowchart TB
  src["7 source files<br/>6 Word documents and 1 Excel workbook"]
  onto["Ontology<br/>Meaning, glossary, synonyms, relationships"]
  ext["Extraction Python<br/>One plain file per source, original text and cell"]
  map["Mappings<br/>Provider term to standard term"]
  pg["Postgres<br/>Original value beside standardized value"]
  neo["Neo4j<br/>Rebuilt from Postgres, conflicts included"]
  chk["Checking skill<br/>Reports problems, never edits data"]

  src --> ext
  onto -->|defines standard terms| map
  ext --> map
  map -->|standardized rows| pg
  pg --> neo
  onto -->|guides labels and relationships| neo
  chk -.->|checks| pg
  chk -.->|checks| neo
```

Python scripts read each source and write what it says, with the cell it came from. The mappings, built on the ontology, turn provider terms into standard terms, and the result goes into one Postgres schema. Neo4j is then built from Postgres, using the ontology as its guide, and shows both conflicting and accepted values. Build Northstar end to end first, then Meridian, Summit and the workbook.

When you build this in Cursor, give it one step at a time and review each step as its own pull request (a set of changes you approve before it joins the main code). Approve Steps 1 and 2 before starting Step 3, because everything after them depends on the terms and mappings.

Checked against the repo at commit `40d6d1b`: 478 result slots (448 in Word, 30 in Excel), 17 studies, 24 mapping rows and 21 demo questions, of which 19 are about the CDMO data. Those answer keys and demo questions now live in `archive/data/gold/`.

## Step 0: List the terms the sources use

Suggestion: a short step before the ontology work, so the ontology and mappings cover only terms that really appear.

| | |
|---|---|
| **What we do** | Read the six Word files and the workbook and list every attribute label, unit, method code, column heading, status word (`NE*`, pending, `<0.10`) and batch alias. |
| **Files touched** | Reads `data/raw/cdmo_documents/` and `data/raw/excel_sources/`. New: `scripts/list_source_terms.py` and its output, for example `mappings/source_terms.csv`. |
| **What comes out** | One row per term, with the provider, the file and where it appears. Expect 24 attribute and unit pairs, plus Appearance from the workbook, which has no mapping row today. |
| **Done when** | Every label seen in the sources is on the list, and each row points to a real location. |
| **You review** | The list itself, and whether any term is missing. |

The list is generated, not typed by hand. Run `make list-terms`. It reads only `data/raw/` and writes `mappings/source_terms.csv`. Each row keeps the provider wording, one example location, and how often the term appears. This step does not map terms to the ontology. Mapping stays in Step 2. When a later source file adds a label, regenerate the list and review only the new rows.

## Step 1: Update the ontology

| | |
|---|---|
| **What we do** | Copy CMCP-O v1.1.1 and IDMP-O 1.5.0 into `ontology/external/` and record their versions. Reuse a CMCP-O or IDMP-O IRI when the definition matches. Keep a project IRI and add `rdfs:seeAlso` when the match is close. Make a broader external term the parent of the project class. Add the glossary from the Step 0 attribute list: each quality attribute becomes a named term (an individual of `cmc:QualityAttribute`) with its standard label and the provider labels as synonyms, using SKOS. Declare the ontology metadata, copy labels and definitions onto reused terms, reuse public relations where the definition fits, keep datatype properties in the ontology, reuse QUDT units, and keep the QUDT SI conversion multipliers on those units. |
| **Files touched** | Changed: `ontology/cmc-stability-ontology.ttl`. New: `ontology/external/pistoia-cmcp-o/`, `ontology/external/idmp-o/`, and the attribute terms with synonyms. Then run `make render-model` so `ontology/diagrams/conceptual.mmd` stays in step, and extend `tests/test_ontology.py`. |
| **What comes out** | An ontology that names every standard attribute the sources use, lists provider synonyms, and records which external terms it aligns with. |
| **Done when** | The Turtle file parses, the existing tests pass, every attribute in the Step 0 list has a standard term or a recorded reason not to, and every external IRI in the file was checked in the downloaded ontology. |
| **You review** | Each alignment in the table below, and the synonyms for each attribute. |

Note: the CMCP-O file calls itself version 1.1.0 inside, while the repository README says v1.1.1. Record the commit you copied (`2549468`) so the version is unambiguous.

## Proposed alignments

Proposals for your review. Every IRI below was found in the downloaded files. Neither ontology has a term for stability, a stability study or a time point, so your ontology leads there.

| Your class | External term and IRI | Match | Note |
|---|---|---|---|
| Product (`cmc:Product`) | IDMP-O: physical medicinal product: https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/PhysicalMedicinalProduct | Close | The physical product. IDMP-O medicinal product is a specification, so it does not fit. |
| Formulation (`cmc:Formulation`) | IDMP-O: pharmaceutical product: https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/PharmaceuticalProduct | Close | A specification of qualitative and quantitative composition, which matches formulation as a description. |
| Batch (`ncit:C171258`) | IDMP-O: batch: https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/Batch | Close | Same meaning: a quantity made in one cycle of manufacture. IDMP-O lot is a batch or part of one. |
| Container (`cmc:Container`) | IDMP-O: medicinal product container: https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/MedicinalProductContainer | Close | A container specification, which fits your container-closure configuration. IDMP-O container is the physical object. |
| Location (`cmc:Location`) | IDMP-O: manufacturing site: https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/ManufacturingSite | Narrower | The IRI exists. Manufacturing site is narrower than Location, because a chamber is also a location. It is not a parent. |
| Organization (`obi:0000245`) | IDMP-O: manufacturer: https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11238-Substances/Manufacturer | Broader | Manufacturer is one role an organization can play. The CDMOs are manufacturers. |
| Analytical Method | IDMP-O: analytical method: https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11238-Substances/AnalyticalMethod | Exact | The IRI exists and is the class. `cmc:AnalyticalMethod` is not used. |
| Drug Product Specification (`ncit:C134021`) | IDMP-O: product specification: https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/ProductSpecification | Broader | CMCP-O also has quality attribute specification (https://spec.industrialontologies.org/ontology/construct/QualityAttributeSpecification), which is closer to one criterion. |
| Study Protocol (`cmc:StudyProtocol`) | CMCP-O: plan specification (IOF): https://spec.industrialontologies.org/ontology/construct/PlanSpecification | Broader | Your class already links to IAO plan specification as seeAlso. A stability protocol is one kind of plan. |
| Sampling (`obi:0000659`) | CMCP-O: Sampling: https://spec.pistoiaalliance.org/cmc/ontology/CMC_1010143 | Close | Taking parts of a whole in order to study it. |
| Test (`obi:0000070`) | CMCP-O: Measuring: https://spec.pistoiaalliance.org/cmc/ontology/CMC_0000003 | Close | Determining a value for an attribute. Your assay class is the OBI one. |
| Condition (`cmc:Condition`) | IDMP-O: special precautions for storage: https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/SpecialPrecautionsForStorage | None | The IRI exists. It is label storage advice, not a study's storage condition. IDMP-O condition means a state of health. Neither term is used. |
| Quality Attribute (`cmc:QualityAttribute`) | CMCP-O: Integrity; Potency: https://spec.pistoiaalliance.org/cmc/ontology/CMC_1001187 ; https://spec.pistoiaalliance.org/cmc/ontology/CMC_1001086 | None for the class | No class for the attribute itself. These are candidate terms for two attribute values, integrity and relative potency. |
| Attribute values: particle size, pH, osmolality | CMCP-O: particle size (quality); pH (quality); osmolality (quality): http://purl.allotrope.org/ontologies/quality#AFQ_0000026 ; http://purl.obolibrary.org/obo/PATO_0001842 ; http://purl.obolibrary.org/obo/PATO_0002027 | Exact for the value | Reused terms inside CMCP-O. Useful as IRIs on attribute nodes. |
| Study (`cmc:Study`) | None | None | No stability study term in either ontology. |
| Result (`cmc:Result`) | None | None | No result or measurement term. |
| Source (`cmc:Source`) | IDMP-O: attached document: https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/AttachedDocument | None | That term is a document submitted to a regulator, so it does not fit. |
| Source Assertion (`cmc:SourceAssertion`) | None | None | No term for one claim in a source. |
| Sample (`obi:0100051`) | None | None | No specimen or sample term. |

## Step 2: Write the mappings

| | |
|---|---|
| **What we do** | Write the working mapping file from the Step 0 list and the ontology, using the names set in the ontology. The older `archive/data/gold/expected_term_mappings.csv` is a reference to compare with, not a target to match. Each row maps a provider, label and unit to a standard attribute term from Step 1, with the target unit, the multiplier and a status. Keep the statuses already used: candidate, broad readout group only, and unresolved label or unit conflict. Add rows for Appearance and for units and status words. |
| **Files touched** | New: `mappings/term_mappings.csv`, kept in Git so every change has a version. The answer key stays in `archive/data/gold/` as a reference. |
| **What comes out** | One versioned mapping file that the standardization step reads. |
| **Done when** | Every Step 0 term has a row or is listed as unmapped, differences from the 24 older mapping rows are noted, and the unclear cases are flagged, not guessed: Meridian Osmolarity with mOsm/kg stays unresolved, Meridian Particle size and Summit Z-average stay broad groups only, the lipid oxidation labels stay broad groups only, and MB-71 stays an unconfirmed alias. |
| **You review** | Every mapping row and its status. |

**Names come from the ontology.** The older files disagree: the expected results use codes such as `integrity`, `pdi` and `potency`, while the 24 mapping rows use `rna_integrity`, `particle_dispersity` and `relative_expression`. Set one code per attribute in Step 1 and use it in the mappings, Postgres and Neo4j. The examples on this page use `rna_integrity` as a proposal. A small lookup from old codes to new ones lets the answer key still be compared.

## Step 3: Extract with Python

| | |
|---|---|
| **What we do** | Write about five extractors: one for the three protocols, which share a layout, one for each of the three report layouts (Northstar pulls as rows, Meridian tests as rows, Summit result listings), and one for the workbook. Each writes one plain file per source, such as CSV or JSON, holding the original text and its location. That file is just for inspection, not a layer. Extractors never read `archive/data/gold/`. |
| **Files touched** | New: `src/cmc_stability/extract/` with `protocol.py`, `report_northstar.py`, `report_meridian.py`, `report_summit.py` and `workbook.py`. Output goes to `data/processed/`, which is empty and reserved for extracted rows today. `tools/sources/documents.py` and `tools/sources/excel.py` generate the sources, so they are not reused as extractors. |
| **What comes out** | For each value: file name, file hash (a fingerprint of the file contents), location such as table 1, row 2, column 6, the label, value, unit, method, study, batch, pull and dates as printed. |
| **Done when** | Northstar first: the protocol and report produce every study, criterion and result cell. Then the others, until all 478 result slots and the two copied workbook claims are present with their locations. |
| **You review** | A sample of extracted rows against the documents. |

## Step 4: Standardize and load Postgres

| | |
|---|---|
| **What we do** | One script reads the extracted files and the mapping file, applies the mapping, and loads one Postgres schema. Each source claim keeps its original value beside the standardized one. Record the file hash in `source_document.file_sha256` and add a small `load_run` record from the first load. Build each claim ID from the file hash, the location and the extraction rule version, so a new reading of the same cell is added beside the old one. |
| **Files touched** | Reused: `sql/001_gold_schema.sql` and its tables `source_document`, `product`, `formulation`, `batch`, `study_protocol`, `study`, `pull`, `specification`, `criterion`, `observation` and `source_assertion`. Changed: add `gold.load_run` and a `load_run_id` on `source_assertion`, in a new `sql/003_load_tracking.sql`. Build each claim ID from the file hash, the location and the extraction rule version, so a new reading of a cell is added beside the old one. New: `src/cmc_stability/standardize.py` and `src/cmc_stability/load_postgres.py`. `sql/002_happy_load.sql` was the old single-question seed. This cleanup already removed it. |
| **What comes out** | Postgres rows where `source_assertion` holds `reported_attribute`, `reported_value` and `reported_unit` next to `normalized_number`, `normalized_unit`, `mapping_rule_id`, `mapping_version` and `mapping_status`, and `observation` holds the standard attribute code. |
| **Done when** | All 478 result slots and both copied claims are loaded, unresolved items are flagged, and running the load twice gives the same rows. |
| **You review** | The flagged rows, and the schema additions. |

Suggestion: one schema is enough, because each claim already keeps the original value beside the standardized one. The earlier Docker Compose setup for Postgres was removed in this cleanup. Decided: install Postgres directly on your Mac, where it can run the same SQL files.

## Step 5: Checking skill

| | |
|---|---|
| **What we do** | Python does the exact checks: row counts, locations, every loaded value against the text in its source cell, orphan rows (rows whose linked study, pull or document is missing), and Postgres versus Neo4j counts. The skill runs those checks, then looks at what needs judgement: a value under the wrong attribute, unmapped terms, and label or unit clashes. It writes a report. It never edits data or approves a mapping. |
| **Files touched** | New: `scripts/check_load.py` and a skill file, for example `.cursor/skills/check-placement/SKILL.md`. Compares with `archive/data/gold/` as a second opinion only. |
| **What comes out** | A report listing each failed check and each item that needs your judgement. |
| **Done when** | Every loaded value matches its source cell, the total is explained against the expected 478, every difference from the answer key is listed and settled by looking at the source document, and the known hard cases are reported as expected: the 87.2 versus 88.2 conflict, Osmolarity with mOsm/kg, `NE*`, the pending workbook test and MB-71. |
| **You review** | The report, and you decide on each flagged item. |

## Step 6: Load Neo4j

| | |
|---|---|
| **What we do** | A script reads Postgres and rebuilds the graph. Node labels and relationship types follow the ontology, and each node carries its class IRI. The ontology is not imported one to one. Every source claim becomes its own node, so conflicting and unresolved values all appear. Neo4j is never edited directly; to change it, change Postgres and rebuild. |
| **Files touched** | New: `src/cmc_stability/load_neo4j.py` and `cypher/` for the demo questions. The Ontop files, such as `mappings/mapping.obda` and `mappings/happy_question.rq`, were already retired in this cleanup. |
| **What comes out** | A graph linking product, batch, study, pull, test, result, source claim and document, with stable IDs and links back to source cells. |
| **Done when** | Node and relationship counts match Postgres, every claim links to its document and cell, the conflict shows both values, and Cypher answers the 19 CDMO questions. |
| **You review** | The graph model below and the answers to the demo questions. |

Small Neo4j model:

```
(:Product)<-[:IS_BATCH_OF]-(:Batch {iri})-[:HAS_FORMULATION]->(:Formulation)
(:Study {iri})-[:HAS_PARTICIPATING_BATCH]->(:Batch)
(:Study)-[:PRESCRIBED_BY_PROTOCOL]->(:StudyProtocol)
(:Sampling)-[:SAMPLING_PART_OF_STUDY]->(:Study)
(:Sampling)-[:SAMPLING_HAS_SPECIFIED_OUTPUT]->(:Sample)-[:COLLECTED_FROM]->(:Batch)
(:Test)-[:TEST_HAS_SPECIFIED_INPUT]->(:Sample)
(:Test)-[:TEST_HAS_SPECIFIED_OUTPUT]->(:Result {iri, resultStatus, reconciliationStatus})
(:Result)-[:RESULT_ABOUT_ATTRIBUTE]->(:QualityAttribute {iri, code})
(:SourceAssertion {reportedValue, reportedUnit, sourceLocator, mappingStatus})-[:REPORTS_RESULT]->(:Result)
(:SourceAssertion)-[:RECORDED_IN]->(:Source {documentCode, fileSha256})
```

The conflict, as it appears in Neo4j. One result has two claims, and the result is marked unresolved:

```
(:SourceAssertion {reportedValue: "87.2", reportedUnit: "%",
    sourceLocator: "word/document.xml; table 5; row 6; column 6"})
    -[:REPORTS_RESULT]->(:Result {reconciliationStatus: "unresolved_conflict"})
(:SourceAssertion {reportedValue: "88.2", reportedUnit: "%",
    sourceLocator: "Report_reconciliation!G3"})
    -[:REPORTS_RESULT]->(:Result {reconciliationStatus: "unresolved_conflict"})
```

The first claim is from `MF-STR-101-02.docx` and the second from the workbook tracker. Neither replaces the other. If you later accept one, the decision is recorded in Postgres and the graph marks that claim as accepted, with the other still visible.

## One value, from Word cell to Neo4j

| Stage | What it holds |
|---|---|
| Word cell | `NS-STR-101-02.docx`, `word/document.xml`; table 1; row 2; column 6. Column heading "RNA integrity [%]", value 97.0. Study NS-LT-2411, batch NS-B2401, month 0. |
| Extracted file | `data/processed/` NS-STR-101-02 extract: label "RNA integrity", value "97.0", unit "%", method CE-RNA-3, with the file hash and that location. |
| Mapping | Northstar, RNA integrity, % maps to the ontology's RNA integrity term, unit %, multiplier 1, status candidate. |
| Postgres | `source_assertion`: `reported_attribute` "RNA integrity", `reported_value` "97.0", `normalized_number` 97.0, `normalized_unit` "%", `source_locator` as above. `observation`: `attribute_code` `rna_integrity`, linked to the month 0 pull. |
| Neo4j | `(:SourceAssertion {reportedValue: "97.0"})-[:REPORTS_RESULT]->(:Result)-[:RESULT_ABOUT_ATTRIBUTE]->(:QualityAttribute {code: "rna_integrity"})`, and the claim `-[:RECORDED_IN]->(:Source {documentCode: "NS-STR-101-02"})`. |

## What comes later

- Revision history and light auditing: keep file versions, load runs, source claims and decisions (what was accepted, when and why), never overwritten. File hashes, load runs and claim IDs are already in place from Step 4, so this adds the decision record. There is no revised source file yet, so one report would need a revised copy with one correction and one missing row. The generators in `tools/` can rebuild a revised report and write the answer keys to `archive/data/gold/`.
- Reference graph: selected terms from versioned CMC, IDMP-O and possibly NCIt releases, with lookup by IRI, label or synonym. Suggestion: put the terms your data uses into Neo4j in Step 6, and leave the wider hierarchy for later.
- Agents and memory: start with read-only questions that return evidence, plus a log of queries and evidence used. Suggestion: leave long-term memory out at first, because a remembered fact can go stale.

## Decisions

| Decision | Where it stands |
|---|---|
| Ontop | Decided: drop it. SQL and Neo4j cover what it did. This cleanup already removed the Ontop mapping and query files. |
| Attribute codes | Decided: do not rely on the answer key, which was an early artefact. The ontology sets the names and the answer key is a reference. The answer key now lives in `archive/data/gold/`. |
| How alignments are recorded | Step 1 rule, proposed for review: reuse a CMCP-O or IDMP-O IRI when the definition matches; keep a project IRI and `rdfs:seeAlso` for a close match; make a broader external term the parent. The choices are in [docs/decisions/002-cmcp-idmp-alignment.md](decisions/002-cmcp-idmp-alignment.md). |
| Where Postgres runs | Decided: install it directly on your Mac. The Docker files were removed in this cleanup. |
| Claim ID reuse | Decided for the new build: build the claim ID from the file hash, the location and the extraction rule version, so a new reading of a cell is added beside the old one. IDs are hard to change afterwards, so this rule should be in place before the first full load. |
