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

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import combinations

from .catalog import ComponentKey, PartKit, component_key
from .design import (
    Circuit,
    DesignComponent,
    Feature,
    Part,
    TranscriptionUnit,
    is_component,
    role_accession,
)
from .inventory import Inventory, stock
from .issues import Issue, IssueKind, label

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


@dataclass(frozen=True, slots=True)
class Resolution:
    """A design realized against a kit, and what resolving it decided."""

    design: DesignComponent
    kit: PartKit | None = None
    choices: tuple[Choice, ...] = ()
    issues: tuple[Issue, ...] = ()

    @property
    def resolved(self) -> bool:
        return not self.issues

    @property
    def undetermined(self) -> tuple[Choice, ...]:
        """Choices the design did not determine and a reviewer should check."""
        return _undetermined(self.choices)


@dataclass(frozen=True, slots=True)
class Build:
    """Designs realized together, so that they share one bench.

    A document holds a construct per backbone, and building them all draws on
    one bench. Resolving them together spends each holding once, which
    resolving them one at a time cannot do.
    """

    designs: tuple[DesignComponent, ...]
    kit: PartKit | None = None
    choices: tuple[Choice, ...] = ()
    issues: tuple[Issue, ...] = ()

    @property
    def resolved(self) -> bool:
        return not self.issues

    @property
    def undetermined(self) -> tuple[Choice, ...]:
        """Choices the designs did not determine and a reviewer should check."""
        return _undetermined(self.choices)


def _undetermined(choices: Iterable[Choice]) -> tuple[Choice, ...]:
    return tuple(
        choice for choice in choices if choice.alternatives and not choice.named
    )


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
    identities = dict(kit.identities)
    amounts = stock(inventory, identities)
    sites = _sites(designs, kit, identities, amounts)
    refusals = _refusals(sites, strict)
    if refusals:
        return Build(designs, kit, issues=refusals)

    charged = _charged(designs, sites, identities, amounts)
    chosen = _search(sites, amounts, charged, identities)
    if chosen is None:
        return Build(
            designs, kit, issues=_shortfall(sites, amounts, charged, identities)
        )

    choices = tuple(
        Choice(
            requested=site.requested,
            member=member,
            alternatives=tuple(item for item in site.candidates if item is not member),
            named=site.named,
            uses=site.uses,
        )
        for site, member in zip(sites, chosen)
    )
    selection = {
        component_key(site.requested, identities): member
        for site, member in zip(sites, chosen)
    }
    return Build(
        tuple(_rebuild(design, selection, identities) for design in designs),
        kit,
        choices,
    )


def _sites(
    objectives: Sequence[DesignComponent],
    kit: PartKit,
    identities: Mapping[DesignComponent, str],
    amounts: Mapping[ComponentKey, int | None],
) -> tuple[_Site, ...]:
    """Find the abstract parts in these designs, each with the members that fit.

    Two sites that place one part object are one site: a design element is
    one part, however many times it is placed, in however many designs.
    """
    uses: dict[ComponentKey, int] = {}
    requested: dict[ComponentKey, DesignComponent] = {}
    defined = frozenset(kit.identities.values())
    for part in (leaf for design in objectives for leaf in _leaves(design)):
        if not _is_abstract(part, kit, identities, amounts, defined):
            continue
        key = component_key(part, identities)
        uses[key] = uses.get(key, 0) + 1
        requested.setdefault(key, part)

    sites: list[_Site] = []
    for key, count in uses.items():
        part = requested[key]
        candidates, named = _candidates(part, kit, identities, amounts)
        sites.append(_Site(part, count, candidates, named))
    # The most constrained site first, so a search fails early. Ties keep the
    # design's own order, which keeps a resolution reproducible.
    return tuple(sorted(sites, key=lambda site: len(site.candidates)))


