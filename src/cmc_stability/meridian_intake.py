"""Build a verified, offline Neo4j batch for the supported Meridian layouts."""

from collections import Counter, defaultdict
from decimal import Decimal

from rdflib import URIRef
from rdflib.namespace import OWL, RDF, SKOS

from cmc_stability.meridian_sources import (
    checked,
    date_text,
    digest,
    protocol_records,
    report_records,
    workbook_records,
)
from cmc_stability.meridian_standardization import (
    CMC,
    DECIMAL_TEXT,
    QUDT,
    RESULT_KEY_FIELDS,
    _glossary_value,
    _id,
    _read_mapping,
    _read_ontology,
    _require_triple,
)
from cmc_stability.source_terms import _docx_root, read_location

ONTOLOGY_VERSION = "0.5.0"
MAPPING_VERSION = "meridian-intake-v1"
UNIT = "http://qudt.org/vocab/unit/"
NCI = "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#"
OBO = "http://purl.obolibrary.org/obo/"
IDMPS = "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11238-Substances/"
TERM_MAPPINGS = {
    ("Particle size", "Å"): ("particle_size", CMC.particleSize, UNIT + "ANGSTROM", UNIT + "NanoM"),
    ("Dispersity", "1"): ("dispersity", CMC.particleDispersity, UNIT + "UNITLESS", UNIT + "UNITLESS"),
    ("RNA encapsulation", "%"): ("rna_encapsulation", CMC.rnaEncapsulation, UNIT + "PERCENT", UNIT + "PERCENT"),
    ("Full length RNA", "%"): ("full_length_rna", CMC.rnaIntegrity, UNIT + "PERCENT", UNIT + "PERCENT"),
    ("Cell expression vs initial", "% of T0"): (
        "cell_expression_vs_initial", CMC.relativePotency, CMC.percentOfTimeZero, CMC.percentOfTimeZero,
    ),
    ("Acidity", "pH"): ("acidity", CMC.ph, UNIT + "PH", UNIT + "PH"),
    ("Osmolarity", "mOsm/kg"): ("osmolarity", None, UNIT + "MilliOSM-PER-KiloGM", None),
    ("Oxidized lipid", "mg/L"): ("oxidized_lipid", CMC.lipidOxidation, UNIT + "MilliGM-PER-L", UNIT + "MilliGM-PER-L"),
    ("Appearance", "text"): ("appearance", CMC.appearance, None, None),
}
NODE_IRIS = {
    "Product": CMC.Product, "Batch": NCI + "C171258", "StudyProtocol": CMC.StudyProtocol,
    "Study": CMC.Study, "Sample": OBO + "OBI_0100051", "AnalyticalMethod": IDMPS + "AnalyticalMethod",
    "Specification": NCI + "C134021", "Criterion": CMC.Criterion, "Source": CMC.Source,
    "Result": CMC.Result, "SourceAssertion": CMC.SourceAssertion,
}


class GraphBatch:
    def __init__(self):
        self.nodes = defaultdict(dict)
        self.relationships = []

    def node(self, label, properties):
        key = properties["ontologyIri"] if label == "QualityAttribute" else properties["id"]
        if label in NODE_IRIS:
            properties = {"ontologyIri": str(NODE_IRIS[label]), **properties}
        properties = {name: value for name, value in properties.items() if value is not None}
        stored = self.nodes[label].setdefault(key, properties)
        checked(stored == properties, f"inconsistent {label} identity {key}")
        return key

    def link(self, start_label, start, relation, end_label, end, *, source=None, locator=None):
        checked(start in self.nodes[start_label] and end in self.nodes[end_label], f"missing endpoint for {relation}")
        relationship = {"fromLabel": start_label, "fromKey": start, "type": relation,
                        "toLabel": end_label, "toKey": end}
        if locator:
            relationship.update(sourceId=source, sourceLocator=locator)
        self.relationships.append(relationship)


