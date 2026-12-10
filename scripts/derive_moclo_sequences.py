"""Derive the CIDAR MoClo kit's sequences from the records that deposit them.

A storage plasmid's insert carries the fusion site its span begins at followed
by the part's own bases, so the leading four bases give the site and the rest
give the part. Variants of one part agree past those four bases, and a
destination vector's backbone is the body every vector built on that parent
shares, reached by cutting the vector at its two BsaI sites and keeping the
fragment the dropout cassette is not on.

Every claim this rests on is checked against the records first, and a
disagreement stops the run rather than reaching the kit.

The destination vectors are read from SBOL 3 Turtle converted from Addgene's
GenBank records.

    uv run python scripts/derive_moclo_sequences.py \
        src/build_planner/kits/moclo/cidar \
        src/build_planner/kits/moclo/sequences.py
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF
from sbol3 import SO_CIRCULAR

RDF_XML = f"{{{RDF}}}"
SBOL = "{http://sbols.org/v2#}"
SBOL3 = Namespace("http://sbols.org/v3#")
BSAI = "GGTCTC"
BSAI_REVERSE = "GAGACC"
EDAM_DNA = "https://identifiers.org/edam:format_1207"
SITES = "ABCDEFGH"

#: A collection entry: a part name, the span it occupies, and SynBioHub's own
#: numeric suffix, which is the part's Addgene number.
ENTRY = re.compile(r"^(?P<part>.+?)_(?P<span>[A-H][A-H])(?:_(?P<number>\d+))?$")

#: Where the collection and the kit name one part differently. A trailing "m"
#: marks the MoClo-modified part, and the kit lower-cases a coding sequence
#: where the collection repeats the protein's name.
KIT_NAMES = {
    "B0032m": "B0032",
    "B0033m": "B0033",
    "B0034m": "B0034",
    "E0030_YFP": "E0030_yfp",
    "E0040m_GFP": "E0040m_gfp",
    "E1010m_RFP": "E1010m_rfp",
    "eBFP2_eBFP2": "ebfp2",
}

#: The kit's name for the backbone each parent plasmid contributes.
BACKBONE_NAMES = {"pSB1A2": "dva_backbone_core", "pSB1K3": "dvk_backbone_core"}


class Disagreement(Exception):
    """The records do not support a claim this derivation rests on."""


def collection_inserts(path: Path) -> dict[str, dict[str, str]]:
    """Each part's sequenced span variants, as span -> elements."""
    tree = ElementTree.parse(path)
    sequences = {
        node.get(f"{RDF_XML}about"): node.findtext(f"{SBOL}elements") or ""
        for node in tree.iter(f"{SBOL}Sequence")
    }
    found: dict[str, dict[str, str]] = defaultdict(dict)
    for node in tree.iter(f"{SBOL}ComponentDefinition"):
        entry = ENTRY.match(node.findtext(f"{SBOL}displayId") or "")
        if entry is None:
            continue
        refs = (
            child.get(f"{RDF_XML}resource") for child in node.findall(f"{SBOL}sequence")
        )
        elements = next((sequences[ref] for ref in refs if sequences.get(ref)), "")
        if elements:
            found[entry["part"]][entry["span"]] = elements.upper()
    return dict(found)


def sites_and_bodies(
    inserts: dict[str, dict[str, str]],
) -> tuple[dict[str, str], dict[str, str]]:
    """The overhang each fusion site carries, and each part's body."""
    sites: dict[str, set[str]] = defaultdict(set)
    bodies: dict[str, set[str]] = defaultdict(set)
    for part, variants in inserts.items():
        for span, elements in variants.items():
            sites[span[0]].add(elements[:4])
            bodies[part].add(elements[4:])
    for site, overhangs in sorted(sites.items()):
        if len(overhangs) > 1:
            raise Disagreement(
                f"fusion site {site} reads as {', '.join(sorted(overhangs))}"
            )
    for part, found in sorted(bodies.items()):
        if len(found) > 1:
            raise Disagreement(
                f"{part} has {len(found)} bodies across its span variants"
            )
    return (
        {site: overhangs.pop() for site, overhangs in sites.items()},
        {part: found.pop() for part, found in bodies.items()},
    )


def vector_backbone(path: Path) -> tuple[str, str, str, str] | None:
    """A circular vector's parent, the site it closes on, that site's
    overhang, and the backbone's body.

    Two inward-pointing BsaI sites split the vector into the dropout cassette,
    which begins at the span's left site, and the backbone, which begins at
    its right one. A partial record holds no whole circle and yields nothing.

    The overhang a vector closes on is the only record of a site that never
    begins a span, so a site reached only at the end of a circle is read here.
    """
    graph = Graph().parse(path, format="turtle")
    components = list(graph.subjects(RDF.type, SBOL3.Component))
    if len(components) != 1:
        raise Disagreement(f"{path.name} must describe one SBOL 3 component")
    (component,) = components
    if (component, SBOL3.type, URIRef(SO_CIRCULAR)) not in graph:
        return None

    description = str(graph.value(component, SBOL3.description) or "")
    parent = re.search(r"based on (\w+)", description)
    span = re.search(r"\[([A-H]):[^:]+:([A-H])\]", description)
    if parent is None or span is None:
        raise Disagreement(f"{path.name} names no parent or no span")

    sequences = list(graph.objects(component, SBOL3.hasSequence))
    if len(sequences) != 1:
        raise Disagreement(f"{path.name} must link to one sequence")
    (sequence,) = sequences
    bases = graph.value(sequence, SBOL3.elements)
    if not isinstance(bases, Literal) or not bases:
        raise Disagreement(f"{path.name} has no sequence elements")
    elements = str(bases).upper()
    size = len(elements)
    forward = [at for at in range(size) if elements.startswith(BSAI, at)]
    reverse = [at for at in range(size) if elements.startswith(BSAI_REVERSE, at)]
    if len(forward) != 1 or len(reverse) != 1:
        raise Disagreement(
            f"{path.name} carries {len(forward)} forward and {len(reverse)} "
            "reverse BsaI sites, not one of each"
        )
    # Each site exposes its overhang one base past the recognition sequence,
    # and that overhang begins the fragment below it.
    first, second = sorted(((forward[0] + 7) % size, (reverse[0] - 5) % size))
    cassette, backbone = elements[first:second], elements[second:] + elements[:first]
    if len(cassette) > len(backbone):
        cassette, backbone = backbone, cassette
    if backbone[:4] != elements[second % size : second % size + 4] and not cassette:
        raise Disagreement(f"{path.name} splits into no two fragments")
    return parent[1], span[2], backbone[:4], backbone[4:]