def _leaves(objective: DesignComponent) -> Iterable[DesignComponent]:
    pending = [objective]
    while pending:
        node = pending.pop()
        children = [feature.part for feature in node.features if feature.part]
        if not children:
            yield node
            continue
        pending.extend(reversed(children))


def _is_abstract(
    part: DesignComponent,
    kit: PartKit,
    identities: Mapping[DesignComponent, str],
    amounts: Mapping[ComponentKey, int | None],
    defined: frozenset[str],
) -> bool:
    """Whether this part still needs a member of the kit to supply it.

    A part carrying a URI the kit defines is asking for that member by name,
    so it is already as concrete as a design can be, and a member sharing its
    display name is not a substitute for it. A URI the kit never heard of, the
    kind a canvas writes, says only where the part was drawn.
    """
    if not isinstance(part, Part) or part.features:
        return False
    key = component_key(part, identities)
    if key in amounts or part in kit.components:
        return False
    if isinstance(key, str) and key in defined:
        return False
    return bool(part.name) or bool(part.roles)


def _candidates(
    part: DesignComponent,
    kit: PartKit,
    identities: Mapping[DesignComponent, str],
    amounts: Mapping[ComponentKey, int | None],
) -> tuple[tuple[DesignComponent, ...], bool]:
    """The members that could supply this part, and whether a name chose them.

    A name the kit records narrows the kit by itself. Without one, the role
    does, which is how a design that labels a glyph with its role resolves.
    """
    named = tuple(kit.named(part.name or ""))
    pool = named or kit.components
    roles = {role_accession(role) for role in part.roles}
    fitting = tuple(
        member
        for member in pool
        if not member.features
        and _stocked(member, identities, amounts)
        and (not roles or not roles.isdisjoint(_roles(member)))
    )
    return fitting, bool(named)


def _roles(member: DesignComponent) -> set[str]:
    return {role_accession(role) for role in member.roles}


def _stocked(
    member: DesignComponent,
    identities: Mapping[DesignComponent, str],
    amounts: Mapping[ComponentKey, int | None],
) -> bool:
    amount = amounts.get(component_key(member, identities), 0)
    return amount is None or amount > 0


def _refusals(sites: Sequence[_Site], strict: bool) -> tuple[Issue, ...]:
    """Report the sites no member can supply, and the undecidable ones.

    Sites that ask for the same part against the same members are one
    report: a design that draws four unlabelled ribosome binding sites has
    one problem, not four.
    """
    missing = _group(site for site in sites if not site.candidates)
    unclear = (
        _group(
            site
            for site in sites
            if site.candidates and not site.named and len(site.candidates) > 1
        )
        if strict
        else {}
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
) -> dict[tuple[str, tuple[DesignComponent, ...]], int]:
    """Count sites that ask the same question, keyed by name and candidates."""
    counted: dict[tuple[str, tuple[DesignComponent, ...]], int] = {}
    for site in sites:
        key = (label(site.requested), site.candidates)
        counted[key] = counted.get(key, 0) + site.uses
    return counted


def _drawn(count: int) -> str:
    return "" if count == 1 else f" The design draws it {count} times."


def _names(members: Iterable[DesignComponent]) -> str:
    return ", ".join(label(item) for item in members)


def _charged(
    objectives: Sequence[DesignComponent],
    sites: Sequence[_Site],
    identities: Mapping[DesignComponent, str],
    amounts: Mapping[ComponentKey, int | None],
) -> dict[ComponentKey, int]:
    """Count what the designs already spend on parts resolving cannot move."""
    abstract = {component_key(site.requested, identities) for site in sites}
    charged: dict[ComponentKey, int] = {}
    for part in (leaf for design in objectives for leaf in _leaves(design)):
        key = component_key(part, identities)
        if key in abstract or key not in amounts:
            continue
        charged[key] = charged.get(key, 0) + 1
    return charged


