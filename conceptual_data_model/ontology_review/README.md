# Ontology review: specification and relationship vocabulary

Reviewed 26 November 2026. This is a sourced conceptual proposal, not an implemented OWL ontology. Exact retrieved property labels replace the earlier business phrases. No new project predicates are introduced.

## Specification name

Use **Drug Product Specification**, the exact NCIt preferred label for **C134021**, IRI `http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C134021`. BioPortal returned its definition as: “The specification which is applied to the drug product.” The label is also listed in the [HL7 PQ-CMC specification-type value set](https://hl7.org/fhir/us/pq-cmc-fda/STU2/ValueSet-pqcmc-specification-type-terminology.html).

In this project it covers the product's listed tests, referenced analytical methods and acceptance criteria, preserving the local version and study/pull applicability. The source examples DEMO-1/DEMO-2 remain fictional criteria sets. This name does not imply that a criterion set is an approved release or shelf-life specification.

Alternative inspected: IOF **material conformance specification**, `https://spec.industrialontologies.org/ontology/construct/MaterialConformanceSpecification`, specifies tests and acceptance criteria for a material's intended use. Its explanatory notes distinguish tests, analytical procedures and criteria. It is a strong structural candidate but belongs to the **Provisional** Material Testing module and is broader than drug product. See the [IOF definition and axioms](https://spec.industrialontologies.org/portal/release/202603/biopharma/MaterialConformanceSpecification.html) and [module maturity](https://spec.industrialontologies.org/portal/release/202603/about.html). Do not assert equivalence with NCIt automatically.

The exact phrase “stability specification” returned no match in the bounded NCIT/AFO/OBI search. That is not evidence of global absence. “Product Quality Specification” was a project label and is superseded.

## Selection rules

1. Prefer an existing property whose definition, direction and endpoints fit.
2. Use a broader existing property when the narrower meaning is unverified; state what meaning is lost.
3. Introduce a local property only if no suitable broader property/pattern can express the required meaning. None is introduced in this revision.
4. Preserve source-specific precision in the scope/applicability records. Broad edges alone cannot answer manufacturer, container configuration, ingredient membership or criterion applicability questions.

The current choices use BioPortal property records for AFO, IAO, OBI, RO, BFO and ENVO; [IOF prescribed by](https://spec.industrialontologies.org/portal/release/202603/core/prescribedBy.html); and the official [DCMI terms](https://www.dublincore.org/specifications/dublin-core/dcmi-terms/) for References, Creator and the generic Relation fallback. DCT is a metadata vocabulary, explicitly used as the broad fallback, not presented as a CMC-specific ontology.

## Verified property register

| Diagram label | Full IRI | Endpoint and meaning check |
|---|---|---|
| is about [IAO] | `http://purl.obolibrary.org/obo/IAO_0000136` | Information artifact → entity; subject matter only. |
| Relation [DCT] | `http://purl.org/dc/terms/relation` | Resource → related resource. Deliberately broad; does not assert the original specific business relation. |
| Creator [DCT] | `http://purl.org/dc/terms/creator` | Resource → agent responsible for making it. Broader than manufacturer. |
| References [DCT] | `http://purl.org/dc/terms/references` | Resource → resource it cites or points to. Does not establish method execution or applicability. |
| causal agent in process [RO] | `http://purl.obolibrary.org/obo/RO_0002500` | Material agent → process. Use where actual performance is supported, not reporting responsibility alone. |
| prescribed by [IOF] | `https://spec.industrialontologies.org/ontology/construct/prescribedBy` | Entity → information content entity serving as its rules, guide or model. |
| has participant [RO] | `http://purl.obolibrary.org/obo/RO_0000057` | Process → participating continuant. Product means studied physical material here, not an abstract product definition. |
| has condition [AFO] | `http://purl.allotrope.org/ontologies/property#AFX_0000408` | Entity → condition information (AFC_0000090); does not prove actual exposure. |
| occurs in [BFO] | `http://purl.obolibrary.org/obo/BFO_0000066` | Process → enclosing physical location; use only with supported spatial extent. Not an organization address property. |
| part of [BFO] | `http://purl.obolibrary.org/obo/BFO_0000050` | Part → whole; here collection/testing activity within the investigation. |
| has specified input [OBI] | `http://purl.obolibrary.org/obo/OBI_0000293` | Planned process → specified input; does not itself assert material origin or scientific focus. |
| has specified output [OBI] | `http://purl.obolibrary.org/obo/OBI_0000299` | Planned process → specified output; pending records do not prove a performed process/output. |
| derives from part of [ENVO] | `http://purl.obolibrary.org/obo/ENVO_01003004` | New material → material from which a part was separated/transformed. Only actual aliquot/sample derivation. |
| has reference [AFO] | `http://purl.allotrope.org/ontologies/property#AFX_0001550` | Entity → entity taken as reference in a context. A criterion reference is not a pass/fail assertion. |
| has information derived from [AFO] | `http://purl.allotrope.org/ontologies/property#AFX_0002744` | Information content entity → information content entity transformed to produce it. |

## Decisions for every relationship

The “scope” column records the project requirement; it is not another ontology predicate. Relationship IDs survive reversals and broader substitutions for traceability. R24, R31, R33–R36 remain retired. R37 and R38 share one Source → Study aboutness edge in the diagram.

| ID | From | Verified predicate | To | Scope and limitation |
|---|---|---|---|---|
| R01 | Formulation | is about [IAO] | Product | Reverse the earlier has formulation shortcut. Formulation denotes the composition description; its product subject is identified. |
| R02 | Formulation | is about [IAO] | Substance | Composition description is about the constituent substances. Ingredient amounts/roles remain source content; aboutness alone is not ingredient membership. |
| R03 | Batch | Relation [DCT] | Product | Batch/product identity association; no suitable precise property verified in the searched sources. Do not substitute rdf:type or physical part of. |
| R04 | Batch | Relation [DCT] | Container | Container type/configuration for the studied batch. Physical contained in was retrieved but rejected for this configuration-level target. |
| R05 | Batch | Creator [DCT] | Organization | Reverse manufactures. Only the documented manufacturer; a report issuer is not automatically a creator of batch material. |
| R06 | Batch | Relation [DCT] | Location | Manufacturing-site association. A precise relation would require a manufacturing process pattern, deferred here. |
| R07 | Organization | Relation [DCT] | Location | Operating-site association. Organization is not a physical object located in its site. |
| R08 | Organization | causal agent in process [RO] | Study | Actual conducting organization; broader than sole responsibility. |
| R09 | Study | prescribed by [IOF] | Study Protocol | The actual governing study plan; contextual protocol references do not qualify. |
| R10 | Study | has participant [RO] | Batch | Studied batch participates. The predicate alone does not state investigative focus. |
| R11 | Study | has participant [RO] | Product | Studied physical product material participates; retain public product identity without inventing a batch. |
| R12 | Study | has condition [AFO] | Condition | Source-defined study condition information. |
| R13 | Study | occurs in [BFO] | Location | Only locations enclosing the study process extent. For a multi-site study, retain local activity locations rather than asserting the whole study occurs in each site. |
| R14 | Sampling Event | part of [BFO] | Study | Performed collection within study. |
| R15 | Sampling Event | has specified input [OBI] | Batch | Batch material is the specified input; origin detail also retained by R18. |
| R16 | Sampling Event | has specified output [OBI] | Sample | Collected material output where collection is supported. |
| R17 | Sampling Event | occurs in [BFO] | Location | Collection activity location. |
| R18 | Sample | derives from part of [ENVO] | Batch | Physical aliquot/sample taken from batch; not data derivation. |
| R19 | Sample | has condition [AFO] | Condition | Recorded condition information; no inferred exposure history. |
| R20 | Organization | causal agent in process [RO] | Sampling Event | Actual collection actor where documented. |
| R21 | Test | part of [BFO] | Study | Test execution within study. |
| R22 | Test | has specified input [OBI] | Sample | Sample is the specified test input. |
| R23 | Test | prescribed by [IOF] | Analytical Method | Method instructions guide the test. IOF allows a direct information-content target; do not shortcut BFO realizes to a document. |
| R25 | Test | has specified output [OBI] | Result | Reported output; missing result slots do not imply completed testing. |
| R26 | Organization | causal agent in process [RO] | Test | Actual testing actor where documented. |
| R27 | Test | occurs in [BFO] | Location | Test execution location. |
| R28 | Result | has reference [AFO] | Result | Identified baseline/reference; no borrowing another study T0. |
| R29 | Result | has information derived from [AFO] | Result | Calculation/conversion input lineage; not assay equivalence. |
| R30 | Drug Product Specification | is about [IAO] | Product | Product subject of the specification. Aboutness does not establish applicability for all studies. |
| R32 | Drug Product Specification | References [DCT] | Analytical Method | Method reference actually supplied in the specification. |
| R37 | Source | is about [IAO] | Study | Source subject matter, broader than evidential documentation. |
| R37 | Source | is about [IAO] | Study Protocol | Source describes the study plan. |
| R37 | Source | is about [IAO] | Analytical Method | Source describes the analytical method. |
| R37 | Source | is about [IAO] | Drug Product Specification | Source describes the product specification. |
| R37 | Source | is about [IAO] | Result | Source describes the result; assertion provenance remains separate. |
| R38 | Source | is about [IAO] | Product | Contextual product subject matter. |
| R38 | Source | is about [IAO] | Study | Contextual study subject matter; same broad edge as R37, consolidated in diagram. |
| R39 | Study | prescribed by [IOF] | Drug Product Specification | Only when the source shows that these testing requirements guide this study. Study/pull/version applicability remains recorded detail. |
| R40 | Result | has reference [AFO] | Drug Product Specification | Specification used as the criterion reference for this result. Does not assert conformance, completed evaluation, or satisfaction. |

## Rejected shortcuts and review limits

- **has formulation / includes substance:** no exact properties returned in the searched AFO/OBI routes. Use the composition description's IAO aboutness links, reversing the Product/Formulation edge. This deliberately loses specific composition membership semantics; source composition content retains that detail. IDMP-O local artifacts were not available through this review route, so no IDMP absence claim is made.
- **uses container type:** AFO contained in (`AFX_0001049`) has material-entity domain and container range. The current Container node is a type/configuration description and no individual vial identities are recorded. Use DCT Relation, not that physical containment property.
- **is evaluated against applicable criteria in:** AFO has reference fits the weaker fact that this specification is taken as reference. Do not replace with satisfies requirement or DCT Conforms To: either would assert a positive conformance fact that a failing, pending or unassessed result does not establish.
- **follows:** BFO realizes does not directly connect an execution to an information document. IOF prescribed by provides the inspected direct entity-to-information relationship without inventing the missing realization/concretization path.
- **investigates product:** RO has participant is broader and fits only studied physical material. An abstract product definition is not a physical participant.
- **provides context for / documents:** IAO is about supplies subject matter, not evidential support, source authority or criterion applicability.
- BFO occurs in applies to the spatial extent of the actual process. A site mentioned in a report does not by itself justify a whole-study occurs in assertion.
- Imported BFO/RO/IAO terms can differ across ontology releases. The BioPortal response metadata is saved; exact import/version alignment and any required subclass bridges remain implementation work. Null domain/range fields in BioPortal are not proof that the source ontology has no further restrictions.

Searches used exact matching, one page and eight hits per query. No exact-match result means only that this bounded query returned none. The audit did not exhaust every synonym, ontology or axiom. Broader inspected terms are used without claiming that all narrower alternatives have been ruled out.

[Public BioPortal response evidence](bioportal_evidence.json), [machine-readable decisions](relationship_decisions.json), [retrieval script](retrieve_review.py), [updated diagram](../conceptual_data_model.mmd). The retrieval script performs only authenticated GET requests and never saves credentials.
