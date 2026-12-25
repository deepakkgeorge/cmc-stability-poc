"""The CMC stability ontology parses, is documented, and matches the diagram."""

import csv
import hashlib
import re
from pathlib import Path

from rdflib import RDF, RDFS, Graph, Literal, URIRef
from rdflib.namespace import OWL, SKOS

ROOT = Path(__file__).resolve().parents[1]
TTL = ROOT / "ontology" / "cmc-stability-ontology.ttl"
NS = "https://github.com/deepakkgeorge/cmc-stability-poc/ns#"
CMCP = ROOT / "ontology" / "external" / "pistoia-cmcp-o" / "PharmaceuticalProcess-Merged.rdf"
IDMP = ROOT / "ontology" / "external" / "idmp-o" / "IdentificationOfMedicinalProductsOntology.rdf"
SOURCE_TERMS = ROOT / "mappings" / "source_terms.csv"
QUALITY = URIRef(NS + "QualityAttribute")
ATTRIBUTE_CODE = URIRef(NS + "attributeCode")
ANALYTICAL_METHOD = URIRef(
    "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11238-Substances/AnalyticalMethod"
)
PLAN_SPECIFICATION = URIRef("https://spec.industrialontologies.org/ontology/construct/PlanSpecification")
EXTERNAL_PREFIXES = (
    "https://spec.pistoiaalliance.org/cmc/ontology/",
    "https://spec.pistoiaalliance.org/idmp/ontology/",
    "https://spec.industrialontologies.org/ontology/construct/",
)
QUALITY_IRIS_FROM_CMCP = (
    URIRef("http://purl.allotrope.org/ontologies/quality#AFQ_0000026"),
    URIRef("http://purl.obolibrary.org/obo/PATO_0001842"),
    URIRef("http://purl.obolibrary.org/obo/PATO_0002027"),
)

BANNED_PARENTS = [
    URIRef("http://purl.org/dc/terms/relation"),
    URIRef("http://purl.obolibrary.org/obo/ENVO_01003004"),
    URIRef("http://purl.obolibrary.org/obo/RO_0002500"),
    URIRef("http://purl.obolibrary.org/obo/RO_0001000"),
]


def graph():
    parsed = Graph()
    parsed.parse(TTL)
    return parsed


def test_turtle_parses_without_owl_or_shacl():
    text = TTL.read_text(encoding="utf-8").lower()
    assert "owl:" not in text
    assert "http://www.w3.org/ns/shacl" not in text
    assert len(graph()) > 0


REUSED = [
    "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C45306",
    "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C171258",
    "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C134021",
    "http://purl.obolibrary.org/obo/OBI_0000245",
    "http://purl.obolibrary.org/obo/OBI_0100051",
    "http://purl.obolibrary.org/obo/OBI_0000659",
    "http://purl.obolibrary.org/obo/OBI_0000070",
    "http://purl.obolibrary.org/obo/OBI_0000338",
    "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11238-Substances/AnalyticalMethod",
]


def test_every_class_and_property_is_documented():
    parsed = graph()
    classes = [term for term in parsed.subjects(RDF.type, RDFS.Class) if str(term).startswith(NS)]
    properties = [term for term in parsed.subjects(RDF.type, RDF.Property) if str(term).startswith(NS)]
    assert len(classes) == 11
    assert len(properties) >= 30
    for term in classes:
        assert list(parsed.objects(term, RDFS.label))
        assert list(parsed.objects(term, RDFS.comment))
    for term in properties:
        assert len(list(parsed.objects(term, RDFS.label))) == 1
        assert len(list(parsed.objects(term, RDFS.comment))) == 1
        assert len(list(parsed.objects(term, RDFS.domain))) == 1
        assert len(list(parsed.objects(term, RDFS.range))) == 1


def test_accepted_external_classes_are_used_directly():
    parsed = graph()
    for iri in REUSED:
        term = URIRef(iri)
        assert list(parsed.triples((term, RDF.type, RDFS.Class))) == []
        assert list(parsed.objects(term, RDFS.label)) == []
        assert list(parsed.objects(term, RDFS.comment)) == []
        assert list(parsed.subjects(RDFS.subClassOf, term)) == []
        used = list(parsed.subjects(RDFS.domain, term)) + list(parsed.subjects(RDFS.range, term))
        assert used
    for name in (
        "Activity", "Substance", "Batch", "Organization", "Sample",
        "SamplingEvent", "Test", "DrugProductSpecification", "DataInterpretation",
        "AnalyticalMethod",
    ):
        assert (URIRef(NS + name), RDF.type, RDFS.Class) not in parsed
    method_ranges = list(parsed.subjects(RDFS.range, ANALYTICAL_METHOD))
    assert method_ranges
    protocol = URIRef(NS + "StudyProtocol")
    assert PLAN_SPECIFICATION in set(parsed.objects(protocol, RDFS.subClassOf))
    assert list(parsed.triples((PLAN_SPECIFICATION, RDF.type, RDFS.Class))) == []
    assert list(parsed.objects(PLAN_SPECIFICATION, RDFS.label)) == []


