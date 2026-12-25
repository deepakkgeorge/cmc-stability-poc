"""Write the conceptual Mermaid diagram from the ontology Turtle file.

Run from the repository root:

    python3 scripts/render_conceptual_mermaid.py

The diagram is a projection. Project object properties are drawn from their
asserted domain and range. Reused public properties have no domain or range
axiom in this ontology, so their intended uses are listed below for the diagram
only. Glossary individuals and datatype properties are not drawn.

A project class that is a subclass of an external class is drawn with that
parent.
"""

import re
from pathlib import Path

from rdflib import OWL, RDF, RDFS, Graph, URIRef

ROOT = Path(__file__).resolve().parents[2]
TTL = ROOT / "ontology" / "cmc-stability-ontology.ttl"
OUT = ROOT / "ontology" / "diagrams" / "conceptual.mmd"
NS = "https://github.com/deepakkgeorge/cmc-stability-poc/ns#"
RESOURCE = URIRef("http://www.w3.org/2000/01/rdf-schema#Resource")

# Diagram node ids. Labels in the ontology are the source labels.
REUSED = {
    "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C45306": ("NCIt_C45306", "Substance [NCIt C45306]"),
    "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C171258": ("NCIt_C171258", "Batch Product [NCIt C171258]"),
    "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C134021": ("NCIt_C134021", "Drug Product Specification [NCIt C134021]"),
    "http://purl.obolibrary.org/obo/OBI_0000245": ("OBI_0000245", "organization [OBI]"),
    "http://purl.obolibrary.org/obo/OBI_0100051": ("OBI_0100051", "specimen [OBI]"),
    "http://purl.obolibrary.org/obo/OBI_0000659": ("OBI_0000659", "specimen collection process [OBI]"),
    "http://purl.obolibrary.org/obo/OBI_0000070": ("OBI_0000070", "assay [OBI]"),
    "http://purl.obolibrary.org/obo/OBI_0000338": ("OBI_0000338", "drawing a conclusion based on data [OBI]"),
    "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11238-Substances/AnalyticalMethod": (
        "IDMP_AnalyticalMethod",
        "analytical method [IDMP-O]",
    ),
    "https://spec.industrialontologies.org/ontology/construct/PlanSpecification": (
        "IOF_PlanSpecification",
        "plan specification [IOF]",
    ),
}

