"""Publish an already revalidated Meridian snapshot and audit it through Neo4j CLI."""

import json
import re
import subprocess
from collections import Counter, defaultdict

from neo4j import GraphDatabase
from neo4j.exceptions import DriverError, Neo4jError

from cmc_stability.meridian_load import _ensure_constraints, _verify_properties, connection_settings

SCHEMA_FILES = ("001_meridian_constraints.cypher", "002_meridian_intake.cypher")
LOOKUP_INDEXES = {"cmc_result_study_lookup", "cmc_source_key_lookup"}
ADD_MISSING = """
WITH entity, wanted
FOREACH (unused IN CASE
    WHEN all(key IN keys(wanted) WHERE entity[key] IS NULL OR entity[key] = wanted[key])
     AND any(key IN keys(wanted) WHERE entity[key] IS NULL)
    THEN [1] ELSE [] END |
    SET entity += wanted
)
RETURN count(entity) AS matched,
       count(CASE WHEN all(key IN keys(wanted) WHERE entity[key] = wanted[key]) THEN 1 END) AS verified
"""
CLAIM_LINKS = """
UNWIND $claim_ids AS id
MATCH (claim:SourceAssertion {id: id})
RETURN claim.id AS id,
       [(claim)-[:REPORTS_RESULT]->(result:Result) | result.id] AS resultIds,
       [(claim)-[:RECORDED_IN]->(source:Source) | source.id] AS sourceIds
"""
RESULT_LINKS = """
UNWIND $result_ids AS id
MATCH (result:Result {id: id})
RETURN result.id AS id,
       [(result)<-[:REPORTS_RESULT]-(claim:SourceAssertion) | claim.id] AS claimIds,
       [(result)-[:RESULT_ABOUT_ATTRIBUTE]->(attribute:QualityAttribute) | attribute.ontologyIri] AS attributeIris
"""


def identity_property(label):
    return "ontologyIri" if label == "QualityAttribute" else "id"


def identifier(value):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", value):
        raise ValueError(f"invalid schema identifier {value!r}")
    return value


def verify_rows(actual, expected, description):
    indexed = {row["id"]: row for row in actual}
    if len(actual) != len(indexed) or indexed.keys() != expected.keys():
        raise ValueError(f"the stored {description} IDs differ from the verified Meridian batch")
    for key, properties in expected.items():
        _verify_properties(indexed[key], properties, f"{description} {key}")


def expected_links(batch):
    claims = batch["nodes"]["SourceAssertion"]
    claim_links = {row["id"]: {"resultIds": [row["resultId"]], "sourceIds": [row["sourceId"]]} for row in claims}
    by_result = defaultdict(list)
    for claim in claims:
        by_result[claim["resultId"]].append(claim["id"])
    result_links = {
        result["id"]: {"claimIds": sorted(by_result[result["id"]]),
                       "attributeIris": [result["qualityAttributeIri"]] if "qualityAttributeIri" in result else []}
        for result in batch["nodes"]["Result"]
    }
    return claim_links, result_links


def write_rows(tx, query, rows, description, totals):
    response = tx.run(query, rows=rows)
    record = response.single(strict=True)
    if record["matched"] != len(rows) or record["verified"] != len(rows):
        raise ValueError(f"stored {description} disagree with the verified Meridian batch")
    counters = response.consume().counters
    totals.update(nodesCreated=counters.nodes_created, relationshipsCreated=counters.relationships_created,
                  propertiesSet=counters.properties_set)


def snapshot_node_rows(batch, label, rows):
    if label != "Source":
        return rows
    return [{**row, "evidenceJson": json.dumps(batch["sourceEvidence"][row["id"]], ensure_ascii=False,
                                               sort_keys=True, separators=(",", ":"))} for row in rows]


