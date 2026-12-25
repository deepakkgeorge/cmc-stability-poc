# Competency questions

These ten questions bound the CMC stability ontology. They come from the earlier question list in `docs/source_of_truth.md` and the CDMO cases in `archive/data/gold/demo_questions.csv`. The public-paper and PMDA questions stay outside this graph.

The SPARQL files are in `queries/competency/`. They run against the ontology plus the fixture in `ontology/examples/competency-fixture.ttl`. The fixture uses the synthetic demo values so each query has a known answer. It is not an extraction of the Word files.

| Id | Question | Query |
|---|---|---|
| CQ1 | For a batch and storage condition, how did a selected attribute change from baseline to a later pull? | `queries/competency/cq01-trend.rq` |
| CQ2 | What document and cell support a reported result? | `queries/competency/cq02-evidence.rq` |
| CQ3 | Which criterion applies to a result, and is the result outside that criterion? | `queries/competency/cq03-criterion.rq` |
| CQ4 | Which results are missing, pending, or not evaluated? | `queries/competency/cq04-missing.rq` |
| CQ5 | When two sources report different values for the same result, what are both claims? | `queries/competency/cq05-conflict.rq` |
| CQ6 | Can two results be compared, given the attribute label, unit, method, and study? | `queries/competency/cq06-comparability.rq` |
| CQ7 | What formulation, packaging, storage condition, and site belong to a study? | `queries/competency/cq07-context.rq` |
| CQ8 | For one result, what are the nominal age, scheduled pull date, actual pull date, and test date? | `queries/competency/cq08-dates.rq` |
| CQ9 | Does a printed batch alias confirm that two batch records are the same batch? | `queries/competency/cq09-alias.rq` |
| CQ10 | Are the supplemental hold studies separate from the original study of the same batch? | `queries/competency/cq10-hold-study.rq` |
