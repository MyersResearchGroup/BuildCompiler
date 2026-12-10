"""Plan the assemblies that build a session's designs from one bench.

Planning answers four questions in order. Whether each design is well formed
where it has to be built, and which steps build it, depend on the design and
the bench alone, so ``survey`` answers them once. Which acceptor closes each
step, and which member of a kit supplies each part the design leaves open,
depend on the kit, so they are answered for each kit in turn, against one
ledger of the bench that also decides whether the bench covers it all.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final, NamedTuple

from lab.compiler import Compilation
from lab.equipment import LiquidHandler

from .catalog import PartKit
from .choose import Site, Use, choose, sites
from .compile import compile_plan
from .design import DesignComponent, Plasmid
from .inventory import Bench, Inventory
from .issues import Issue, IssueKind, label
from .products import built_plasmid
from .survey import Input, Step, Survey, Taken, survey
from .vocab import role_uri

__all__ = ["Assembly", "BuildPlanner", "Choice", "Plan", "PlanError"]


class PlanError(Exception):
    """The objectives cannot be built from the catalogs and inventory."""

    def __init__(self, issues: tuple[Issue, ...]) -> None:
        self.issues = issues
        detail = "; ".join(issue.message for issue in issues)
        super().__init__(detail or "Plan failed")


@dataclass(frozen=True, slots=True)
class Assembly:
    """One Golden Gate reaction.

    ``parts`` are the materials the reaction draws on, which is what a bench
    is charged for. ``contents`` are the components the product holds in
    order, which for a standard joining parts on fusion sites puts each site
    before the part that joins on it and before the backbone. It is empty for
    a standard that joins its parts directly, where the product holds the
    parts and the backbone alone.
    """

    level: int
    product: DesignComponent
    parts: tuple[DesignComponent, ...]
    backbone: DesignComponent
    contents: tuple[DesignComponent, ...] = ()
    #: The bases each held component contributes, aligned to ``contents``,
    #: and ``None`` for one whose bases this plan cannot know.
    bases: tuple[str | None, ...] = ()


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
        bench = Bench.of(inventory)
        surveyed = survey(objectives, bench)
        if surveyed.issues:
            raise PlanError(surveyed.issues)
        if not surveyed.steps:
            return Plan(objectives, None)

        failures: list[Issue] = []
        for catalog in self.catalogs or (PartKit(name="inventory", components=()),):
            outcome = attempt(surveyed, catalog, bench, selection, strict)
            if isinstance(outcome, Realization):
                assemblies, choices = outcome
                return Plan(objectives, catalog, assemblies, choices)
            failures.extend(outcome)
        raise PlanError(tuple(failures))


class Realization(NamedTuple):
    """The assemblies one catalog runs, and the choices it made."""

    assemblies: tuple[Assembly, ...]
    choices: tuple[Choice, ...]


def attempt(
    surveyed: Survey,
    catalog: PartKit,
    bench: Bench,
    selection: Sequence[str | None],
    strict: bool,
) -> Realization | list[Issue]:
    """Close each step and fill each open part from this catalog, or say why not."""
    acceptors = Acceptors(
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

    spans = spans_of(surveyed.steps, catalog)
    if catalog.spans:
        for step in surveyed.steps:
            # A step that spans nothing because an input of it spans nothing
            # is reporting that input's shortfall, not one of its own.
            if id(step) not in spans and all(
                id(item) in spans for item in step.parts if isinstance(item, Step)
            ):
                message = (
                    f"{catalog.name} joins parts on {len(catalog.spans)} "
                    f"positions, and {label(step.product)} needs more."
                )
                issues.append(Issue(IssueKind.NO_SPAN, message, step.path))
        if issues:
            return issues

    assemblies: list[Assembly] = []
    # Steps come lowest level first, so what a product releases is known by
    # the time the assembly above it asks for it.
    released: dict[int, str | None] = {}
    for step in surveyed.steps:
        parts = tuple(map(supplied, step.parts))
        backbone = (
            supplied(step.backbone) if step.backbone is not None else closing[step]
        )
        span = spans.get(id(step))
        contents = (
            contents_of(step, parts, backbone, span, catalog)
            if span is not None
            else ()
        )
        bases = (
            tuple(bases_of(item, span, catalog, released) for item in contents)
            if span is not None
            else ()
        )
        released[id(step.product)] = released_by(contents, bases, catalog)
        assemblies.append(
            Assembly(step.level, step.product, parts, backbone, contents, bases)
        )
    return Realization(tuple(assemblies), tuple(map(_choice, found, chosen)))


def spans_of(steps: Sequence[Step], kit: PartKit) -> dict[int, tuple[str, str]]:
    """The pair of sites each step's product spans, by the step's identity.

    A unit's position among everything that closes into one product decides
    the sites it occupies, whether the units beside it are built here or taken
    from the bench: a unit the bench already holds still occupies its place in
    the order. A product closing several units together opens where its first
    one opens and closes where its last one closes. A kit that names no spans
    leaves every step out.
    """
    if not kit.spans:
        return {}
    position = {
        id(part): index for step in steps for index, part in enumerate(step.parts)
    }
    found: dict[int, tuple[str, str]] = {}
    for step in steps:
        if step.level > 1:
            # The units are its inputs, in order, each occupying one position.
            last = len(step.parts) - 1
            if last >= len(kit.spans):
                continue
            span = (kit.spans[0][0], kit.spans[last][1])
        else:
            index = position.get(id(step), 0)
            if index >= len(kit.spans):
                continue
            span = kit.spans[index]
        found[id(step)] = span
    return found


def contents_of(
    step: Step,
    parts: Sequence[DesignComponent],
    backbone: DesignComponent,
    span: tuple[str, str],
    kit: PartKit,
) -> tuple[DesignComponent, ...]:
    """What the product holds in order, each part behind the site it joins on.

    A part whose role the standard places joins on a named site, and one it
    does not place carries its own sites already, which is the case for a
    unit closed into a circuit. The backbone joins on the site the span
    closes at.
    """
    held: list[DesignComponent] = []
    for part in parts:
        site = opening_site(part, span, kit)
        if site is not None:
            held.append(site)
        held.append(part)
    closing = kit.sites.get(span[1])
    if closing is not None:
        held.append(closing)
    held.append(backbone)
    return tuple(held)


def opening_site(
    part: DesignComponent, span: tuple[str, str], kit: PartKit
) -> DesignComponent | None:
    """The site this part joins on, or none when the standard places no part
    of its role: such a part carries its own sites already, which is the case
    for a unit closed into a circuit."""
    junction = next(
        (
            kit.junctions[role]
            for role in map(role_uri, part.roles)
            if role in kit.junctions
        ),
        _UNPLACED,
    )
    if junction is _UNPLACED:
        return None
    return kit.sites.get(junction if junction is not None else span[0])


#: Distinguishes a role the standard does not place from one it places at the
#: site its unit opens on, which is recorded as ``None``.
_UNPLACED: Final = object()


def bases_of(
    component: DesignComponent,
    span: tuple[str, str],
    kit: PartKit,
    built: Mapping[int, str | None],
) -> str | None:
    """The bases this component contributes, as far as they are known.

    A component carrying its own bases gives them. One built earlier in this
    plan gives what that assembly releases. A unit the bench holds gives what
    its design says it holds, each part behind the site it joins on, which is
    known whenever the kit describes every part of it. Anything else is
    unknown, and a product holding it reports no sequence rather than a
    sequence missing the middle of itself.
    """
    if component.sequences:
        return component.sequences[0].elements
    if id(component) in built:
        return built[id(component)]
    if not component.features:
        return None
    elements: list[str] = []
    for feature in component.features:
        part = feature.part
        if part is None:
            return None
        site = opening_site(part, span, kit)
        if site is not None:
            found = bases_of(site, span, kit, built)
            if found is None:
                return None
            elements.append(found)
        found = bases_of(part, span, kit, built)
        if found is None:
            return None
        elements.append(found)
    return "".join(elements)


def released_by(
    contents: Sequence[DesignComponent],
    bases: Sequence[str | None],
    kit: PartKit,
) -> str | None:
    """What a product contributes to the assembly above it.

    The product is cut at the sites its span opens and closes on, so it gives
    up everything it holds but the site it closes at and the backbone behind
    it: that site opens the next piece round the circle.
    """
    if not kit.sites or len(contents) < 2:
        return None
    released = bases[:-2] if contents[-2] in kit.sites.values() else bases[:-1]
    return None if any(item is None for item in released) else "".join(released)  # type: ignore[arg-type]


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


class Acceptors:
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
