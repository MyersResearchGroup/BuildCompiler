"""The plasmids a plan builds.

An assembly closes its parts into an acceptor, and what comes off the bench
is a circular plasmid. These records are that plasmid: the parts the design
puts in, in the order the design puts them, and the backbone they close into.

A plasmid carries a sequence only when every input to it has one. The shipped
kits describe their parts by name and role without elements, so a plasmid
built from them is a structure; a design whose parts carry sequences yields a
plasmid whose sequence is theirs in order. Nothing here invents a junction
between two parts, so a kit whose assembly adds one, as a fusion site, must
place that site in the design for it to appear in the sequence.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import TYPE_CHECKING

from .design import (
    DesignComponent,
    Feature,
    Plasmid,
    Sequence,
    is_vector,
)

if TYPE_CHECKING:
    from .planner import Assembly, Plan

__all__ = [
    "backbone_of",
    "built_plasmid",
    "inserts_of",
    "plan_plasmids",
    "plasmid_markers",
]

_CIRCULAR = (
    "https://identifiers.org/SBO:0000251",
    "https://identifiers.org/SO:0000988",
)
_ENGINEERED_PLASMID = ("https://identifiers.org/SO:0000637",)


def built_plasmid(assembly: Assembly, name: str | None = None) -> Plasmid:
    """The plasmid one assembly builds.

    The parts come first, in the order the assembly received them, and the
    backbone last, which is how the shipped kits record a plasmid. A circular
    molecule has no first feature, so the record declares no precedence.
    """
    inserts = tuple(Feature(part=part) for part in assembly.parts)
    backbone = Feature(part=assembly.backbone)
    product = assembly.product
    return Plasmid(
        name=name if name is not None else product.name,
        types=_CIRCULAR,
        roles=_ENGINEERED_PLASMID,
        features=(*inserts, backbone),
        sequences=_joined(assembly.parts, assembly.backbone),
        display_id=product.display_id,
        constraints=(),
    )


def plan_plasmids(plan: Plan) -> tuple[Plasmid, ...]:
    """The plasmid each assembly in a plan builds, lowest level first.

    A plan with no assemblies builds nothing: its objective is already held.
    """
    return tuple(built_plasmid(assembly) for assembly in plan.assemblies)


def _joined(
    parts: Iterable[DesignComponent], backbone: DesignComponent
) -> tuple[Sequence, ...]:
    """Join the inputs' elements, or none when any input has no sequence."""
    inputs = (*parts, backbone)
    elements: list[str] = []
    encodings: set[str] = set()
    for item in inputs:
        sequence = _sole(item)
        if sequence is None or not sequence.elements:
            return ()
        elements.append(sequence.elements)
        if sequence.encoding:
            encodings.add(sequence.encoding)
    if len(encodings) > 1:
        return ()
    return (
        Sequence(
            elements="".join(elements),
            encoding=next(iter(encodings), None),
        ),
    )


def _sole(item: DesignComponent) -> Sequence | None:
    return item.sequences[0] if len(item.sequences) == 1 else None


def backbone_of(plasmid: Plasmid) -> DesignComponent | None:
    """The vector this plasmid closed into."""
    for feature in plasmid.features:
        if feature.part is not None and is_vector(feature.part):
            return feature.part
    return None


def inserts_of(plasmid: Plasmid) -> tuple[DesignComponent, ...]:
    """What this plasmid carries, apart from the vector it closed into."""
    return tuple(
        feature.part
        for feature in plasmid.features
        if feature.part is not None and not is_vector(feature.part)
    )


def plasmid_markers(
    plasmids: Iterable[Plasmid], resistances: Mapping[DesignComponent, str]
) -> dict[Plasmid, str]:
    """The antibiotic each plasmid selects for, from its backbone's marker."""
    markers: dict[Plasmid, str] = {}
    for plasmid in plasmids:
        backbone = backbone_of(plasmid)
        marker = resistances.get(backbone) if backbone is not None else None
        if marker is not None:
            markers[plasmid] = marker
    return markers
