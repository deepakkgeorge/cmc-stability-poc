// Apply after 001_meridian_constraints.cypher.
CREATE CONSTRAINT cmc_product_id_unique IF NOT EXISTS
FOR (product:Product) REQUIRE product.id IS UNIQUE;

CREATE CONSTRAINT cmc_batch_id_unique IF NOT EXISTS
FOR (batch:Batch) REQUIRE batch.id IS UNIQUE;

CREATE CONSTRAINT cmc_protocol_id_unique IF NOT EXISTS
FOR (protocol:StudyProtocol) REQUIRE protocol.id IS UNIQUE;

CREATE CONSTRAINT cmc_study_id_unique IF NOT EXISTS
FOR (study:Study) REQUIRE study.id IS UNIQUE;

CREATE CONSTRAINT cmc_pull_id_unique IF NOT EXISTS
FOR (pull:Pull) REQUIRE pull.id IS UNIQUE;

CREATE CONSTRAINT cmc_sample_id_unique IF NOT EXISTS
FOR (sample:Sample) REQUIRE sample.id IS UNIQUE;

CREATE CONSTRAINT cmc_method_id_unique IF NOT EXISTS
FOR (method:AnalyticalMethod) REQUIRE method.id IS UNIQUE;

CREATE CONSTRAINT cmc_specification_id_unique IF NOT EXISTS
FOR (specification:Specification) REQUIRE specification.id IS UNIQUE;

CREATE CONSTRAINT cmc_criterion_id_unique IF NOT EXISTS
FOR (criterion:Criterion) REQUIRE criterion.id IS UNIQUE;

CREATE INDEX cmc_result_study_lookup IF NOT EXISTS
FOR (result:Result) ON (result.studyCode);

CREATE INDEX cmc_source_key_lookup IF NOT EXISTS
FOR (source:Source) ON (source.sourceKey);
