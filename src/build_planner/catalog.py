"""Catalogs of defined parts. A catalog is the standard, not the bench."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .design import DesignComponent, Feature, Plasmid, is_component

if TYPE_CHECKING:
    from .sbol.records import Binding, DomainObject

ComponentKey = str | DesignComponent

#: Words that name a part's role rather than the part. A design tool labels a
#: glyph "GFP_CDS" or "pTet promoter", so a role word is dropped before a name
#: is matched against a catalog. A design that carries only a role word, such
#: as "RBS", names no part and resolves through its role instead.
_ROLE_WORDS = frozenset(
    {
        "cds",
        "coding",
        "gene",
        "insulator",
        "part",
        "pro",
        "prom",
        "promoter",
        "rbs",
        "site",
        "ter",
        "term",
        "terminator",
    }
)


def display_key(name: str) -> str:
    """Reduce a name to what identifies the part in it.

    Case, spacing, and separators do not distinguish two spellings of one
    part, and neither does a role word beside it.
    """
    words = [
        word
        for word in re.split(r"[\s_\-.]+", name.strip().casefold())
        if word and word not in _ROLE_WORDS
    ]
    return "".join(words)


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
    position. ``display_names`` are the names a design calls a member by, such
    as the promoter R0040_pTet drawn as "pTet", so that reading a design against
    this kit is an auditable mapping rather than a string coincidence.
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
    display_names: Mapping[DesignComponent, tuple[str, ...]] = field(
        default_factory=dict[DesignComponent, tuple[str, ...]]
    )

    def named(self, name: str) -> tuple[DesignComponent, ...]:
        """Members this name identifies, by catalog name or by display name.

        Empty when the name identifies no member, which is the answer for a
        design that labels a part with nothing but its role.
        """
        key = display_key(name)
        if not key:
            return ()
        return tuple(
            member
            for member in self.components
            if key
            in {
                display_key(spelling)
                for spelling in (
                    member.name or "",
                    *self.display_names.get(member, ()),
                )
                if spelling
            }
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
