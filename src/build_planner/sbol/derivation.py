"""Combinatorial derivations over a design template."""

from __future__ import annotations

from dataclasses import dataclass

from ..design import DesignComponent, Feature


@dataclass(frozen=True, slots=True)
class VariantSite:
    """One variable feature and the component URIs that can fill it."""

    feature: Feature
    variants: tuple[DesignComponent, ...]
    variant_uris: tuple[str, ...]
    cardinality: str | None = None
    identity: str | None = None
    variant_collection_uris: tuple[str, ...] = ()
    variant_derivation_uris: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Derivation:
    """A combinatorial derivation and the template it varies."""

    identity: str
    template: DesignComponent | None
    sites: tuple[VariantSite, ...]
    template_uri: str | None = None
