# CMC Stability POC — Source of Truth

**Status:** Revised 2 December 2026. Dataset counts below include the ICH-style stress arms and dated results. The conceptual model is the RDFS file `ontology/conceptual.ttl`.
**Purpose:** Govern the POC requirements and the design of its data. Update this document when scope changes; dataset and implementation decisions should trace back to these requirements.

## 1. POC objective

Build a CMC stability knowledge graph that can answer domain questions and provide the linked evidence and context behind each answer. The graph should support cross-study and cross-batch analysis across CDMOs by harmonizing their data and terminology. Extracting information from documents and source-system records is the ingestion step that supplies the harmonized graph.

The POC is successful when a user can ask a meaningful stability question and receive an answer grounded in graph data, with enough context to understand which product, study, batch, condition, time point, test, method, specification, result, source, and mapping support it.

## 2. Primary use cases

1. **Cross-study and cross-batch analysis:** compare stability attributes and results for relevant products/lots/batches across studies, storage conditions, pull points, and time.
2. **CDMO data harmonization:** bring differently named, structured, and formatted CDMO records into shared concepts while preserving their original values, terminology, units, and source context.
3. **Document-to-graph ingestion:** extract stability study design and results from documents, map extracted/source-system fields to the ontology, validate them, and retain traceability to the source location.
4. **Contextual question answering:** answer questions over the graph and return relevant linked context and evidence, rather than only a disconnected value or summary.

## 3. Initial domain scope

Start with drug product stability. Include the relationships needed to interpret results:

- Product, strength/formulation, drug substance or material where relevant, container-closure/packaging, manufacturing site/CDMO, and lot/batch.
- Stability study, protocol, study status/type, storage condition (including temperature and humidity where applicable), chamber or storage location when available, pull point/time point, sample, and tested batch.
- Quality attribute/test, analytical method, specification/acceptance criterion, result/value, unit, result status, and impurity/degradation product where relevant.
- Source document or source-system record, extracted assertion, source location, CDMO terminology, semantic mapping, validation issue, and provenance.
- Stability assessment/conclusion and proposed or supported retest period/shelf life only when the source supports it. Do not infer a regulatory conclusion from synthetic values without clearly identifying it as illustrative.

Manufacturing/process detail, reference standards, and broader document management are extension points. Add them when needed to explain stability differences or answer a prioritized question; they are not required to make the first stability slice coherent.

## 4. Data requirements

The dataset must be designed around the questions, not just around populating ontology classes. It should:

- Contain linked study, batch, condition, time-point, test, method, specification, result, and source records so that comparisons are computable.
- Include multiple fictional or anonymized CDMOs with realistic differences in field names, terminology, units, document layouts, identifiers, and degrees of completeness. Equivalent concepts must be alignable without erasing the original source representation.
- Include enough batches, studies, time points, and measured attributes to demonstrate meaningful comparisons and trends. Include some controlled data quality or harmonization challenges (for example, unit conversion, synonym mapping, missing values, conflicting identifiers, or method changes), with their resolution or status represented explicitly.
- Preserve value, unit, qualifiers, test date/pull point, batch, method, specification/version, source document and page/table/row, extraction status, mapping decision, and transformation history wherever available.
- Distinguish **public-source facts**, **synthetic illustrative data**, and any **derived/inferred values**. Record source, license/usage notes when available, and generation or derivation method. Synthetic data must never be presented as actual company or regulatory evidence.
- Include both successful and non-successful/exceptional patterns only when they are plausible and clearly labeled; do not encode invented failures as real regulatory outcomes.

## 5. Ontology, terminology, and regulatory alignment

Translate CMC and stability concepts into an ontology and controlled vocabulary. Reuse or align with established models where appropriate (including Allotrope Foundation Ontologies and Pistoia Alliance IDMP-O) and use terminology consistent with applicable ICH stability and specification guidance, including ICH Q1 and Q6. Record mappings and any local extensions with rationale. Standards and guidance inform the model; they are not substitutes for study-specific source data.

The POC should make it possible to evolve the stability slice toward manufacturing, reference standards, and document management without conflating distinct source concepts or losing provenance.

## 6. Question-answering requirements

The graph/data should support questions such as:

- For a given product and storage condition, how did a selected attribute change over time for each batch and study?
- Which batches or studies have comparable conditions, methods, and specifications, and where are comparisons not directly valid?
- How do results for a quality attribute compare across CDMOs after harmonizing terminology and units?
- Which batches show a result outside a specification or a notable trend, and what test, method, specification, time point, and source evidence support that finding?
- What source document and source location support a result, and what transformation or CDMO-to-standard mapping was applied?
- Which relevant data are missing, inconsistent, unmapped, or based on a method/specification change?

Answers should return the relevant entities and relationships as context, cite/identify source evidence available in the graph, expose material caveats (such as non-comparable methods or synthetic data), and avoid unsupported conclusions. The graph is the evidence and context layer; a language model may phrase answers, but must not silently invent missing values or regulatory interpretations.

## 7. Data workflow

Represent and/or implement the following path:

**Documents and source systems → extraction → source-field capture → terminology/unit mapping → validation and issue handling → harmonized knowledge graph → graph queries and contextual answers.**

Keep the raw/source representation and harmonized representation linked. Extraction confidence, review status, mapping version, ontology version, and relevant provenance should be available where practical. Human review can be represented for uncertain or consequential extraction/mapping decisions.

