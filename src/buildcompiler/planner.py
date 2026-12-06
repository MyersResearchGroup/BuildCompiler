"""Resolve objectives against inventory records and report design evidence."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from enum import StrEnum

from lab import Protocol
from lab.deck import Deck
from lab.experiments.cloning.types import Assembly

from .design import Component, Implementation, Inventory, Occurrence, PartKit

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
    kit: PartKit
    evidence: tuple[Evidence, ...] = ()
    protocols: tuple[PlannedProtocol, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class UnresolvedBuild:
    objective: Component
    kit: PartKit
    issues: tuple[PlanningIssue, ...]
    evidence: tuple[Evidence, ...] = ()


PlanningResult = BuildPlan | UnresolvedBuild


@dataclass(frozen=True, slots=True)
class BuildPlanner:
    inventory: Inventory

    def plan(self, objective: Component, kit: PartKit) -> PlanningResult:
        """Resolve an existing objective or report evidence from its authored design."""
        implementations: dict[Component, list[Implementation]] = defaultdict(list)
        for record in self.inventory.implementations:
            if record.component is not None:
                implementations[record.component].append(record)

        kit_components = set(kit.components)
        existing = tuple(implementations.get(objective, ()))
        if existing:
            return BuildPlan(
                objective=objective,
                kit=kit,
                evidence=(
                    Evidence(
                        component=objective,
                        path=(),
                        in_kit=objective in kit_components,
                        implementations=existing,
                    ),
                ),
            )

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

        # A populated BuildPlan would return here, after the evidence walk.
        # - objective, the requested design definition and its authored occurrences.
        # - kit, the catalog of component definitions.
        # - implementations, inventory records indexed by component.
        # - evidence, catalog and inventory matches tied to occurrence paths.
        return UnresolvedBuild(
            objective=objective,
            kit=kit,
            issues=tuple(issues),
            evidence=tuple(evidence),
        )
