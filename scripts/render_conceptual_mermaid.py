"""Write the conceptual Mermaid diagram from the RDFS Turtle model.

Run from the repository root:

    python3 scripts/render_conceptual_mermaid.py

The diagram is a projection. Parent properties that only exist so RDFS can
share a meaning are omitted, because their specific subproperties are drawn.
A property whose domain or range is rdfs:Resource is omitted for the same reason.

Accepted external classes are not redeclared in the Turtle file. Their diagram
labels are the preferred labels from the November 2026 review, shown here only.
"""

import re
from pathlib import Path

from rdflib import RDF, RDFS, Graph, URIRef

ROOT = Path(__file__).resolve().parent.parent
TTL = ROOT / "ontology" / "cmc_stability_conceptual.ttl"
OUT = ROOT / "conceptual_data_model" / "conceptual_data_model.mmd"
NS = "https://github.com/deepakkgeorge/cmc-stability-poc/ns#"
RESOURCE = URIRef("http://www.w3.org/2000/01/rdf-schema#Resource")

# Preferred labels from the ontology review. Not written back as triples.
REUSED = {
    "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C45306": ("NCIt_C45306", "Substance [NCIt C45306]"),
    "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C171258": ("NCIt_C171258", "Batch Product [NCIt C171258]"),
    "http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C134021": ("NCIt_C134021", "Drug Product Specification [NCIt C134021]"),
    "http://purl.obolibrary.org/obo/OBI_0000245": ("OBI_0000245", "organization [OBI]"),
    "http://purl.obolibrary.org/obo/OBI_0100051": ("OBI_0100051", "specimen [OBI]"),
    "http://purl.obolibrary.org/obo/OBI_0000659": ("OBI_0000659", "specimen collection process [OBI]"),
    "http://purl.obolibrary.org/obo/OBI_0000070": ("OBI_0000070", "assay [OBI]"),
    "http://purl.obolibrary.org/obo/OBI_0000338": ("OBI_0000338", "drawing a conclusion based on data [OBI]"),
}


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
    return str(labels[0])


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
    project_classes = {term for term in graph.subjects(RDF.type, RDFS.Class) if str(term).startswith(NS)}
    reused = {URIRef(iri) for iri in REUSED}
    properties = {term for term in graph.subjects(RDF.type, RDF.Property) if str(term).startswith(NS)}
    parents = set()
    for prop in properties:
        for parent in graph.objects(prop, RDFS.subPropertyOf):
            if parent in properties:
                parents.add(parent)

    edges = []
    drawn = set(project_classes)
    for prop in properties:
        if prop in parents:
            continue
        domains = list(graph.objects(prop, RDFS.domain))
        ranges = list(graph.objects(prop, RDFS.range))
        if len(domains) != 1 or len(ranges) != 1:
            raise ValueError(f"{prop} needs exactly one domain and one range")
        if domains[0] == RESOURCE or ranges[0] == RESOURCE:
            continue
        if domains[0] not in project_classes and domains[0] not in reused:
            raise ValueError(f"{prop} domain is not a project or reused class: {domains[0]}")
        if ranges[0] not in project_classes and ranges[0] not in reused:
            raise ValueError(f"{prop} range is not a project or reused class: {ranges[0]}")
        drawn.add(domains[0])
        drawn.add(ranges[0])
        edges.append((node_id(domains[0]), label_of(graph, prop), node_id(ranges[0]), inventory_of(graph, prop)))

    lines = [
        "flowchart LR",
        "",
        "    %% Generated from ontology/cmc_stability_conceptual.ttl",
        "    %% by scripts/render_conceptual_mermaid.py. Do not edit by hand.",
        "    %% Local cmc: classes have plain labels. Bracketed labels are external",
        "    %% classes used by their original IRI. A parent property with its own",
        "    %% subproperties is not drawn; the specific subproperty is.",
        "",
    ]
    for cls in sorted(drawn, key=lambda term: label_of(graph, term)):
        lines.append(f'    {node_id(cls)}["{label_of(graph, cls)}"]')
    lines.append("")
    for src, label, dst, inventory in sorted(edges):
        if inventory:
            lines.append(f"    %% {inventory}")
        lines.append(f'    {src} -->|"{label}"| {dst}')
    lines.append("")
    return "\n".join(lines)


def main():
    graph = Graph()
    graph.parse(TTL)
    OUT.write_text(render(graph), encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
