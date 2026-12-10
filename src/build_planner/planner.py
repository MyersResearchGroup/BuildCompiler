"""Resolve an objective against a bench inventory and plan assembly levels."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from operator import attrgetter
from typing import TypeAlias

from lab.compiler import Compilation
from lab.equipment import LiquidHandler

from .catalog import ComponentKey, PartKit
from .compile import compile_plan
from .design import (
    DesignComponent,
    Feature,
    Order,
    Plasmid,
    is_plasmid_role,
    is_vector,
)
from .inventory import Bench, Inventory
from .issues import Issue, IssueKind, label
from .products import built_plasmid, plan_plasmids
from .resolve import Choice, resolve

__all__ = ["Assembly", "BuildPlanner", "Plan", "PlanError"]


_STRUCTURAL = frozenset(
    {IssueKind.MISSING_COMPONENT, IssueKind.CYCLIC, IssueKind.UNORDERED}
)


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
    #: What realizing the design against this catalog decided, each choice
    #: beside the alternatives it was chosen over. Empty when the design named
    #: members of the catalog itself and nothing had to be chosen.
    choices: tuple[Choice, ...] = ()
    identities: Mapping[DesignComponent, str] = field(
        default_factory=dict[DesignComponent, str], kw_only=True, repr=False
    )

    def __post_init__(self) -> None:
        inherited: Mapping[DesignComponent, str] = (
            self.catalog.identities if self.catalog is not None else {}
        )
        object.__setattr__(self, "identities", {**inherited, **self.identities})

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


#: A child an assembly takes in: the material, and the level that built it,
#: zero for a material taken from the bench.
_Input: TypeAlias = tuple[DesignComponent, int]


def _wanted(selection: Sequence[str | None], level: int) -> str | None:
    """The marker requested for this level, if any."""
    return selection[level - 1] if level <= len(selection) else None


class _Acceptors:
    """Choose one stocked acceptor per assembly level, and keep the choice.

    A requested marker takes the first acceptor carrying it. Otherwise the level
    takes the first marker no lower level has spent, so a product is plated
    against a selection its own inputs do not survive. A kit that declares no
    resistances keeps the positional acceptor.
    """

    def __init__(
        self,
        held: tuple[DesignComponent, ...],
        resistances: Mapping[DesignComponent, str],
        selection: Sequence[str | None],
    ) -> None:
        self._held = held
        self._resistances = resistances
        self._selection = selection
        self._chosen: dict[int, DesignComponent | None] = {}

    def __call__(self, level: int) -> DesignComponent | None:
        if level not in self._chosen:
            self._chosen[level] = self._pick(level)
        return self._chosen[level]

    def _pick(self, level: int) -> DesignComponent | None:
        held, resistances = self._held, self._resistances
        if not held:
            return None
        wanted = _wanted(self._selection, level)
        if wanted is not None:
            return next(
                (item for item in held if resistances.get(item) == wanted), None
            )
        positional = held[min(level, len(held)) - 1]
        if not resistances:
            return positional
        spent = {
            marker
            for lower in range(1, level)
            if (item := self(lower)) is not None
            and (marker := resistances.get(item)) is not None
        }
        return next(
            (item for item in held if resistances.get(item) not in spent), positional
        )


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

        A design names a part and its role, and each catalog is asked which of
        its members supplies it, so an abstract design is realized against the
        catalog being tried rather than before the search begins.

        A holding of ``objective`` is a finished plan. Supply gaps try the next
        catalog. A cycle, a missing child, or an unordered composite stops the search.
        """
        identities: dict[DesignComponent, str] = {}
        for catalog in reversed(self.catalogs):  # The first catalog's URI wins.
            identities.update(catalog.identities)
        bench = Bench.of(inventory, identities)
        if bench.stocked(objective):
            return Plan(objective, None)

        catalogs = self.catalogs or (PartKit(name="inventory", components=()),)
        collected: list[Issue] = []
        for catalog in catalogs:
            realized = resolve(objective, catalog, inventory)
            if not realized.resolved:
                collected.extend(realized.issues)
                continue
            assembler = _Assembler(catalog, bench, selection, realized.choices)
            try:
                return assembler.plan(objective)
            except PlanError as exc:
                if any(issue.kind in _STRUCTURAL for issue in exc.issues):
                    raise
                collected.extend(exc.issues)
        raise PlanError(tuple(collected))


