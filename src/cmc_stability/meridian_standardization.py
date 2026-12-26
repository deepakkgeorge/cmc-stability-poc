"""Map the verified Meridian pair to the CMC ontology and graph contract."""

import json
import re
from decimal import Decimal
from hashlib import sha256

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, SKOS, XSD

ONTOLOGY = URIRef("https://w3id.org/cmc-stability")
CMC = Namespace(f"{ONTOLOGY}#")
QUDT = Namespace("http://qudt.org/schema/qudt/")
SCHEMA = Namespace("https://schema.org/")
IS_ABOUT = URIRef("http://purl.obolibrary.org/obo/IAO_0000136")
DECIMAL_TEXT = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")

MAPPED_FIELDS = ("measurementProviderCode", "reportedAttribute", "reportedUnit")
RESULT_KEY_FIELDS = ("measurementProviderCode", "studyCode", "nominalAge", "nominalAgeUnit", "methodCode")
MAPPING_FIELDS = {
    *MAPPED_FIELDS, "mappingVersion", "ontologyVersion", "providerReadoutKey", "attributeIri", "unitIri",
}


def _read_mapping(path):
    mapping = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(mapping, dict) or mapping.keys() != MAPPING_FIELDS:
        raise ValueError("Meridian mapping has missing or undeclared fields")
    if any(not isinstance(value, str) or not value.strip() for value in mapping.values()):
        raise ValueError("Meridian mapping fields must be nonempty strings")
    return mapping


def _require_triple(graph, subject, predicate, obj):
    if (subject, predicate, obj) not in graph:
        raise ValueError(f"ontology is missing the declaration {subject} {predicate} {obj}")


def _read_ontology(path, version):
    try:
        graph = Graph().parse(path, format="turtle")
    except SyntaxError as error:
        raise ValueError(f"cannot parse the CMC ontology: {path}") from error
    if set(graph.objects(ONTOLOGY, OWL.versionInfo)) != {Literal(version)}:
        raise ValueError(f"Meridian mapping requires CMC ontology version {version}")
    _require_triple(graph, ONTOLOGY, OWL.versionIRI, URIRef(f"{ONTOLOGY}/{version}"))

    for term in (CMC.Source, CMC.SourceAssertion, CMC.Result, CMC.QualityAttribute):
        _require_triple(graph, term, RDF.type, OWL.Class)
    for triple in (
        (CMC.recordedIn, RDF.type, OWL.ObjectProperty),
        (CMC.recordedIn, RDFS.domain, CMC.SourceAssertion),
        (CMC.recordedIn, RDFS.range, CMC.Source),
        (IS_ABOUT, RDF.type, OWL.ObjectProperty),
        (IS_ABOUT, SCHEMA.domainIncludes, CMC.SourceAssertion),
        (IS_ABOUT, SCHEMA.rangeIncludes, CMC.Result),
        (IS_ABOUT, SCHEMA.domainIncludes, CMC.Result),
        (IS_ABOUT, SCHEMA.rangeIncludes, CMC.QualityAttribute),
        (CMC.hasNormalizedUnit, RDFS.domain, CMC.SourceAssertion),
        (CMC.hasNormalizedUnit, RDFS.range, QUDT.Unit),
        (CMC.reportedValue, RDFS.range, XSD.decimal),
        (CMC.normalizedValue, RDFS.range, XSD.decimal),
    ):
        _require_triple(graph, *triple)
    return graph


def _glossary_value(graph, attribute_iri, predicate):
    values = {
        str(value) for value in graph.objects(attribute_iri, predicate)
        if isinstance(value, Literal) and value.language in (None, "en") and str(value).strip()
    }
    if len(values) != 1:
        raise ValueError(f"expected one glossary value for {predicate} on {attribute_iri}")
    return values.pop()