def terms_for(ontology, pilot_mapping):
    terms = {}
    for (label, unit), (key, attribute, reported_unit, normalized_unit) in TERM_MAPPINGS.items():
        terms[label, unit] = {
            "key": key, "reportedUnitIri": str(reported_unit) if reported_unit else None,
            "normalizedUnitIri": str(normalized_unit) if normalized_unit else None, "attribute": None,
            "mappingVersion": MAPPING_VERSION,
        }
        term = terms[label, unit]
        if attribute:
            _require_triple(ontology, attribute, RDF.type, CMC.QualityAttribute)
            labels = (*ontology.objects(attribute, SKOS.prefLabel), *ontology.objects(attribute, SKOS.altLabel))
            checked(label in map(str, labels), f"{label} is not an ontology label for {attribute}")
            term["attribute"] = {
                "ontologyIri": str(attribute), "code": _glossary_value(ontology, attribute, CMC.attributeCode),
                "name": _glossary_value(ontology, attribute, SKOS.prefLabel),
            }
        if reported_unit:
            iri = URIRef(reported_unit)
            _require_triple(ontology, iri, RDF.type, QUDT.Unit)
            labels = (*ontology.objects(iri, QUDT.symbol), *ontology.objects(iri, SKOS.altLabel))
            checked(unit in map(str, labels), f"{unit} is not an ontology symbol or alias for {iri}")
        if normalized_unit:
            _require_triple(ontology, URIRef(normalized_unit), RDF.type, QUDT.Unit)
            if reported_unit != normalized_unit:
                source_factor = ontology.value(URIRef(reported_unit), QUDT.conversionMultiplier, any=False)
                target_factor = ontology.value(URIRef(normalized_unit), QUDT.conversionMultiplier, any=False)
                checked(source_factor and target_factor, f"missing conversion factors for {label}")
                term["conversion"] = Decimal(str(source_factor)) / Decimal(str(target_factor))
        if (label, unit) == (pilot_mapping["reportedAttribute"], pilot_mapping["reportedUnit"]):
            checked(key == pilot_mapping["providerReadoutKey"] and str(attribute) == pilot_mapping["attributeIri"]
                    and str(normalized_unit) == pilot_mapping["unitIri"], "intake mapping differs from pilot identity")
            term["mappingVersion"] = pilot_mapping["mappingVersion"]
    return terms


def source_node(batch, record, path, fingerprint):
    return batch.node("Source", {
        "id": _id("source", record["sourceKey"], fingerprint), **record,
        "fileSha256": fingerprint, "filename": path.name,
    })


def local_term(terms, record):
    label, unit = record["reportedAttribute"], record["reportedUnit"]
    # Keep a provider-local result identity even when a future label or unit is unapproved.
    return terms.get((label, unit), {"key": _id("local-readout", label, unit), "attribute": None,
                                    "mappingVersion": MAPPING_VERSION})


def result_identity(record, term):
    context = {field: record[field] for field in RESULT_KEY_FIELDS if field != "measurementProviderCode"}
    context = {"measurementProviderCode": "MF", **context}
    return {"id": _id("result", *context.values(), term["key"]), **context, "batchCode": record["batchCode"],
            "providerReadoutKey": term["key"], "mappingVersion": term["mappingVersion"],
            "ontologyVersion": ONTOLOGY_VERSION}


def match_key(record):
    return tuple(record[field] for field in (
        "studyCode", "batchCode", "nominalAge", "nominalAgeUnit", "methodCode", "reportedAttribute", "reportedUnit",
    ))


def value_fields(record, term):
    value, unit, state = record["reportedValueText"], record["reportedUnit"], record["resultStatus"]
    if state in {"pending", "not_evaluated"}:
        checked(value == ("" if state == "pending" else "NE*") and not record.get("testDate"),
                f"invalid unmeasured claim at {record['sourceLocator']}")
        return {"valueKind": state}
    checked(state == "reported" and bool(value), f"invalid result state or value at {record['sourceLocator']}")
    if unit == "text":
        return {"valueKind": "qualitative"}
    text = value.removeprefix("<").strip()
    checked(DECIMAL_TEXT.fullmatch(text) is not None, f"invalid decimal at {record['sourceLocator']}: {value}")
    fields = {"valueKind": "upper_bound" if value.startswith("<") else "numeric",
              "comparator": "<" if value.startswith("<") else "=", "reportedNumericText": text}
    if term.get("normalizedUnitIri"):
        number = Decimal(text)
        if "conversion" in term:
            number *= term["conversion"]
        fields.update(normalizedValueText=format(number, "f"), normalizedUnitIri=term["normalizedUnitIri"])
    return fields


