MERGE (result:Result {id: $result.id})
ON CREATE SET result += $result
MERGE (attribute:QualityAttribute {ontologyIri: $attribute.ontologyIri})
ON CREATE SET attribute += $attribute
MERGE (result)-[:RESULT_ABOUT_ATTRIBUTE]->(attribute)
WITH result
UNWIND $claims AS claim
MERGE (source:Source {id: claim.source.id})
ON CREATE SET source += claim.source
MERGE (assertion:SourceAssertion {id: claim.assertion.id})
ON CREATE SET assertion += claim.assertion
MERGE (assertion)-[:RECORDED_IN]->(source)
MERGE (assertion)-[:REPORTS_RESULT]->(result)
