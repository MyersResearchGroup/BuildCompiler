"""What stopped a build from being planned.

Resolving a design against a kit and planning its assemblies both report in
these terms, so one list of issues describes a build however far it got.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .design import DesignComponent, Feature

__all__ = ["Issue", "IssueKind", "label"]


class IssueKind(StrEnum):
    MISSING_PART = "missing_part"
    MISSING_BACKBONE = "missing_backbone"
    SHORT_STOCK = "short_stock"
    MISSING_COMPONENT = "missing_component"
    CYCLIC = "cyclic"
    UNORDERED = "unordered"
    AMBIGUOUS_PART = "ambiguous_part"
    NO_SPAN = "no_span"


@dataclass(frozen=True, slots=True)
class Issue:
    """One reason a kit and a bench cannot build the objective."""

    kind: IssueKind
    message: str
    path: tuple[Feature, ...] = ()


def label(component: DesignComponent) -> str:
    """Name a component as a person reading an issue would recognize it."""
    return component.name or component.display_id or component.identity or "this part"
