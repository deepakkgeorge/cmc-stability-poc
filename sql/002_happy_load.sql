-- Happy-flow seed: Northstar batch NS-B2401, frozen study NS-LT-2411,
-- RNA integrity at month 0 and month 12 only.
-- Values and cell locators are copied from data/extraction_reference/expected_results.csv
-- (records SYN-NS-1-LT-0-4 and SYN-NS-1-LT-12-4). No other result is loaded.

INSERT INTO gold.source_document (
    source_document_id, document_code, filename, document_type, file_sha256, issued_date, provenance_category
) VALUES
    ('a0000000-0000-4000-8000-000000000011', 'NS-STP-101-02', 'raw/cdmo_documents/NS-STP-101-02.docx', 'protocol',
     '4ab5da45dd846c187e6d4f7ac736434a003c48d0ef2b44ed5105e1bfad2089c5', DATE '2024-01-15', 'synthetic_illustrative'),
    ('a0000000-0000-4000-8000-000000000012', 'NS-STR-101-02', 'raw/cdmo_documents/NS-STR-101-02.docx', 'report',
     'b1a7edcea88ce415a6cb5f9e5d9f8dbaeddc4a00b513e00c70239b2762d2a7db', DATE '2025-02-15', 'synthetic_illustrative');

INSERT INTO gold.product (product_id, product_code, product_name) VALUES
    ('a0000000-0000-4000-8000-000000000001', 'LNP-101', 'LNP-101');

INSERT INTO gold.formulation (
    formulation_id, product_id, formulation_code, formulation_description, strength_value, strength_unit
) VALUES
    ('a0000000-0000-4000-8000-000000000002', 'a0000000-0000-4000-8000-000000000001',
     'LNP-101-01', 'LNP-101 drug product; 0.10 mg RNA/mL', 0.10, 'mg RNA/mL');

INSERT INTO gold.batch (
    batch_id, formulation_id, manufacturer_code, batch_code, fill_volume, fill_volume_unit,
    container_description, manufacturing_site, context_document_id, context_locator,
    reported_alias, alias_status
) VALUES
    ('a0000000-0000-4000-8000-000000000021', 'a0000000-0000-4000-8000-000000000002',
     'Northstar', 'NS-B2401', 1.0, 'mL',
     '2 mL Type I glass vial / bromobutyl stopper', 'Northstar Site A',
     'a0000000-0000-4000-8000-000000000011', 'section 1 study definition',
     NULL, NULL);

INSERT INTO gold.study_protocol (
    protocol_id, provider_code, protocol_code, version_label, source_document_id, source_locator
) VALUES
    ('a0000000-0000-4000-8000-000000000031', 'Northstar', 'NS-STP-101-02', 'Revision 02',
     'a0000000-0000-4000-8000-000000000011', 'section 1');

INSERT INTO gold.study (
    study_id, batch_id, provider_code, study_code, study_type, start_date, snapshot_date,
    condition_description, temperature_c, temperature_tolerance_c, humidity_description, light_condition,
    chamber_code, design_document_id, design_locator, governing_protocol_id, criteria_status
) VALUES
    ('a0000000-0000-4000-8000-000000000041', 'a0000000-0000-4000-8000-000000000021',
     'Northstar', 'NS-LT-2411', 'Long-term frozen', DATE '2024-02-01', DATE '2025-02-15',
     '-20 ± 5 °C', -20, 5, 'ambient, uncontrolled', 'protected from light',
     'NS-CH-LT', 'a0000000-0000-4000-8000-000000000011', 'section 1 sampling schedule',
     'a0000000-0000-4000-8000-000000000031', 'fictional_demo_criteria');

INSERT INTO gold.pull (
    pull_id, study_id, nominal_age, nominal_age_unit, scheduled_date, actual_pull_date,
    pull_status, sample_reference, schedule_locator, criterion_selection_locator
) VALUES
    ('a0000000-0000-4000-8000-000000000051', 'a0000000-0000-4000-8000-000000000041',
     0, 'month', DATE '2024-02-01', DATE '2024-02-01', 'reported', 'NS-B2401/LT/0month',
     'section 1 sampling schedule', 'section 1 per-pull revision rule'),
    ('a0000000-0000-4000-8000-000000000052', 'a0000000-0000-4000-8000-000000000041',
     12, 'month', DATE '2025-02-01', DATE '2025-02-01', 'reported', 'NS-B2401/LT/12month',
     'section 1 sampling schedule', 'section 1 per-pull revision rule');

