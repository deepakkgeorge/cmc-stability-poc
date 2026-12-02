# mRNA-LNP stability process flow

The [conceptual data model](../conceptual_data_model/conceptual_data_model.mmd) shows the domain concepts and relationships. It is generated from the RDFS file [ontology/cmc_stability_conceptual.ttl](../ontology/cmc_stability_conceptual.ttl); edit that file and run `make render-model`. Its [ontology review](../conceptual_data_model/ontology_review/README.md) records the specification term and relationship IRIs. The [logical data model](../logical_data_model/logical_data_model.mmd) describes the Gold schema.

## Purpose and boundary

Describe the mRNA-LNP drug-product stability questions this project will help answer: what was studied, what happened to each measured attribute, whether a local criterion was exceeded, which observations can be compared, and what evidence is missing or conflicting. The flow is reusable across products and providers; the current dataset supplies its concrete cases.

The boundary follows the [project source of truth](../CMC_Stability_POC_Source_of_Truth.md), especially sections 2, 3, 6, 8 and 13. Study execution supplies context; the POC supports interpretation, harmonization, comparison and evidence-backed answers. Extraction and the knowledge graph supply that capability but are not drawn as a software pipeline. These capabilities remain to be implemented.

Formal approval workflows, validated GxP execution, investigations, batch disposition, new study execution and shelf-life or regulatory decisions are outside the POC. QA and regulatory appear as domain contributors and consumers of evidence, without adding approval gates. Synthetic limits support illustrative criterion assessments only.

## Reading the diagram

Read sections 1–5 in order. Solid arrows show progression or labelled alternatives. Dashed arrows supply context, indicate evidence feedback, or hand off to external action. Grey-blue boxes establish context, green boxes interpret evidence, amber boxes show decisions or limitations, and the dashed grey box marks external actions. Labels carry the meaning independently of colour.

| Stage and perspective | Process and output |
|---|---|
| 1. Sponsor / CMC | Define the question and identify product, formulation/strength, packaging, batch, manufacturing site, protocol and study context. Select frozen, refrigerated, excursion or independent supplemental hold evidence. |
| 2. CDMO stability operations | Interpret storage and planned pulls at the source snapshot. Distinguish future pulls, sampled pulls, late pulls and unknown dates; retain nominal and actual timing separately. |
| 3. Analytical laboratory / CDMO reporting | Associate each readout with its method, unit, sample and source. Distinguish reported numeric, bounded and qualitative results from pending or unavailable measurements. |
| 4. Sponsor / CMC with QA input | Resolve what the evidence supports: observation identity, terminology, unit conversion, criterion applicability and scientific comparability. Preserve unresolved issues and restrict affected conclusions. |
| 5. CMC, QA and regulatory consumers | Receive traceable findings and caveats; identify exactly what further evidence is needed. Formal investigations or regulatory actions remain external. |

These are logical responsibilities, not a mandated organisational structure. Stages 2–3 describe interpreting supplied records, not instructions for the POC to schedule pulls or perform assays. The same evidence can be revisited for different questions. Missing dates do not erase reported measurements; unresolved issues constrain the affected question rather than discarding all evidence.

## Concepts and interpretation rules

The evidence chain is **product/formulation → batch/site → study/protocol/condition → sample/pull → attribute/test/method → result → applicable criterion/version → source assertion/location**. Product strength, fill and container-closure explain the material studied. Temperature, chamber, light and humidity describe exposure where recorded; absent context stays absent. Study status and the source snapshot frame completeness.

| Readout family in this dataset | Interpretation |
|---|---|
| mRNA integrity and encapsulation | Separate measures of RNA condition and encapsulation; neither alone establishes functional potency. |
| Particle size and dispersity | Distinct LNP physical readouts; local size labels and methods need comparability evidence. |
| Relative expression / potency | Preserve the assay's definition and batch/study-arm T0 denominator; a relative percentage is not absolute potency. |
| pH, osmolality and appearance | Preserve numeric or qualitative form. An “Osmolarity” label with mOsm/kg is an unresolved terminology conflict. |
| Lipid oxidation | Retain analyte/marker and method identity; equal concentration units do not establish equal measurands. |

Mapping a source label to a shared concept does not establish assay equivalence. Exact unit conversions retain raw values, units and transformation history. Trend/comparison eligibility depends on the question and relevant formulation, packaging, exposure, age, measurand, method and baseline evidence. A method change without bridging evidence prevents treating the series as an unchanged assay. Criterion versions remain attached to individual observations; a changed limit can change classification without changing the measurement.

For a bounded result, retain the comparator and bound. Assess against a criterion only when the bound proves the relationship; otherwise mark it indeterminate. Qualitative results need a suitable supplied criterion. Without an applicable study-specific criterion, report the observation without pass/fail. Descriptive changes do not establish a formal out-of-trend designation, degradation mechanism, root cause or shelf life.

