# BioPortal candidate review

**Current revision:** [Drug Product Specification and verified relationship review](ontology_review/README.md). NCIt C134021 replaces the project label Product Quality Specification. Every diagram predicate now has an identified vocabulary IRI; exact/broader usage and endpoint limitations are recorded in that review. The original tables below are historical and do not describe the current diagram.

## Historical lookup record

Reviewed 26 November 2026 during the conceptual model review. No bindings are approved.

**Scope update, 26 November:** the diagram now uses Container (C05), Study Protocol (C08), Analytical Method (C13) and Product Quality Specification (C17); C15 and C18 and relationships R24, R31, R33–R36 are retired. The tables below preserve the earlier lookup record, including its original labels and fit statuses; those statuses do not approve the revised scopes. New relationships R39–R40 have not been mapped. See the [conceptual diagram](conceptual_data_model.mmd) and the [current relationship review](ontology_review/README.md).

- **Candidate fit:** retrieved meaning fits the intended use; final compatibility review remains.
- **Needs review:** a candidate exists, but the stated scope, direction or modeling check remains.
- **Unresolved:** no suitable direct mapping verified; review a path or propose a project-defined property.

## Concepts

| Concept ID | Concept | Ontology | Term ID | Candidate term | IRI | Status | Check or fit note |
|---|---|---|---|---|---|---|---|
| C01 | Product | NCIT | C221818 | Drug Product | http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C221818 | Needs review | Check experimental preparations against finished-dosage-form scope. |
| C02 | Formulation | AFO | AFR_0001218 | formulation description | http://purl.allotrope.org/ontologies/result#AFR_0001218 | Needs review | Composition information, not the physical mixture. |
| C03 | Substance | NCIT | C45306 | Substance | http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C45306 | Candidate fit | Broad substance concept. |
| C04 | Batch | NCIT | C171258 | Batch Product | http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C171258 | Candidate fit | Discrete produced quantity. |
| C05 | Packaging | NCIT | C96112 | Container Closure System | http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C96112 | Needs review | Definition missing; distinguish physical system from configuration. |
| C06 | Organization | OBI | OBI_0000245 | organization | http://purl.obolibrary.org/obo/OBI_0000245 | Candidate fit | Organization, distinct from its responsibilities. |
| C07 | Study | OBI | OBI_0000066 | investigation | http://purl.obolibrary.org/obo/OBI_0000066 | Needs review | Broader than stability study. |
| C08 | Protocol | IAO | IAO_0000104 | plan specification | http://purl.obolibrary.org/obo/IAO_0000104 | Needs review | Broader than governing stability protocol. |
| C09 | Condition | AFO | AFC_0000090 | condition | http://purl.allotrope.org/ontologies/common#AFC_0000090 | Needs review | Information about circumstances; not actual exposure. |
| C10 | Location | NCIT | C37901 | Site | http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C37901 | Needs review | Check spatial alignment; distinguish place from equipment. |
| C11 | Sample | OBI | OBI_0100051 | specimen | http://purl.obolibrary.org/obo/OBI_0100051 | Candidate fit | Physical material collected for examination. |
| C12 | Sampling Event | OBI | OBI_0000659 | specimen collection process | http://purl.obolibrary.org/obo/OBI_0000659 | Candidate fit | Collection activity, distinct from sample. |
| C13 | Procedure | AFO | AFR_0000895 | analytical method | http://purl.allotrope.org/ontologies/result#AFR_0000895 | Needs review | Check coverage of non-analytical procedures. |
| C14 | Test | OBI | OBI_0000070 | assay | http://purl.obolibrary.org/obo/OBI_0000070 | Candidate fit | Examination of material to produce information. |
| C15 | Product Characteristic | PATO | PATO_0000001 | characteristic | http://purl.obolibrary.org/obo/PATO_0000001 | Needs review | Check functional capabilities; do not assume criticality. |
| C16 | Result | IAO | IAO_0000027 | data entity | http://purl.obolibrary.org/obo/IAO_0000027 | Needs review | Broader than result; check reported value forms. |
| C17 | Specification | NCIT | C73537 | Specification | http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C73537 | Needs review | Check pharmaceutical requirements and criteria. |
| C18 | Data Interpretation | OBI | OBI_0000338 | drawing a conclusion based on data | http://purl.obolibrary.org/obo/OBI_0000338 | Candidate fit | Interpretation activity, distinct from its conclusion. |
| C19 | Source | IAO | IAO_0000310 | document | http://purl.obolibrary.org/obo/IAO_0000310 | Needs review | Check individual system records. |

