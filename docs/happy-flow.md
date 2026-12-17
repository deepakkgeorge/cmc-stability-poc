# Happy flow

One question, one chain, one answer.

**Question.** How did frozen RNA integrity for batch NS-B2401 change from month 0 to month 12?

**Answer.** 97.0% at month 0 and 95.0% at month 12. Both numbers come from `NS-STR-101-02.docx`: table 1, row 2, column 6, and table 1, row 6, column 6. The month-12 pull date is 2025-02-01 and the test date is 2025-02-03.

Nothing else is loaded. The other CDMOs, the Excel workbook, and the other 19 questions are not in this database.

## What runs

| Piece | Role |
|---|---|
| Postgres | Holds the gold tables. `sql/001_gold_schema.sql` creates them. `sql/002_happy_load.sql` inserts the chain. |
| Ontop | Reads those tables through `ontop/mapping.obda` and answers SPARQL. It does not write triples by hand. |
| GraphDB `gene-kg` | Still empty. This load does not copy the answer into GraphDB. |

The mapping uses the classes already in the RDFS file. `ontology/cmc_stability_literals.ttl` adds only the fields that were columns in the gold tables, such as the reported value and the cell locator, plus `cmc:recordedIn` from the assertion to its document.

## Run it

Docker Desktop must be running. From the repository root:

```sh
docker compose down -v
docker compose up -d postgres ontop
```

`down -v` is required the first time after this load was added. Without it, Postgres keeps the old empty volume and skips the SQL files.

Wait until Ontop is up. The first start downloads the image and builds the mapping. Then:

```sh
docker compose ps
python3 scripts/ask_happy_question.py
```

A successful run prints the SPARQL result and this line:

```text
Happy flow: NS-B2401 frozen RNA integrity is 97.0% at month 0 and 95.0% at month 12.
```

The SPARQL endpoint is http://127.0.0.1:8080/sparql . The query is `ontop/happy_question.rq`.

Stop the containers with `docker compose down`. Add `-v` only when you want to delete the database and load it again from the SQL files.