def write_snapshot(tx, batch, *, replay):
    totals = Counter(nodesCreated=0, relationshipsCreated=0, propertiesSet=0)
    for label, rows in batch["nodes"].items():
        key = identity_property(label)
        query = f"""
        UNWIND $rows AS row
        MERGE (entity:{identifier(label)} {{{key}: row.{key}}})
        WITH entity, row AS wanted
        {ADD_MISSING}
        """
        write_rows(tx, query, snapshot_node_rows(batch, label, rows), f"{label} nodes", totals)

    relationships = defaultdict(list)
    for edge in batch["relationships"]:
        group = (edge["fromLabel"], edge["type"], edge["toLabel"])
        properties = {key: edge[key] for key in ("sourceId", "sourceLocator") if key in edge}
        relationships[group].append({"startKey": edge["fromKey"], "endKey": edge["toKey"], "properties": properties})
    for (start, rel_type, end), rows in relationships.items():
        query = f"""
        UNWIND $rows AS row
        MATCH (origin:{identifier(start)} {{{identity_property(start)}: row.startKey}})
        MATCH (destination:{identifier(end)} {{{identity_property(end)}: row.endKey}})
        MERGE (origin)-[entity:{identifier(rel_type)}]->(destination)
        WITH entity, row.properties AS wanted
        {ADD_MISSING}
        """
        write_rows(tx, query, rows, f"{start}-[{rel_type}]->{end} relationships", totals)

    claim_links, result_links = expected_links(batch)
    verify_rows(tx.run(CLAIM_LINKS, claim_ids=list(claim_links)).data(), claim_links, "claim links")
    result_rows = tx.run(RESULT_LINKS, result_ids=list(result_links)).data()
    for row in result_rows:
        row["claimIds"].sort()
    verify_rows(result_rows, result_links, "result links")
    if replay and any(totals.values()):
        raise ValueError(f"Meridian replay would change the graph: {dict(totals)}")
    return dict(totals)


def selected_database(env_path, expected_database):
    uri, auth, database = connection_settings(env_path)
    if expected_database and expected_database != database:
        raise ValueError(f"expected database {expected_database}, configured database is {database}")
    return uri, auth, database


def publish_intake(batch, *, env_path, schema_dir, expected_database=None, replay=False):
    uri, auth, database = selected_database(env_path, expected_database)
    schema = "\n".join((schema_dir / name).read_text(encoding="utf-8") for name in SCHEMA_FILES)
    constraints = {(label, identity_property(label)) for label in batch["nodes"]}
    try:
        with GraphDatabase.driver(uri, auth=auth, connection_timeout=10, max_transaction_retry_time=10) as driver:
            with driver.session(database=database) as session:
                _ensure_constraints(session, schema if not replay else "", required=constraints)
                totals = session.execute_write(lambda tx: write_snapshot(tx, batch, replay=replay))
    except (Neo4jError, DriverError) as error:
        code = getattr(error, "code", None) or type(error).__name__
        raise ValueError(f"Meridian Neo4j publish failed ({code})") from None
    return {"status": "replayed" if replay else "loaded", "database": database, **totals,
            "resultCount": len(batch["nodes"]["Result"]), "claimCount": len(batch["nodes"]["SourceAssertion"])}


def audit_intake(batch, *, env_path, audit_query, expected_database=None):
    _, _, database = selected_database(env_path, expected_database)
    source_ids = [row["id"] for row in batch["nodes"]["Source"]]
    completed = subprocess.run(
        ["neo4j-cli", "query", "--env", str(env_path), "--format", "json", "--max-rows", "0",
         "--truncate-arrays-over", "0", "--param", "source_ids=" + json.dumps(source_ids)],
        input=audit_query.read_text(encoding="utf-8"), text=True, capture_output=True,
    )
    if completed.returncode:
        raise ValueError(f"Neo4j CLI audit failed with exit {completed.returncode}: {completed.stderr.strip()}")
    envelopes = json.loads(completed.stdout)
    if len(envelopes) != 3 or any(envelope["truncated"] or envelope["arrays_truncated"] for envelope in envelopes):
        raise ValueError("Neo4j CLI returned incomplete audit results")
    results, claims, indexes = [envelope["rows"] for envelope in envelopes]
    claim_links, result_links = expected_links(batch)
    for row in results:
        row["claimIds"].sort()
    verify_rows(results, result_links, "CLI result links")
    verify_rows(claims, claim_links, "CLI source claim links")
    for rows, label, column in ((results, "Result", "result"), (claims, "SourceAssertion", "claim")):
        expected = {row["id"]: row for row in batch["nodes"][label]}
        verify_rows([row[column] for row in rows], expected, f"CLI {label} properties")
    online = {index["name"] for index in indexes if index["state"] == "ONLINE"}
    if online != LOOKUP_INDEXES:
        raise ValueError(f"missing online Meridian lookup indexes: {', '.join(sorted(LOOKUP_INDEXES - online))}")
    return {"status": "cli_verified", "database": database, "resultCount": len(results), "claimCount": len(claims),
            "lookupIndexesOnline": sorted(online),
            "claimsByRole": dict(Counter(row["claim"]["claimRole"] for row in claims))}
