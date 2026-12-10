"""Choose the kit members that supply a session's open leaves.

An open leaf names a part and its role but not the member of a kit that
supplies it. One choice constrains the next, because two sites drawing on one
holding cannot both take the last of it, so members are chosen by searching
combinations against the stock left once fixed uses are charged: a
combination the bench cannot supply is rejected whole.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations

from .catalog import ComponentKey, PartKit
from .design import DesignComponent, Part
from .inventory import Bench
from .issues import Issue, IssueKind, label
from .survey import Open, Path
from .vocab import accessions

__all__ = ["Site", "Use", "choose", "sites"]

#: Past this many candidate pools, a shortfall is reported against all of
#: them together rather than searched for its smallest cause.
_MAX_EXHAUSTIVE_POOLS = 10


@dataclass(frozen=True, slots=True)
class Site:
    """One open part, every place it is drawn, and the members that fit it."""

    requested: DesignComponent
    paths: tuple[Path, ...]
    candidates: tuple[DesignComponent, ...]
    named: bool

    @property
    def uses(self) -> int:
        return len(self.paths)


@dataclass(frozen=True, slots=True)
class Use:
    """One draw on the bench that no choice can move."""

    item: DesignComponent
    path: Path


def sites(
    opened: Iterable[Open], kit: PartKit, bench: Bench
) -> tuple[tuple[Site, ...], tuple[Issue, ...]]:
    """Group open leaves into sites, and refuse those this kit cannot match.

    Two placements of one part object are one site: a design element is one
    part, however many times it is placed. A leaf the kit defines, or one with
    nothing to match by, names a member this bench lacks.
    """
    paths: dict[ComponentKey, list[Path]] = {}
    requested: dict[ComponentKey, DesignComponent] = {}
    issues: list[Issue] = []
    defined = frozenset(member.identity for member in kit.components if member.identity)
    for leaf in opened:
        if not _is_abstract(leaf.part, kit, bench, defined):
            message = f"No holding supplies {label(leaf.part)}."
            issues.append(Issue(IssueKind.MISSING_PART, message, leaf.path))
            continue
        key = bench.key(leaf.part)
        paths.setdefault(key, []).append(leaf.path)
        requested.setdefault(key, leaf.part)
    found = [
        Site(requested[key], tuple(drawn), *_candidates(requested[key], kit, bench))
        for key, drawn in paths.items()
    ]
    # The most constrained site first, so a search fails early. Ties keep the
    # design's own order, which keeps a choice reproducible.
    return tuple(sorted(found, key=lambda site: len(site.candidates))), tuple(issues)


def _is_abstract(
    part: DesignComponent, kit: PartKit, bench: Bench, defined: frozenset[str]
) -> bool:
    """Whether this leaf asks a kit for a member rather than naming one.

    A part carrying a URI the kit defines is asking for that member by name,
    and a member sharing its display name is not a substitute for it. A URI
    the kit never heard of, the kind a canvas writes, says only where the part
    was drawn.
    """
    if not isinstance(part, Part) or part in kit.components:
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
    A part whose name no member bears and which carries no role says nothing
    about what would supply it, so nothing does.
    """
    named = kit.named(part.name or "")
    roles = accessions(part.roles)
    if not named and not roles:
        return (), False
    fitting = tuple(
        member
        for member in named or kit.components
        if not member.features
        and bench.stocked(member)
        and (not roles or not roles.isdisjoint(accessions(member.roles)))
    )
    return fitting, bool(named)


def choose(
    found: Sequence[Site], bench: Bench, fixed: Sequence[Use], *, strict: bool
) -> tuple[tuple[DesignComponent, ...], tuple[Issue, ...]]:
    """Pick one member per site so that no holding is overspent.

    Returns the members in site order, or the issues that prevent any choice.
    """
    issues = [*_refusals(found, strict), *_overspent(fixed, bench)]
    if issues:
        return (), tuple(issues)
    charged = Counter(bench.key(use.item) for use in fixed)
    chosen = _search(found, bench, charged)
    if chosen is None:
        return (), (_shortfall(found, bench, charged),)
    return chosen, ()


def _refusals(found: Sequence[Site], strict: bool) -> list[Issue]:
    """Report the sites no member fits, and under ``strict`` the open ones.

    Sites that ask for the same part against the same members are one report:
    a design that draws four unlabelled ribosome binding sites has one
    problem, not four.
    """
    issues: list[Issue] = []
    for (name, _), drawn in _group(site for site in found if not site.candidates):
        message = f"No holding of this kit supplies {name}.{_drawn(drawn)}"
        issues.append(Issue(IssueKind.MISSING_PART, message, drawn[0]))
    undecided = (
        site for site in found if strict and not site.named and len(site.candidates) > 1
    )
    for (name, pool), drawn in _group(undecided):
        message = (
            f"{name} fits {len(pool)} holdings and the design does not choose "
            f"between them: {_names(pool)}.{_drawn(drawn)}"
        )
        issues.append(Issue(IssueKind.AMBIGUOUS_PART, message, drawn[0]))
    return issues