## Relationships

From/to columns reference concept IDs above. A candidate property may require an intermediate pattern.

| Relationship ID | From concept ID | Relationship | To concept ID | Ontology | Property ID | Candidate property | IRI | Status | Check or fit note |
|---|---|---|---|---|---|---|---|---|---|
| R01 | C01 | has formulation | C02 | — | — | — | — | Unresolved | Review formulation-description pattern or define hasFormulation. |
| R02 | C02 | includes substance | C03 | — | — | — | — | Unresolved | Composition information is not physical parthood. |
| R03 | C04 | is batch of | C01 | — | — | — | — | Unresolved | Review batch-to-product identity; do not use rdf:type. |
| R04 | C04 | is packaged in | C05 | AFO | AFX_0001049 | contained in | http://purl.allotrope.org/ontologies/property#AFX_0001049 | Needs review | Physical material-to-container only; not packaging configuration. |
| R05 | C06 | manufactures | C04 | — | — | — | — | Unresolved | Review manufacturer → manufacturing process → output batch. |
| R06 | C04 | is manufactured at | C10 | — | — | — | — | Unresolved | Review manufacturing process → location. |
| R07 | C06 | operates at | C10 | — | — | — | — | Unresolved | Operating-site association is not physical containment. |
| R08 | C06 | conducts | C07 | RO | RO_0002500 | causal agent in process | http://purl.obolibrary.org/obo/RO_0002500 | Needs review | Causal agency is broader than study responsibility. |
| R09 | C07 | follows | C08 | BFO | BFO_0000055 | realizes | http://purl.obolibrary.org/obo/BFO_0000055 | Needs review | Requires intermediate realizable plan and RO_0000059 concretizes. |
| R10 | C07 | investigates | C04 | RO | RO_0000057 | has participant | http://purl.obolibrary.org/obo/RO_0000057 | Needs review | Participation does not establish investigative focus. |
| R11 | C07 | investigates product | C01 | — | — | — | — | Unresolved | Product definition may not be a physical participant. |
| R12 | C07 | has condition | C09 | AFO | AFX_0000408 | has condition | http://purl.allotrope.org/ontologies/property#AFX_0000408 | Needs review | Distinguish condition information from experienced exposure. |
| R13 | C07 | takes place at | C10 | BFO | BFO_0000066 | occurs in | http://purl.obolibrary.org/obo/BFO_0000066 | Needs review | Check location alignment and whole-study spatial extent. |
| R14 | C12 | is part of | C07 | BFO | BFO_0000050 | part of | http://purl.obolibrary.org/obo/BFO_0000050 | Candidate fit | Actual collection activity within study. |
| R15 | C12 | obtains material from | C04 | OBI | OBI_0000293 | has specified input | http://purl.obolibrary.org/obo/OBI_0000293 | Needs review | Input alone does not establish material origin. |
| R16 | C12 | produces | C11 | OBI | OBI_0000299 | has specified output | http://purl.obolibrary.org/obo/OBI_0000299 | Candidate fit | Sample obtained by performed collection. |
| R17 | C12 | occurs at | C10 | BFO | BFO_0000066 | occurs in | http://purl.obolibrary.org/obo/BFO_0000066 | Needs review | Check physical location alignment. |
| R18 | C11 | is collected from | C04 | ENVO | ENVO_01003004 | derives from part of | http://purl.obolibrary.org/obo/ENVO_01003004 | Needs review | Check physical separation from retained batch. |
| R19 | C11 | is studied under | C09 | AFO | AFX_0000408 | has condition | http://purl.allotrope.org/ontologies/property#AFX_0000408 | Needs review | Does not establish actual exposure or timing. |
| R20 | C06 | performs | C12 | RO | RO_0002500 | causal agent in process | http://purl.obolibrary.org/obo/RO_0002500 | Needs review | Check collecting-party responsibility; causal agency is broader. |
| R21 | C14 | is part of | C07 | BFO | BFO_0000050 | part of | http://purl.obolibrary.org/obo/BFO_0000050 | Candidate fit | Actual examination within study. |
| R22 | C14 | examines | C11 | OBI | OBI_0000293 | has specified input | http://purl.obolibrary.org/obo/OBI_0000293 | Needs review | Identify examined material, not merely any input. |
| R23 | C14 | follows | C13 | BFO | BFO_0000055 | realizes | http://purl.obolibrary.org/obo/BFO_0000055 | Needs review | Requires intermediate realizable plan and RO_0000059 concretizes. |
| R24 | C14 | evaluates | C15 | — | — | — | — | Unresolved | Review test → output result → is about → characteristic. |
| R25 | C14 | produces | C16 | OBI | OBI_0000299 | has specified output | http://purl.obolibrary.org/obo/OBI_0000299 | Candidate fit | Reported output of supported performed testing. |
| R26 | C06 | performs | C14 | RO | RO_0002500 | causal agent in process | http://purl.obolibrary.org/obo/RO_0002500 | Needs review | Check testing-party responsibility; causal agency is broader. |
| R27 | C14 | takes place at | C10 | BFO | BFO_0000066 | occurs in | http://purl.obolibrary.org/obo/BFO_0000066 | Needs review | Check physical location alignment. |
| R28 | C16 | uses as reference | C16 | AFO | AFX_0001550 | has reference | http://purl.allotrope.org/ontologies/property#AFX_0001550 | Candidate fit | Retain identified reference context. |
| R29 | C16 | is derived from | C16 | AFO | AFX_0002744 | has information derived from | http://purl.allotrope.org/ontologies/property#AFX_0002744 | Candidate fit | Information-to-information transformation. |
| R30 | C17 | applies to | C01 | IAO | IAO_0000136 | is about | http://purl.obolibrary.org/obo/IAO_0000136 | Needs review | Subject matter alone does not establish applicability. |
| R31 | C17 | sets requirements for | C15 | — | — | — | — | Unresolved | Aboutness alone does not express requirements. |
| R32 | C17 | references procedure | C13 | — | — | — | — | Unresolved | No precise procedure-reference property verified. |
| R33 | C18 | evaluates | C16 | OBI | OBI_0000293 | has specified input | http://purl.obolibrary.org/obo/OBI_0000293 | Needs review | Check evaluation-input role. |
| R34 | C18 | uses requirements from | C17 | — | — | — | — | Unresolved | Input alone does not establish applicable requirements. |
| R35 | C18 | compares | C16 | — | — | — | — | Unresolved | Result input alone does not assert comparison. |
| R36 | C18 | concerns | C07 | — | — | — | — | Unresolved | Do not apply information-only aboutness directly to a process. |
| R37 | C19 | documents | C07 / C08 / C13 / C17 / C16 / C18 | IAO | IAO_0000136 | is about | http://purl.obolibrary.org/obo/IAO_0000136 | Needs review | Broader than documentation; not evidential support. |
| R38 | C19 | provides context for | C01 / C07 | — | — | — | — | Unresolved | No precise contextual-support property verified. |

## Remaining checks

- Verify definition, direction, domain/range and imported versions before binding terms.
- RO uses BioPortal acronym [OBOREL](https://bioportal.bioontology.org/ontologies/OBOREL). BFO and ENVO properties were also retrieved through importing ontologies.
- Reject obsolete RO_0002218 (has active participant). Do not use material RO_0001000 (derives from) for result calculations or routine sample withdrawal.
- Unresolved rows may use project definitions and IRIs after namespace selection. Bounded searches do not establish absence.

BioPortal sources: [NCIT](https://bioportal.bioontology.org/ontologies/NCIT), [OBI](https://bioportal.bioontology.org/ontologies/OBI), [IAO](https://bioportal.bioontology.org/ontologies/IAO), [PATO](https://bioportal.bioontology.org/ontologies/PATO), [Allotrope](https://bioportal.bioontology.org/ontologies/AFO), [RO](https://bioportal.bioontology.org/ontologies/OBOREL).
