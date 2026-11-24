# Stability POC dataset

A fictional sponsor receives stability protocols and results from three CDMOs for LNP-101. Each provider supplies different layouts, terminology, units and identifiers. The POC will extract the documents, connect results to their study context and local criteria, map shared concepts, and answer stability questions with source evidence.

## What is here

| Location | Purpose |
|---|---|
| `cdmo_documents/` | Six primary extraction inputs: three DOCX protocols and three DOCX reports |
| `extraction_reference/` | Generated answer keys, document manifest, checks and fourteen demo questions; keep answer keys out of extraction inputs |
| `reference_sources/` | Public paper, real-measurement transcriptions, ICH/PMDA reference PDFs, source register and reference notes |
| `synthetic_cdmo_docx_inputs.zip` | Download bundle containing just the six DOCX inputs |

The duplicate 864-row CSV pool, duplicate specification CSV and superseded collection/review/case-coverage notes have been removed. Generation scripts live in `../scripts/`; they no longer write intermediate CSV pools.

## Main document inputs

| Fictional CDMO | Protocol | Report | Batches | Report layout |
|---|---|---|---|---|
| Northstar | NS-STP-101-02.docx | NS-STR-101-02.docx | NS-B2401 | Pulls as rows, tests as columns |
| Meridian | MF-STP-101-02.docx | MF-STR-101-02.docx | MF-B2412, MF-B2413 | Tests as rows, pulls as columns |
| Summit | SB-STP-101-02.docx | SB-STR-101-02.docx | SB-B2423 | Long result listings and footnotes |

Four batches × three study arms (frozen, refrigerated, excursion), eight readouts and 384 result slots: 383 numeric results and one explicitly missing result. Protocols supply design, packaging, methods and two fictional criterion versions. Reports supply measurements and local terms. These are digitally generated Word files, not scanned OCR examples.

## The demonstration

1. Extract protocol design/criteria and report results, preserving local labels, units and source cells.
2. Link product → batch → study/condition → nominal pull → test/method → result → applicable criterion, with report → protocol links.
3. Harmonize selected terms/units while retaining the original source representation and unresolved issues.
4. Answer questions and show trends, criterion exceptions and supporting document locations.

Examples include Meridian particle size in Å versus Northstar nm; an unresolved Meridian batch alias; a Summit method change; one unavailable Summit baseline result; and Meridian refrigerated RNA integrity declining below its fictional criterion. Different assays are not automatically comparable just because units can be converted. Actual sampling/test dates are absent; nominal ages are not dates.

The public paper supports a separate real-measurement example, including means, standard deviations and sample size. ICH/PMDA documents support reference-text and study-context questions. Keep those sources separate from the fictional product history. Governance programs, compliance assessment and validated GxP execution are outside this POC.

## Answer keys and checks

`extraction_reference/expected_results.csv` has 384 result slots and exact one-based DOCX table/row/column references; `NE*` corresponds to a blank numeric result. `expected_studies.csv` has twelve linked study contexts. `expected_specifications.csv` has 48 local criterion rows. `document_manifest.csv` links and hashes the six documents. `demo_questions.csv` contains fourteen question/answer cases, twelve CDMO cases plus a public-paper and a reference-context case.

These are generated/curated reference answers, not actual extractor outputs. `validation_summary.json` records package/cell/value checks. Logical section sheets are not verified rendered page numbers; table locators are authoritative for this dataset. Visual pagination remains unverified.

Regenerate the documents, answer keys, manifest, validation summary and ZIP from the repository root, using Python 3 standard library only:

```sh
python3 scripts/generate_cdmo_documents.py
```

The question CSV is curated separately; review it if generation rules change. Public inputs remain unchanged. The generation script validates all 384 result-cell locations, fictional criterion statuses and relative-to-T0 baselines. Extraction, ontology implementation and graph question answering remain to be built.

## Independent Excel source

`excel_sources/LNP101_supplemental_hold_tracker.xlsx` is a source workbook, not an answer-key export. Its five sheets contain study design, sample scheduling, provider results and two transcriptions of existing report observations.

Two supplemental refrigerated hold studies use existing Northstar/Meridian batches but new study and sample IDs. Thirty new result slots contain 17 exact numeric results, six upper-bound results (`<0.10`), six qualitative appearance results and one pending test. Two future day-28 samples are not due at the workbook snapshot. One sampled pull is late, so nominal age, actual pull date and test date differ. No acceptance criteria are supplied for these new studies; document criteria must not be inherited just because the batch matches.

The reconciliation sheet carries one matching copy and one unresolved conflicting copy of document results. They are source assertions about existing observations, not two more independent measurements. The combined primary sources have **414 unique result slots** (384 Word + 30 Excel), plus two copied assertions. The Word-only ZIP still contains just the six DOCX files.

Excel answer keys are named `expected_excel_*.csv`; `expected_cross_source_cases.csv` describes duplicate/conflict handling. `excel_source_manifest.csv` and `excel_validation_summary.json` record hashes and package/cell checks. `demo_questions.csv` now has 21 cases. `expected_term_mappings.csv` supplies 24 candidate source-term/unit mappings; it does not assert analytical method equivalence or implement an ontology.

```sh
python3 scripts/generate_excel_source.py
```

Run the Word generator first when rebuilding from scratch. The Excel generator adds its question cases idempotently and does not change Word results. Excel formulas, merged-cell layouts and application rendering are not covered by this workbook. Dates are ISO text; numeric measurements remain numeric spreadsheet cells, while censored and qualitative results are text.

## Remaining dataset limits

The dataset is enough for an initial extraction, linking and question-answering slice. The most valuable next additions, if the demo needs them, are:

- One explicit corrected result or revised report with a stated replacement relationship. The current unresolved conflict deliberately supplies no authoritative winner.
- A small number of replicate measurements or uncertainty estimates and less regular trajectories before evaluating statistical trend detection. Most synthetic Word series are deterministic and smooth; successful demo queries would not establish alert performance.
- A small held-out source prepared separately, after mappings/extraction rules are fixed. Generated answer-key checks do not measure generalization to unseen CDMO layouts.
- Method definitions or a small bridging example if the goal is to claim valid cross-provider analytical comparisons. Matching names and convertible units alone are insufficient.

Scanned documents, complicated Excel formulas, raw instrument files, manufacturing histories and additional product families can wait unless a prioritized question requires them. The most significant remaining implementation work is the shared entity/relationship model, observation identity rules, extraction, linking and evidence-backed queries. More measurement rows cannot replace those pieces. Governance and validated GxP operation remain outside scope.