def vector_sites_and_bodies(
    paths: list[Path],
) -> tuple[dict[str, str], dict[str, str]]:
    """The overhang each vector closes on, and each parent's backbone body."""
    sites: dict[str, set[str]] = defaultdict(set)
    found: dict[str, set[str]] = defaultdict(set)
    for path in paths:
        read = vector_backbone(path)
        if read is not None:
            parent, site, overhang, body = read
            sites[site].add(overhang)
            found[parent].add(body)
    for site, overhangs in sorted(sites.items()):
        if len(overhangs) > 1:
            raise Disagreement(
                f"the vectors closing on fusion site {site} open their "
                f"backbones on {', '.join(sorted(overhangs))}"
            )
    for parent, bodies in sorted(found.items()):
        if len(bodies) > 1:
            raise Disagreement(
                f"{parent} backbones disagree past their overhang: "
                f"{len(bodies)} distinct bodies"
            )
    return (
        {site: overhangs.pop() for site, overhangs in sites.items()},
        {
            BACKBONE_NAMES[parent]: bodies.pop()
            for parent, bodies in found.items()
            if parent in BACKBONE_NAMES
        },
    )


def merged(collection: dict[str, str], vectors: dict[str, str]) -> dict[str, str]:
    """The fusion sites both sources give, which must agree where they meet."""
    for site in sorted(set(collection) & set(vectors)):
        if collection[site] != vectors[site]:
            raise Disagreement(
                f"fusion site {site} opens spans as {collection[site]} but "
                f"closes vectors as {vectors[site]}"
            )
    return dict(sorted((vectors | collection).items()))


def wrapped(elements: str, width: int = 60, indent: str = " " * 8) -> str:
    return "\n".join(
        f'{indent}"{elements[at : at + width]}"'
        for at in range(0, len(elements), width)
    )


def render(sites: dict[str, str], bodies: dict[str, str]) -> str:
    entries = [(f"Fusion_Site_{site}", sites[site]) for site in sorted(sites)]
    entries += sorted(
        (KIT_NAMES.get(part, part), body) for part, body in bodies.items()
    )
    lines = [
        '"""The bases each CIDAR MoClo component carries.',
        "",
        "A fusion site carries the four-base overhang it joins on. Every other",
        "component carries its body: the bases that follow that overhang, which",
        "every span variant of the part shares. An assembly's sequence is its",
        "sites and bodies in order, so no part needs a variant per span.",
        "",
        "Generated by scripts/derive_moclo_sequences.py from the deposited",
        "records in src/build_planner/kits/moclo/cidar.",
        '"""',
        "",
        "from typing import Final",
        "",
        "from ...design import Sequence",
        "",
        f'EDAM_DNA: Final = "{EDAM_DNA}"',
        "",
        "__all__ = [",
        '    "EDAM_DNA",',
        *(f'    "{name}",' for name, _ in entries),
        "]",
    ]
    for name, elements in entries:
        lines += [
            "",
            "",
            f"{name}: Final = Sequence(",
            "    elements=(",
            wrapped(elements),
            "    ),",
            "    encoding=EDAM_DNA,",
            ")",
        ]
    return "\n".join(lines) + "\n"


def main() -> int:
    data, destination = Path(sys.argv[1]), Path(sys.argv[2])
    try:
        inserts = collection_inserts(next(data.glob("*_collection.xml")))
        sites, bodies = sites_and_bodies(inserts)
        closing, backbones = vector_sites_and_bodies(
            sorted(data.glob("addgene-plasmid-*.ttl"))
        )
        sites, bodies = merged(sites, closing), bodies | backbones
    except Disagreement as disagreement:
        print(f"The records disagree: {disagreement}", file=sys.stderr)
        return 1

    destination.write_text(render(sites, bodies))
    print(
        f"Wrote {destination}: {len(sites)} fusion sites, {len(bodies)} bodies, "
        f"{sum(map(len, sites.values())) + sum(map(len, bodies.values()))} bases"
    )
    absent = [site for site in SITES if site not in sites]
    if absent:
        print(
            f"No record gives fusion site {', '.join(absent)}. A site that "
            "never begins a span carries no overhang in the collection, so an "
            "assembly reaching it builds no sequence."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
