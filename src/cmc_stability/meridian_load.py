"""Write and verify the ontology-checked Meridian batch using Neo4j."""

from urllib.parse import urlsplit

from dotenv import dotenv_values
from neo4j import GraphDatabase, RoutingControl
from neo4j.exceptions import DriverError, Neo4jError

REQUIRED_KEYS = ("NEO4J_URI", "NEO4J_USERNAME", "NEO4J_PASSWORD")
REQUIRED_CONSTRAINTS = {
    ("Source", "id"),
    ("SourceAssertion", "id"),
    ("Result", "id"),
    ("QualityAttribute", "ontologyIri"),
}


def connection_settings(env_path):
    if not env_path.is_file():
        raise ValueError("save the Aura connection settings in the repository's .env file")
    settings = dotenv_values(env_path, interpolate=False)
    missing = [key for key in REQUIRED_KEYS if not settings.get(key)]
    if missing:
        raise ValueError(f"missing settings in .env: {', '.join(missing)}")

    uri, username, password = (settings[key] for key in REQUIRED_KEYS)
    parsed = urlsplit(uri)
    if not parsed.hostname or "@" in parsed.netloc or parsed.scheme not in {
        "neo4j+s", "neo4j", "bolt+s", "bolt",
    }:
        raise ValueError("NEO4J_URI must be a Neo4j connection URI with credentials in separate settings")
    return uri, (username, password), settings.get("NEO4J_DATABASE") or "neo4j"


def _ensure_constraints(session, schema, required=REQUIRED_CONSTRAINTS):
    for statement in schema.split(";"):
        if statement.strip():
            session.run(statement).consume()

    constraints = session.run(
        """
        SHOW CONSTRAINTS YIELD entityType, type, labelsOrTypes, properties
        WHERE entityType = 'NODE' AND type IN ['UNIQUENESS', 'NODE_PROPERTY_UNIQUENESS', 'NODE_KEY']
        RETURN labelsOrTypes, properties
        """
    )
    identities = {
        (record["labelsOrTypes"][0], record["properties"][0])
        for record in constraints
        if len(record["labelsOrTypes"]) == 1 and len(record["properties"]) == 1
    }
    missing = required - identities
    if missing:
        names = ", ".join(f"{label}.{key}" for label, key in sorted(missing))
        raise ValueError(f"Neo4j did not establish the required uniqueness constraints for {names}")


def _batch_parameters(batch):
    sources = {source["id"]: source for source in batch["sources"]}
    return {
        "result": {
            **batch["result"],
            "ontologyVersion": batch["ontologyVersion"],
            "mappingVersion": batch["mappingVersion"],
        },
        "attribute": batch["qualityAttribute"],
        "claims": [
            {"source": sources[assertion["sourceId"]], "assertion": assertion}
            for assertion in batch["assertions"]
        ],
    }


def _verify_properties(actual, expected, description):
    if any(actual.get(key) != value for key, value in expected.items()):
        raise ValueError(f"the stored {description} differs from the verified Meridian batch")


def _verify_readback(actual, expected):
    result, attribute = expected["result"], expected["attribute"]
    _verify_properties(actual["result"], result, "result")
    if len(actual["attributes"]) != 1:
        raise ValueError("the result must link to one quality attribute")
    _verify_properties(actual["attributes"][0], attribute, "quality attribute")

    actual_claims = actual["claims"]
    stored = {row["assertion"].get("id"): row for row in actual_claims}
    expected_ids = {claim["assertion"]["id"] for claim in expected["claims"]}
    if len(actual_claims) != len(expected_ids) or set(stored) != expected_ids:
        raise ValueError("the existing result is linked to a different set of source claims")

    verified = []
    for expected_claim in expected["claims"]:
        assertion, source = expected_claim["assertion"], expected_claim["source"]
        row = stored[assertion["id"]]
        _verify_properties(row["assertion"], assertion, "source assertion")
        if row["resultIds"] != [result["id"]] or len(row["sources"]) != 1:
            raise ValueError("a source assertion must link to exactly one result and one source")
        _verify_properties(row["sources"][0], source, "source version")
        verified.append(row)
    return verified


def _write_verified(tx, write_query, read_query, parameters):
    counters = tx.run(write_query, parameters).consume().counters
    actual = tx.run(read_query, result_id=parameters["result"]["id"]).single(strict=True)
    claims = _verify_readback(actual, parameters)
    return {
        "nodesCreated": counters.nodes_created,
        "relationshipsCreated": counters.relationships_created,
    }, claims


def load_meridian_batch(batch, *, env_path, cypher_dir):
    """Load the checked batch, verify it in the write transaction, and replay it."""
    uri, auth, database = connection_settings(env_path)
    schema = (cypher_dir / "schema/001_meridian_constraints.cypher").read_text(encoding="utf-8")
    write_query = (cypher_dir / "meridian/load.cypher").read_text(encoding="utf-8")
    read_query = (cypher_dir / "meridian/readback.cypher").read_text(encoding="utf-8")
    parameters = _batch_parameters(batch)

    try:
        with GraphDatabase.driver(uri, auth=auth, connection_timeout=10, max_transaction_retry_time=10) as driver:
            driver.verify_connectivity()
            driver.execute_query("RETURN 1 AS connected", database_=database, routing_=RoutingControl.READ)
            with driver.session(database=database) as session:
                _ensure_constraints(session, schema)
                initial, _ = session.execute_write(_write_verified, write_query, read_query, parameters)
                replay, claims = session.execute_write(_write_verified, write_query, read_query, parameters)
    except (Neo4jError, DriverError) as error:
        code = getattr(error, "code", None) or type(error).__name__
        raise ValueError(f"Neo4j load failed ({code})") from None

    if replay != {"nodesCreated": 0, "relationshipsCreated": 0}:
        raise ValueError("Neo4j replay created nodes or relationships")
    return {
        "status": "verified",
        "database": database,
        "resultId": batch["result"]["id"],
        "qualityAttribute": batch["qualityAttribute"],
        "reconciliationStatus": batch["result"]["reconciliationStatus"],
        "resultCount": 1,
        "claimCount": len(claims),
        "claims": [
            {
                **{key: row["assertion"][key] for key in ("id", "sourceLocator", "reportedValueText", "reportedUnit")},
                "sourceFilename": row["sources"][0]["filename"],
            }
            for row in claims
        ],
        "initialWrite": initial,
        "replay": replay,
    }
