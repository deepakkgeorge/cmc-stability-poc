# Ontology review: specification and relationship vocabulary

**Current model, 2 December 2026.** The conceptual model is [`ontology/cmc_stability_conceptual.ttl`](../../ontology/cmc_stability_conceptual.ttl). It is RDFS only. The [Mermaid diagram](../conceptual_data_model.mmd) is generated from that file. This note is the alignment record. The edge-by-edge rationale, including every relation that replaced `dct:relation`, is [docs/decisions/001-conceptual-model.md](../../docs/decisions/001-conceptual-model.md).

Classes follow the OBO reuse rule. An accepted external class is used by its original IRI and is not wrapped in a `cmc:` subclass and not given a new label here. A `cmc:` class exists only where no IRI was accepted, with `rdfs:seeAlso` to the retrieved term. Accepted classes are NCIt C45306 Substance, C171258 Batch Product, C134021 Drug Product Specification, and OBI organization, specimen, specimen collection process, assay, and drawing a conclusion based on data.

The 26 November review used external predicates directly and introduced no project properties. Project properties are still used where an external predicate would stretch its definition, domain or direction. Those alignments are `rdfs:subPropertyOf` or `rdfs:seeAlso`. A see-also link is not a subproperty assertion.

## Specification name

Use **Drug Product Specification**, the exact NCIt preferred label for **C134021**, IRI `http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C134021`. BioPortal returned its definition as: “The specification which is applied to the drug product.” The label is also listed in the [HL7 PQ-CMC specification-type value set](https://hl7.org/fhir/us/pq-cmc-fda/STU2/ValueSet-pqcmc-specification-type-terminology.html).

In this project the class is that NCIt IRI. It covers the product's listed tests, referenced analytical methods and acceptance criteria, preserving the local version and study/pull applicability. The source examples DEMO-1/DEMO-2 remain fictional criteria sets. Using the IRI does not imply that a criterion set is an approved release or shelf-life specification, and it does not change NCIt's definition.

Alternative inspected: IOF **material conformance specification**, `https://spec.industrialontologies.org/ontology/construct/MaterialConformanceSpecification`, specifies tests and acceptance criteria for a material's intended use. It is a strong structural candidate but belongs to the **Provisional** Material Testing module and is broader than drug product. Do not assert equivalence with NCIt.

## Selection rules

1. Prefer an existing property whose definition, direction and endpoints fit, and use it as `rdfs:subPropertyOf` when the local property is narrower.
2. Use `rdfs:seeAlso` when a broader or neighbouring term was inspected but its definition, domain or direction does not fit. State what was not asserted.
3. Introduce a project property when no external property can carry the meaning without stretching it. Domain and range are single RDFS axioms. Where one meaning applies to several classes, the specific subproperties carry the domains, because multiple `rdfs:domain` axioms intersect.
4. Preserve source-specific precision in the scope records. Broad edges alone cannot answer manufacturer, container configuration, ingredient membership or criterion applicability questions.

## Alignment vocabulary

These are the external terms the model aligns to. They are not, by themselves, the predicates of the diagram.

| Diagram role | Full IRI | Endpoint and meaning check |
|---|---|---|
| is about [IAO] | `http://purl.obolibrary.org/obo/IAO_0000136` | Information artifact → entity; subject matter only. Parent of the aboutness properties. |
| creator [DCT] | `http://purl.org/dc/terms/creator` | Parent of `manufacturedBy` only. Broader than manufacturer. |
| references [DCT] | `http://purl.org/dc/terms/references` | Parent of `referencesMethod`. Citation is not method execution. |
| relation [DCT] | `http://purl.org/dc/terms/relation` | See-also only, on the four properties that replaced it. Not a parent, so it is not inferred. |
| causal agent in process [RO] | `http://purl.obolibrary.org/obo/RO_0002500` | See-also on `performedBy`. Not a parent. Material agent → process, which is not organizational performance. |
| prescribed by [IOF] | `https://spec.industrialontologies.org/ontology/construct/prescribedBy` | Parent of the protocol, method and specification prescription properties. |
| has participant [RO] | `http://purl.obolibrary.org/obo/RO_0000057` | Parent of the study participation properties. |
| has condition [AFO] | `http://purl.allotrope.org/ontologies/property#AFX_0000408` | Parent of the condition properties. Does not prove exposure. |
| occurs in [BFO] | `http://purl.obolibrary.org/obo/BFO_0000066` | Parent of the process-location properties. Not an organization address. |
| part of [BFO] | `http://purl.obolibrary.org/obo/BFO_0000050` | Parent of the sampling and test part-of properties. |
| has specified input [OBI] | `http://purl.obolibrary.org/obo/OBI_0000293` | Parent of the sampling and test input properties. See-also only on `evaluatesResult`. |
| has specified output [OBI] | `http://purl.obolibrary.org/obo/OBI_0000299` | Parent of the sampling and test output properties. |
| derives from part of [ENVO] | `http://purl.obolibrary.org/obo/ENVO_01003004` | See-also on `collectedFrom`. Not a parent. Environmental-material derivation. |
| derives from [RO] | `http://purl.obolibrary.org/obo/RO_0001000` | See-also on `collectedFrom`. Not a parent. The predecessor would have to cease to exist. |
| contained in [AFO] | `http://purl.allotrope.org/ontologies/property#AFX_0001049` | See-also on `hasContainerConfiguration`. Not a parent. |
| has reference [AFO] | `http://purl.allotrope.org/ontologies/property#AFX_0001550` | Parent of the baseline and criterion-reference properties. Not a pass or fail. |
| has information derived from [AFO] | `http://purl.allotrope.org/ontologies/property#AFX_0002744` | Parent of `derivedFromResult`. Unit conversion is not this link and is not assay equivalence. |

## What changed in the asserted edges

| IDs | Change |
|---|---|
| R03, R04, R06, R07 | Replaced `dct:relation` with `isBatchOf`, `hasContainerConfiguration`, `manufacturedAt`, `operatesAt`. |
| R05 | `manufacturedBy`, a subproperty of `dct:creator`. |
| R08, R20, R26 | `studyPerformedBy`, `samplingPerformedBy`, `testPerformedBy`, under `performedBy`. Replaces RO causal agent. Direction is activity → organization. |
| R18 | `collectedFrom`. Replaces ENVO derives-from-part-of. |
| R24, R31, R33–R36 | Restored as project properties. R24 also has `resultAboutAttribute`. |
| R01–R02, R09–R17, R19, R21–R23, R25, R27–R30, R32, R37–R40 | Kept the external meaning as `rdfs:subPropertyOf`, with a project property so the diagram name is specific. |

`hasFormulation` aligns with `gold.batch.formulation_id` and was not in the old inventory. `reportsResult` links a source assertion to the result slot. Values stay on the assertion. `candidateAliasOf` is a candidate match between batch records and is never a merge; MB-71 remains an unresolved string, not an edge.

Accepted classes are the external IRIs listed above. Needs-review classes stay local and are see-also only.

## Rejected shortcuts

- **has formulation / includes substance** as physical membership. The formulation is a description. `aboutProduct` and `aboutSubstance` are IAO aboutness. `hasFormulation` is the batch-to-description link, not ingredient membership.
- **uses container type** via Allotrope contained-in. Rejected as a parent. See R04.
- **satisfies / conforms to** a criterion. `hasCriterionReference` does not assert a pass.
- **BFO realizes** from a test directly to a document. Prescription properties are used instead.
- **RO derives-from** for routine sample withdrawal or for calculated results. See R18 and R29.
- **Obsolete RO_0002218** (has active participant). Not used.

Imported BFO, RO and IAO terms can differ across releases. The BioPortal response metadata in `bioportal_evidence.json` is the November retrieval. Exact import versions are not pinned in this RDFS file. Null domain or range fields in BioPortal are not proof that the source ontology has no further restrictions.

[Machine-readable revision note](relationship_decisions.json), [retrieval script](retrieve_review.py), [decision record](../../docs/decisions/001-conceptual-model.md). The retrieval script performs only authenticated GET requests and never saves credentials.
