"""Resolve an objective against a bench inventory and plan assembly levels."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum

from lab.compiler import Compilation
from lab.equipment import LiquidHandler

from .catalog import ComponentKey, PartKit, component_key
from .compile import PlannedProtocol, compile_plan
from .design import (
    DesignComponent,
    Feature,
    Order,
    Part,
    Plasmid,
    is_plasmid_role,
    is_vector,
    role_accession,
)
from .inventory import Inventory
from .products import built_plasmid, plan_plasmids

__all__ = [
    "Assembly",
    "BuildPlanner",
    "Issue",
    "IssueKind",
    "Plan",
    "PlanError",
    "PlannedProtocol",
]


class IssueKind(StrEnum):
    MISSING_PART = "missing_part"
    MISSING_BACKBONE = "missing_backbone"
    SHORT_STOCK = "short_stock"
    MISSING_COMPONENT = "missing_component"
    CYCLIC = "cyclic"
    UNORDERED = "unordered"
    AMBIGUOUS_PART = "ambiguous_part"


_STRUCTURAL = frozenset(
    {IssueKind.MISSING_COMPONENT, IssueKind.CYCLIC, IssueKind.UNORDERED}
)


@dataclass(frozen=True, slots=True)
class Issue:
    """One reason a catalog cannot build the objective."""

    kind: IssueKind
    message: str
    path: tuple[Feature, ...] = ()


class PlanError(Exception):
    """The objective cannot be built from the catalogs and inventory."""

    def __init__(self, issues: tuple[Issue, ...]) -> None:
        self.issues = issues
        detail = "; ".join(issue.message for issue in issues)
        super().__init__(detail or "Plan failed")


@dataclass(frozen=True, slots=True)
class Assembly:
    """One Golden Gate reaction."""

    level: int
    product: DesignComponent
    parts: tuple[DesignComponent, ...]
    backbone: DesignComponent


@dataclass(frozen=True, slots=True)
class Plan:
    """Assemblies that build the objective from one catalog."""

    objective: DesignComponent
    catalog: PartKit | None
    assemblies: tuple[Assembly, ...] = ()
    identities: Mapping[DesignComponent, str] = field(
        default_factory=dict[DesignComponent, str], kw_only=True, repr=False
    )

    def __post_init__(self) -> None:
        aliases: dict[DesignComponent, str] = {}
        if self.catalog is not None:
            aliases.update(self.catalog.identities)
        aliases.update(self.identities)
        object.__setattr__(self, "identities", aliases)

    def at(self, level: int) -> tuple[Assembly, ...]:
        return tuple(item for item in self.assemblies if item.level == level)

    @property
    def plasmids(self) -> tuple[Plasmid, ...]:
        """The plasmid each assembly builds, lowest level first."""
        return plan_plasmids(self)

    @property
    def product(self) -> Plasmid | None:
        """The plasmid that is the objective, or none when it is already held."""
        for assembly in reversed(self.assemblies):
            if assembly.product is self.objective:
                return built_plasmid(assembly)
        return None

    def compile(self, robot: LiquidHandler | None) -> tuple[Compilation, ...]:
        """Write one bundle per assembly.

        A liquid handler selects that robot. None writes the manual worksheet.
        """
        return compile_plan(self, robot)


def _acceptor_at(
    held: tuple[DesignComponent, ...],
    resistances: Mapping[DesignComponent, str],
    selection: Sequence[str | None],
) -> Callable[[int], DesignComponent | None]:
    """Resolve one stocked acceptor per assembly level.

    A requested marker takes the first acceptor carrying it. Otherwise the level
    takes the first marker no lower level has spent, so a product is plated
    against a selection its own inputs do not survive. A kit that declares no
    resistances keeps the positional acceptor.
    """
    chosen: dict[int, DesignComponent | None] = {}

    def at(level: int) -> DesignComponent | None:
        if level not in chosen:
            chosen[level] = pick(level)
        return chosen[level]

    def pick(level: int) -> DesignComponent | None:
        if not held:
            return None
        wanted = selection[level - 1] if level <= len(selection) else None
        if wanted is not None:
            return next(
                (item for item in held if resistances.get(item) == wanted), None
            )
        positional = held[min(level, len(held)) - 1]
        if not resistances:
            return positional
        lower_items = (at(lower) for lower in range(1, level))
        spent = {
            marker
            for item in lower_items
            if item is not None and (marker := resistances.get(item)) is not None
        }
        return next(
            (item for item in held if resistances.get(item) not in spent), positional
        )

    return at


class BuildPlanner:
    """Try each catalog, in order, against one inventory."""

    def __init__(self, *catalogs: PartKit) -> None:
        self.catalogs = catalogs

    def plan(
        self,
        objective: DesignComponent,
        inventory: Inventory,
        selection: Sequence[str | None] = (),
    ) -> Plan:
        """Return the assemblies that build ``objective`` from ``inventory``.

        A holding of ``objective`` is a finished plan. Supply gaps try the next
        catalog. A cycle, a missing child, or an unordered composite stops the search.
        """
        identities: dict[DesignComponent, str] = {}
        for catalog in self.catalogs:
            for item, uri in catalog.identities.items():
                identities.setdefault(item, uri)
        amounts = stock(inventory, identities)
        if amounts.get(component_key(objective, identities), 0) != 0:
            return Plan(objective, None)

        catalogs = self.catalogs or (PartKit(name="inventory", components=()),)
        collected: list[Issue] = []
        for catalog in catalogs:
            try:
                return self.build(objective, catalog, identities, amounts, selection)
            except PlanError as exc:
                if any(issue.kind in _STRUCTURAL for issue in exc.issues):
                    raise
                collected.extend(exc.issues)
        raise PlanError(tuple(collected))

    def build(
        self,
        objective: DesignComponent,
        catalog: PartKit,
        identities: Mapping[DesignComponent, str],
        amounts: Mapping[ComponentKey, int | None],
        selection: Sequence[str | None] = (),
    ) -> Plan:
        """Plan against one catalog by visiting each assembly after its inputs."""
        held = tuple(
            item
            for item in catalog.acceptors
            if component_key(item, identities) in amounts
        )
        acceptor_at = _acceptor_at(held, catalog.resistances, selection)
        assemblies: dict[ComponentKey, Assembly] = {}
        issues: list[Issue] = []
        uses: list[tuple[DesignComponent, tuple[Feature, ...]]] = []
        resolved: list[tuple[DesignComponent, int] | None] = []
        pending: list[
            tuple[
                DesignComponent | None,
                tuple[Feature, ...],
                frozenset[ComponentKey],
                bool,
            ]
        ] = [(objective, (), frozenset(), False)]

        # An assembly collects one result per direct child, in feature order.
        # A failed child leaves None so later siblings can still report issues.
        while pending:
            item, path, ancestors, finishing = pending.pop()
            if item is None:
                issues.append(self.missing(path, ancestors))
                resolved.append(None)
                continue

            key = component_key(item, identities)
            if finishing:
                count = len(item.features)
                results = resolved[-count:]
                del resolved[-count:]
                inputs = tuple(entry for entry in results if entry is not None)
                if len(inputs) != count:
                    resolved.append(None)
                    continue
                entry = self.assemble(item, inputs, acceptor_at, selection, path)
                if isinstance(entry, Issue):
                    issues.append(entry)
                    resolved.append(None)
                    continue
                assembly, acceptor = entry
                if acceptor is not None:
                    uses.append((acceptor, path))
                assemblies[key] = assembly
                resolved.append((item, assembly.level))
                continue

            if key in ancestors:
                issues.append(
                    Issue(IssueKind.CYCLIC, f"Cyclic component {label(item)}.", path)
                )
                resolved.append(None)
                continue
            existing = assemblies.get(key)
            if existing is not None:
                resolved.append((existing.product, existing.level))
                continue
            if path:
                material = self.supply(item, key, catalog, identities, amounts)
                if material is not None:
                    uses.append((material, path))
                    resolved.append((material, 0))
                    continue
            if not item.features:
                issues.append(
                    Issue(
                        IssueKind.MISSING_PART,
                        f"No holding supplies {label(item)}.",
                        path,
                    )
                )
                resolved.append(None)
                continue
            if item.order is not Order.SPECIFIED:
                issues.append(
                    Issue(
                        IssueKind.UNORDERED,
                        f"{label(item)} is {item.order.value}.",
                        path,
                    )
                )
                resolved.append(None)
                continue
            pending.append((item, path, ancestors, True))
            lineage = ancestors | {key}
            pending.extend(
                (feature.part, (*path, feature), lineage, False)
                for feature in reversed(item.features)
            )

        issues.extend(self.shortages(uses, identities, amounts))
        if issues:
            raise PlanError(tuple(issues))
        ordered = sorted(assemblies.values(), key=lambda assembly: assembly.level)
        return Plan(objective, catalog, tuple(ordered), identities=identities)

    @staticmethod
    def supply(
        part: DesignComponent,
        key: ComponentKey,
        catalog: PartKit,
        identities: Mapping[DesignComponent, str],
        amounts: Mapping[ComponentKey, int | None],
    ) -> DesignComponent | None:
        """Find a held input, or realize an abstract leaf through the catalog."""
        if amounts.get(key, 0) != 0:
            return part
        if part.features:
            return None
        if key in amounts:
            return part  # Keep exhausted leaf stock visible to shortage reporting.
        if (
            isinstance(key, str)
            or part in catalog.components
            or not isinstance(part, Part)
        ):
            return None
        roles = {role_accession(role) for role in part.roles}
        if part.name is None and not roles:
            return None
        for member in catalog.components:
            if member.features or (part.name is not None and member.name != part.name):
                continue
            if roles and roles.isdisjoint(map(role_accession, member.roles)):
                continue
            return member if component_key(member, identities) in amounts else None
        return None

    @staticmethod
    def assemble(
        product: DesignComponent,
        inputs: tuple[tuple[DesignComponent, int], ...],
        acceptor_at: Callable[[int], DesignComponent | None],
        selection: Sequence[str | None],
        path: tuple[Feature, ...],
    ) -> tuple[Assembly, DesignComponent | None] | Issue:
        level = 1 + max(input_level for _, input_level in inputs)
        children = tuple(item for item, _ in inputs)
        backbone, parts = split(children)
        if backbone is None:
            acceptor = acceptor_at(level)
            if acceptor is None:
                wanted = selection[level - 1] if level <= len(selection) else None
                missing = f"no {wanted} acceptor" if wanted else "no backbone"
                return Issue(
                    IssueKind.MISSING_BACKBONE,
                    f"{label(product)} has {missing} on hand.",
                    path,
                )
            return Assembly(level, product, children, acceptor), acceptor

        if not parts:
            return Issue(
                IssueKind.MISSING_PART,
                f"{label(product)} has a backbone and needs at least one part.",
                path,
            )
        return Assembly(level, product, parts, backbone), None

    @staticmethod
    def missing(path: tuple[Feature, ...], ancestors: frozenset[ComponentKey]) -> Issue:
        feature = path[-1]
        target = feature.ref or feature.identity or "a component"
        if feature.ref in ancestors:
            return Issue(IssueKind.CYCLIC, f"Cyclic component {target}.", path)
        return Issue(IssueKind.MISSING_COMPONENT, f"Missing component {target}.", path)

    @staticmethod
    def shortages(
        uses: list[tuple[DesignComponent, tuple[Feature, ...]]],
        identities: Mapping[DesignComponent, str],
        amounts: Mapping[ComponentKey, int | None],
    ) -> list[Issue]:
        counts: Counter[ComponentKey] = Counter()
        first_uses: dict[ComponentKey, tuple[DesignComponent, tuple[Feature, ...]]] = {}
        for item, path in uses:
            key = component_key(item, identities)
            counts[key] += 1
            first_uses.setdefault(key, (item, path))

        issues: list[Issue] = []
        for key, count in counts.items():
            amount = amounts[key]
            if amount is not None and count > amount:
                item, path = first_uses[key]
                issues.append(
                    Issue(
                        IssueKind.SHORT_STOCK,
                        f"Inventory has {amount} of {label(item)} and this plan uses {count}.",
                        path,
                    )
                )
        return issues


def stock(
    inventory: Inventory, identities: Mapping[DesignComponent, str]
) -> dict[ComponentKey, int | None]:
    totals: dict[ComponentKey, int | None] = {}
    for holding in inventory.holdings:
        key = component_key(holding.item, identities)
        current = totals.get(key, 0)
        if holding.amount is None or current is None:
            totals[key] = None
        else:
            totals[key] = current + holding.amount
    return totals


def split(
    children: tuple[DesignComponent, ...],
) -> tuple[DesignComponent | None, tuple[DesignComponent, ...]]:
    """Prefer a vector-role child, then the first plasmid child."""
    backbone_at = None
    for index, child in enumerate(children):
        if is_vector(child):
            backbone_at = index
            break
        if backbone_at is None and (
            isinstance(child, Plasmid) or is_plasmid_role(child)
        ):
            backbone_at = index
    if backbone_at is None:
        return None, children
    return children[backbone_at], children[:backbone_at] + children[backbone_at + 1 :]


def label(component: DesignComponent) -> str:
    return component.name or component.display_id or component.identity or "this part"
