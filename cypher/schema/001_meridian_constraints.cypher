CREATE CONSTRAINT cmc_source_id_unique IF NOT EXISTS
FOR (source:Source) REQUIRE source.id IS UNIQUE;

CREATE CONSTRAINT cmc_source_assertion_id_unique IF NOT EXISTS
FOR (assertion:SourceAssertion) REQUIRE assertion.id IS UNIQUE;

CREATE CONSTRAINT cmc_result_id_unique IF NOT EXISTS
FOR (result:Result) REQUIRE result.id IS UNIQUE;

CREATE CONSTRAINT cmc_quality_attribute_ontology_iri_unique IF NOT EXISTS
FOR (attribute:QualityAttribute) REQUIRE attribute.ontologyIri IS UNIQUE;
