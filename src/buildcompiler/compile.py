"""Compile one assembly plan into robot bundles."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from itertools import count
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
from lab.experiments.cloning.addresses import uri_name
from lab.experiments.cloning.types import Assembly as LabAssembly
from lab.labware import ContainerSpec, LabwareKind, LabwareSpec

from .catalog import ComponentKey, PartKit, component_key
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
    """Lower the plan and write one bundle for each assembly."""
    aliases = plan.identities
    materials = plan_materials(plan, aliases)
    entries = tuple(
        assembly_protocol(assembly, aliases, materials) for assembly in plan.assemblies
    )
    return compile_protocols(entries, robot, catalog=plan.catalog)


def assembly_protocol(
    assembly: Assembly,
    aliases: Mapping[DesignComponent, str],
    materials: Mapping[ComponentKey, sbol3.Component],
) -> PlannedProtocol:
    lab_assembly = LabAssembly(
        product=materials[component_key(assembly.product, aliases)],
        backbone=materials[component_key(assembly.backbone, aliases)],
        parts=tuple(materials[component_key(part, aliases)] for part in assembly.parts),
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


def plan_materials(
    plan: Plan, aliases: Mapping[DesignComponent, str]
) -> dict[ComponentKey, sbol3.Component]:
    """Assign one SBOL component per material for the full plan."""
    nodes: dict[ComponentKey, DesignComponent] = {}
    for assembly in plan.assemblies:
        for node in (assembly.product, assembly.backbone, *assembly.parts):
            nodes.setdefault(component_key(node, aliases), node)

    reserved = {uri_name(key) for key in nodes if isinstance(key, str)}
    numbers = count(1)
    result: dict[ComponentKey, sbol3.Component] = {}
    for key, node in nodes.items():
        if isinstance(key, str):
            identity = key
        else:
            label = f"material_{next(numbers)}"
            while label in reserved:
                label = f"material_{next(numbers)}"
            identity = f"{_PLAN_NAMESPACE}/{label}"
        result[key] = sbol3.Component(
            identity,
            node.types or (sbol3.SBO_DNA,),
            roles=node.roles or None,
            name=node.name,
        )
    return result


def compile_protocols(
    entries: tuple[PlannedProtocol, ...],
    robot: LiquidHandler | None,
    *,
    catalog: PartKit | None = None,
) -> tuple[Compilation, ...]:
    """Write bundles for protocols that already have their decks assigned."""
    names = bundle_names(entries)
    compilations: list[Compilation] = []
    for entry, name in zip(entries, names, strict=True):
        directory = _bundle_directory(catalog, name, robot)
        if robot is None:
            compilations.append(compile_protocol(entry.protocol, to=directory))
            continue
        if entry.deck is None:
            raise ValueError(f"{entry.protocol.name} has no deck.")
        compilations.append(
            compile_protocol(
                entry.protocol,
                deck=_deck_for(entry.deck, robot),
                liquid_handler=robot,
                to=directory,
            )
        )
    return tuple(compilations)


def bundle_names(entries: tuple[PlannedProtocol, ...]) -> tuple[str, ...]:
    names = tuple(_segment(entry.protocol.name) for entry in entries)
    reserved = {name.casefold() for name in names}
    used: set[str] = set()
    unique: list[str] = []
    for name in names:
        candidate = name
        suffix = 2
        if candidate.casefold() in used:
            candidate = f"{name} ({suffix})"
            while candidate.casefold() in used or candidate.casefold() in reserved:
                suffix += 1
                candidate = f"{name} ({suffix})"
        used.add(candidate.casefold())
        unique.append(candidate)
    return tuple(unique)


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
