"""Catalogs of defined parts. A catalog is the standard, not the bench."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .design import DesignComponent, Feature, Plasmid, is_component

if TYPE_CHECKING:
    from .sbol.records import Binding, DomainObject

ComponentKey = str | DesignComponent


def component_key(
    component: DesignComponent, identities: Mapping[DesignComponent, str]
) -> ComponentKey:
    """Use the full SBOL URI when known, or the authored object itself."""
    return component.identity or identities.get(component) or component


def target_key(
    feature: Feature, identities: Mapping[DesignComponent, str]
) -> ComponentKey | None:
    """Identify the definition referenced by a placement."""
    if feature.ref is not None:
        return feature.ref
    if feature.part is not None:
        return component_key(feature.part, identities)
    return None


@dataclass(frozen=True, slots=True)
class Catalog:
    """The directly declared members of a named catalog."""

    name: str
    members: tuple[DesignComponent, ...]


@dataclass(frozen=True, slots=True)
class PartKit:
    """Every part and plasmid a standard defines.

    ``acceptors`` are the backbones an assembly can close into. ``identities``
    maps a member to its SBOL URI when the catalog was loaded from a document or
    a shipped kit. ``resistances`` names the antibiotic each acceptor selects
    for, which is what lets a level be planned against a marker rather than a
    position.
    """

    name: str
    components: tuple[DesignComponent, ...]
    catalogs: tuple[Catalog, ...] = ()
    acceptors: tuple[DesignComponent, ...] = ()
    identities: Mapping[DesignComponent, str] = field(
        default_factory=dict[DesignComponent, str]
    )
    resistances: Mapping[DesignComponent, str] = field(
        default_factory=dict[DesignComponent, str]
    )

    @property
    def parts(self) -> tuple[DesignComponent, ...]:
        return self.components

    @property
    def plasmids(self) -> tuple[Plasmid, ...]:
        return tuple(item for item in self.components if isinstance(item, Plasmid))

    def containers(self, part: DesignComponent) -> tuple[DesignComponent, ...]:
        """Members that directly reference this definition."""
        expected = component_key(part, self.identities)
        return tuple(
            member
            for member in self.components
            if any(
                target_key(feature, self.identities) == expected
                for feature in member.features
            )
        )

    def plasmids_containing(self, part: DesignComponent) -> tuple[Plasmid, ...]:
        return tuple(
            item for item in self.containers(part) if isinstance(item, Plasmid)
        )


def component_identities(
    bindings: Mapping[DomainObject, Binding],
) -> dict[DesignComponent, str]:
    """Copy component URIs out of an SBOL binding map."""
    return {
        key: binding.identity for key, binding in bindings.items() if is_component(key)
    }


def feature_bindings(bindings: Mapping[DomainObject, Binding]) -> dict[Feature, str]:
    return {
        key: binding.identity
        for key, binding in bindings.items()
        if isinstance(key, Feature)
    }
