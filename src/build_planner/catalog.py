"""Catalogs of defined parts. A catalog is the standard, not the bench."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TypeAlias

from .design import DesignComponent, Plasmid

ComponentKey: TypeAlias = str | DesignComponent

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


def component_key(component: DesignComponent) -> ComponentKey:
    """Use the component's SBOL URI when it has one, or the object itself.

    An authored component that no document defines is identified by itself,
    so two parts of one name remain two parts.
    """
    return component.identity or component


@dataclass(frozen=True, slots=True)
class Catalog:
    """The directly declared members of a named catalog."""

    name: str
    members: tuple[DesignComponent, ...]


@dataclass(frozen=True, slots=True)
class PartKit:
    """Every part and plasmid a standard defines.

    ``acceptors`` are the backbones an assembly can close into. A member
    carries its own SBOL URI, so there is one answer to what identifies it.
    ``resistances`` names the antibiotic each acceptor selects
    for, which is what lets a level be planned against a marker rather than a
    position. ``display_names`` are the names a design calls a member by, such
    as the promoter R0040_pTet drawn as "pTet", so that reading a design against
    this kit is an auditable mapping rather than a string coincidence.

    ``sites`` are the junctions this standard joins parts on, each under the
    name the standard gives it. ``junctions`` names the site that precedes a
    part of each role, and ``spans`` the pair of sites a unit occupies at each
    position, so what sits between a product's parts is read from the standard
    rather than invented. A kit leaving these empty joins its parts directly.
    """

    name: str
    components: tuple[DesignComponent, ...]
    catalogs: tuple[Catalog, ...] = ()
    acceptors: tuple[DesignComponent, ...] = ()
    resistances: Mapping[DesignComponent, str] = field(
        default_factory=dict[DesignComponent, str]
    )
    display_names: Mapping[DesignComponent, tuple[str, ...]] = field(
        default_factory=dict[DesignComponent, tuple[str, ...]]
    )
    sites: Mapping[str, DesignComponent] = field(
        default_factory=dict[str, DesignComponent]
    )
    junctions: Mapping[str, str | None] = field(default_factory=dict[str, str | None])
    spans: tuple[tuple[str, str], ...] = ()
    _by_display_key: Mapping[str, tuple[DesignComponent, ...]] = field(
        init=False, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        index: dict[str, list[DesignComponent]] = {}
        for member in self.components:
            spellings = (member.name, *self.display_names.get(member, ()))
            for key in {display_key(spelling) for spelling in spellings if spelling}:
                index.setdefault(key, []).append(member)
        frozen = {key: tuple(members) for key, members in index.items()}
        object.__setattr__(self, "_by_display_key", frozen)

    def named(self, name: str) -> tuple[DesignComponent, ...]:
        """Members this name identifies, by catalog name or by display name.

        Empty when the name identifies no member, which is the answer for a
        design that labels a part with nothing but its role.
        """
        key = display_key(name)
        return self._by_display_key.get(key, ()) if key else ()

    @property
    def plasmids(self) -> tuple[Plasmid, ...]:
        return tuple(item for item in self.components if isinstance(item, Plasmid))

    def containers(self, part: DesignComponent) -> tuple[DesignComponent, ...]:
        """Members that directly reference this definition."""
        expected = component_key(part)
        return tuple(
            member
            for member in self.components
            if any(feature.target == expected for feature in member.features)
        )
