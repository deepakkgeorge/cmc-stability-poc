MATCH (result:Result {measurementProviderCode: 'MF'})
RETURN result.id AS id, properties(result) AS result,
       [(result)<-[:REPORTS_RESULT]-(claim:SourceAssertion) | claim.id] AS claimIds,
       [(result)-[:RESULT_ABOUT_ATTRIBUTE]->(attribute:QualityAttribute) | attribute.ontologyIri] AS attributeIris
ORDER BY id;

MATCH (claim:SourceAssertion)
WHERE claim.sourceId IN $source_ids
   OR EXISTS { MATCH (claim)-[:REPORTS_RESULT]->(:Result {measurementProviderCode: 'MF'}) }
RETURN claim.id AS id, properties(claim) AS claim,
       [(claim)-[:REPORTS_RESULT]->(result:Result) | result.id] AS resultIds,
       [(claim)-[:RECORDED_IN]->(source:Source) | source.id] AS sourceIds
ORDER BY id;

SHOW INDEXES YIELD name, state
WHERE name IN ['cmc_result_study_lookup', 'cmc_source_key_lookup']
RETURN name, state ORDER BY name;
