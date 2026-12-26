# Decision 005 — Units, normalized values, pull dates and ontology IRIs

**Date:** 26 December 2026
**Status:** Proposed for review

This note records the unit model, the missing result fields, and the ontology IRI scheme in [ontology/cmc-stability-ontology.ttl](../../ontology/cmc-stability-ontology.ttl). Step 2 mappings are not written here.

## Units and QUDT

The unit class is QUDT `Unit` (`http://qudt.org/schema/qudt/Unit`). That definition matches a unit of measure, so the QUDT IRI is reused. A project `cmc:Unit` class is not minted.

Each printed Step 0 unit is an individual of that class:

| Printed unit | Unit individual | Match |
|---|---|---|
| `nm` | `http://qudt.org/vocab/unit/NanoM` | QUDT nanometre |
| `Å` | `http://qudt.org/vocab/unit/ANGSTROM` | QUDT angstrom |
| `%` | `http://qudt.org/vocab/unit/PERCENT` | QUDT percent |
| `1` | `http://qudt.org/vocab/unit/UNITLESS` | QUDT unitless |
| `pH` | `http://qudt.org/vocab/unit/PH` | QUDT pH |
| `mOsm/kg` | `http://qudt.org/vocab/unit/MilliOSM-PER-KiloGM` | QUDT milliosmole per kilogram |
| `ug/mL` | `http://qudt.org/vocab/unit/MicroGM-PER-MilliL` | QUDT microgram per millilitre |
| `mg/L` | `http://qudt.org/vocab/unit/MilliGM-PER-L` | QUDT milligram per litre |
| `month` | `http://qudt.org/vocab/unit/MO` | QUDT month |
| `day` | `http://qudt.org/vocab/unit/DAY` | QUDT day |
| `% of T0` | `cmc:percentOfTimeZero` | No QUDT unit. Percent is a see-also only. |
| `text` | none | Appearance is qualitative. `text` is not a unit. |

Labels, definitions, symbols and QUDT SI conversion multipliers were copied from QUDT 3.5.5. The printed source string stays on `cmc:reportedUnit`. The matching individual is linked with `cmc:hasReportedUnit`.

## Conversion factors

QUDT stores conversion on the unit. `qudt:conversionMultiplier` converts a value in that unit to SI. To convert from unit U1 to unit U2, multiply by the U1 multiplier and divide by the U2 multiplier. A project `Unit Conversion` class is not minted. The earlier conversion individuals, `cmc:fromUnit`, `cmc:toUnit` and `cmc:conversionMultiplier`, are removed.

The target unit for a printed source unit stays a mapping choice. The QUDT multipliers already give the factor:

| From | To | Multiplier from QUDT |
|---|---|---|
| Å | nm | 0.0000000001 / 0.000000001 = 0.1 |
| mg/L | ug/mL | 0.001 / 0.001 = 1.0 |
| each other numeric unit already in its target unit | same unit | 1.0 |

`% of T0` stays `% of T0`. It is not converted to plain percent. pH stays pH: QUDT records multiplier 0.0 because pH is logarithmic. A unit conversion is not assay equivalence. Meridian Osmolarity with mOsm/kg stays unresolved as a concept mapping.

## Normalized value and unit

The source assertion now has `cmc:normalizedValue` and `cmc:normalizedUnit`, plus `cmc:hasNormalizedUnit` for the target unit individual. The converted number stays on the same assertion. It is not a second result.

## Comparator for `<0.10`

The workbook prints `<0.10` for some lipid-oxidation results. That cell is a reported upper bound: the true value is below 0.10 in the printed concentration unit. It is not zero, and it is not a missing result.

`cmc:reportedValue` can store `0.10`. `cmc:reportedUnit` can store `ug/mL`. Neither field stores the `<`. `cmc:comparator` stores that operator. The claim is therefore comparator `<`, reported value `0.10`, reported unit `ug/mL`.

## Scheduled and actual pull dates

`cmc:scheduledPullDate` is the planned calendar date. `cmc:actualPullDate` is the date the sample was pulled. They stay separate. A late pull keeps both dates. A pull that is not yet due has a scheduled date and no actual date. The earlier single `cmc:pullDate` property is removed. Nominal age and test date stay separate from both pull dates.

## Ontology IRI, versioning and named graphs

The earlier GitHub IRIs did not resolve: opening them did not return the Turtle file. The ontology now uses a persistent w3id scheme.

| Role | IRI |
|---|---|
| Ontology IRI, and named graph for the current release | `https://w3id.org/cmc-stability` |
| Version IRI, and named graph for this snapshot | `https://w3id.org/cmc-stability/0.5.0` |
| Term namespace | `https://w3id.org/cmc-stability#` |
| Instance IRIs | `https://w3id.org/cmc-stability/id/` |
| Named graph for loaded instance data | `https://w3id.org/cmc-stability/graph/data` |
| Named graph for the competency fixture | `https://w3id.org/cmc-stability/graph/competency-fixture` |

The ontology IRI stays the same across releases. Each release gets a new version IRI. `owl:priorVersion` points at `https://w3id.org/cmc-stability/0.4.0`. Term IRIs do not contain a version number, so instance data does not have to change when the ontology version changes.

A named graph is a fourth IRI that labels a set of triples in a store. Loading the ontology into the graph named by the version IRI keeps that snapshot distinct from instance data. Querying `GRAPH <https://w3id.org/cmc-stability/graph/data>` then reads only the loaded claims.

These IRIs identify the ontology. They resolve on the web only after `w3id.org/cmc-stability` is registered to redirect to the Turtle file. That registration is a publication step.
