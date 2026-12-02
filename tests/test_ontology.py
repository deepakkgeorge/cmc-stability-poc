"""The conceptual Turtle parses, is documented, and matches the diagram."""

import importlib.util
import re
from pathlib import Path

from rdflib import RDF, RDFS, Graph, URIRef

ROOT = Path(__file__).resolve().parents[1]
TTL = ROOT / "ontology" / "cmc_stability_conceptual.ttl"
NS = "https://github.com/deepakkgeorge/cmc-stability-poc/ns#"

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
]


def test_every_class_and_property_is_documented():
    parsed = graph()
    classes = [term for term in parsed.subjects(RDF.type, RDFS.Class) if str(term).startswith(NS)]
    properties = [term for term in parsed.subjects(RDF.type, RDF.Property) if str(term).startswith(NS)]
    assert len(classes) == 12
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
    ):
        assert (URIRef(NS + name), RDF.type, RDFS.Class) not in parsed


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
    script = ROOT / "scripts" / "render_conceptual_mermaid.py"
    spec = importlib.util.spec_from_file_location("render_conceptual_mermaid", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    expected = module.render(graph())
    actual = (ROOT / "conceptual_data_model" / "conceptual_data_model.mmd").read_text(encoding="utf-8")
    assert actual == expected
    assert "Relation [DCT]" not in actual
    assert "causal agent" not in actual
    assert "derives from part of" not in actual
