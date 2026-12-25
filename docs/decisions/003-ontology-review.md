# Decision 003 — Ontology metadata, reuse and relations

**Date:** 25 December 2026
**Status:** Proposed for review

This note records the review changes to [ontology/cmc-stability-ontology.ttl](../../ontology/cmc-stability-ontology.ttl). The logical model stays at the RDFS level. OWL declarations are present so Protégé and ELK can type the ontology, its classes, object properties and datatype properties. There are no OWL restrictions and no SHACL shapes.

## Ontology metadata

The file now declares an ontology. The metadata follows the FAIR vocabulary guidance of Garijo and Poveda-Villalón, the WIDOCO metadata set, and OBO Foundry principles 3 and 4.

| Item | Value |
|---|---|
| Ontology IRI | `https://github.com/deepakkgeorge/cmc-stability-poc/ontology/cmc-stability-ontology` |
| Version IRI | `https://github.com/deepakkgeorge/cmc-stability-poc/ontology/2026-12-25/cmc-stability-ontology` |
| Version | `0.2.0` |
| Title, description, licence, creator, created, modified | Dublin Core |
| Preferred prefix and namespace | `cmc` and `https://github.com/deepakkgeorge/cmc-stability-poc/ns#` |

The ontology IRI and the term namespace are provisional. They do not yet resolve to the Turtle file. Register a permanent IRI before publication.

## Reused terms

A reused class or property keeps its source IRI and carries the source label, definition and synonyms. NCIt Container Closure System has a label and no definition in the OLS record checked for this revision.

PATO and Allotrope quality IRIs keep the labels of those parent ontologies. CMCP-O reprints some of those terms with a local label such as `pH (quality)`.

The later scope revision keeps alignment-only terms as `rdfs:seeAlso` and does not declare them as classes. See [decision 004](004-competency-scope.md).

## Relations

OBO Foundry principle 7 and the Allotrope relation ontology both say to reuse an existing relation when the definition fits, and to mint a local relation only when it does not. The earlier model minted a specific property for each inventory edge. That does not scale.

Generic public relations are now reused directly:

| Inventory | Public relation |
|---|---|
| R01, R02, R24, R30, R37, R38 | IAO is about |
| R05 | OBI is manufactured by |
| R08, R20, R26 | OBI has performer |
| R09, R23, R39 | IOF prescribed by |
| R10, R11 | RO has participant |
| R12, R19 | Allotrope has condition |
| R13, R17, R27 | BFO occurs in |
| R14, R21 | BFO part of |
| R15, R22 | OBI has specified input |
| R16, R25 | OBI has specified output |
| R18 | ENVO derives from part of |
| R28, R40 | Allotrope has reference |
| R29 | Allotrope has information derived from |
| R33 | IDMP-O evaluates |

A project property remains only where no checked public property has the same meaning: is batch of, has formulation, has container configuration, manufactured at, operates at, evaluates attribute, sets criterion for, references method, uses requirements from, compares result, concerns study, candidate alias of, and recorded in.

`bfo:0000050` and the other reused relations are declared as object properties. An undeclared property is otherwise read as an annotation property.

## Domain and range

A reused generic relation has no `rdfs:domain` or `rdfs:range` in this file. The intended use is recorded with `schema:domainIncludes` and `schema:rangeIncludes`, which are annotation properties and are not used for inference.

A remaining project property keeps domain and range, because that property was minted for one pair of classes in this model.

## Datatype properties

The datatype properties that lived only in `ontology/literals.ttl` are now in the ontology: batch code, product code, study code, nominal age, nominal age unit, pull date, attribute code, test date, reported value, reported unit, source locator, local attribute label, document code and condition text.

## Alignment IRI check

Every IRI in the review table was found in the downloaded CMCP-O or IDMP-O copy, or in OLS for the PATO and Allotrope quality terms.

| Review row | Check |
|---|---|
| Product, Formulation, Container | IRIs exist. Close matches. Project IRIs kept. |
| Batch | IDMP-O batch IRI exists. NCIt Batch Product stays the class already reused. |
| Location | Manufacturing site IRI exists. The table says Broader. The definition is narrower than Location, because a chamber is also a location. Not a parent. |
| Organization | Manufacturer IRI exists. Manufacturer is a role. OBI organization stays the class. |
| Analytical Method | IDMP-O IRI exists and is already the class. The table still names `cmc:AnalyticalMethod`. |
| Drug Product Specification | IDMP-O product specification is broader. NCIt C134021 stays the class. Quality attribute specification is closer to one criterion than to the specification as a whole. |
| Study Protocol | IOF plan specification IRI exists and is the parent. |
| Sampling, Test | CMCP-O IRIs exist. Close matches. OBI classes stay. |
| Condition | Both IDMP-O IRIs exist. Special precautions for storage is label advice. IDMP-O condition is a state of health. Neither fits. |
| Quality Attribute | No class for the attribute itself. Integrity and Potency IRIs exist. |
| Particle size, pH, osmolality | The three quality IRIs exist. They stay see-also links on the glossary individuals. |
| Study, Result, Source Assertion, Sample | No fitting term. |
| Source | Attached document IRI exists and does not fit. |
