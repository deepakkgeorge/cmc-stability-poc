"""The CMC stability ontology parses, is documented, and matches the diagram."""

import csv
import hashlib
import re
from pathlib import Path

from rdflib import OWL, RDF, RDFS, Graph, Literal, URIRef
from rdflib.namespace import DCTERMS, SKOS, XSD

ROOT = Path(__file__).resolve().parents[1]
TTL = ROOT / "ontology" / "cmc-stability-ontology.ttl"
NS = "https://github.com/deepakkgeorge/cmc-stability-poc/ns#"
ONTOLOGY = URIRef("https://github.com/deepakkgeorge/cmc-stability-poc/ontology/cmc-stability-ontology")
VERSION = URIRef("https://github.com/deepakkgeorge/cmc-stability-poc/ontology/2026-12-25/cmc-stability-ontology")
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
PUBLIC_OBJECT_PROPERTIES = (
    URIRef("http://purl.obolibrary.org/obo/IAO_0000136"),
    URIRef("http://purl.obolibrary.org/obo/BFO_0000050"),
    URIRef("http://purl.obolibrary.org/obo/BFO_0000066"),
    URIRef("http://purl.obolibrary.org/obo/RO_0000057"),
    URIRef("http://purl.obolibrary.org/obo/OBI_0000293"),
    URIRef("http://purl.obolibrary.org/obo/OBI_0000299"),
    URIRef("http://purl.obolibrary.org/obo/OBI_0001950"),
    URIRef("http://purl.obolibrary.org/obo/OBI_0000304"),
    URIRef("https://spec.industrialontologies.org/ontology/construct/prescribedBy"),
    URIRef("http://purl.allotrope.org/ontologies/property#AFX_0000408"),
    URIRef("http://purl.allotrope.org/ontologies/property#AFX_0001550"),
    URIRef("http://purl.allotrope.org/ontologies/property#AFX_0002744"),
    URIRef("http://purl.obolibrary.org/obo/ENVO_01003004"),
    URIRef("https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/evaluates"),
)


def graph():
    parsed = Graph()
    parsed.parse(TTL)
    return parsed


def test_turtle_parses_without_shacl_or_owl_restrictions():
    text = TTL.read_text(encoding="utf-8").lower()
    assert "http://www.w3.org/ns/shacl" not in text
    assert "owl:restriction" not in text
    assert "owl:equivalentclass" not in text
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


def test_ontology_metadata_follows_fair_practice():
    parsed = graph()
    assert (ONTOLOGY, RDF.type, OWL.Ontology) in parsed
    assert list(parsed.objects(ONTOLOGY, OWL.versionIRI)) == [VERSION]
    assert list(parsed.objects(ONTOLOGY, OWL.versionInfo)) == [Literal("0.3.0")]
    assert list(parsed.objects(ONTOLOGY, DCTERMS.title))
    assert list(parsed.objects(ONTOLOGY, DCTERMS.description))
    assert list(parsed.objects(ONTOLOGY, DCTERMS.license))
    assert list(parsed.objects(ONTOLOGY, DCTERMS.creator))
    assert list(parsed.objects(ONTOLOGY, DCTERMS.created))


def test_every_class_and_property_is_documented():
    parsed = graph()
    classes = [term for term in parsed.subjects(RDF.type, OWL.Class) if str(term).startswith(NS)]
    object_properties = [
        term for term in parsed.subjects(RDF.type, OWL.ObjectProperty) if str(term).startswith(NS)
    ]
    datatype_properties = [
        term for term in parsed.subjects(RDF.type, OWL.DatatypeProperty) if str(term).startswith(NS)
    ]
    assert len(classes) == 12
    assert len(object_properties) >= 13
    assert len(datatype_properties) >= 25
    for term in classes:
        assert list(parsed.objects(term, RDFS.label))
        assert list(parsed.objects(term, SKOS.definition))
    for term in object_properties + datatype_properties:
        assert len(list(parsed.objects(term, RDFS.label))) == 1
        assert len(list(parsed.objects(term, RDFS.comment))) == 1
        assert len(list(parsed.objects(term, RDFS.domain))) == 1
        assert len(list(parsed.objects(term, RDFS.range))) == 1
    for term in datatype_properties:
        ranges = list(parsed.objects(term, RDFS.range))
        assert ranges[0] in {XSD.string, XSD.integer, XSD.date, XSD.decimal}