def claim_node(batch, record, term, source, result):
    doc = batch.nodes["Source"][source]
    locator = record["sourceLocator"]
    claim = batch.node("SourceAssertion", {
        "id": _id("assertion", doc["sourceKey"], doc["fileSha256"], locator), "sourceId": source, "resultId": result,
        "sourceLocator": locator, "reportedAttribute": record["reportedAttribute"],
        "reportedUnit": record["reportedUnit"], "reportedValueText": record["reportedValueText"],
        "resultStatus": record["resultStatus"], "reportedUnitIri": term.get("reportedUnitIri"),
        **{key: record.get(key) for key in ("testDate", "testDateLocator", "sourceRowId", "notes", "claimRole",
                                           "relatedReportCode", "transcriptionDate")},
        **value_fields(record, term),
    })
    batch.link("SourceAssertion", claim, "RECORDED_IN", "Source", source)
    batch.link("SourceAssertion", claim, "REPORTS_RESULT", "Result", result)
    return claim


def method_node(batch, code):
    checked(bool(code), "missing Meridian method code")
    return batch.node("AnalyticalMethod", {
        "id": _id("method", "MF", code), "providerCode": "MF", "methodCode": code,
    })


def add_criteria(batch, records, terms, protocol, source):
    specifications = {}
    for record in records:
        spec_code = record["specificationCode"]
        spec = batch.node("Specification", {"id": _id("specification", protocol, spec_code),
                                           "specificationCode": spec_code, "protocolId": protocol})
        specifications[spec_code] = spec
        term = local_term(terms, record)
        rule = record["criterionText"]
        locator = record["sourceLocator"]
        checked(bool(rule), f"empty criterion at {locator}")
        limits = {}
        if rule.startswith(("≤ ", "≥ ")):
            limit = "upperLimitText" if rule.startswith("≤ ") else "lowerLimitText"
            limits[limit] = rule[2:]
        elif " to " in rule:
            limits["lowerLimitText"], limits["upperLimitText"] = rule.split(" to ", 1)
        checked(all(DECIMAL_TEXT.fullmatch(value) for value in limits.values()), f"invalid criterion at {locator}")
        criterion = batch.node("Criterion", {"id": _id("criterion", source, locator), **record, **limits,
                                              "sourceId": source, "mappingStatus": (
                                                  "mapped" if term["attribute"] else "review_required")})
        batch.link("Specification", spec, "HAS_CRITERION", "Criterion", criterion)
        batch.link("Criterion", criterion, "DOCUMENTED_IN", "Source", source)
        method = method_node(batch, record["methodCode"])
        batch.link("Criterion", criterion, "USES_METHOD", "AnalyticalMethod", method)
        batch.link("Specification", spec, "REFERENCES_METHOD", "AnalyticalMethod", method)
        if term["attribute"]:
            attribute = batch.node("QualityAttribute", term["attribute"])
            batch.link("Criterion", criterion, "SETS_CRITERION_FOR", "QualityAttribute", attribute)
    for spec in specifications.values():
        batch.link("StudyProtocol", protocol, "STATES_SPECIFICATION", "Specification", spec)
    return specifications


