MATCH (result:Result {id: $result_id})
OPTIONAL MATCH (result)<-[reports:REPORTS_RESULT]-(claim:SourceAssertion)
OPTIONAL MATCH (claim)-[recordedIn:RECORDED_IN]->(document:Source)
RETURN result, reports, claim, recordedIn, document