def test_accepted_external_classes_are_used_directly():
    parsed = graph()
    for iri in REUSED:
        term = URIRef(iri)
        assert (term, RDF.type, OWL.Class) in parsed
        assert list(parsed.objects(term, RDFS.label))
        assert list(parsed.objects(term, SKOS.definition)) or iri.endswith("C96112")
        assert list(parsed.subjects(RDFS.subClassOf, term)) == []
    for name in (
        "Activity", "Substance", "Batch", "Organization", "Sample",
        "SamplingEvent", "Test", "DrugProductSpecification", "DataInterpretation",
        "AnalyticalMethod",
    ):
        assert (URIRef(NS + name), RDF.type, OWL.Class) not in parsed
    protocol = URIRef(NS + "StudyProtocol")
    assert PLAN_SPECIFICATION in set(parsed.objects(protocol, RDFS.subClassOf))
    assert (PLAN_SPECIFICATION, RDF.type, OWL.Class) in parsed
    assert list(parsed.objects(PLAN_SPECIFICATION, RDFS.label))
    assert ANALYTICAL_METHOD in set(parsed.objects(URIRef(NS + "referencesMethod"), RDFS.range))


def test_public_object_properties_are_declared_and_have_no_local_domain():
    parsed = graph()
    for term in PUBLIC_OBJECT_PROPERTIES:
        assert (term, RDF.type, OWL.ObjectProperty) in parsed
        assert list(parsed.objects(term, RDFS.label))
        assert list(parsed.objects(term, SKOS.definition))
        assert list(parsed.objects(term, RDFS.domain)) == []
        assert list(parsed.objects(term, RDFS.range)) == []
    assert (URIRef("http://purl.obolibrary.org/obo/BFO_0000050"), RDF.type, OWL.AnnotationProperty) not in parsed


def test_inventory_covers_every_register_id():
    found = set(re.findall(r"\bR(\d{2})\b", TTL.read_text(encoding="utf-8")))
    assert {f"{number:02d}" for number in range(1, 41)} <= found


def test_retired_local_relations_are_not_minted():
    parsed = graph()
    for name in (
        "aboutProduct", "describes", "performedBy", "samplingPartOfStudy",
        "hasParticipatingBatch", "prescribedByProtocol", "manufacturedBy",
        "collectedFrom", "evaluatesResult", "reportsResult",
    ):
        assert (URIRef(NS + name), RDF.type, OWL.ObjectProperty) not in parsed


def test_mermaid_diagram_is_generated_from_the_turtle():
    from cmc_stability.diagram import render

    expected = render(graph())
    actual = (ROOT / "ontology" / "diagrams" / "conceptual.mmd").read_text(encoding="utf-8")
    assert actual == expected
    assert "part of" in actual
    assert "is about" in actual
    assert "derives from part of" in actual
    assert "evaluates" in actual
    assert "Criterion" in actual


