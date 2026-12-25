# Decision 004 — Competency scope and alignment classes

**Date:** 25 December 2026
**Status:** Proposed for review

The ontology is scoped to the ten competency questions in [docs/competency-questions.md](../competency-questions.md).

## Alignment terms

A term that is only an alignment stays in the ontology as `rdfs:seeAlso`. It is not declared as a class. The classes that remain declared are the project classes and the reused classes the model uses: Substance, Batch Product, Drug Product Specification, organization, specimen, specimen collection process, assay, drawing a conclusion based on data, analytical method, and plan specification.

`cmc:Condition` is the only condition class. Allotrope condition, IDMP-O condition, and IDMP-O special precautions for storage stay as see-also links on that class.

## Subclass

Study Protocol stays a subclass of plan specification. No other subclass was added. A close or rejected match stays a see-also.

## Terms added for the questions

The earlier datatype list could not answer every competency question. These terms were added:

| Term | Why the questions need it |
|---|---|
| `cmc:Criterion` | One acceptance rule, with its limit, for one quality attribute |
| `cmc:hasCriterion` | The specification states that rule |
| `cmc:lowerLimit`, `cmc:upperLimit`, `cmc:limitUnit` | Whether a result is outside the criterion |
| `cmc:resultStatus` | Missing, pending, not evaluated, or not due |
| `cmc:reconciliationStatus` | Two claims for one result stay unresolved |
| `cmc:formulationText`, `cmc:containerText`, `cmc:locationName` | Study context |
| `cmc:methodCode` | Whether two results used the same method |
| `cmc:reportedAlias`, `cmc:aliasStatus` | A printed alias is not a confirmed identity |

IOF quality attribute specification is a close match for `cmc:Criterion` and stays a see-also. It is not a parent.

The SPARQL checks use `ontology/examples/competency-fixture.ttl`. That fixture is a query check, not an extraction of the source files.
