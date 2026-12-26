MATCH (result:Result {id: $result_id})
RETURN properties(result) AS result,
       [(result)-[:RESULT_ABOUT_ATTRIBUTE]->(attribute) | properties(attribute)] AS attributes,
       [(result)<-[:REPORTS_RESULT]-(assertion) | {
           assertion: properties(assertion),
           sources: [(assertion)-[:RECORDED_IN]->(source) | properties(source)],
           resultIds: [(assertion)-[:REPORTS_RESULT]->(linkedResult) | linkedResult.id]
       }] AS claims