def workbook_claim(fields, *, copy=False):
    columns = {"studyCode": "study_id", "batchCode": "batch_id", "reportedAttribute": "source_attribute",
               "reportedUnit": "source_unit", "methodCode": "method_id"}
    columns.update({"sourceRowId": "tracker_row_id", "relatedReportCode": "related_report", "notes": "note"}
                   if copy else {"sourceRowId": "source_row_id", "sampleCode": "sample_id", "notes": "notes"})
    locator, value = fields["copied_value" if copy else "source_value"]
    checked(copy or fields["source_cdmo"][1] == "Meridian", f"provider is not Meridian at {locator}")
    return {
        **{key: fields[column][1] for key, column in columns.items()},
        "sourceLocator": locator, "reportedValueText": value,
        "nominalAge": int(fields["nominal_age" if copy else "nominal_age_day"][1]),
        "nominalAgeUnit": fields["age_unit"][1] if copy else "day",
        "resultStatus": "reported" if copy else fields["result_state"][1],
        "testDate": None if copy else date_text(fields["actual_test_date"][1]),
        "testDateLocator": None if copy else fields["actual_test_date"][0],
        "transcriptionDate": date_text(fields["transcription_date"][1]) if copy else None,
        "claimRole": "transcription" if copy else "measurement",
    }


def study_node(batch, record, product, protocol_source, *, contextual):
    batch_code, study_code = record["batchCode"], record["studyCode"]
    lot = batch.node("Batch", {"id": _id("batch", "MF", batch_code), "batchCode": batch_code, "providerCode": "MF"})
    study = batch.node("Study", {"id": _id("study", "MF", study_code), **record})
    batch.link("Batch", lot, "IS_BATCH_OF", "Product", product)
    batch.link("Study", study, "STUDIES_BATCH", "Batch", lot)
    batch.link("Source", protocol_source, "RECORDS_STUDY", "Study", study)
    batch.link("Study", study, "CITES_PRODUCT_CONTEXT" if contextual else "GOVERNED_BY",
               "StudyProtocol", record["protocolId"])
    return study


def pull_identity(record):
    return record["studyCode"], record["nominalAge"], record["nominalAgeUnit"]


def add_pull(batch, samples, record, study, source):
    key = pull_identity(record)
    checked(key not in samples and key[1] >= 0, f"ambiguous or invalid pull {key}")
    pull = batch.node("Pull", {"id": _id("pull", "MF", *key), **record, "sourceId": source})
    samples[key] = pull
    batch.link("Study", study, "HAS_PULL", "Pull", pull)
    batch.link("Pull", pull, "DOCUMENTED_IN", "Source", source)
    return pull