# Intended uses of reused public properties. Not rdfs:domain or rdfs:range.
INTENDED = [
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Formulation", "http://purl.obolibrary.org/obo/IAO_0000136", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Product", "R01"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Formulation", "http://purl.obolibrary.org/obo/IAO_0000136", "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C45306", "R02"),
    ("http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C171258", "http://purl.obolibrary.org/obo/OBI_0000304", "http://purl.obolibrary.org/obo/OBI_0000245", "R05"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Study", "http://purl.obolibrary.org/obo/OBI_0001950", "http://purl.obolibrary.org/obo/OBI_0000245", "R08"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Study", "https://spec.industrialontologies.org/ontology/construct/prescribedBy", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#StudyProtocol", "R09"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Study", "http://purl.obolibrary.org/obo/RO_0000057", "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C171258", "R10"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Study", "http://purl.obolibrary.org/obo/RO_0000057", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Product", "R11"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Study", "http://purl.allotrope.org/ontologies/property#AFX_0000408", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Condition", "R12"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Study", "http://purl.obolibrary.org/obo/BFO_0000066", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Location", "R13"),
    ("http://purl.obolibrary.org/obo/OBI_0000659", "http://purl.obolibrary.org/obo/BFO_0000050", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Study", "R14"),
    ("http://purl.obolibrary.org/obo/OBI_0000659", "http://purl.obolibrary.org/obo/OBI_0000293", "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C171258", "R15"),
    ("http://purl.obolibrary.org/obo/OBI_0000659", "http://purl.obolibrary.org/obo/OBI_0000299", "http://purl.obolibrary.org/obo/OBI_0100051", "R16"),
    ("http://purl.obolibrary.org/obo/OBI_0000659", "http://purl.obolibrary.org/obo/BFO_0000066", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Location", "R17"),
    ("http://purl.obolibrary.org/obo/OBI_0100051", "http://purl.obolibrary.org/obo/ENVO_01003004", "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C171258", "R18"),
    ("http://purl.obolibrary.org/obo/OBI_0100051", "http://purl.allotrope.org/ontologies/property#AFX_0000408", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Condition", "R19"),
    ("http://purl.obolibrary.org/obo/OBI_0000659", "http://purl.obolibrary.org/obo/OBI_0001950", "http://purl.obolibrary.org/obo/OBI_0000245", "R20"),
    ("http://purl.obolibrary.org/obo/OBI_0000070", "http://purl.obolibrary.org/obo/BFO_0000050", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Study", "R21"),
    ("http://purl.obolibrary.org/obo/OBI_0000070", "http://purl.obolibrary.org/obo/OBI_0000293", "http://purl.obolibrary.org/obo/OBI_0100051", "R22"),
    ("http://purl.obolibrary.org/obo/OBI_0000070", "https://spec.industrialontologies.org/ontology/construct/prescribedBy", "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11238-Substances/AnalyticalMethod", "R23"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Result", "http://purl.obolibrary.org/obo/IAO_0000136", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#QualityAttribute", "R24"),
    ("http://purl.obolibrary.org/obo/OBI_0000070", "http://purl.obolibrary.org/obo/OBI_0000299", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Result", "R25"),
    ("http://purl.obolibrary.org/obo/OBI_0000070", "http://purl.obolibrary.org/obo/OBI_0001950", "http://purl.obolibrary.org/obo/OBI_0000245", "R26"),
    ("http://purl.obolibrary.org/obo/OBI_0000070", "http://purl.obolibrary.org/obo/BFO_0000066", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Location", "R27"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Result", "http://purl.allotrope.org/ontologies/property#AFX_0001550", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Result", "R28"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Result", "http://purl.allotrope.org/ontologies/property#AFX_0002744", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Result", "R29"),
    ("http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C134021", "http://purl.obolibrary.org/obo/IAO_0000136", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Product", "R30"),
    ("http://purl.obolibrary.org/obo/OBI_0000338", "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11615-MedicinalProducts/evaluates", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Result", "R33"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Source", "http://purl.obolibrary.org/obo/IAO_0000136", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Study", "R37"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Source", "http://purl.obolibrary.org/obo/IAO_0000136", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#StudyProtocol", "R37"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Source", "http://purl.obolibrary.org/obo/IAO_0000136", "https://spec.pistoiaalliance.org/idmp/ontology/ISO/ISO11238-Substances/AnalyticalMethod", "R37"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Source", "http://purl.obolibrary.org/obo/IAO_0000136", "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C134021", "R37"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Source", "http://purl.obolibrary.org/obo/IAO_0000136", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Result", "R37"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Source", "http://purl.obolibrary.org/obo/IAO_0000136", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Product", "R38"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Study", "https://spec.industrialontologies.org/ontology/construct/prescribedBy", "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C134021", "R39"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Result", "http://purl.allotrope.org/ontologies/property#AFX_0001550", "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C134021", "R40"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#Result", "http://purl.allotrope.org/ontologies/property#AFX_0001550", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Criterion", "R40"),
    ("https://github.com/deepakkgeorge/cmc-stability-poc/ns#SourceAssertion", "http://purl.obolibrary.org/obo/IAO_0000136", "https://github.com/deepakkgeorge/cmc-stability-poc/ns#Result", ""),
]


def node_id(term):
    text = str(term)
    if text in REUSED:
        return REUSED[text][0]
    if text.startswith(NS):
        return text[len(NS):]
    raise ValueError(f"no diagram id for {term}")


def label_of(graph, term):
    text = str(term)
    if text in REUSED:
        return REUSED[text][1]
    labels = list(graph.objects(term, RDFS.label))
    if len(labels) != 1:
        raise ValueError(f"{term} has {len(labels)} labels")
    label = str(labels[0])
    if text in REUSED:
        return REUSED[text][1]
    return label


def inventory_of(graph, term):
    comments = list(graph.objects(term, RDFS.comment))
    if len(comments) != 1:
        raise ValueError(f"{term} has {len(comments)} comments")
    match = re.match(r"Inventory:\s*([^.]+)\.", str(comments[0]))
    if not match:
        return ""
    text = match.group(1).strip()
    if text == "none":
        return ""
    return text


def render(graph):
    project_classes = {term for term in graph.subjects(RDF.type, OWL.Class) if str(term).startswith(NS)}
    reused = {URIRef(iri) for iri in REUSED}
    properties = {
        term for term in graph.subjects(RDF.type, OWL.ObjectProperty) if str(term).startswith(NS)
    }

    edges = []
    subclass_edges = []
    drawn = set(project_classes)
    reused_and_parents = set(reused)
    for cls in project_classes:
        for parent in graph.objects(cls, RDFS.subClassOf):
            if parent not in project_classes and parent not in reused_and_parents:
                raise ValueError(f"{cls} parent is not a project or recorded external class: {parent}")
            drawn.add(parent)
            subclass_edges.append((node_id(cls), node_id(parent)))
    for prop in properties:
        domains = list(graph.objects(prop, RDFS.domain))
        ranges = list(graph.objects(prop, RDFS.range))
        if len(domains) != 1 or len(ranges) != 1:
            raise ValueError(f"{prop} needs exactly one domain and one range")
        if domains[0] not in project_classes and domains[0] not in reused_and_parents:
            raise ValueError(f"{prop} domain is not a project or reused class: {domains[0]}")
        if ranges[0] not in project_classes and ranges[0] not in reused_and_parents:
            raise ValueError(f"{prop} range is not a project or reused class: {ranges[0]}")
        drawn.add(domains[0])
        drawn.add(ranges[0])
        edges.append((node_id(domains[0]), label_of(graph, prop), node_id(ranges[0]), inventory_of(graph, prop)))
    for domain, prop, range_, inventory in INTENDED:
        domain_term, prop_term, range_term = URIRef(domain), URIRef(prop), URIRef(range_)
        if prop_term not in set(graph.subjects(RDF.type, OWL.ObjectProperty)):
            raise ValueError(f"{prop} is not declared as an object property")
        drawn.add(domain_term)
        drawn.add(range_term)
        edges.append((node_id(domain_term), label_of(graph, prop_term), node_id(range_term), inventory))

    lines = [
        "flowchart LR",
        "",
        "    %% Generated from ontology/cmc-stability-ontology.ttl",
        "    %% by scripts/render_conceptual_mermaid.py. Do not edit by hand.",
        "    %% Local cmc: classes have plain labels. Bracketed labels are external",
        "    %% classes used by their original IRI. Reused public properties are drawn",
        "    %% from the intended uses recorded for the diagram.",
        "    %% A dashed arrow is rdfs:subClassOf.",
        "",
    ]
    for cls in sorted(drawn, key=lambda term: label_of(graph, term)):
        lines.append(f'    {node_id(cls)}["{label_of(graph, cls)}"]')
    lines.append("")
    for src, label, dst, inventory in sorted(edges):
        if inventory:
            lines.append(f"    %% {inventory}")
        lines.append(f'    {src} -->|"{label}"| {dst}')
    for child, parent in sorted(subclass_edges):
        lines.append(f"    {child} -.-> {parent}")
    lines.append("")
    return "\n".join(lines)


def main():
    graph = Graph()
    graph.parse(TTL)
    OUT.write_text(render(graph), encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