def _quality_attribute(graph, mapping):
    iri = URIRef(mapping["attributeIri"])
    _require_triple(graph, iri, RDF.type, CMC.QualityAttribute)
    labels = {*graph.objects(iri, SKOS.prefLabel), *graph.objects(iri, SKOS.altLabel)}
    if mapping["reportedAttribute"] not in {str(label) for label in labels}:
        raise ValueError(f"{mapping['reportedAttribute']} is not an ontology label for {iri}")
    unit = URIRef(mapping["unitIri"])
    _require_triple(graph, unit, RDF.type, QUDT.Unit)
    _require_triple(graph, unit, QUDT.symbol, Literal(mapping["reportedUnit"]))
    return {
        "ontologyIri": str(iri),
        "code": _glossary_value(graph, iri, CMC.attributeCode),
        "name": _glossary_value(graph, iri, SKOS.prefLabel),
    }


def _id(kind, *parts):
    encoded = json.dumps(parts, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return f"{kind}-{sha256(encoded).hexdigest()}"


def standardize_verified_pair(records, paths, *, mapping_path, ontology_path):
    """Build one batch from the source-verified report and workbook, in that order."""
    mapping = _read_mapping(mapping_path)
    graph = _read_ontology(ontology_path, mapping["ontologyVersion"])
    attribute = _quality_attribute(graph, mapping)
    report, workbook = records
    report_path, workbook_path = paths
    if (
        workbook["relatedReportCode"] != report["sourceKey"]
        or workbook["sourceKey"] == report["sourceKey"]
        or any(report[field] != workbook[field] for field in (*RESULT_KEY_FIELDS, "batchCode"))
    ):
        raise ValueError("Meridian claims must cite distinct sources for the same report result")

    values = []
    for claim in records:
        if any(claim[field] != mapping[field] for field in MAPPED_FIELDS):
            raise ValueError(f"no approved Meridian mapping for the claim at {claim['sourceLocator']}")
        value = claim["reportedValueText"]
        if not DECIMAL_TEXT.fullmatch(value):
            raise ValueError(f"expected a decimal value at {claim['sourceLocator']}")
        values.append(Decimal(value))

    context = {field: report[field] for field in RESULT_KEY_FIELDS}
    readout_key = mapping["providerReadoutKey"]
    result_id = _id("result", *context.values(), readout_key)
    result = {
        "id": result_id,
        "ontologyIri": str(CMC.Result),
        **context,
        "batchCode": report["batchCode"],
        "providerReadoutKey": readout_key,
        "qualityAttributeIri": attribute["ontologyIri"],
        "reconciliationStatus": "duplicate_match" if values[0] == values[1] else "unresolved_conflict",
    }

    sources = []
    assertions = []
    for claim, path, value in zip(records, (report_path, workbook_path), values):
        source_key = (claim["sourceKey"], claim["sourceSha256"])
        source_id = _id("source", *source_key)
        sources.append({
            "id": source_id,
            "ontologyIri": str(CMC.Source),
            "sourceKey": claim["sourceKey"],
            "fileSha256": claim["sourceSha256"],
            "filename": path.name,
        })
        assertion = {
            "id": _id("assertion", *source_key, claim["sourceLocator"]),
            "ontologyIri": str(CMC.SourceAssertion),
            "sourceId": source_id,
            "resultId": result_id,
            "sourceLocator": claim["sourceLocator"],
            "reportedAttribute": claim["reportedAttribute"],
            "reportedValueText": claim["reportedValueText"],
            "reportedUnit": claim["reportedUnit"],
            "normalizedValueText": format(value, "f"),
            "normalizedUnitIri": mapping["unitIri"],
        }
        if "relatedReportCode" in claim:
            assertion["relatedReportCode"] = claim["relatedReportCode"]
        assertions.append(assertion)
    return {
        "ontologyVersion": mapping["ontologyVersion"],
        "mappingVersion": mapping["mappingVersion"],
        "result": result,
        "qualityAttribute": attribute,
        "sources": sources,
        "assertions": assertions,
    }