Every answer retains local terminology, source value/unit, source location, mapping/review status and provenance where available. A derived conversion or change is labelled and linked to its inputs. Synthetic study data, real public research measurements and regulatory/reference context remain distinct; guidance is not a source of fictional batch measurements.

## Dataset coverage and conditional paths

The primary dataset has three CDMOs, four batches, seventeen studies and **478 unique result slots**, plus two copied assertions. Six DOCX files contribute fifteen studies and 448 slots, including three ICH-style stress arms on NS-B2401. The workbook contributes two independent supplemental holds and 30 slots. “Slots” includes pending/unavailable entries; it does not mean 478 measured numeric values. The existing [demo questions](../data/extraction_reference/demo_questions.csv) and [cross-source cases](../data/extraction_reference/expected_cross_source_cases.csv) anchor this coverage.

| Dataset case | Flow behaviour |
|---|---|
| Frozen, refrigerated and excursion arms; packaging/storage context | Select the correct study/exposure; compare within the relevant context. A defined excursion arm is not evidence of an accidental excursion investigation. |
| Supplemental holds on existing batches | Keep separate study/sample identities and T0; do not append them to the earlier refrigerated series or inherit its criteria. |
| Future day-28 pulls; pending day-14 test; unavailable Word baseline | Route to not due, pending or unavailable respectively. No zero filling or borrowing another arm's baseline. |
| Late nominal day-7 pull; Word pull and test dates | Keep nominal age, pull date and test date distinct. Word reports state both dates (test date is two days after the pull). The report issue date is not a test date. The unavailable `NE*` baseline has a pull date and no test date. |
| Numeric, `<0.10`, qualitative appearance | Preserve exact, censored and qualitative forms; do not coerce all observations into exact numbers. |
| Matching Word-to-workbook transcription | Count one underlying observation with two source assertions. |
| Conflicting 87.2% versus 88.2%; unconfirmed batch alias | Keep alternatives unresolved. Do not average, select the newest copy, or silently merge identities. |
| Å to nm; mg/L to µg/mL; local synonyms | Convert units where justified and retain mappings; assay/measurand equivalence remains a separate question. |
| Osmolarity/mOsm/kg conflict; changed particle-size method | Flag terminology review; separate method segments unless bridging evidence supports comparison. |
| DEMO-1/DEMO-2 criteria; refrigerated RNA criterion exception | Apply the source-defined version. Report an illustrative exception with its evidence; investigation and cause are absent. |
| Workbook criteria absent | Return contextual values/trends with no pass/fail against borrowed DOCX limits. |
| Public measurements with mean, SD and n; ICH/PMDA context | Keep the experimental product separate and preserve uncertainty. Reference text explains concepts, not synthetic batch results. |

Only study types needed by the current dataset are drawn. Additional stability programmes and manufacturing details can be added if a future question requires them.

## Internet context used

Sources checked online on 25 November 2026. The flow's decision paths combine these domain references with the project requirements and dataset cases; they are not a verbatim regulatory workflow.

| Source | Contribution and limit |
|---|---|
| [WHO TRS 1039, Annex 3 (2022)](https://cdn.who.int/media/docs/default-source/biologicals/vaccine-standardization/annex-3---mrna-vaccines_who_trs_1039_web-2.pdf), section 6.8, especially stability | Supports considering RNA, LNP properties, function and lipid-related changes together. Its scope is preventive mRNA vaccines; this informs the model, not a universal test panel for every mRNA-LNP drug product. |
| [ICH Q1A(R2)](https://database.ich.org/sites/default/files/Q1A_R2_Guideline.pdf), section 2.2 | Provides study-design vocabulary for batches, packaging, storage, sampling, methods and criteria. Product-specific applicability and conditions need scientific justification. |
| [ICH Q1E](https://database.ich.org/sites/default/files/Q1E_Guideline.pdf), sections 2.1 and 2.5 | Informs evaluation across attributes/batches and interpretation of refrigerated/frozen evidence. This flow does not apply its shelf-life extrapolation procedures. |
| [EMA: ICH Q5C](https://www.ema.europa.eu/en/scientific-guidelines/ich-q5c-stability-testing-biotechnological-biological-products) | Biological-product context with a defined scope; no blanket claim that it directly governs every mRNA-LNP product. |
| [FDA consolidated Q1 guidance page](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/q1-stability-testing-drug-substances-and-drug-products) | Intended as context for the June 2025 consolidated draft, not as an implemented rule set here. An automated fetch on 2 December 2026 did not retrieve the page (the client was sent to an FDA abuse-detection apology URL). The citation is unverified from this environment and has not been replaced. |
| [FDA OOS guidance, May 2022](https://www.fda.gov/media/158416/download) | Supports distinguishing a result outside an applicable limit from an investigated conclusion. The POC ends at an evidence-backed review flag and external handoff; applicability of formal procedures requires domain review. |

Dataset-specific identity, duplicate, conflict, missingness and mapping paths come from the supplied records and question cases. No new experimental, compliance or regulatory conclusions are introduced.
