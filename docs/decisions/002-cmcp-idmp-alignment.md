# Decision 002 — CMCP-O, IDMP-O and the quality-attribute glossary

**Date:** 25 December 2026
**Status:** Proposed for review

The CMC stability ontology is [ontology/cmc-stability-ontology.ttl](../../ontology/cmc-stability-ontology.ttl). This note records the Step 1 alignments against the downloaded copies in [ontology/external/](../../ontology/external/). The reviewer of the ontology file decides which of these stay.

## Copies

| Ontology | What was copied | Version record |
|---|---|---|
| CMCP-O | Public v1.1.1 release, commit `2549468` | The README says v1.1.1. The file's `owl:versionInfo` is 1.1.0. The commit is the unambiguous id. |
| IDMP-O | `IDMP-O/1.5.0/IdentificationOfMedicinalProductsOntology.rdf` | `owl:versionInfo` 1.5.0 |

Lookup uses the merged RDF files. See the `SOURCE.md` note in each folder.

## Alignment rule used in this revision

1. A perfect match reuses the CMCP-O or IDMP-O IRI as the class. The project does not mint a `cmc:` class and does not record that match as `rdfs:seeAlso` only.
2. A close match keeps the project IRI and adds `rdfs:seeAlso`.
3. A broader external term is a parent. The project class is `rdfs:subClassOf` that IRI.
4. A term that is narrower than the project class, or that means something else, is not a parent and is not reused.

Already accepted NCIt and OBI classes stay in place. IDMP-O batch has the same manufacturing-cycle meaning as NCIt Batch Product, and the model already uses that NCIt IRI. This revision does not replace it.

## Class alignments

| Project class | External term | Decision |
|---|---|---|
| Analytical Method | IDMP-O analytical method | Reused. Definition: method or procedure for performing some analysis. The project class `cmc:AnalyticalMethod` is removed. |
| Study Protocol | CMCP-O / IOF plan specification | Broader parent. A stability protocol is one kind of plan specification. IAO plan specification stays `rdfs:seeAlso`. |
| Product | IDMP-O physical medicinal product | Close. Experimental preparations may fall outside the finished medicinal-product scope, so the IRI is not reused. |
| Formulation | IDMP-O pharmaceutical product | Close. It is a composition specification, tied to the approved dose form. |
| Container | IDMP-O medicinal product container | Close. It is a container specification. IDMP-O container is the physical object. |
| Batch | IDMP-O batch | Same manufacturing meaning as the NCIt class already reused. NCIt IRI kept. |
| Drug Product Specification | IDMP-O product specification | Broader than a drug-product specification. NCIt C134021 stays the class. |
| Location | IDMP-O manufacturing site | Narrower than Location, because a chamber is also a location. Not a parent. |
| Organization | IDMP-O manufacturer | Manufacturer is a role an organization can play. OBI organization stays the class. |
| Sampling | CMCP-O Sampling | Close to specimen collection. OBI specimen collection process stays the class. |
| Test | CMCP-O Measuring | Close to determining a value. OBI assay stays the class. |
| Condition | IDMP-O special precautions for storage; IDMP-O condition | Label storage advice, and a state of health. Neither fits a study condition. |
| Quality Attribute | none | Neither ontology has a class for the attribute itself. |
| Study, Result, Source, Source Assertion, Sample | none | No stability-study, result, source-claim or specimen term that fits. IDMP-O attached document is a regulator submission. |

Sampling and Test stay the OBI IRIs. Reused classes now carry the source label, definition and synonyms. The IRI check of the later review table is in [decision 003](003-ontology-review.md).

## Glossary

Each quality attribute from the Step 0 list is an individual of `cmc:QualityAttribute` and a `skos:Concept`. `skos:prefLabel` is the standard label. `skos:altLabel` holds the provider labels printed in the sources. `cmc:attributeCode` is the code later mappings should use.

| Code | Standard label | Provider labels from Step 0 |
|---|---|---|
| `particle_size` | particle size | Mean particle diameter; Particle size; Z-average |
| `particle_dispersity` | particle dispersity | PDI; Dispersity; Polydispersity index |
| `rna_encapsulation` | RNA encapsulation | Encap. efficiency; RNA encapsulation; RNA EE |
| `rna_integrity` | RNA integrity | RNA integrity; Full length RNA; Intact transcript |
| `relative_potency` | relative potency | Relative potency; Cell expression vs initial; Relative expression |
| `ph` | pH | pH; Acidity; pH value |
| `osmolality` | osmolality | Osmolality; Osmolality result |
| `lipid_oxidation` | lipid oxidation | Lipid oxidation marker; Oxidized lipid; Lipid peroxide index |
| `appearance` | appearance | Appearance |

Meridian **Osmolarity** with unit mOsm/kg is on the Step 0 list and is not an `altLabel` of osmolality. The label and the unit disagree, so that row stays unresolved.

A synonym is a lookup label. It does not say that two provider methods are the same assay. Particle size, Z-average and the lipid-oxidation labels remain broad readout groups for mapping.

Where CMCP-O already carries a quality term, the glossary individual `rdfs:seeAlso` that IRI: particle size, pH, osmolality, Integrity and Potency. Those IRIs are classes, so they are not reused as the individuals.