## 8. POC data checks and traceability

Governance programs, stewardship processes, approval workflows and validated GxP operation are outside this POC. Retain only the source links and data checks needed to evaluate extraction and question answering:

- Link a result to its source cell, local value/unit, study, batch, nominal pull, method and criterion version.
- Keep missing values, unresolved aliases, terminology conflicts and method changes visible.
- Distinguish synthetic, public and derived values. A generated answer key is not an extraction result.
- Preserve local terms alongside demonstrated mappings and unit conversions.

## 9. Data sourcing strategy

Use a hybrid dataset:

1. Public standards, regulatory materials, and structured examples to ground terminology, workflow, document structure, and data shapes.
2. Public research datasets or published stability tables for measured values where licensing and context permit.
3. Carefully designed synthetic records to supply linked multi-study, multi-batch, multi-CDMO coverage and realistic harmonization cases that public sources do not provide.

Do not assume one public source will provide the complete, linked, multi-CDMO dataset. Every imported source should be assessed for relevance, license, context, and whether values are actually suitable for the chosen product/domain. Do not mix unrelated real products into one fictional product history.

## 10. Scope boundary and working assumptions

- The POC is an ontology/KG and data harmonization demonstration, not a validated GxP system or a regulatory submission.
- Initial emphasis is drug product stability; mRNA/LNP is a candidate illustrative product domain, subject to the data-source and question design.
- Public and synthetic inputs may be combined in the project, but their provenance and status must remain distinct at record/fact level.
- The first dataset should be small enough to inspect and explain, yet complete enough to answer the prioritized questions end to end.

## 11. Dataset acceptance criteria

The initial dataset is fit for the POC when:

1. At least two CDMO source representations map to shared concepts while original terms/values and mapping provenance remain queryable.
2. Linked study, batch, condition, time-point, test, method, specification, result, and source data support cross-study and cross-batch comparisons.
3. A document-derived result can be traced to its source document/location and through extraction, mapping, and validation status.
4. The example questions in Section 6 can be answered with graph queries or a graph-grounded answer flow, including contextual entities and caveats.
5. Public, synthetic, and derived content are distinguishable, and no fabricated value is represented as actual regulatory evidence.
6. Known incompleteness, non-comparability, and unresolved mapping/data issues are visible rather than hidden.

## 12. Current document dataset

The initial extraction inputs are six synthetic DOCX files in `data/raw/cdmo_documents/`: one protocol and one report for each of Northstar, Meridian and Summit. Four batches span fifteen batch/arm studies and 448 result slots (447 numeric and one explicitly unavailable). Twelve of the studies are the frozen, refrigerated and excursion arms. Three more are ICH-style stress arms (25 °C/60% RH, 30 °C/65% RH, 40 °C/75% RH) on Northstar batch NS-B2401 only; they are not the proposed storage condition. Reported numbers are means of three replicates from a fixed seed, with pull dates and test dates. The protocols carry study design, packaging, methods and two fictional criterion versions; reports use three different table layouts.

Superseded CSV pools and collection/review notes have been removed. Actual DOCX table/row/column locators and linked study/specification answer keys are in `data/gold/`. Generation scripts are in `scripts/` and operate without intermediate CSV files. Relative-to-T0 baselines are normalized to 100%.

Public research measurements remain a separate real-data question/extraction example. ICH and PMDA documents remain an optional reference-text corpus. These materials are grouped in `data/reference/`; neither is combined into the fictional LNP-101 batch history. See `data/README.md` for the dataset story and `data/gold/demo_questions.csv` for concrete question/answer cases. Document preparation is complete and the conceptual model is serialized as RDFS. Postgres loads one Northstar chain and Ontop answers that question. Extraction of the documents, SHACL, the other studies, and the other questions remain to be built.

---

**Change rule:** This document remains the project source of truth until explicitly revised. Dataset schemas, sample records, ontology modules, mappings, and demos should document any intentional deviation from it.

## 13. Excel source and dataset completeness

A separate synthetic source workbook, `data/raw/excel_sources/LNP101_supplemental_hold_tracker.xlsx`, contributes two new supplemental hold studies on existing batches, 30 independent result slots, and two transcriptions of existing report observations. The transcriptions demonstrate one duplicate and one unresolved conflict; they do not increase unique measurement count. New workbook studies do not inherit criteria or T0 from the original document studies.

The combined primary dataset has seventeen studies and 478 unique result slots (448 Word + 30 Excel). Workbook study design and sample logs distinguish scheduled/actual dates, pending tests and future pulls not due. Word reports now state pull dates and test dates as well; the report issue date is still not a test date, and the one unavailable Word baseline still has no test date. Result forms include numeric, upper-bound and qualitative values. Separate Excel answer keys preserve worksheet/cell locations. Twenty-four curated candidate mappings group source terms/units without establishing assay equivalence; 21 demo question cases cover the sources and cross-source behavior. Two Word results are illustrative out-of-specification cases and two are illustrative out-of-trend cases. Unit conversion is not assay equivalence, and a batch alias is a candidate match rather than a merge.

Dataset expansion is optional: prioritize one explicit correction/revision, a few replicates or uncertainties for trend evaluation, independent held-out examples, or assay-definition/bridging evidence only when needed by the demo. Additional volume, manufacturing scope and governance are not prerequisites. Extraction, observation identity rules, the shared knowledge model and graph queries remain implementation work.