ALIGNMENT_ONLY = (
    "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C221818",
    "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C96112",
    "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C37901",
    "http://purl.obolibrary.org/obo/OBI_0000066",
    "http://purl.obolibrary.org/obo/IAO_0000104",
    "http://purl.obolibrary.org/obo/IAO_0000027",
    "http://purl.obolibrary.org/obo/IAO_0000310",
    "http://purl.obolibrary.org/obo/PATO_0000001",
    "http://purl.obolibrary.org/obo/PATO_0001842",
    "http://purl.obolibrary.org/obo/PATO_0002027",
    "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/PhysicalMedicinalProduct",
    "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/PharmaceuticalProduct",
    "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/MedicinalProductContainer",
    "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/Batch",
    "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/ProductSpecification",
    "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/ManufacturingSite",
    "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11238-Substances/Manufacturer",
    "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/SpecialPrecautionsForStorage",
    "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/Condition",
    "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/AttachedDocument",
    "https://spec.pistoiaalliance.org/cmc/ontology/CMC_1010143",
    "https://spec.pistoiaalliance.org/cmc/ontology/CMC_0000003",
    "https://spec.pistoiaalliance.org/cmc/ontology/CMC_1001187",
    "https://spec.pistoiaalliance.org/cmc/ontology/CMC_1001086",
    "http://purl.allotrope.org/ontologies/result#AFR_0001218",
    "http://purl.allotrope.org/ontologies/common#AFC_0000090",
    "http://purl.allotrope.org/ontologies/quality#AFQ_0000026",
    "https://spec.industrialontologies.org/ontology/construct/QualityAttributeSpecification",
)


def test_alignment_terms_stay_see_also_and_are_not_classes():
    parsed = graph()
    declared = set(parsed.subjects(RDF.type, OWL.Class))
    see_also = set(parsed.objects(None, RDFS.seeAlso))
    for iri in ALIGNMENT_ONLY:
        term = URIRef(iri)
        assert term not in declared
        assert term in see_also
    condition = URIRef(NS + "Condition")
    assert (condition, RDF.type, OWL.Class) in parsed
    assert set(parsed.objects(condition, RDFS.seeAlso)) == {
        URIRef("http://purl.allotrope.org/ontologies/common#AFC_0000090"),
        URIRef("https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/Condition"),
        URIRef("https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/SpecialPrecautionsForStorage"),
    }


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


def _competency_graph():
    parsed = graph()
    parsed.parse(ROOT / "ontology" / "examples" / "competency-fixture.ttl")
    return parsed


def _rows(query_name):
    query = (ROOT / "queries" / "competency" / query_name).read_text(encoding="utf-8")
    return list(_competency_graph().query(query))


def test_competency_queries_cover_the_ten_questions():
    trend = _rows("cq01-trend.rq")
    assert len(trend) == 1
    assert str(trend[0].baselineValue) == "97.0"
    assert str(trend[0].laterValue) == "95.0"

    evidence = _rows("cq02-evidence.rq")
    assert len(evidence) == 1
    assert str(evidence[0].document) == "NS-STR-101-02"
    assert "row 6; column 6" in str(evidence[0].locator)

    criterion = _rows("cq03-criterion.rq")
    assert len(criterion) == 1
    assert str(criterion[0].lowerLimit) == "91.0"
    assert bool(criterion[0].outside) is True

    missing = _rows("cq04-missing.rq")
    assert len(missing) == 1
    assert str(missing[0].status) == "not_evaluated"
    assert str(missing[0].batchCode) == "SB-B2423"

    conflict = _rows("cq05-conflict.rq")
    assert [str(row.value) for row in conflict] == ["87.2", "88.2"]

    comparability = _rows("cq06-comparability.rq")
    assert len(comparability) == 1
    assert bool(comparability[0].sameMethod) is False
    assert {str(comparability[0].leftUnit), str(comparability[0].rightUnit)} == {"nm", "Å"}

    context = _rows("cq07-context.rq")
    assert len(context) == 1
    assert str(context[0].condition) == "-20 ± 5 °C"
    assert "Type I glass vial" in str(context[0].container)

    dates = _rows("cq08-dates.rq")
    assert len(dates) == 1
    assert str(dates[0].age) == "12"
    assert str(dates[0].pullDate) == "2025-02-01"
    assert str(dates[0].testDate) == "2025-02-03"

    alias = _rows("cq09-alias.rq")
    assert len(alias) == 1
    assert str(alias[0].status) == "unconfirmed"
    assert bool(alias[0].confirmed) is False

    hold = _rows("cq10-hold-study.rq")
    assert len(hold) == 1
    assert bool(hold[0].separate) is True
    assert str(hold[0].batchCode) == "NS-B2401"