def _group(
    found: Iterable[Site],
) -> Iterable[tuple[tuple[str, tuple[DesignComponent, ...]], list[Path]]]:
    """Gather sites that ask the same question, keyed by name and candidates."""
    grouped: dict[tuple[str, tuple[DesignComponent, ...]], list[Path]] = {}
    for site in found:
        grouped.setdefault((label(site.requested), site.candidates), []).extend(
            site.paths
        )
    return grouped.items()


def _drawn(paths: Sequence[Path]) -> str:
    return "" if len(paths) == 1 else f" The design draws it {len(paths)} times."


def _names(members: Iterable[DesignComponent]) -> str:
    return ", ".join(label(item) for item in members)


def _overspent(fixed: Sequence[Use], bench: Bench) -> list[Issue]:
    """Report each holding the fixed uses alone draw past its amount."""
    first: dict[ComponentKey, Use] = {}
    counts: Counter[ComponentKey] = Counter()
    for use in fixed:
        key = bench.key(use.item)
        counts[key] += 1
        first.setdefault(key, use)
    issues: list[Issue] = []
    for key, count in counts.items():
        amount = bench.amount(first[key].item)
        if amount is not None and count > amount:
            message = (
                f"This plan uses {count} of {label(first[key].item)} "
                f"and the bench holds {amount}."
            )
            issues.append(Issue(IssueKind.SHORT_STOCK, message, first[key].path))
    return issues


def _search(
    found: Sequence[Site], bench: Bench, charged: Mapping[ComponentKey, int]
) -> tuple[DesignComponent, ...] | None:
    spent = Counter(charged)
    chosen: list[DesignComponent] = []

    def fits(member: DesignComponent, uses: int) -> bool:
        amount = bench.amount(member)
        return amount is None or spent[bench.key(member)] + uses <= amount

    def walk(index: int) -> bool:
        if index == len(found):
            return True
        site = found[index]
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
    found: Sequence[Site], bench: Bench, charged: Mapping[ComponentKey, int]
) -> Issue:
    """Name the holdings a session outruns, not every site that wanted one.

    Each site fits a pool of holdings. A combination exists unless some group
    of sites, with the fixed uses of the same holdings, asks for more than
    those holdings hold, so the report is the smallest such group.
    """
    pools = sorted({site.candidates for site in found}, key=len)
    tightest: tuple[tuple[Site, ...], tuple[DesignComponent, ...], int, int] | None = (
        None
    )
    for selected in _subsets(pools):
        members = {bench.key(item): item for pool in selected for item in pool}
        amounts = {key: bench.amount(item) for key, item in members.items()}
        if None in amounts.values():
            continue
        drawing = tuple(
            site
            for site in found
            if all(bench.key(item) in members for item in site.candidates)
        )
        demand = sum(site.uses for site in drawing) + sum(
            charged.get(key, 0) for key in members
        )
        supply = sum(amount or 0 for amount in amounts.values())
        if demand > supply and (
            tightest is None
            or (len(drawing), len(members)) < (len(tightest[0]), len(tightest[1]))
        ):
            tightest = (drawing, tuple(members.values()), demand, supply)
    if tightest is None:
        return Issue(
            IssueKind.SHORT_STOCK,
            "The bench cannot supply every part of this plan at once.",
        )
    drawing, members, demand, supply = tightest
    names = dict.fromkeys(label(site.requested) for site in drawing)
    asked = ", ".join(names)
    # Naming the holdings says something only when the request does not.
    between = (
        ""
        if {label(item) for item in members} == set(names)
        else (f" between {_names(members)}")
    )
    return Issue(
        IssueKind.SHORT_STOCK,
        f"This plan uses {demand} of {asked} and the bench holds {supply}{between}.",
        drawing[0].paths[0] if drawing else (),
    )


def _subsets(
    pools: Sequence[tuple[DesignComponent, ...]],
) -> Iterable[tuple[tuple[DesignComponent, ...], ...]]:
    """Every group of pools, smallest first, while the count stays tractable."""
    if len(pools) > _MAX_EXHAUSTIVE_POOLS:
        yield tuple(pools)
        return
    for size in range(1, len(pools) + 1):
        yield from combinations(pools, size)