def add_context(batch, protocol_record, protocol_studies, report_studies, report_pulls,
                workbook, source_ids, specifications):
    protocol_source, report_source, workbook_source = source_ids
    protocol, product = protocol_record["id"], _id("product", protocol_record["productCode"])
    batch.node("Product", {"id": product, "productCode": protocol_record["productCode"]})
    studies, samples, expected_pulls = {}, {}, {}
    for record in protocol_studies:
        study_code = record["studyCode"]
        checked(study_code not in studies, f"duplicate study {study_code}")
        expected_pulls[study_code] = record["pulls"]
        study_fields = {key: value for key, value in record.items() if key != "pulls"}
        studies[study_code] = study_node(batch, {**study_fields, "protocolId": protocol}, product, protocol_source,
                                        contextual=False)
    reported_codes = [record["studyCode"] for record in report_studies]
    checked(len(reported_codes) == len(studies) and set(reported_codes) == set(studies),
            "report and protocol study coverage differs")
    for reported in report_studies:
        study = studies[reported["studyCode"]]
        planned = batch.nodes["Study"][study]
        checked(all(reported[key] == planned[key] for key in ("batchCode", "studyType", "conditionText", "chamberCode"))
                and reported["protocolCode"] == protocol_record["protocolCode"]
                and reported["productCode"] == protocol_record["productCode"],
                f"report study differs from protocol at {reported['sourceLocator']}")
        batch.link("Source", report_source, "RECORDS_STUDY", "Study", study,
                   source=report_source, locator=reported["sourceLocator"])
    for pull in report_pulls:
        code, nominal_age, unit = pull_identity(pull)
        planned = expected_pulls[code]
        checked((nominal_age, unit) in planned, f"unplanned Meridian report pull {code}, {nominal_age} {unit}")
        spec = "DEMO-1" if planned.index((nominal_age, unit)) < 2 else "DEMO-2"
        checked(pull["specificationCode"] == spec and spec in specifications,
                f"specification does not follow the protocol at {pull['specificationLocator']}")
        pull_id = add_pull(batch, samples, pull, studies[code], report_source)
        batch.link("Pull", pull_id, "USES_SPECIFICATION", "Specification", specifications[spec],
                   source=report_source, locator=pull["specificationLocator"])
    checked(sum(map(len, expected_pulls.values())) == len(samples), "report does not cover every planned protocol pull")

    workbook_plans = {}
    for fields in workbook["Study_design"]:
        locator, code = fields["study_id"]
        values = {field: cell[1] for field, cell in fields.items()}
        checked(code not in studies and values["product"] == protocol_record["productCode"]
                and values["related_product_context_protocol"] == protocol_record["protocolCode"],
                f"invalid supplemental study at {locator}")
        checked(values["acceptance_criteria"].startswith("Not supplied"), f"unsupported supplemental criteria at {locator}")
        workbook_plans[code] = [int(day) for day in values["planned_days"].split(";")]
        studies[code] = study_node(batch, {
            "studyCode": code, "batchCode": values["batch_id"], "studyType": values["study_type"],
            "conditionText": values["condition"], "chamberCode": values["chamber"], "startDate": date_text(values["start_date"]),
            "snapshotDate": date_text(values["snapshot_date"]), "priorStorageText": values["prior_storage"],
            "protocolId": protocol, "protocolContextText": values["relationship"], "sourceLocator": locator,
            "criteriaStatus": "unsupplied", "criteriaText": values["acceptance_criteria"],
        }, product, workbook_source, contextual=True)
    codes = set()
    for fields in workbook["Samples"]:
        locator, sample_code = fields["sample_id"]
        values = {field: cell[1] for field, cell in fields.items()}
        code, nominal_age = values["study_id"], int(values["nominal_age_day"])
        state, actual = values["sample_state"], date_text(values["actual_pull_date"])
        checked(code in workbook_plans and nominal_age in workbook_plans[code] and sample_code not in codes,
                f"invalid supplemental sample identity at {locator}")
        checked(values["batch_id"] == batch.nodes["Study"][studies[code]]["batchCode"] and
                ((state == "pulled" and actual) or (state == "not_due" and not actual)),
                f"invalid sample batch, date or state at {locator}")
        codes.add(sample_code)
        pull = add_pull(batch, samples, {
            "studyCode": code, "batchCode": values["batch_id"], "sampleCode": sample_code,
            "nominalAge": nominal_age, "nominalAgeUnit": "day", "actualPullDate": actual,
            "scheduledPullDate": date_text(values["scheduled_pull_date"]), "sampleState": state,
            "sourceLocator": locator, "notes": values["notes"],
        }, studies[code], workbook_source)
        if state == "pulled":
            sample = batch.node("Sample", {"id": _id("sample", "MF", sample_code), "sampleCode": sample_code,
                                           "batchCode": values["batch_id"], "sourceId": workbook_source,
                                           "sourceLocator": locator})
            batch.link("Pull", pull, "HAS_COLLECTED_SAMPLE", "Sample", sample)
    checked(sum(map(len, workbook_plans.values())) == len(codes), "workbook does not cover every planned supplemental sample")
    return samples