class _Assembler:
    """Plan against one catalog by visiting each assembly after its inputs.

    An assembly collects one input per direct child, in feature order. A failed
    child is reported and the visit carries on, so later siblings can still
    report their own issues.
    """

    def __init__(
        self,
        catalog: PartKit,
        bench: Bench,
        selection: Sequence[str | None],
        choices: tuple[Choice, ...],
    ) -> None:
        self.catalog = catalog
        self.bench = bench
        self.selection = selection
        self.choices = choices
        self.chosen = {bench.key(choice.requested): choice.member for choice in choices}
        self.acceptors = _Acceptors(
            tuple(item for item in catalog.acceptors if bench.holds(item)),
            catalog.resistances,
            selection,
        )
        self.assemblies: dict[ComponentKey, Assembly] = {}
        self.issues: list[Issue] = []
        self.uses: list[tuple[DesignComponent, tuple[Feature, ...]]] = []

    def plan(self, objective: DesignComponent) -> Plan:
        self.visit(objective, (), frozenset())
        self.issues.extend(self.shortages())
        if self.issues:
            raise PlanError(tuple(self.issues))
        ordered = sorted(self.assemblies.values(), key=attrgetter("level"))
        return Plan(
            objective,
            self.catalog,
            tuple(ordered),
            self.choices,
            identities=self.bench.identities,
        )

    def visit(
        self,
        item: DesignComponent | None,
        path: tuple[Feature, ...],
        ancestors: frozenset[ComponentKey],
    ) -> _Input | None:
        """Supply ``item`` from the bench, or plan the assembly that builds it."""
        if item is None:
            self.issues.append(_missing(path, ancestors))
            return None
        key = self.bench.key(item)
        if key in ancestors:
            self._report(IssueKind.CYCLIC, f"Cyclic component {label(item)}.", path)
            return None
        if (existing := self.assemblies.get(key)) is not None:
            return existing.product, existing.level
        if path and (material := self.supply(item, key)) is not None:
            self.uses.append((material, path))
            return material, 0
        if not item.features:
            self._report(
                IssueKind.MISSING_PART, f"No holding supplies {label(item)}.", path
            )
            return None
        if item.order is not Order.SPECIFIED:
            self._report(
                IssueKind.UNORDERED, f"{label(item)} is {item.order.value}.", path
            )
            return None

        lineage = ancestors | {key}
        visited = [
            self.visit(feature.part, (*path, feature), lineage)
            for feature in item.features
        ]
        inputs = tuple(entry for entry in visited if entry is not None)
        if len(inputs) != len(visited):
            return None
        assembly = self.assemble(item, inputs, path)
        if assembly is None:
            return None
        self.assemblies[key] = assembly
        return item, assembly.level

    def supply(
        self, part: DesignComponent, key: ComponentKey
    ) -> DesignComponent | None:
        """Find a held input, or the member ``resolve`` chose for an abstract one.

        Which member of a catalog supplies an abstract part is decided by
        ``resolve``, against the whole design at once, so that two parts asking
        for the same holding do not both take the last of it. Consulting that
        decision here leaves the design the caller authored untouched, so a
        holding of a composite still matches the object they hold.
        """
        if (picked := self.chosen.get(key)) is not None:
            return picked
        if self.bench.stocked(part):
            return part
        if part.features or not self.bench.holds(part):
            return None
        return part  # An exhausted leaf stays visible to shortage reporting.

    def assemble(
        self,
        product: DesignComponent,
        inputs: tuple[_Input, ...],
        path: tuple[Feature, ...],
    ) -> Assembly | None:
        level = 1 + max(input_level for _, input_level in inputs)
        children = tuple(item for item, _ in inputs)
        backbone, parts = split(children)
        if backbone is None:
            acceptor = self.acceptors(level)
            if acceptor is None:
                wanted = _wanted(self.selection, level)
                missing = f"no {wanted} acceptor" if wanted else "no backbone"
                self._report(
                    IssueKind.MISSING_BACKBONE,
                    f"{label(product)} has {missing} on hand.",
                    path,
                )
                return None
            self.uses.append((acceptor, path))
            return Assembly(level, product, children, acceptor)
        if not parts:
            self._report(
                IssueKind.MISSING_PART,
                f"{label(product)} has a backbone and needs at least one part.",
                path,
            )
            return None
        return Assembly(level, product, parts, backbone)

    def shortages(self) -> Iterator[Issue]:
        """Report each holding this plan uses more often than the bench has it."""
        counts: Counter[ComponentKey] = Counter()
        first_uses: dict[ComponentKey, tuple[DesignComponent, tuple[Feature, ...]]] = {}
        for item, path in self.uses:
            key = self.bench.key(item)
            counts[key] += 1
            first_uses.setdefault(key, (item, path))
        for key, count in counts.items():
            amount = self.bench.amounts[key]
            if amount is not None and count > amount:
                item, path = first_uses[key]
                yield Issue(
                    IssueKind.SHORT_STOCK,
                    f"Inventory has {amount} of {label(item)} and this plan uses {count}.",
                    path,
                )

    def _report(self, kind: IssueKind, message: str, path: tuple[Feature, ...]) -> None:
        self.issues.append(Issue(kind, message, path))


def _missing(path: tuple[Feature, ...], ancestors: frozenset[ComponentKey]) -> Issue:
    feature = path[-1]
    target = feature.ref or feature.identity or "a component"
    if feature.ref in ancestors:
        return Issue(IssueKind.CYCLIC, f"Cyclic component {target}.", path)
    return Issue(IssueKind.MISSING_COMPONENT, f"Missing component {target}.", path)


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
