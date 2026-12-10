"""What a session at one bench has to build, before any kit is consulted.

A design is taken from the bench wherever the bench holds it, and assembled
from its children everywhere else, so nothing inside a holding needs to be
well formed, chosen, or charged. What remains is a set of assembly steps,
each after its inputs, and the leaves those steps draw on: the ones the bench
holds, and the open ones a kit must supply.

None of this depends on a kit. Levels do not either, because whatever member
a kit chooses for an open leaf enters its step at level zero.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypeAlias

from .catalog import ComponentKey
from .design import DesignComponent, Feature, Order, Plasmid, is_plasmid_role, is_vector
from .inventory import Bench
from .issues import Issue, IssueKind, label

__all__ = ["Input", "Open", "Path", "Step", "Survey", "Taken", "survey"]

Path: TypeAlias = tuple[Feature, ...]


@dataclass(frozen=True, slots=True)
class Taken:
    """A material the bench holds, placed at ``path``."""

    item: DesignComponent
    path: Path


@dataclass(frozen=True, slots=True)
class Open:
    """A leaf the bench does not hold, placed at ``path``."""

    part: DesignComponent
    path: Path


@dataclass(frozen=True, slots=True, eq=False)
class Step:
    """One assembly: its product, and the inputs it closes together.

    ``backbone`` is the input the parts close into, when the design places
    one. Without it, the kit's acceptor for this level closes the assembly.
    """

    product: DesignComponent
    path: Path
    level: int
    parts: tuple[Input, ...]
    backbone: Input | None


Input = Step | Taken | Open


@dataclass(frozen=True, slots=True)
class Survey:
    """The steps a session runs, lowest level first, and what they draw on.

    ``taken`` and ``open`` hold one entry per placement, so a part placed
    twice is drawn twice; a unit two designs share is one step, drawn once.
    """

    steps: tuple[Step, ...]
    taken: tuple[Taken, ...]
    open: tuple[Open, ...]
    issues: tuple[Issue, ...]


def survey(objectives: tuple[DesignComponent, ...], bench: Bench) -> Survey:
    """Find the steps that build every objective the bench does not hold."""
    steps: dict[ComponentKey, Step] = {}
    taken: list[Taken] = []
    opened: list[Open] = []
    issues: list[Issue] = []

    def visit(
        node: DesignComponent | None, path: Path, ancestors: frozenset[ComponentKey]
    ) -> Input | None:
        if node is None:
            issues.append(_missing(path, ancestors))
            return None
        key = bench.key(node)
        if key in ancestors:
            issues.append(
                Issue(IssueKind.CYCLIC, f"Cyclic component {label(node)}.", path)
            )
            return None
        if (built := steps.get(key)) is not None:
            return built
        if path and (bench.stocked(node) or (bench.holds(node) and not node.features)):
            # An exhausted leaf stays a use, so the ledger reports it short.
            taken.append(material := Taken(node, path))
            return material
        if not node.features:
            opened.append(leaf := Open(node, path))
            return leaf
        if node.order is not Order.SPECIFIED:
            message = f"{label(node)} is {node.order.value}."
            issues.append(Issue(IssueKind.UNORDERED, message, path))
            return None

        lineage = ancestors | {key}
        visited = [
            visit(feature.part, (*path, feature), lineage) for feature in node.features
        ]
        inputs = tuple(entry for entry in visited if entry is not None)
        if len(inputs) != len(visited):
            return None
        backbone, parts = _split(inputs)
        if backbone is not None and not parts:
            message = f"{label(node)} has a backbone and needs at least one part."
            issues.append(Issue(IssueKind.MISSING_PART, message, path))
            return None
        level = 1 + max(_level(entry) for entry in inputs)
        steps[key] = step = Step(node, path, level, parts, backbone)
        return step

    for objective in objectives:
        if not bench.stocked(objective):
            visit(objective, (), frozenset())
    ordered = sorted(steps.values(), key=lambda step: step.level)
    return Survey(tuple(ordered), tuple(taken), tuple(opened), tuple(issues))


def _level(entry: Input) -> int:
    return entry.level if isinstance(entry, Step) else 0


def _design_of(entry: Input) -> DesignComponent:
    if isinstance(entry, Step):
        return entry.product
    return entry.item if isinstance(entry, Taken) else entry.part


def _split(inputs: tuple[Input, ...]) -> tuple[Input | None, tuple[Input, ...]]:
    """Prefer a vector-role input as the backbone, then the first plasmid."""
    designs = [_design_of(entry) for entry in inputs]
    at = next((index for index, item in enumerate(designs) if is_vector(item)), None)
    if at is None:
        at = next(
            (
                index
                for index, item in enumerate(designs)
                if isinstance(item, Plasmid) or is_plasmid_role(item)
            ),
            None,
        )
    if at is None:
        return None, inputs
    return inputs[at], inputs[:at] + inputs[at + 1 :]


def _missing(path: Path, ancestors: frozenset[ComponentKey]) -> Issue:
    feature = path[-1]
    target = feature.ref or feature.identity or "a component"
    if feature.ref in ancestors:
        return Issue(IssueKind.CYCLIC, f"Cyclic component {target}.", path)
    return Issue(IssueKind.MISSING_COMPONENT, f"Missing component {target}.", path)
