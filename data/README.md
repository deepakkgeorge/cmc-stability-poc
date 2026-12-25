# Stability POC dataset

A fictional sponsor receives stability protocols and results from three CDMOs for LNP-101. Each provider supplies different layouts, terminology, units and identifiers. All of this data is synthetic.

## What is here

| Location | Purpose |
|---|---|
| `raw/cdmo_documents/` | Six primary extraction inputs: three DOCX protocols and three DOCX reports |
| `raw/excel_sources/` | One synthetic workbook |
| `reference/` | Public paper, real-measurement transcriptions, ICH/PMDA reference PDFs, source register and reference notes |
| `processed/` | Reserved for extracted rows. Empty today |
| `../mappings/source_terms.csv` | Terms printed in the Word files and workbook. Generated from `raw/`; not a mapping |

The early answer keys, manifests, checks and 21 demo questions now live in [`../archive/data/gold/`](../archive/data/gold/). They are a reference to compare with, not an input to extraction. New extraction code must never read `archive/`.

Generation scripts live in `../tools/`. They write the Word files and workbook under `raw/`, and they write the answer keys to the archive.

## Main document inputs

| Fictional CDMO | Protocol | Report | Batches | Report layout |
|---|---|---|---|---|
| Northstar | NS-STP-101-02.docx | NS-STR-101-02.docx | NS-B2401 | Pulls as rows, tests as columns |
| Meridian | MF-STP-101-02.docx | MF-STR-101-02.docx | MF-B2412, MF-B2413 | Tests as rows, pulls as columns |
| Summit | SB-STP-101-02.docx | SB-STR-101-02.docx | SB-B2423 | Long result listings and footnotes |

Four batches, eight readouts and 448 result slots: 447 numeric results and one explicitly missing result. Each documented batch has frozen, refrigerated and excursion arms. Northstar batch NS-B2401 also has three ICH-style stress arms (25 °C/60% RH, 30 °C/65% RH and 40 °C/75% RH). Those arms are extra studies, not the proposed storage condition, and the other providers do not run them. Protocols supply design, packaging, methods and two fictional criterion versions. Reports supply measurements, pull dates, test dates and local terms. Reported numbers are means of three replicates drawn from a fixed seed (`20261202`) with a small kinetic drift and measurement noise. These are digitally generated Word files, not scanned OCR examples.

Examples in the files include Meridian particle size in Å versus Northstar nm; an unresolved Meridian batch alias (a candidate match, never a merge); a Summit method change; one unavailable Summit baseline result (`NE*`, and that cell has no test date); Meridian refrigerated RNA integrity pinned at 87.2%, below its fictional criterion; a borderline ICH accelerated RNA integrity result at 89.5%; and two in-spec results that sit above both neighbouring pulls. Different assays are not automatically comparable just because units can be converted. Nominal age, pull date and test date are separate. The report issue date is not a test date.

The public paper supports a separate real-measurement example, including means, standard deviations and sample size. ICH/PMDA documents support reference-text and study-context questions. Keep those sources separate from the fictional product history.

## Answer keys and checks

`archive/data/gold/expected_results.csv` has 448 result slots and exact one-based DOCX table/row/column references; `NE*` corresponds to a blank numeric result. `archive/data/gold/expected_studies.csv` has fifteen linked study contexts. `archive/data/gold/expected_specifications.csv` has 48 local criterion rows. `archive/data/gold/document_manifest.csv` links and hashes the six documents. `archive/data/gold/demo_questions.csv` contains 21 question/answer cases: twelve CDMO cases, a public-paper case, a reference-context case, and seven Excel cases.

These are generated/curated reference answers, not actual extractor outputs. `archive/data/gold/validation_summary.json` records package/cell/value checks. Logical section sheets are not verified rendered page numbers; table locators are authoritative for this dataset. Visual pagination remains unverified.

Regenerate the documents, answer keys, manifest, and validation summary from the repository root:

```sh
python3 tools/generate_cdmo_documents.py
```

Or run `make generate-data` (the Word generator, then the Excel generator). The Word generator refreshes the numeric demo answers from the rows it writes. Public inputs remain unchanged. The generator validates all 448 result-cell locations, fictional criterion statuses and relative-to-T0 baselines. A test checks that running the generators again does not change the committed source files or the archived keys. Extraction, Postgres loading and Neo4j remain to be built. The CMC stability ontology is the RDFS file `ontology/cmc-stability-ontology.ttl`.

## Independent Excel source

`raw/excel_sources/LNP101_supplemental_hold_tracker.xlsx` is a source workbook, not an answer-key export. Its five sheets contain study design, sample scheduling, provider results and two transcriptions of existing report observations.

Two supplemental refrigerated hold studies use existing Northstar/Meridian batches but new study and sample IDs. Thirty new result slots contain 17 exact numeric results, six upper-bound results (`<0.10`), six qualitative appearance results and one pending test. Two future day-28 samples are not due at the workbook snapshot. One sampled pull is late, so nominal age, actual pull date and test date differ. No acceptance criteria are supplied for these new studies; document criteria must not be inherited just because the batch matches.

The reconciliation sheet carries one matching copy and one unresolved conflicting copy of document results. They are source assertions about existing observations, not two more independent measurements. The conflict remains 87.2% in the report versus 88.2% in the workbook. The combined primary sources have **478 unique result slots** (448 Word + 30 Excel), plus two copied assertions. The six DOCX files live in `raw/cdmo_documents/`.

Excel answer keys in `archive/data/gold/` are named `expected_excel_*.csv`; `archive/data/gold/expected_cross_source_cases.csv` describes duplicate/conflict handling. `archive/data/gold/excel_source_manifest.csv` and `archive/data/gold/excel_validation_summary.json` record hashes and package/cell checks. `archive/data/gold/demo_questions.csv` has 21 cases. `archive/data/gold/expected_term_mappings.csv` supplies 24 candidate source-term/unit mappings; it does not assert analytical method equivalence or implement an ontology.

```sh
python3 tools/generate_excel_source.py
```

Run the Word generator first when rebuilding from scratch. The Excel generator adds its question cases idempotently and does not change Word results. Excel formulas, merged-cell layouts and application rendering are not covered by this workbook. Dates are ISO text; numeric measurements remain numeric spreadsheet cells, while censored and qualitative results are text.