def test_inventory_covers_every_register_id():
    found = set(re.findall(r"\bR(\d{2})\b", TTL.read_text(encoding="utf-8")))
    assert {f"{number:02d}" for number in range(1, 41)} <= found


def test_replaced_relations_are_not_asserted_as_parents():
    parsed = graph()
    predicates = set(parsed.predicates())
    for iri in BANNED_PARENTS:
        assert iri not in predicates
        assert list(parsed.subjects(RDFS.subPropertyOf, iri)) == []
    collected = URIRef(NS + "collectedFrom")
    performed = URIRef(NS + "performedBy")
    see_also = set(parsed.objects(collected, RDFS.seeAlso))
    assert URIRef("http://purl.obolibrary.org/obo/ENVO_01003004") in see_also
    assert URIRef("http://purl.obolibrary.org/obo/RO_0001000") in see_also
    assert URIRef("http://purl.obolibrary.org/obo/RO_0002500") in set(parsed.objects(performed, RDFS.seeAlso))


def test_mermaid_diagram_is_generated_from_the_turtle():
    from cmc_stability.diagram import render

    expected = render(graph())
    actual = (ROOT / "ontology" / "diagrams" / "conceptual.mmd").read_text(encoding="utf-8")
    assert actual == expected
    assert "Relation [DCT]" not in actual
    assert "causal agent" not in actual
    assert "derives from part of" not in actual


def test_literals_file_parses():
    parsed = Graph()
    parsed.parse(ROOT / "ontology" / "literals.ttl")
    assert len(parsed) > 0


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_external_ontology_copies_record_the_requested_versions():
    cmcp = Graph()
    cmcp.parse(CMCP)
    idmp = Graph()
    idmp.parse(IDMP)
    cmcp_versions = {str(value) for value in cmcp.objects(None, OWL.versionInfo)}
    idmp_versions = {str(value) for value in idmp.objects(None, OWL.versionInfo)}
    assert "1.1.0" in cmcp_versions
    assert "1.5.0" in idmp_versions
    cmcp_source = (ROOT / "ontology" / "external" / "pistoia-cmcp-o" / "SOURCE.md").read_text(encoding="utf-8")
    idmp_source = (ROOT / "ontology" / "external" / "idmp-o" / "SOURCE.md").read_text(encoding="utf-8")
    assert "v1.1.1" in cmcp_source
    assert "2549468f3e59f8e179dd4172e6dabc0b6a20638b" in cmcp_source
    assert "1.5.0" in idmp_source
    assert _sha256(CMCP) in cmcp_source
    assert _sha256(IDMP) in idmp_source


def test_cmcp_and_idmp_iris_in_the_model_exist_in_the_downloaded_copies():
    parsed = graph()
    external = Graph()
    external.parse(CMCP)
    external.parse(IDMP)
    found = set()
    for term in set(parsed.subjects()) | set(parsed.objects()):
        if isinstance(term, URIRef) and str(term).startswith(EXTERNAL_PREFIXES):
            found.add(term)
    assert found
    found.update(QUALITY_IRIS_FROM_CMCP)
    missing = [str(term) for term in sorted(found, key=str) if (term, None, None) not in external]
    assert missing == []


def _step0_attribute_labels():
    with SOURCE_TERMS.open(newline="", encoding="utf-8") as handle:
        return {
            row["term_text"]
            for row in csv.DictReader(handle)
            if row["term_kind"] == "attribute_label"
        }


def test_glossary_covers_every_step0_attribute_label():
    parsed = graph()
    individuals = [
        term
        for term in parsed.subjects(RDF.type, QUALITY)
        if str(term).startswith(NS)
    ]
    assert individuals
    labels = set()
    codes = set()
    for term in individuals:
        pref = list(parsed.objects(term, SKOS.prefLabel))
        assert len(pref) == 1
        assert list(parsed.objects(term, RDFS.label)) == [Literal(str(pref[0]))]
        code = list(parsed.objects(term, ATTRIBUTE_CODE))
        assert len(code) == 1
        codes.add(str(code[0]))
        labels.add(str(pref[0]))
        alt_labels = {str(label) for label in parsed.objects(term, SKOS.altLabel)}
        assert alt_labels
        labels.update(alt_labels)
    assert len(codes) == len(individuals)
    step0 = _step0_attribute_labels()
    assert "Osmolarity" in step0
    assert "Appearance" in step0
    unresolved = {"Osmolarity"}
    missing = sorted(step0 - unresolved - labels)
    assert missing == []
    for term in individuals:
        for label in parsed.objects(term, SKOS.altLabel):
            assert str(label) in step0
    assert "Osmolarity" not in labels
    osmolality = URIRef(NS + "osmolality")
    comments = " ".join(str(comment) for comment in parsed.objects(osmolality, RDFS.comment))
    assert "Osmolarity" in comments
    assert "unresolved" in comments
