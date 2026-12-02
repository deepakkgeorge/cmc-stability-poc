# Decision 001 — RDFS conceptual model and named relations

**Date:** 2 December 2026
**Status:** Proposed for review

The conceptual model is now [ontology/cmc_stability_conceptual.ttl](../../ontology/cmc_stability_conceptual.ttl). It uses RDFS only: `rdfs:Class`, `rdf:Property`, `rdfs:subClassOf`, `rdfs:subPropertyOf`, `rdfs:domain`, `rdfs:range`, `rdfs:label`, `rdfs:comment`, `rdfs:seeAlso` and `rdfs:isDefinedBy`. There are no OWL axioms and no SHACL shapes.

The Mermaid diagram is generated from that file by `scripts/render_conceptual_mermaid.py`. Edit the Turtle, then run `make render-model`. A test fails if the diagram is stale.

The namespace `https://github.com/deepakkgeorge/cmc-stability-poc/ns#` is provisional. Register a permanent IRI before any external publication.

External IRIs are copied from `conceptual_data_model/ontology_review/` only. `rdfs:subClassOf` and `rdfs:subPropertyOf` are used when the external definition covers the local use. `rdfs:seeAlso` is used when the term was inspected but the definition, domain or direction does not fit. A see-also link is not a subclass assertion.

RDFS treats multiple domains as an intersection, so a property that applies to study, sampling and test uses the local class `Activity` as its domain, with a specific subproperty for each. The diagram draws the specific subproperty and not the parent.

## Relations that replaced `dct:relation`

These four edges were `http://purl.org/dc/terms/relation`. None of the new properties is a subproperty of it, so a generic Dublin Core relation is not inferred. Each property `rdfs:seeAlso` that IRI so the previous fallback stays visible.

| ID | From | To | New property | Why this shape |
|---|---|---|---|---|
| R03 | Batch | Product | `cmc:isBatchOf` | The batch is a produced quantity of the product. Not `rdf:type`, and not BFO part-of. Gold stores the link through `batch.formulation_id` and `formulation.product_id`; the direct edge must agree with that path. |
| R04 | Batch | Container | `cmc:hasContainerConfiguration` | Configuration recorded for the batch. Allotrope `AFX_0001049` (contained in) stays a see-also: its domain is a material entity and its range is a physical container, and this model has no identified vial. |
| R06 | Batch | Location | `cmc:manufacturedAt` | Manufacturing-site association. BFO occurs-in is not used, because a batch is not a process. A manufacturing-process pattern is still deferred. |
| R07 | Organization | Location | `cmc:operatesAt` | Operating-site association. The organization is not asserted to be physically located in the site. |

R05 was already `dct:creator`, not `dct:relation`. It is now `cmc:manufacturedBy`, a subproperty of `dct:creator`, limited to the documented manufacturer. A report issuer is not the manufacturer.

## Stretched axioms that were removed

| ID | Previous assertion | Replacement | Why |
|---|---|---|---|
| R18 | Sample `ENVO_01003004` "derives from part of" Batch | `cmc:collectedFrom` | The ENVO relation is an environmental-material derivation. A stability sample taken from a retained batch is outside that domain. `RO_0001000` (derives from) is also only a see-also: it requires the predecessor material to cease to exist, and the batch does not. See-also records both IRIs. Neither is a parent. |
| R08, R20, R26 | Organization `RO_0002500` "causal agent in process" Study, Sampling Event or Test | `cmc:studyPerformedBy`, `cmc:samplingPerformedBy`, `cmc:testPerformedBy`, each a subproperty of `cmc:performedBy` | The RO relation was being used to mean "performed by". It relates a material causal agent to a process. Organizational performance is a different claim, and issuing a report is not performance. The direction is now activity to organization. `RO_0002500` is a see-also on the parent only. |

## Relations restored from the register

R24, R31 and R33–R36 were in the historical register and absent from the diagram. The 26 November review had retired them together with Product Characteristic and Data Interpretation. They are restored as project properties, because the dataset still needs an attribute target and an explicit interpretation step, and no verified external property carried that meaning without stretching it.