INSERT INTO gold.specification (
    specification_id, product_id, provider_code, version_code, source_document_id, source_locator
) VALUES
    ('a0000000-0000-4000-8000-000000000061', 'a0000000-0000-4000-8000-000000000001',
     'Northstar', 'DEMO-1', 'a0000000-0000-4000-8000-000000000011', 'section 2 table 2 DEMO-1 column'),
    ('a0000000-0000-4000-8000-000000000062', 'a0000000-0000-4000-8000-000000000001',
     'Northstar', 'DEMO-2', 'a0000000-0000-4000-8000-000000000011', 'section 2 table 2 DEMO-2 column');

INSERT INTO gold.criterion (
    criterion_id, specification_id, local_attribute_label, method_code, criterion_unit,
    lower_limit, lower_operator, source_locator
) VALUES
    ('a0000000-0000-4000-8000-000000000071', 'a0000000-0000-4000-8000-000000000061',
     'RNA integrity', 'CE-RNA-3', '%', 90.0, '>=', 'section 2 RNA integrity DEMO-1'),
    ('a0000000-0000-4000-8000-000000000072', 'a0000000-0000-4000-8000-000000000062',
     'RNA integrity', 'CE-RNA-3', '%', 90.0, '>=', 'section 2 RNA integrity DEMO-2');

INSERT INTO gold.observation (
    observation_id, pull_id, attribute_code, method_code, method_design_locator,
    actual_test_date, result_status, reconciliation_status, criterion_id
) VALUES
    ('a0000000-0000-4000-8000-000000000081', 'a0000000-0000-4000-8000-000000000051',
     'integrity', 'CE-RNA-3', 'section 2 analytical panel', DATE '2024-02-03',
     'reported', 'single_source', 'a0000000-0000-4000-8000-000000000071'),
    ('a0000000-0000-4000-8000-000000000082', 'a0000000-0000-4000-8000-000000000052',
     'integrity', 'CE-RNA-3', 'section 2 analytical panel', DATE '2025-02-03',
     'reported', 'single_source', 'a0000000-0000-4000-8000-000000000072');

INSERT INTO gold.source_assertion (
    source_assertion_id, observation_id, source_document_id, source_locator,
    source_record_id, reported_attribute, reported_value, reported_unit, reported_status,
    value_kind, parsed_number, normalized_number, normalized_unit, conversion_multiplier,
    mapping_rule_id, mapping_version, mapping_status, extraction_status
) VALUES
    ('a0000000-0000-4000-8000-000000000091', 'a0000000-0000-4000-8000-000000000081',
     'a0000000-0000-4000-8000-000000000012', 'word/document.xml; table 1; row 2; column 6',
     'SYN-NS-1-LT-0-4', 'RNA integrity', '97.0', '%', 'reported',
     'numeric', 97.0, 97.0, '%', 1,
     'northstar-rna-integrity', 'happy-1', 'synthetic_poc_candidate', 'happy_load_not_extracted'),
    ('a0000000-0000-4000-8000-000000000092', 'a0000000-0000-4000-8000-000000000082',
     'a0000000-0000-4000-8000-000000000012', 'word/document.xml; table 1; row 6; column 6',
     'SYN-NS-1-LT-12-4', 'RNA integrity', '95.0', '%', 'reported',
     'numeric', 95.0, 95.0, '%', 1,
     'northstar-rna-integrity', 'happy-1', 'synthetic_poc_candidate', 'happy_load_not_extracted');

-- Flat views so the Ontop mapping SQL stays a simple select.
CREATE VIEW gold.happy_pull AS
SELECT
    replace(pl.sample_reference, '/', '-') AS sample_slug,
    s.study_code,
    b.batch_code,
    pl.nominal_age::integer AS nominal_age,
    pl.nominal_age_unit,
    pl.actual_pull_date AS pull_date
FROM gold.pull pl
JOIN gold.study s ON s.study_id = pl.study_id
JOIN gold.batch b ON b.batch_id = s.batch_id;

CREATE VIEW gold.happy_observation AS
SELECT
    a.source_record_id AS record_id,
    s.study_code,
    replace(pl.sample_reference, '/', '-') AS sample_slug,
    o.attribute_code,
    o.method_code,
    o.actual_test_date AS test_date,
    sp.provider_code || '-' || sp.version_code AS spec_code
FROM gold.observation o
JOIN gold.pull pl ON pl.pull_id = o.pull_id
JOIN gold.study s ON s.study_id = pl.study_id
JOIN gold.source_assertion a ON a.observation_id = o.observation_id
JOIN gold.criterion c ON c.criterion_id = o.criterion_id
JOIN gold.specification sp ON sp.specification_id = c.specification_id;
