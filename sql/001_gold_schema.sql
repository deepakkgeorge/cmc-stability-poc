-- Gold tables for the stability POC. Translated from logical_data_model/logical_data_model.dbml.
-- This file creates tables only. sql/002_happy_load.sql loads the one happy-flow chain.

CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE gold.source_document (
    source_document_id uuid PRIMARY KEY,
    document_code text,
    filename text NOT NULL,
    document_type text NOT NULL,
    file_sha256 text NOT NULL,
    issued_date date,
    provenance_category text NOT NULL
);

CREATE TABLE gold.product (
    product_id uuid PRIMARY KEY,
    product_code text NOT NULL UNIQUE,
    product_name text
);

CREATE TABLE gold.formulation (
    formulation_id uuid PRIMARY KEY,
    product_id uuid NOT NULL REFERENCES gold.product (product_id),
    formulation_code text,
    formulation_description text,
    strength_value numeric,
    strength_unit text
);

CREATE TABLE gold.batch (
    batch_id uuid PRIMARY KEY,
    formulation_id uuid NOT NULL REFERENCES gold.formulation (formulation_id),
    manufacturer_code text NOT NULL,
    batch_code text NOT NULL,
    fill_volume numeric,
    fill_volume_unit text,
    container_description text,
    manufacturing_site text,
    context_document_id uuid NOT NULL REFERENCES gold.source_document (source_document_id),
    context_locator text NOT NULL,
    reported_alias text,
    alias_status text,
    alias_document_id uuid REFERENCES gold.source_document (source_document_id),
    alias_locator text,
    UNIQUE (manufacturer_code, batch_code)
);

CREATE TABLE gold.study_protocol (
    protocol_id uuid PRIMARY KEY,
    provider_code text NOT NULL,
    protocol_code text NOT NULL,
    version_label text,
    source_document_id uuid NOT NULL REFERENCES gold.source_document (source_document_id),
    source_locator text NOT NULL
);

CREATE TABLE gold.study (
    study_id uuid PRIMARY KEY,
    batch_id uuid NOT NULL REFERENCES gold.batch (batch_id),
    provider_code text NOT NULL,
    study_code text NOT NULL,
    study_type text NOT NULL,
    start_date date,
    snapshot_date date,
    condition_description text,
    temperature_c numeric,
    temperature_tolerance_c numeric,
    relative_humidity_percent numeric,
    humidity_description text,
    light_condition text,
    chamber_code text,
    prior_storage_description text,
    design_document_id uuid NOT NULL REFERENCES gold.source_document (source_document_id),
    design_locator text NOT NULL,
    governing_protocol_id uuid REFERENCES gold.study_protocol (protocol_id),
    product_context_protocol_id uuid REFERENCES gold.study_protocol (protocol_id),
    product_context_locator text,
    criteria_status text NOT NULL,
    UNIQUE (provider_code, study_code)
);

CREATE TABLE gold.pull (
    pull_id uuid PRIMARY KEY,
    study_id uuid NOT NULL REFERENCES gold.study (study_id),
    nominal_age numeric NOT NULL,
    nominal_age_unit text NOT NULL,
    scheduled_date date,
    actual_pull_date date,
    pull_status text NOT NULL,
    sample_reference text,
    schedule_locator text,
    criterion_selection_locator text,
    UNIQUE (study_id, nominal_age, nominal_age_unit)
);

CREATE TABLE gold.specification (
    specification_id uuid PRIMARY KEY,
    product_id uuid NOT NULL REFERENCES gold.product (product_id),
    provider_code text NOT NULL,
    version_code text NOT NULL,
    source_document_id uuid NOT NULL REFERENCES gold.source_document (source_document_id),
    source_locator text NOT NULL
);

CREATE TABLE gold.criterion (
    criterion_id uuid PRIMARY KEY,
    specification_id uuid NOT NULL REFERENCES gold.specification (specification_id),
    local_attribute_label text NOT NULL,
    method_code text,
    criterion_unit text,
    lower_limit numeric,
    lower_operator text,
    upper_limit numeric,
    upper_operator text,
    accepted_text text,
    source_locator text NOT NULL
);

CREATE TABLE gold.observation (
    observation_id uuid PRIMARY KEY,
    pull_id uuid NOT NULL REFERENCES gold.pull (pull_id),
    attribute_code text,
    method_code text,
    method_version text,
    method_design_locator text,
    actual_test_date date,
    result_status text NOT NULL,
    reconciliation_status text NOT NULL,
    criterion_id uuid REFERENCES gold.criterion (criterion_id),
    baseline_observation_id uuid REFERENCES gold.observation (observation_id)
);

CREATE TABLE gold.source_assertion (
    source_assertion_id uuid PRIMARY KEY,
    observation_id uuid REFERENCES gold.observation (observation_id),
    source_document_id uuid NOT NULL REFERENCES gold.source_document (source_document_id),
    source_locator text NOT NULL,
    test_date_locator text,
    method_locator text,
    source_record_id text,
    reported_attribute text NOT NULL,
    reported_value text,
    reported_unit text,
    reported_status text,
    value_kind text NOT NULL,
    comparator text,
    parsed_number numeric,
    parsed_text text,
    normalized_number numeric,
    normalized_unit text,
    conversion_multiplier numeric,
    mapping_rule_id text,
    mapping_version text,
    mapping_status text,
    extraction_status text NOT NULL
);
