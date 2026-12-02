"""Write the conceptual Mermaid diagram from the RDFS Turtle model.

Run from the repository root:

    python3 scripts/render_conceptual_mermaid.py

The diagram is a projection. Parent properties that only exist so RDFS can
share a domain are omitted, because their specific subproperties are drawn.
A property whose range is not a project class is omitted for the same reason.
"""

import re
from pathlib import Path

from rdflib import RDF, RDFS, Graph

ROOT = Path(__file__).resolve().parent.parent
TTL = ROOT / "ontology" / "cmc_stability_conceptual.ttl"
OUT = ROOT / "conceptual_data_model" / "conceptual_data_model.mmd"
NS = "https://github.com/deepakkgeorge/cmc-stability-poc/ns#"


def local_name(term):
    text = str(term)
    if not text.startswith(NS):
        raise ValueError(f"not a project term: {term}")
    return text[len(NS):]


def label_of(graph, term):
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
    classes = {term for term in graph.subjects(RDF.type, RDFS.Class) if str(term).startswith(NS)}
    properties = {term for term in graph.subjects(RDF.type, RDF.Property) if str(term).startswith(NS)}
    parents = set()
    for prop in properties:
        for parent in graph.objects(prop, RDFS.subPropertyOf):
            if parent in properties:
                parents.add(parent)

    edges = []
    for prop in properties:
        if prop in parents:
            continue
        domains = list(graph.objects(prop, RDFS.domain))
        ranges = list(graph.objects(prop, RDFS.range))
        if len(domains) != 1 or len(ranges) != 1:
            raise ValueError(f"{prop} needs exactly one domain and one range")
        if domains[0] not in classes or ranges[0] not in classes:
            continue
        edges.append((local_name(domains[0]), label_of(graph, prop), local_name(ranges[0]), inventory_of(graph, prop)))

    subclass_edges = []
    for cls in classes:
        for parent in graph.objects(cls, RDFS.subClassOf):
            if parent in classes:
                subclass_edges.append((local_name(cls), local_name(parent)))

    lines = [
        "flowchart LR",
        "",
        "    %% Generated from ontology/cmc_stability_conceptual.ttl",
        "    %% by scripts/render_conceptual_mermaid.py. Do not edit by hand.",
        "    %% Project classes and the relations that connect them.",
        "    %% Dotted arrows are rdfs:subClassOf. A parent property with its own",
        "    %% subproperties is not drawn; the specific subproperty is.",
        "",
    ]
    for cls in sorted(classes, key=lambda term: label_of(graph, term)):
        lines.append(f'    {local_name(cls)}["{label_of(graph, cls)}"]')
    lines.append("")
    for src, dst in sorted(subclass_edges):
        lines.append(f'    {src} -.->|"subClassOf"| {dst}')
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