def attach_results(batch, source_ids, samples, report_claims, workbook, terms, report_key):
    _, report_source, workbook_source = source_ids
    copies = defaultdict(list)
    for row in workbook["Report_reconciliation"]:
        record = workbook_claim(row, copy=True)
        checked(record["relatedReportCode"] == report_key, f"wrong report reference at {record['sourceLocator']}")
        copies[match_key(record)].append(record)
    primary = [(report_source, {**record, "claimRole": "measurement"}) for record in report_claims]
    primary.extend((workbook_source, workbook_claim(row)) for row in workbook["Results"])
    seen = set()
    for source, record in primary:
        term = local_term(terms, record)
        result = result_identity(record, term)
        checked(result["id"] not in seen, f"ambiguous measurement identity at {record['sourceLocator']}")
        seen.add(result["id"])
        pull_id = samples.get(pull_identity(record))
        checked(pull_id is not None, f"result without a matching pull at {record['sourceLocator']}")
        pull = batch.nodes["Pull"][pull_id]
        checked(record["batchCode"] == pull["batchCode"] and record.get("sampleCode") == pull.get("sampleCode")
                and pull["sampleState"] == "pulled", f"result does not match its sample at {record['sourceLocator']}")
        if record["resultStatus"] == "reported":
            checked(record.get("testDate") and record["testDate"] >= pull["actualPullDate"],
                    f"missing test date or test before the pull at {record['sourceLocator']}")
        alternatives = copies.pop(match_key(record), []) if source == report_source else []
        if alternatives:
            checked(record["resultStatus"] == "reported" and term["attribute"] is not None,
                    f"transcription without a mapped, reported measurement at {record['sourceLocator']}")
            values = [value_fields(claim, term) for claim in (record, *alternatives)]
            checked(all(value["valueKind"] == "numeric" for value in values), "unsupported transcription value type")
            reported_numbers = {Decimal(value["reportedNumericText"]) for value in values}
            status = "duplicate_match" if len(reported_numbers) == 1 else "unresolved_conflict"
        else:
            status = "single_source"
        attribute = term["attribute"]
        result_id = batch.node("Result", {
            **result, "pullId": pull_id, "resultStatus": record["resultStatus"], "reconciliationStatus": status,
            "qualityAttributeIri": attribute["ontologyIri"] if attribute else None,
            "mappingStatus": "mapped" if attribute else "review_required",
        })
        batch.link("Pull", pull_id, "HAS_RESULT", "Result", result_id)
        batch.link("Result", result_id, "USES_METHOD", "AnalyticalMethod", method_node(batch, record["methodCode"]))
        if attribute:
            batch.link("Result", result_id, "RESULT_ABOUT_ATTRIBUTE", "QualityAttribute",
                       batch.node("QualityAttribute", attribute))
        claim_node(batch, record, term, source, result_id)
        for copy in alternatives:
            claim_node(batch, copy, term, workbook_source, result_id)
    checked(not copies, "unmatched report transcriptions at " + ", ".join(
        record["sourceLocator"] for rows in copies.values() for record in rows
    ))


def verify_batch(batch, paths, evidence):
    source_paths = dict(zip(evidence, paths))
    claims = batch.nodes["SourceAssertion"]
    by_result = defaultdict(list)
    by_source = Counter()
    for claim in claims.values():
        source, locator = claim["sourceId"], claim["sourceLocator"]
        path = source_paths[source]
        expected = claim["reportedValueText"]
        checked(evidence[source].get(locator) == expected and read_location(path.parent, path.name, locator) == expected,
                f"claim does not match raw source {path.name} at {locator}")
        by_result[claim["resultId"]].append(claim)
        by_source[batch.nodes["Source"][source]["documentType"]] += 1
    checked(set(by_result) == set(batch.nodes["Result"]), "one or more results lack a source claim")
    checked(all(sum(claim["claimRole"] == "measurement" for claim in items) == 1 for items in by_result.values()),
            "a result lacks one unambiguous primary claim")
    for source, path in source_paths.items():
        checked(digest(path) == batch.nodes["Source"][source]["fileSha256"], f"source changed during intake: {path.name}")
    return by_result, by_source


