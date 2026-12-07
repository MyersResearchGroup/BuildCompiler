"""Compile one assembly plan into robot bundles."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING

import sbol3
from lab import Protocol
from lab import compile as compile_protocol
from lab.compiler import Compilation
from lab.deck import (
    Carrier,
    Channel,
    Container,
    Deck,
    DeckLayout,
    DeckSite,
    HolderSite,
    Placement,
    Rail,
)
from lab.deck import (
    TipRack as DeckTipRack,
)
from lab.equipment import CarrierModel, LabwareModel, LiquidHandler, TipRackModel
from lab.experiments.cloning import BSAI, assembly_deck, build_assembly
from lab.experiments.cloning.types import Assembly as LabAssembly
from lab.labware import ContainerSpec, LabwareKind, LabwareSpec

from .catalog import PartKit
from .design import DesignComponent

if TYPE_CHECKING:
    from .planner import Assembly, Plan

_PLAN_NAMESPACE = "https://buildcompiler.local/plan"

_TARGET_DIRECTORY: dict[LiquidHandler | None, str] = {
    None: "Manual",
    LiquidHandler.OT2: "OT-2",
    LiquidHandler.FLEX: "Flex",
    LiquidHandler.STAR: "Hamilton STAR (PyLabRobot)",
}

_STAR_PLATE_MODEL = {
    LabwareKind.PLATE: LabwareModel.CORNING_96_360_UL,
    LabwareKind.PCR_PLATE: LabwareModel.AZENTA_96_PCR_200_UL,
    LabwareKind.CULTURE_PLATE: LabwareModel.AZENTA_96_PCR_200_UL,
}


@dataclass(frozen=True, slots=True, kw_only=True)
class PlannedProtocol:
    """A protocol and its optional deck, level, and declared assembly."""

    protocol: Protocol
    deck: Deck | None = None
    level: int | None = None
    assembly: LabAssembly | None = None


def compile_plan(plan: Plan, robot: LiquidHandler | None) -> tuple[Compilation, ...]:
    """Write one bundle for each assembly, or for protocols already on the plan."""
    entries = plan.protocols or tuple(
        _protocol(assembly, plan.catalog) for assembly in plan.assemblies
    )
    return _compile_entries(entries, plan.catalog, robot)


def _protocol(assembly: Assembly, catalog: PartKit | None) -> PlannedProtocol:
    product, backbone, parts = _materials(assembly, catalog)
    lab_assembly = LabAssembly(
        product=product,
        backbone=backbone,
        parts=parts,
        restriction_enzyme=BSAI,
    )
    name = assembly.product.name or "component"
    return PlannedProtocol(
        protocol=build_assembly(
            (lab_assembly,),
            name=f"Level {assembly.level} assembly of {name}",
        ),
        deck=assembly_deck(),
        level=assembly.level,
        assembly=lab_assembly,
    )


def _materials(
    assembly: Assembly, catalog: PartKit | None
) -> tuple[sbol3.Component, sbol3.Component, tuple[sbol3.Component, ...]]:
    used: set[str] = set()
    return (
        _lab_component(assembly.product, catalog, used),
        _lab_component(assembly.backbone, catalog, used),
        tuple(_lab_component(part, catalog, used) for part in assembly.parts),
    )


def _lab_component(
    node: DesignComponent, catalog: PartKit | None, used: set[str]
) -> sbol3.Component:
    identity = catalog.identities.get(node) if catalog is not None else None
    if identity is None:
        identity = node.identity
    if identity is None or identity in used:
        identity = _mint(node, used)
    else:
        used.add(identity)
    return sbol3.Component(
        identity,
        node.types or (sbol3.SBO_DNA,),
        roles=node.roles or None,
        name=node.name,
    )


def _mint(node: DesignComponent, used: set[str]) -> str:
    label = _slug(node.name)
    identity = f"{_PLAN_NAMESPACE}/{label}"
    suffix = 2
    while identity in used:
        identity = f"{_PLAN_NAMESPACE}/{label}_{suffix}"
        suffix += 1
    used.add(identity)
    return identity


def _slug(name: str | None) -> str:
    label = re.sub(r"[^A-Za-z0-9_]+", "_", name or "").strip("_")
    if not label or label[0].isdigit():
        return f"component_{label}" if label else "component"
    return label


def _compile_entries(
    entries: tuple[PlannedProtocol, ...],
    catalog: PartKit | None,
    robot: LiquidHandler | None,
) -> tuple[Compilation, ...]:
    compilations: list[Compilation] = []
    for entry in entries:
        if robot is None:
            compilations.append(
                compile_protocol(
                    entry.protocol,
                    to=_bundle_directory(catalog, entry.protocol.name, None),
                )
            )
            continue
        if entry.deck is None:
            raise ValueError(f"{entry.protocol.name} has no deck.")
        compilations.append(
            compile_protocol(
                entry.protocol,
                deck=_deck_for(entry.deck, robot),
                liquid_handler=robot,
                to=_bundle_directory(catalog, entry.protocol.name, robot),
            )
        )
    return tuple(compilations)


def _bundle_directory(
    catalog: PartKit | None, protocol_name: str, handler: LiquidHandler | None
) -> Path:
    """One directory per kit, protocol, and target."""
    configured = os.environ.get("LAB_HOME")
    root = Path(configured).expanduser() if configured else Path.home() / ".lab"
    segments = [_segment(protocol_name), _segment(_TARGET_DIRECTORY[handler])]
    if catalog is not None and catalog.name:
        segments.insert(0, _segment(catalog.name))
    return root.joinpath(*segments)


def _segment(value: str) -> str:
    cleaned = value.replace("/", "_").replace("\\", "_").replace("\x00", "").strip()
    if cleaned in {"", ".", ".."}:
        raise ValueError("A compilation directory needs a protocol and target name.")
    return cleaned


def _deck_for(deck: Deck, liquid_handler: LiquidHandler) -> Deck:
    """Keep the logical deck, and describe a STAR layout when the preset cannot."""
    if liquid_handler is not LiquidHandler.STAR or deck.layout_for(LiquidHandler.STAR):
        return deck
    if deck.layouts or _star_preset_covers(deck):
        return deck
    return _star_thermal_deck(deck)


def _star_preset_covers(deck: Deck) -> bool:
    return all(
        isinstance(container, Container)
        and container.site in (DeckSite.PLATES, DeckSite.MORE_PLATES)
        and container.labware.kind in (LabwareKind.PLATE, LabwareKind.PCR_PLATE)
        for container in deck.containers
    )


def _is_thermal(container: ContainerSpec) -> bool:
    if container.labware.kind is LabwareKind.COLD_BLOCK:
        return True
    return isinstance(container, Container) and container.site in (
        DeckSite.TEMPERATURE_MODULE,
        DeckSite.THERMOCYCLER,
    )


def _star_spec(spec: LabwareSpec) -> LabwareSpec:
    """Address a cold block by its well names on an SBS plate."""
    if spec.kind is not LabwareKind.COLD_BLOCK:
        return spec
    return LabwareSpec(
        kind=LabwareKind.PLATE,
        rows=spec.rows,
        columns=spec.columns,
        capacity_ul=spec.capacity_ul,
    )


def _star_thermal_deck(deck: Deck) -> Deck:
    if len(deck.containers) > 10:
        raise ValueError("The STAR plate carrier preset holds at most ten plates.")
    containers: list[ContainerSpec] = []
    placements: list[Placement] = []
    thermal: list[str] = []
    for index, container in enumerate(deck.containers):
        spec = _star_spec(container.labware)
        model = _STAR_PLATE_MODEL.get(spec.kind)
        if model is None:
            raise ValueError(
                f"{container.id} has no STAR placement for {container.labware.kind.value}."
            )
        containers.append(ContainerSpec(id=container.id, labware=spec))
        carrier = "plate_carrier" if index < 5 else "overflow_carrier"
        placements.append(
            Placement(
                container=container.id,
                model=model,
                location=HolderSite(carrier, index % 5),
            )
        )
        if _is_thermal(container):
            thermal.append(container.id)
    carriers = [
        Carrier(id="tip_carrier", model=CarrierModel.HAMILTON_TIP_5, location=Rail(3)),
        Carrier(
            id="plate_carrier", model=CarrierModel.HAMILTON_PLATE_5, location=Rail(15)
        ),
    ]
    if len(deck.containers) > 5:
        carriers.append(
            Carrier(
                id="overflow_carrier",
                model=CarrierModel.HAMILTON_PLATE_5,
                location=Rail(30),
            )
        )
    layout = DeckLayout(
        liquid_handler=LiquidHandler.STAR,
        placements=tuple(placements),
        carriers=tuple(carriers),
        tip_racks=(
            DeckTipRack(
                id="tips",
                model=TipRackModel.HAMILTON_50_UL,
                location=HolderSite("tip_carrier", 0),
            ),
        ),
        channels=(
            Channel(
                index=0,
                min_volume_ul=Decimal(1),
                max_volume_ul=Decimal(50),
                tip_racks=("tips",),
            ),
        ),
        external_thermal_resources=tuple(thermal),
    )
    return Deck(containers=tuple(containers), layouts=(layout,))