| ID | Property | Domain | Range | Parent |
|---|---|---|---|---|
| R24 | `cmc:evaluatesAttribute` | Test | Quality Attribute | none |
| R24 | `cmc:resultAboutAttribute` | Result | Quality Attribute | IAO is about |
| R31 | `cmc:setsCriterionFor` | Drug Product Specification | Quality Attribute | none. Aboutness does not state a requirement. |
| R33 | `cmc:evaluatesResult` | Data Interpretation | Result | none. OBI has specified input is a see-also only. |
| R34 | `cmc:usesRequirementsFrom` | Data Interpretation | Drug Product Specification | none |
| R35 | `cmc:comparesResult` | Data Interpretation | Result | none |
| R36 | `cmc:concernsStudy` | Data Interpretation | Study | none. Is-about is for information content, and interpretation is an activity. |

`QualityAttribute` is aligned to PATO characteristic with `rdfs:seeAlso` only. The review status was needs-review, and the class does not imply criticality. `DataInterpretation` is a subclass of OBI "drawing a conclusion based on data" (`OBI_0000338`), which was a candidate fit, and of local `Activity`.

The gold schema does not gain tables for these. Attribute remains `observation.attribute_code`. There is no interpretation table in this slice.

## How a harmonised value relates to source assertions

The logical model stores values only on `gold.source_assertion` (`reported_*` and `normalized_*`). The conceptual model matches that:

- `Result` is the slot (the gold `observation`): pull, attribute, method, status. It has no numeric value.
- `SourceAssertion` is the claim. `cmc:reportsResult` links it to exactly one slot in the sense of a single object, and many assertions may report one slot.
- A unit-normalized value is another pair of fields on that same assertion. It is not a second `Result` and it is not a new observation.
- `cmc:derivedFromResult` is reserved for a distinct result calculated from another result, such as relative potency from the same arm's time zero. The comment states that unit conversion is not this link and is not assay equivalence.
- A duplicate transcription (COPY-01) is two assertions for one slot. The 87.2 versus 88.2 conflict is two assertions and stays unresolved: no average, no newest-wins.

`cmc:hasFormulation` was added so the gold foreign key `batch.formulation_id` is visible. It is not one of the old R-ids. `isBatchOf` and the formulation's product must name the same product.

## Batch alias

`cmc:candidateAliasOf` links a batch to another batch only as a candidate match. It is never a merge. The current MB-71 string is not a second batch node, so the dataset creates no alias edge. Gold keeps `reported_alias` and `alias_status` on the batch row.

## What the gold schema did not change

The Postgres model already used specific foreign keys. The generic `dct:relation` problem was in the conceptual diagram. No column was renamed and no table was added. Notes in the DBML point at the Turtle properties. Postgres is still empty.

## Class alignment rule used in the file

Candidate-fit classes from the review are `rdfs:subClassOf` the external class: Substance, Batch, Organization, Sample, Sampling Event, Test, and Data Interpretation. Drug Product Specification is a subclass of NCIt C134021 because the 26 November review adopted that term as the class name. Needs-review classes are `rdfs:seeAlso` only: Product, Formulation, Container, Study, Study Protocol, Condition, Location, Analytical Method, Quality Attribute, Result, Source, and Source Assertion.

## Links that were not re-verified from this environment

Checked with HTTP HEAD on 2 December 2026:

- The FDA consolidated Q1 guidance page cited in the process flow (`https://www.fda.gov/regulatory-information/search-fda-guidance-documents/q1-stability-testing-drug-substances-and-drug-products`) did not return the guidance. The client was sent to an FDA abuse-detection apology URL. The citation is unchanged and unverified.
- The eCFR 21 CFR 211.166 link did not return the section text. The response ended at `https://unblock.federalregister.gov/`. The citation is unchanged and unverified.
- ICH Q1A(R2) and Q1E PDFs, the WHO TRS 1039 annex PDF, the EMA ICH Q5C page, and the FDA OOS PDF (`/media/158416/download`) returned HTTP 200.
- The IOF `prescribedBy` construct URL redirected to a raw RDF file on GitHub and returned HTTP 200. The HTML portal page was not re-fetched. The IRI in the model is unchanged.