def build_dry_run(paths, *, ontology_path, pilot_mapping_path, expected_results=None, expected_claims=None):
    fingerprints = [digest(path) for path in paths]
    protocol_path, report_path, workbook_path = paths
    protocol_doc, protocol_evidence, protocol, planned_studies, criteria = protocol_records(_docx_root(protocol_path))
    report_doc, report_evidence, report_studies, pulls, report_claims = report_records(_docx_root(report_path))
    workbook_doc, workbook_evidence, workbook = workbook_records(workbook_path)
    ontology = _read_ontology(ontology_path, ONTOLOGY_VERSION)
    for term in NODE_IRIS.values():
        _require_triple(ontology, URIRef(term), RDF.type, OWL.Class)
    terms = terms_for(ontology, _read_mapping(pilot_mapping_path))
    batch = GraphBatch()
    source_ids = tuple(source_node(batch, record, path, fingerprint) for record, path, fingerprint in zip(
        (protocol_doc, report_doc, workbook_doc), paths, fingerprints
    ))
    evidence = dict(zip(source_ids, (protocol_evidence, report_evidence, workbook_evidence)))
    protocol_id = _id("protocol", source_ids[0])
    protocol_record = {"id": protocol_id, **protocol, "sourceId": source_ids[0]}
    batch.node("StudyProtocol", protocol_record)
    batch.link("StudyProtocol", protocol_id, "DOCUMENTED_IN", "Source", source_ids[0])
    protocol_panel = {(row["reportedAttribute"], row["reportedUnit"], row["methodCode"]) for row in criteria}
    report_panels = defaultdict(Counter)
    for record in report_claims:
        report_panels[pull_identity(record)][record["reportedAttribute"], record["reportedUnit"], record["methodCode"]] += 1
    for pull in pulls:
        key = pull_identity(pull)
        checked(report_panels[key] == Counter(protocol_panel), f"report readouts differ from the protocol panel for {key}")
    specifications = add_criteria(batch, criteria, terms, protocol_id, source_ids[0])
    samples = add_context(batch, protocol_record, planned_studies, report_studies, pulls, workbook,
                          source_ids, specifications)
    attach_results(batch, source_ids, samples, report_claims, workbook, terms, report_doc["sourceKey"])
    by_result, by_source = verify_batch(batch, paths, evidence)
    results, claims = batch.nodes["Result"], batch.nodes["SourceAssertion"]
    checked(expected_results is None or expected_results == len(results),
            f"expected {expected_results} unique results, found {len(results)}")
    checked(expected_claims is None or expected_claims == len(claims),
            f"expected {expected_claims} source claims, found {len(claims)}")
    review = defaultdict(list)
    for claim in claims.values():
        if results[claim["resultId"]]["mappingStatus"] == "review_required":
            review[claim["reportedAttribute"], claim["reportedUnit"]].append({
                "resultId": claim["resultId"], "sourceId": claim["sourceId"], "sourceLocator": claim["sourceLocator"],
            })
    aliases = [
        {"sourceId": source, "sourceLocator": locator, "reportedAlias": "MB-71", "batchCode": "MF-B2412"}
        for source in source_ids[:2] for locator, text in evidence[source].items()
        if "MB-71" in text and "MF-B2412" in text and "; paragraph " in locator
    ]
    edges = list({tuple(edge.items()): edge for edge in batch.relationships}.values())
    relationship_counts = Counter(edge["type"] for edge in edges)
    return {
        "status": "dry_run_verified", "schemaVersion": "002_meridian_intake", "ontologyVersion": ONTOLOGY_VERSION,
        "mappingVersion": MAPPING_VERSION,
        "summary": {
            "resultCount": len(results), "claimCount": len(claims), "claimsByDocumentType": dict(by_source),
            "reportMeasurementCount": len(report_claims), "workbookMeasurementSlotCount": len(workbook["Results"]),
            "transcriptionCount": len(workbook["Report_reconciliation"]),
            "nodesByLabel": {label: len(items) for label, items in sorted(batch.nodes.items())},
            "relationshipsByType": dict(sorted(relationship_counts.items())),
            "resultStates": dict(Counter(result["resultStatus"] for result in results.values())),
            "claimValueKinds": dict(Counter(claim["valueKind"] for claim in claims.values())),
            "conflicts": [{"resultId": result, "claims": [
                {key: claim[key] for key in ("id", "sourceId", "sourceLocator", "reportedValueText", "reportedUnit")}
                for claim in by_result[result]
            ]} for result, row in results.items() if row["reconciliationStatus"] == "unresolved_conflict"],
            "terminologyReview": [{"reportedAttribute": label, "reportedUnit": unit,
                                   "claimCount": len(items), "claims": items}
                                  for (label, unit), items in sorted(review.items())],
            "batchAliasReview": aliases,
        },
        "resultIds": sorted(results),
        "nodes": {label: list(items.values()) for label, items in sorted(batch.nodes.items())},
        "relationships": edges,
        "sourceEvidence": evidence,
    }
