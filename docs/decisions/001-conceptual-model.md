# Decision 001 — RDFS conceptual model and named relations

**Date:** 2 December 2026
**Status:** Proposed for review

The CMC stability ontology is [ontology/cmc-stability-ontology.ttl](../../ontology/cmc-stability-ontology.ttl). The logical axioms stay at the RDFS level: subclass, and domain or range only on the remaining project properties. OWL declarations type the ontology, classes, object properties and datatype properties so Protégé and ELK can read them. There are no OWL restrictions and no SHACL shapes. The later review changes are in [decision 003](003-ontology-review.md).

The Mermaid diagram is generated from that file by `scripts/render_conceptual_mermaid.py`. Edit the Turtle, then run `make render-model`. A test fails if the diagram is stale.

The namespace `https://github.com/deepakkgeorge/cmc-stability-poc/ns#` is provisional. Register a permanent IRI before any external publication.

External IRIs in the first review were copied from `archive/ontology/review/`. Step 1 also checks CMCP-O and IDMP-O copies in `ontology/external/`; see [decision 002](002-cmcp-idmp-alignment.md). For properties, `rdfs:subPropertyOf` is used when the external definition covers the local use, and `rdfs:seeAlso` when the definition, domain or direction does not fit. A see-also link is not a subproperty assertion. For classes, an accepted IRI is the class; see the class-reuse section below.

RDFS treats multiple domains as an intersection, so a property that applies to several classes uses a specific subproperty for each. The diagram draws the specific subproperty and not the parent.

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

`QualityAttribute` is aligned to PATO characteristic with `rdfs:seeAlso` only. The review status was needs-review, and the class does not imply criticality. Data interpretation is OBI `OBI_0000338` itself, which was a candidate fit.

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

## Class reuse

Checked against the OBO Foundry reuse rule ([principle 1, ontology re-use](https://obofoundry.org/principles/fp-001-open.html)): if a term is reused without a change to its definition, use its original IRI. If the definition would change, do not reuse that IRI. MIREOT ([Courtot et al., 2009](https://doi.org/10.1038/npre.2009.3574.1)) references an external class by its source IRI rather than minting a duplicate.

Accepted classes are therefore the external IRIs. The review revision declares those IRIs and copies the source label, definition and synonyms. See [decision 003](003-ontology-review.md). The accepted classes are:

| Class in the model | IRI |
|---|---|
| Substance | NCIt C45306 |
| Batch Product | NCIt C171258 |
| Drug Product Specification | NCIt C134021 |
| organization | OBI_0000245 |
| specimen | OBI_0100051 |
| specimen collection process | OBI_0000659 |
| assay | OBI_0000070 |
| drawing a conclusion based on data | OBI_0000338 |

A `cmc:` class remains where the retrieved IRI was needs-review, because using it would change the definition: Product, Formulation, Container, Study, Study Protocol, Condition, Location, Quality Attribute, Result, Source, and Source Assertion. Those classes `rdfs:seeAlso` the retrieved IRI. Analytical Method is now the IDMP-O IRI; see [decision 002](002-cmcp-idmp-alignment.md).

`cmc:Activity` was removed. It existed only so performed-by could have one domain, and keeping it would have required either a local wrapper or a claim that the OBI classes are subclasses of a project class. `cmc:performedBy` has domain `rdfs:Resource`. The three subproperties carry the real domains.

## Links that were not re-verified from this environment

Checked with HTTP HEAD on 2 December 2026:

- The FDA consolidated Q1 guidance page cited in the process flow (`https://www.fda.gov/regulatory-information/search-fda-guidance-documents/q1-stability-testing-drug-substances-and-drug-products`) did not return the guidance. The client was sent to an FDA abuse-detection apology URL. The citation is unchanged and unverified.
- The eCFR 21 CFR 211.166 link did not return the section text. The response ended at `https://unblock.federalregister.gov/`. The citation is unchanged and unverified.
- ICH Q1A(R2) and Q1E PDFs, the WHO TRS 1039 annex PDF, the EMA ICH Q5C page, and the FDA OOS PDF (`/media/158416/download`) returned HTTP 200.
- The IOF `prescribedBy` construct URL redirected to a raw RDF file on GitHub and returned HTTP 200. The HTML portal page was not re-fetched. The IRI in the model is unchanged.
