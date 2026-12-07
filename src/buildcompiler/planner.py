"""Resolve objectives against inventory and plan Golden Gate assemblies.

A part names a role and a catalog name. Planning realizes that part in a kit
from the inventory, then checks that each stock amount covers every placement.
"""

from __future__ import annotations

import os
import re
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from pathlib import Path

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
from lab.experiments.cloning.types import Assembly
from lab.labware import ContainerSpec, LabwareKind, LabwareSpec

from .design import (
    Component,
    Implementation,
    Inventory,
    Occurrence,
    PartKit,
    Plasmid,
)

__all__ = [
    "BuildPlan",
    "BuildPlanner",
    "Evidence",
    "IssueKind",
    "OccurrencePath",
    "PlannedProtocol",
    "PlanningIssue",
    "PlanningResult",
    "UnresolvedBuild",
]

OccurrencePath = tuple[Occurrence[Component], ...]


class IssueKind(StrEnum):
    MISSING_OBJECTIVE_RECORD = "missing_objective_record"
    MISSING_COMPONENT = "missing_component"
    CYCLIC_REFERENCE = "cyclic_reference"
    UNAVAILABLE_PART = "unavailable_part"


@dataclass(frozen=True, slots=True, kw_only=True)
class Evidence:
    component: Component
    path: OccurrencePath
    in_kit: bool
    implementations: tuple[Implementation, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class PlanningIssue:
    kind: IssueKind
    path: OccurrencePath
    message: str


@dataclass(frozen=True, slots=True, kw_only=True)
class PlannedProtocol:
    """A protocol and its optional deck, level, and declared assembly."""

    protocol: Protocol
    deck: Deck | None = None
    level: int | None = None
    assembly: Assembly | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class BuildPlan:
    objective: Component
    kit: PartKit | None = None
    evidence: tuple[Evidence, ...] = ()
    protocols: tuple[PlannedProtocol, ...] = ()

    def compile(self, liquid_handler: LiquidHandler | None) -> tuple[Compilation, ...]:
        """Write one bundle for each protocol in this plan.

        A liquid handler selects that robot. None writes the manual worksheet.
        """
        compilations: list[Compilation] = []
        for entry in self.protocols:
            if liquid_handler is None:
                compilations.append(
                    compile_protocol(
                        entry.protocol,
                        to=_bundle_directory(self.kit, entry.protocol.name, None),
                    )
                )
                continue
            if entry.deck is None:
                raise ValueError(f"{entry.protocol.name} has no deck.")
            compilations.append(
                compile_protocol(
                    entry.protocol,
                    deck=_deck_for(entry.deck, liquid_handler),
                    liquid_handler=liquid_handler,
                    to=_bundle_directory(self.kit, entry.protocol.name, liquid_handler),
                )
            )
        return tuple(compilations)


@dataclass(frozen=True, slots=True, kw_only=True)
class UnresolvedBuild:
    objective: Component
    kit: PartKit | None = None
    issues: tuple[PlanningIssue, ...]
    evidence: tuple[Evidence, ...] = ()


PlanningResult = BuildPlan | UnresolvedBuild


@dataclass(frozen=True, slots=True)
class BuildPlanner:
    inventory: Inventory

    def plan(self, objective: Component) -> PlanningResult:
        """Compile the objective onto a kit from the inventory."""
        implementations: dict[Component, list[Implementation]] = defaultdict(list)
        for record in self.inventory.implementations:
            if record.component is not None:
                implementations[record.component].append(record)

        existing = tuple(implementations.get(objective, ()))
        if existing:
            return BuildPlan(
                objective=objective,
                evidence=(
                    Evidence(
                        component=objective,
                        path=(),
                        in_kit=False,
                        implementations=existing,
                    ),
                ),
            )

        if not self.inventory.kits:
            return self._compile(objective, None, implementations)

        selected: PlanningResult | None = None
        for kit in self.inventory.kits:
            selected = self._compile(objective, kit, implementations)
            if isinstance(selected, BuildPlan):
                return selected
            if _has_structural_issue(selected):
                return selected
        if selected is None:
            return self._compile(objective, None, implementations)
        return selected

    def _compile(
        self,
        objective: Component,
        kit: PartKit | None,
        implementations: Mapping[Component, list[Implementation]],
    ) -> PlanningResult:
        kit_components: set[Component] = set() if kit is None else set(kit.components)
        issues = [
            PlanningIssue(
                kind=IssueKind.MISSING_OBJECTIVE_RECORD,
                path=(),
                message="Inventory has no implementation record for this objective.",
            )
        ]
        evidence: list[Evidence] = []
        if objective in kit_components:
            evidence.append(
                Evidence(component=objective, path=(), in_kit=True, implementations=())
            )

        # Ancestors are local to each path so shared definitions keep every occurrence.
        pending: list[
            tuple[Occurrence[Component], OccurrencePath, frozenset[Component]]
        ] = [
            (occurrence, (), frozenset((objective,)))
            for occurrence in reversed(objective.occurrences)
        ]
        while pending:
            occurrence, parent_path, ancestors = pending.pop()
            path = (*parent_path, occurrence)
            component = occurrence.component
            if component is None:
                issues.append(
                    PlanningIssue(
                        kind=IssueKind.MISSING_COMPONENT,
                        path=path,
                        message="This occurrence has no component definition.",
                    )
                )
                continue
            if component in ancestors:
                issues.append(
                    PlanningIssue(
                        kind=IssueKind.CYCLIC_REFERENCE,
                        path=path,
                        message="This occurrence references an ancestor definition.",
                    )
                )
                continue

            in_kit = component in kit_components
            records = tuple(implementations.get(component, ()))
            if in_kit or records:
                evidence.append(
                    Evidence(
                        component=component,
                        path=path,
                        in_kit=in_kit,
                        implementations=records,
                    )
                )
            child_ancestors = ancestors | {component}
            pending.extend(
                (child, path, child_ancestors)
                for child in reversed(component.occurrences)
            )

        structural = any(
            issue.kind is not IssueKind.MISSING_OBJECTIVE_RECORD for issue in issues
        )
        if kit is None or structural:
            if kit is None and not structural:
                issues.append(
                    PlanningIssue(
                        kind=IssueKind.UNAVAILABLE_PART,
                        path=(),
                        message="No part kit is on hand.",
                    )
                )
            return UnresolvedBuild(
                objective=objective,
                kit=kit,
                issues=tuple(issues),
                evidence=tuple(evidence),
            )
        supply_issues: list[PlanningIssue] = []
        protocols = _plan_protocols(
            objective,
            kit,
            implementations,
            kit_components,
            self.inventory,
            supply_issues,
        )
        if protocols is None:
            return UnresolvedBuild(
                objective=objective,
                kit=kit,
                issues=tuple(issues) + tuple(supply_issues),
                evidence=tuple(evidence),
            )
        return BuildPlan(
            objective=objective,
            kit=kit,
            evidence=tuple(evidence),
            protocols=protocols,
        )


_VECTOR_ROLE = "https://identifiers.org/SO:0000755"
_PLASMID_ROLES = frozenset(
    {
        "https://identifiers.org/SO:0000155",
        "https://identifiers.org/SO:0000637",
    }
)
_PLAN_NAMESPACE = "https://buildcompiler.local/plan"


def _has_structural_issue(result: UnresolvedBuild) -> bool:
    return any(
        issue.kind is not IssueKind.MISSING_OBJECTIVE_RECORD
        and issue.kind is not IssueKind.UNAVAILABLE_PART
        for issue in result.issues
    )


def _plan_protocols(
    objective: Component,
    kit: PartKit,
    implementations: Mapping[Component, list[Implementation]],
    kit_components: set[Component],
    inventory: Inventory,
    supply_issues: list[PlanningIssue],
) -> tuple[PlannedProtocol, ...] | None:
    """Plan one Golden Gate protocol for each composite that still has to be built."""
    acceptors = _acceptors(kit)
    materials: dict[Component, sbol3.Component] = {}
    identities: set[str] = set()
    levels: dict[Component, int] = {}
    planned: list[tuple[int, Assembly]] = []
    inputs: dict[Component, Component] = {}
    uses: dict[Component, int] = defaultdict(int)
    first_path: dict[Component, OccurrencePath] = {}
    unresolved_products: set[Component] = set()
    limits = _stock_limits(inventory)
    kit_on_hand = _kit_on_hand(inventory, kit)

    def note_use(concrete: Component, path: OccurrencePath) -> None:
        uses[concrete] += 1
        first_path.setdefault(concrete, path)

    def resolve(
        component: Component,
        ancestors: frozenset[Component],
        path: OccurrencePath,
    ) -> sbol3.Component | None:
        realized = inputs.get(component)
        if realized is not None:
            note_use(realized, path)
            return materials[realized]
        cached = materials.get(component)
        if cached is not None:
            return cached
        if component in unresolved_products or component in ancestors:
            return None
        if component is not objective:
            concrete = _input_part(
                component, kit, kit_components, implementations, supply_issues, path
            )
            if concrete is not None:
                inputs[component] = concrete
                note_use(concrete, path)
                return _material(concrete, materials, identities)
            if _is_leaf(component):
                return None

        children: list[sbol3.Component] = []
        child_levels: list[int] = []
        failed = False
        for occurrence in component.occurrences:
            child = occurrence.component
            if child is None:
                failed = True
                continue
            resolved = resolve(child, ancestors | {component}, (*path, occurrence))
            if resolved is None:
                failed = True
                continue
            children.append(resolved)
            child_levels.append(levels.get(child, 0))
        if failed or not children:
            unresolved_products.add(component)
            return None
        level = 1 + max(child_levels)
        backbone, parts, acceptor = _split_backbone(
            component, children, level, acceptors, materials, identities
        )
        if acceptor is not None:
            note_use(acceptor, path)
        if backbone is None or not parts:
            if backbone is None:
                label = component.name or "This assembly"
                supply_issues.append(
                    PlanningIssue(
                        kind=IssueKind.UNAVAILABLE_PART,
                        path=path,
                        message=f"{label} has no backbone on hand.",
                    )
                )
            unresolved_products.add(component)
            return None
        product = _material(component, materials, identities)
        planned.append(
            (
                level,
                Assembly(
                    product=product,
                    backbone=backbone,
                    parts=parts,
                    restriction_enzyme=BSAI,
                ),
            )
        )
        levels[component] = level
        return product

    objective_material = resolve(objective, frozenset(), ())
    supply_issues.extend(
        _shortage_issues(
            uses,
            first_path,
            limits,
            implementations,
            kit_on_hand,
            kit_components,
        )
    )
    if objective_material is None or supply_issues:
        return None
    return tuple(
        PlannedProtocol(
            protocol=build_assembly(
                (assembly,),
                name=(
                    f"Level {level} assembly of {assembly.product.name or 'component'}"
                ),
            ),
            deck=assembly_deck(),
            level=level,
            assembly=assembly,
        )
        for level, assembly in sorted(planned, key=lambda item: item[0])
    )


def _input_part(
    component: Component,
    kit: PartKit,
    kit_components: set[Component],
    implementations: Mapping[Component, list[Implementation]],
    supply_issues: list[PlanningIssue],
    path: OccurrencePath,
) -> Component | None:
    """Return the kit part or recorded component that supplies this definition."""
    if component in kit_components or implementations.get(component):
        return component
    if not _is_leaf(component):
        return None
    concrete = _match_part(component, kit)
    if concrete is None:
        label = component.name or "this part"
        supply_issues.append(
            PlanningIssue(
                kind=IssueKind.UNAVAILABLE_PART,
                path=path,
                message=f"No part in this kit matches {label}.",
            )
        )
    return concrete


def _is_leaf(component: Component) -> bool:
    return not component.occurrences


def _match_part(part: Component, kit: PartKit) -> Component | None:
    """Return the first kit member that fits this part.

    A name has to match when the part has one. A role has to overlap when the
    part has any. The part needs a name or a role.
    """
    if part.name is None and not part.roles:
        return None
    for member in kit.components:
        if part.name is not None and member.name != part.name:
            continue
        if part.roles and set(part.roles).isdisjoint(member.roles):
            continue
        return member
    return None


def _stock_limits(inventory: Inventory) -> dict[Component, int]:
    limits: dict[Component, int] = {}
    for stock in inventory.stocks:
        limits[stock.component] = limits.get(stock.component, 0) + stock.amount
    return limits


def _kit_on_hand(inventory: Inventory, kit: PartKit) -> bool:
    """A kit is on hand when inventory records that kit object."""
    return any(item is kit for item in inventory.kits)


def _amount_on_hand(
    component: Component,
    limits: Mapping[Component, int],
    implementations: Mapping[Component, list[Implementation]],
    kit_on_hand: bool,
    kit_components: set[Component],
) -> int | None:
    """The counted stock, or None when inventory does not limit this component.

    A stock record is the amount left. Otherwise a kit on hand supplies its
    members, and an implementation record supplies that component.
    """
    if component in limits:
        return limits[component]
    if implementations.get(component):
        return None
    if kit_on_hand and component in kit_components:
        return None
    return 0


def _shortage_issues(
    uses: Mapping[Component, int],
    first_path: Mapping[Component, OccurrencePath],
    limits: Mapping[Component, int],
    implementations: Mapping[Component, list[Implementation]],
    kit_on_hand: bool,
    kit_components: set[Component],
) -> tuple[PlanningIssue, ...]:
    issues: list[PlanningIssue] = []
    for component, count in uses.items():
        available = _amount_on_hand(
            component, limits, implementations, kit_on_hand, kit_components
        )
        if available is None or count <= available:
            continue
        name = component.name or "this part"
        issues.append(
            PlanningIssue(
                kind=IssueKind.UNAVAILABLE_PART,
                path=first_path.get(component, ()),
                message=f"Inventory has {available} of {name} and this plan uses {count}.",
            )
        )
    return tuple(issues)


def _split_backbone(
    component: Component,
    children: list[sbol3.Component],
    level: int,
    acceptors: tuple[Component, ...],
    materials: dict[Component, sbol3.Component],
    identities: set[str],
) -> tuple[sbol3.Component | None, tuple[sbol3.Component, ...], Component | None]:
    backbone_at = _authored_backbone(component)
    if backbone_at is None:
        if not acceptors:
            return None, (), None
        acceptor = acceptors[min(level, len(acceptors)) - 1]
        return _material(acceptor, materials, identities), tuple(children), acceptor
    backbone = children[backbone_at]
    parts = tuple(child for index, child in enumerate(children) if index != backbone_at)
    return backbone, parts, None


def _authored_backbone(component: Component) -> int | None:
    """Prefer a vector-role child, then the first plasmid child."""
    plasmid_at = None
    for index, occurrence in enumerate(component.occurrences):
        child = occurrence.component
        if child is None:
            continue
        if _VECTOR_ROLE in child.roles:
            return index
        if plasmid_at is None and _is_plasmid(child):
            plasmid_at = index
    return plasmid_at


def _acceptors(kit: PartKit) -> tuple[Component, ...]:
    """Vector-role kit members, or the kit plasmids when none are declared."""
    vectors = tuple(
        component for component in kit.components if _VECTOR_ROLE in component.roles
    )
    if vectors:
        return vectors
    return kit.plasmids


def _is_plasmid(component: Component) -> bool:
    return isinstance(component, Plasmid) or bool(
        _PLASMID_ROLES.intersection(component.roles)
    )


def _material(
    component: Component,
    materials: dict[Component, sbol3.Component],
    identities: set[str],
) -> sbol3.Component:
    cached = materials.get(component)
    if cached is not None:
        return cached
    label = _slug(component.name)
    identity = f"{_PLAN_NAMESPACE}/{label}"
    suffix = 2
    while identity in identities:
        identity = f"{_PLAN_NAMESPACE}/{label}_{suffix}"
        suffix += 1
    identities.add(identity)
    material = sbol3.Component(
        identity,
        component.types or (sbol3.SBO_DNA,),
        roles=component.roles or None,
        name=component.name,
    )
    materials[component] = material
    return material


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


def _bundle_directory(
    kit: PartKit | None, protocol_name: str, handler: LiquidHandler | None
) -> Path:
    """One directory per kit, protocol, and target."""
    configured = os.environ.get("LAB_HOME")
    root = Path(configured).expanduser() if configured else Path.home() / ".lab"
    segments = [_segment(protocol_name), _segment(_TARGET_DIRECTORY[handler])]
    if kit is not None and kit.name:
        segments.insert(0, _segment(kit.name))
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


def _slug(name: str | None) -> str:
    label = re.sub(r"[^A-Za-z0-9_]+", "_", name or "").strip("_")
    if not label or label[0].isdigit():
        return f"component_{label}" if label else "component"
    return label
