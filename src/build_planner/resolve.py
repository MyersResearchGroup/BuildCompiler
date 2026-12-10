"""Realize an abstract design against one kit and one bench.

A design drawn in a canvas tool names a part and its role but not the member
of a kit that supplies it. Resolving replaces each such part with a member
this kit defines and this bench holds, and returns the design that results.

One choice constrains the next, because two sites drawing on one holding
cannot both take the last of it. Resolution therefore searches combinations
rather than choosing a member per site: a combination the bench cannot
supply is rejected whole, and what remains is reported.

Every choice is recorded beside the alternatives it was chosen over, so a
design that says only "RBS" leaves a reviewable account of which ribosome
binding site the plan now uses.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import combinations

from .catalog import ComponentKey, PartKit
from .design import (
    DesignComponent,
    Feature,
    Part,
    iter_components,
)
from .inventory import Bench, Inventory
from .issues import Issue, IssueKind, label
from .vocab import accessions

__all__ = ["Build", "Choice", "Resolution", "resolve", "resolve_all"]


@dataclass(frozen=True, slots=True)
class Choice:
    """One abstract part and the member that now supplies it.

    ``alternatives`` are the other members that would have fit, in kit order.
    ``named`` marks a choice the design's own name determined, as against one
    resolved by role alone.
    """

    requested: DesignComponent
    member: DesignComponent
    alternatives: tuple[DesignComponent, ...] = ()
    named: bool = False
    uses: int = 1


class _Outcome:
    """What resolving decided, read the same way for one design or several."""

    __slots__ = ()
    choices: tuple[Choice, ...]
    issues: tuple[Issue, ...]

    @property
    def resolved(self) -> bool:
        return not self.issues

    @property
    def undetermined(self) -> tuple[Choice, ...]:
        """Choices the design did not determine and a reviewer should check."""
        return tuple(
            choice
            for choice in self.choices
            if choice.alternatives and not choice.named
        )


@dataclass(frozen=True, slots=True)
class Resolution(_Outcome):
    """A design realized against a kit, and what resolving it decided."""

    design: DesignComponent
    kit: PartKit | None = None
    choices: tuple[Choice, ...] = ()
    issues: tuple[Issue, ...] = ()


@dataclass(frozen=True, slots=True)
class Build(_Outcome):
    """Designs realized together, so that they share one bench.

    A document holds a construct per backbone, and building them all draws on
    one bench. Resolving them together spends each holding once, which
    resolving them one at a time cannot do.
    """

    designs: tuple[DesignComponent, ...]
    kit: PartKit | None = None
    choices: tuple[Choice, ...] = ()
    issues: tuple[Issue, ...] = ()


@dataclass(frozen=True, slots=True)
class _Bottleneck:
    """Sites that together ask for more than their shared holdings hold."""

    sites: tuple[_Site, ...]
    members: tuple[DesignComponent, ...]
    demand: int
    supply: int


@dataclass(frozen=True, slots=True)
class _Site:
    """One abstract part, the uses the designs make of it, and what fits."""

    requested: DesignComponent
    uses: int
    candidates: tuple[DesignComponent, ...]
    named: bool


#: Past this many candidate pools, a shortfall is reported against all of
#: them together rather than searched for its smallest cause.
_MAX_EXHAUSTIVE_POOLS = 10


def resolve(
    objective: DesignComponent,
    kit: PartKit,
    inventory: Inventory,
    *,
    strict: bool = False,
) -> Resolution:
    """Realize ``objective`` against ``kit`` and ``inventory``.

    A part this kit defines or this bench already holds is left alone. Any
    other part is matched by the names ``kit`` records for its members, and
    by role when no name matches. ``strict`` refuses a part whose role alone
    cannot narrow the kit to one member, rather than choosing among them.

    Designs that will be built from one bench belong in one call to
    ``resolve_all``, which spends each holding once across all of them.
    """
    build = resolve_all((objective,), kit, inventory, strict=strict)
    return Resolution(
        build.designs[0] if build.designs else objective,
        build.kit,
        build.choices,
        build.issues,
    )


def resolve_all(
    objectives: Iterable[DesignComponent],
    kit: PartKit,
    inventory: Inventory,
    *,
    strict: bool = False,
) -> Build:
    """Realize several designs against one kit and one bench together.

    A holding spent on one design is not available to the next, so the search
    covers every design at once: a bench that can supply either design alone
    but not both is reported rather than planned twice.
    """
    designs = tuple(objectives)
    if not designs:
        return Build((), kit)
    bench = Bench.of(inventory, kit.identities)
    sites = _sites(designs, kit, bench)
    refusals = _refusals(sites, strict)
    if refusals:
        return Build(designs, kit, issues=refusals)

    charged = _charged(designs, sites, bench)
    chosen = _search(sites, bench, charged)
    if chosen is None:
        return Build(designs, kit, issues=_shortfall(sites, bench, charged))

    choices = tuple(
        Choice(
            requested=site.requested,
            member=member,
            alternatives=tuple(item for item in site.candidates if item is not member),
            named=site.named,
            uses=site.uses,
        )
        for site, member in zip(sites, chosen, strict=True)
    )
    selection = {
        bench.key(site.requested): member
        for site, member in zip(sites, chosen, strict=True)
    }
    return Build(
        tuple(_rebuild(design, selection, bench) for design in designs),
        kit,
        choices,
    )


def _placements(objectives: Iterable[DesignComponent]) -> Iterator[DesignComponent]:
    """Every leaf these designs place, once per placement."""
    for design in objectives:
        yield from iter_components(design, leaves=True)


def _sites(
    objectives: Sequence[DesignComponent], kit: PartKit, bench: Bench
) -> tuple[_Site, ...]:
    """Find the abstract parts in these designs, each with the members that fit.

    Two sites that place one part object are one site: a design element is
    one part, however many times it is placed, in however many designs.
    """
    uses: Counter[ComponentKey] = Counter()
    requested: dict[ComponentKey, DesignComponent] = {}
    defined = frozenset(kit.identities.values())
    for part in _placements(objectives):
        if _is_abstract(part, kit, bench, defined):
            key = bench.key(part)
            uses[key] += 1
            requested.setdefault(key, part)

    sites = [
        _Site(requested[key], count, *_candidates(requested[key], kit, bench))
        for key, count in uses.items()
    ]
    # The most constrained site first, so a search fails early. Ties keep the
    # design's own order, which keeps a resolution reproducible.
    return tuple(sorted(sites, key=lambda site: len(site.candidates)))


def _is_abstract(
    part: DesignComponent, kit: PartKit, bench: Bench, defined: frozenset[str]
) -> bool:
    """Whether this part still needs a member of the kit to supply it.

    A part carrying a URI the kit defines is asking for that member by name,
    so it is already as concrete as a design can be, and a member sharing its
    display name is not a substitute for it. A URI the kit never heard of, the
    kind a canvas writes, says only where the part was drawn.
    """
    if not isinstance(part, Part) or part.features:
        return False
    if bench.holds(part) or part in kit.components:
        return False
    key = bench.key(part)
    if isinstance(key, str) and key in defined:
        return False
    return bool(part.name) or bool(part.roles)


def _candidates(
    part: DesignComponent, kit: PartKit, bench: Bench
) -> tuple[tuple[DesignComponent, ...], bool]:
    """The members that could supply this part, and whether a name chose them.

    A name the kit records narrows the kit by itself. Without one, the role
    does, which is how a design that labels a glyph with its role resolves.
    """
    named = kit.named(part.name or "")
    roles = accessions(part.roles)
    fitting = tuple(
        member
        for member in named or kit.components
        if not member.features
        and bench.stocked(member)
        and (not roles or not roles.isdisjoint(accessions(member.roles)))
    )
    return fitting, bool(named)


def _refusals(sites: Sequence[_Site], strict: bool) -> tuple[Issue, ...]:
    """Report the sites no member can supply, and the undecidable ones.

    Sites that ask for the same part against the same members are one
    report: a design that draws four unlabelled ribosome binding sites has
    one problem, not four.
    """
    missing = _group(site for site in sites if not site.candidates)
    unclear = _group(
        site for site in sites if strict and not site.named and len(site.candidates) > 1
    )
    issues = [
        Issue(
            IssueKind.MISSING_PART,
            f"No holding of this kit supplies {name}.{_drawn(count)}",
        )
        for (name, _), count in missing.items()
    ]
    issues.extend(
        Issue(
            IssueKind.AMBIGUOUS_PART,
            f"{name} fits {len(pool)} holdings and the design does not choose "
            f"between them: {_names(pool)}.{_drawn(count)}",
        )
        for (name, pool), count in unclear.items()
    )
    return tuple(issues)


def _group(
    sites: Iterable[_Site],
) -> Counter[tuple[str, tuple[DesignComponent, ...]]]:
    """Count sites that ask the same question, keyed by name and candidates."""
    counted: Counter[tuple[str, tuple[DesignComponent, ...]]] = Counter()
    for site in sites:
        counted[label(site.requested), site.candidates] += site.uses
    return counted


def _drawn(count: int) -> str:
    return "" if count == 1 else f" The design draws it {count} times."


def _names(members: Iterable[DesignComponent]) -> str:
    return ", ".join(label(item) for item in members)


def _charged(
    objectives: Sequence[DesignComponent], sites: Sequence[_Site], bench: Bench
) -> Counter[ComponentKey]:
    """Count what the designs already spend on parts resolving cannot move."""
    abstract = {bench.key(site.requested) for site in sites}
    return Counter(
        key
        for part in _placements(objectives)
        if (key := bench.key(part)) not in abstract and bench.holds(part)
    )


def _search(
    sites: Sequence[_Site], bench: Bench, charged: Mapping[ComponentKey, int]
) -> tuple[DesignComponent, ...] | None:
    """Assign one member per site so that no holding is overspent."""
    spent = Counter(charged)
    chosen: list[DesignComponent] = []

    def fits(member: DesignComponent, uses: int) -> bool:
        amount = bench.amount(member)
        return amount is None or spent[bench.key(member)] + uses <= amount

    def walk(index: int) -> bool:
        if index == len(sites):
            return True
        site = sites[index]
        for member in site.candidates:
            if not fits(member, site.uses):
                continue
            key = bench.key(member)
            spent[key] += site.uses
            chosen.append(member)
            if walk(index + 1):
                return True
            chosen.pop()
            spent[key] -= site.uses
        return False

    return tuple(chosen) if walk(0) else None


def _shortfall(
    sites: Sequence[_Site], bench: Bench, charged: Mapping[ComponentKey, int]
) -> tuple[Issue, ...]:
    """Name the holdings a design outruns, not every site that wanted one.

    Each site fits a pool of holdings. A combination exists unless some group
    of sites together asks for more than the pools they draw on hold, so the
    report is the smallest such group: those sites and that shared stock.
    """
    pools = sorted({site.candidates for site in sites}, key=len)
    found: list[_Bottleneck] = []
    for selected in _subsets(pools):
        members = {bench.key(item): item for pool in selected for item in pool}
        amounts = {key: bench.amount(item) for key, item in members.items()}
        if None in amounts.values():
            continue
        drawing = tuple(
            site
            for site in sites
            if all(bench.key(item) in members for item in site.candidates)
        )
        demand = sum(site.uses for site in drawing)
        supply = sum(
            max((amount or 0) - charged.get(key, 0), 0)
            for key, amount in amounts.items()
        )
        if demand > supply:
            found.append(_Bottleneck(drawing, tuple(members.values()), demand, supply))
    if not found:
        return (
            Issue(
                IssueKind.SHORT_STOCK,
                "The bench cannot supply every part of this build at once.",
            ),
        )
    tightest = min(found, key=lambda item: (len(item.sites), len(item.members)))
    asked = ", ".join(dict.fromkeys(label(site.requested) for site in tightest.sites))
    return (
        Issue(
            IssueKind.SHORT_STOCK,
            f"This build needs {tightest.demand} of {asked} and the bench "
            f"holds {tightest.supply} between {_names(tightest.members)}.",
        ),
    )


def _subsets(
    pools: Sequence[tuple[DesignComponent, ...]],
) -> Iterator[tuple[tuple[DesignComponent, ...], ...]]:
    """Every group of pools, smallest first, while the count stays tractable."""
    if len(pools) > _MAX_EXHAUSTIVE_POOLS:
        yield tuple(pools)
        return
    for size in range(1, len(pools) + 1):
        yield from combinations(pools, size)


def _rebuild(
    node: DesignComponent,
    selection: Mapping[ComponentKey, DesignComponent],
    bench: Bench,
) -> DesignComponent:
    """Rewrite a design so each abstract part is the member chosen for it."""
    chosen = selection.get(bench.key(node))
    if chosen is not None:
        return chosen
    replaced: dict[Feature, Feature] = {}
    for feature in node.features:
        if feature.part is None:
            continue
        rebuilt = _rebuild(feature.part, selection, bench)
        if rebuilt is not feature.part:
            replaced[feature] = replace(feature, part=rebuilt, ref=None)
    return node.with_features(replaced)