def _search(
    sites: Sequence[_Site],
    amounts: Mapping[ComponentKey, int | None],
    charged: Mapping[ComponentKey, int],
    identities: Mapping[DesignComponent, str],
) -> tuple[DesignComponent, ...] | None:
    """Assign one member per site so that no holding is overspent."""
    spent = dict(charged)
    chosen: list[DesignComponent] = []

    def fits(member: DesignComponent, uses: int) -> bool:
        key = component_key(member, identities)
        amount = amounts.get(key)
        return amount is None or spent.get(key, 0) + uses <= amount

    def walk(index: int) -> bool:
        if index == len(sites):
            return True
        site = sites[index]
        for member in site.candidates:
            if not fits(member, site.uses):
                continue
            key = component_key(member, identities)
            spent[key] = spent.get(key, 0) + site.uses
            chosen.append(member)
            if walk(index + 1):
                return True
            chosen.pop()
            spent[key] -= site.uses
        return False

    return tuple(chosen) if walk(0) else None


def _shortfall(
    sites: Sequence[_Site],
    amounts: Mapping[ComponentKey, int | None],
    charged: Mapping[ComponentKey, int],
    identities: Mapping[DesignComponent, str],
) -> tuple[Issue, ...]:
    """Name the holdings a design outruns, not every site that wanted one.

    Each site fits a pool of holdings. A combination exists unless some group
    of sites together asks for more than the pools they draw on hold, so the
    report is the smallest such group: those sites and that shared stock.
    """
    pools = sorted({site.candidates for site in sites}, key=len)
    found: list[_Bottleneck] = []
    for selected in _subsets(pools):
        members = {
            component_key(item, identities): item for pool in selected for item in pool
        }
        if any(amounts.get(key) is None for key in members):
            continue
        drawing = tuple(
            site
            for site in sites
            if all(
                component_key(item, identities) in members for item in site.candidates
            )
        )
        demand = sum(site.uses for site in drawing)
        supply = sum(
            max((amounts.get(key) or 0) - charged.get(key, 0), 0) for key in members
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
) -> Iterable[tuple[tuple[DesignComponent, ...], ...]]:
    """Every group of pools, smallest first, while the count stays tractable."""
    limit = 10
    if len(pools) > limit:
        yield tuple(pools)
        return
    for size in range(1, len(pools) + 1):
        yield from combinations(pools, size)


def _rebuild(
    node: DesignComponent,
    selection: Mapping[ComponentKey, DesignComponent],
    identities: Mapping[DesignComponent, str],
) -> DesignComponent:
    """Rewrite a design so each abstract part is the member chosen for it."""
    chosen = selection.get(component_key(node, identities))
    if chosen is not None:
        return chosen
    if not node.features:
        return node

    replaced: dict[Feature, Feature] = {}
    features: list[Feature] = []
    for feature in node.features:
        part = feature.part
        if part is None:
            features.append(feature)
            continue
        rebuilt = _rebuild(part, selection, identities)
        if rebuilt is part:
            features.append(feature)
            continue
        placed = replace(feature, part=rebuilt, ref=None)
        replaced[feature] = placed
        features.append(placed)
    if not replaced:
        return node

    precedence = (
        tuple(
            (
                replaced.get(before, before) if isinstance(before, Feature) else before,
                replaced.get(after, after) if isinstance(after, Feature) else after,
            )
            for before, after in node.precedence
        )
        if node.precedence is not None
        else None
    )
    kind = type(node)
    if kind in (Circuit, TranscriptionUnit):
        return kind(
            node.name,
            features=tuple(features),
            annotations=node.annotations,
            sequences=node.sequences,
            types=node.types,
            roles=node.roles,
            identity=node.identity,
            display_id=node.display_id,
            precedence=precedence,
        )
    rebuilt_node = kind(
        node.name,
        types=node.types,
        roles=node.roles,
        features=tuple(features),
        annotations=node.annotations,
        sequences=node.sequences,
        identity=node.identity,
        display_id=node.display_id,
        precedence=precedence,
    )
    assert is_component(rebuilt_node)
    return rebuilt_node
