"""Plan the assemblies that build a session's designs from one bench.

Planning answers four questions in order. Whether each design is well formed
where it has to be built, and which steps build it, depend on the design and
the bench alone, so ``_survey`` answers them once. Which acceptor closes each
step, and which member of a kit supplies each part the design leaves open,
depend on the kit, so they are answered for each kit in turn, against one
ledger of the bench that also decides whether the bench covers it all.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import NamedTuple

from lab.compiler import Compilation
from lab.equipment import LiquidHandler

from ._choose import Site, Use, choose, sites
from ._survey import Input, Step, Survey, Taken, survey
from .catalog import PartKit
from .compile import compile_plan
from .design import DesignComponent, Plasmid
from .inventory import Bench, Inventory
from .issues import Issue, IssueKind, label
from .products import built_plasmid

__all__ = ["Assembly", "BuildPlanner", "Choice", "Plan", "PlanError"]


class PlanError(Exception):
    """The objectives cannot be built from the catalogs and inventory."""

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
class Choice:
    """One part a design left open, and the member that supplies it.

    ``alternatives`` are the other members that would have fit, in kit order.
    ``named`` marks a choice the design's own name determined, as against one
    made by role alone. ``uses`` counts the placements the member fills.
    """

    requested: DesignComponent
    member: DesignComponent
    alternatives: tuple[DesignComponent, ...] = ()
    named: bool = False
    uses: int = 1


@dataclass(frozen=True, slots=True)
class Plan:
    """The assemblies that build a session's objectives from one catalog.

    ``catalog`` is ``None`` when the bench already holds every objective.
    ``choices`` records each part the designs left open, beside the
    alternatives it was chosen over.
    """

    objectives: tuple[DesignComponent, ...]
    catalog: PartKit | None
    assemblies: tuple[Assembly, ...] = ()
    choices: tuple[Choice, ...] = ()
    identities: Mapping[DesignComponent, str] = field(
        default_factory=dict[DesignComponent, str], kw_only=True, repr=False
    )

    def __post_init__(self) -> None:
        inherited: Mapping[DesignComponent, str] = (
            self.catalog.identities if self.catalog is not None else {}
        )
        object.__setattr__(self, "identities", {**self.identities, **inherited})

    def at(self, level: int) -> tuple[Assembly, ...]:
        return tuple(item for item in self.assemblies if item.level == level)

    @property
    def undetermined(self) -> tuple[Choice, ...]:
        """Choices the designs did not determine and a reviewer should check."""
        return tuple(
            choice
            for choice in self.choices
            if choice.alternatives and not choice.named
        )

    @property
    def plasmids(self) -> tuple[Plasmid, ...]:
        """The plasmid each assembly builds, lowest level first."""
        return tuple(built_plasmid(assembly) for assembly in self.assemblies)

    @property
    def products(self) -> Mapping[DesignComponent, Plasmid | None]:
        """Each objective's plasmid, or ``None`` for one the bench already holds."""
        built = {assembly.product: assembly for assembly in self.assemblies}
        return {
            objective: built_plasmid(built[objective]) if objective in built else None
            for objective in self.objectives
        }

    def compile(self, robot: LiquidHandler | None) -> tuple[Compilation, ...]:
        """Write one bundle per assembly.

        A liquid handler selects that robot. None writes the manual worksheet.
        """
        return compile_plan(self, robot)


class BuildPlanner:
    """Try each catalog, in order, against one inventory."""

    def __init__(self, *catalogs: PartKit) -> None:
        self.catalogs = catalogs

    def plan(
        self,
        *objectives: DesignComponent,
        inventory: Inventory,
        selection: Sequence[str | None] = (),
        strict: bool = False,
    ) -> Plan:
        """Return the assemblies that build ``objectives`` from ``inventory``.

        The objectives are one session at one bench: each holding is spent
        once across all of them, and a unit two of them share is built once.
        ``selection`` names the marker each level's acceptor should carry.
        ``strict`` refuses to choose among members the design does not name.

        A design that is not well formed where it must be built fails before
        any catalog is tried. Otherwise the first catalog that supplies every
        step wins, and the issues of each catalog tried are raised together.
        """
        if not objectives:
            raise ValueError("A plan needs at least one objective")
        identities: dict[DesignComponent, str] = {}
        for catalog in reversed(self.catalogs):  # The first catalog's URI wins.
            identities.update(catalog.identities)
        bench = Bench.of(inventory, identities)
        surveyed = survey(objectives, bench)
        if surveyed.issues:
            raise PlanError(surveyed.issues)
        if not surveyed.steps:
            return Plan(objectives, None, identities=identities)

        failures: list[Issue] = []
        for catalog in self.catalogs or (PartKit(name="inventory", components=()),):
            outcome = _attempt(surveyed, catalog, bench, selection, strict)
            if isinstance(outcome, _Realized):
                assemblies, choices = outcome
                return Plan(
                    objectives, catalog, assemblies, choices, identities=identities
                )
            failures.extend(outcome)
        raise PlanError(tuple(failures))


class _Realized(NamedTuple):
    """The assemblies one catalog runs, and the choices it made."""

    assemblies: tuple[Assembly, ...]
    choices: tuple[Choice, ...]


def _attempt(
    surveyed: Survey,
    catalog: PartKit,
    bench: Bench,
    selection: Sequence[str | None],
    strict: bool,
) -> _Realized | list[Issue]:
    """Close each step and fill each open part from this catalog, or say why not."""
    acceptors = _Acceptors(
        tuple(item for item in catalog.acceptors if bench.holds(item)),
        catalog.resistances,
        selection,
    )
    issues: list[Issue] = []
    closing: dict[Step, DesignComponent] = {}
    for step in surveyed.steps:
        if step.backbone is not None:
            continue
        acceptor = acceptors(step.level)
        if acceptor is None:
            wanted = _wanted(selection, step.level)
            missing = f"no {wanted} acceptor" if wanted else "no backbone"
            message = f"{label(step.product)} has {missing} on hand."
            issues.append(Issue(IssueKind.MISSING_BACKBONE, message, step.path))
        else:
            closing[step] = acceptor

    found, unmatched = sites(surveyed.open, catalog, bench)
    issues.extend(unmatched)
    fixed = [Use(taken.item, taken.path) for taken in surveyed.taken]
    fixed.extend(Use(acceptor, step.path) for step, acceptor in closing.items())
    chosen, shortages = choose(found, bench, fixed, strict=strict)
    issues.extend(shortages)
    if issues:
        return issues

    members = {
        bench.key(site.requested): member
        for site, member in zip(found, chosen, strict=True)
    }

    def supplied(entry: Input) -> DesignComponent:
        if isinstance(entry, Step):
            return entry.product
        if isinstance(entry, Taken):
            return entry.item
        return members[bench.key(entry.part)]

    assemblies = tuple(
        Assembly(
            step.level,
            step.product,
            tuple(map(supplied, step.parts)),
            supplied(step.backbone) if step.backbone is not None else closing[step],
        )
        for step in surveyed.steps
    )
    return _Realized(assemblies, tuple(map(_choice, found, chosen)))


def _choice(site: Site, member: DesignComponent) -> Choice:
    return Choice(
        requested=site.requested,
        member=member,
        alternatives=tuple(item for item in site.candidates if item is not member),
        named=site.named,
        uses=site.uses,
    )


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
