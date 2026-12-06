"""SBOL vocabulary, identity bindings, and record queries."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from functools import partial
from graphlib import CycleError, TopologicalSorter
from typing import Literal

import sbol3
from rdflib import Namespace, URIRef
from sbol3.feature import Feature
from sbol3.identified import Identified
from sbol3.toplevel import TopLevel

from .. import design

SBOL = Namespace(sbol3.SBOL3_NS)
COMPONENT_KIND = URIRef(
    "https://github.com/MyersResearchGroup/BuildCompiler/vocab/componentKind"
)
COMPONENT_KINDS: dict[str, type[design.Component]] = {
    "part": design.Part,
    "transcription_unit": design.TranscriptionUnit,
    "circuit": design.Circuit,
    "plasmid": design.Plasmid,
}
_PLASMID_ROLES = {"SO:0000155", "SO:0000637"}

DomainObject = (
    design.Component | design.Annotation | design.Sequence | design.Implementation
)


ComponentOrder = Literal["specified", "unspecified", "cyclic", "unresolved"]


@dataclass(frozen=True, kw_only=True)
class FeatureRecord:
    identity: str
    name: str | None
    roles: tuple[str, ...]
    orientation: str | None
    location_uris: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class ComponentOccurrence(FeatureRecord):
    definition: str | None


def identity_of(obj: Identified) -> str:
    if not obj.identity:
        raise ValueError("SBOL record has no assigned identity")
    return obj.identity


def index_top_levels(*documents: sbol3.Document) -> dict[str, TopLevel]:
    """Index exact URIs, preferring the first document for duplicate records."""
    objects: dict[str, TopLevel] = {}
    for document in documents:
        for obj in document.objects:
            objects.setdefault(identity_of(obj), obj)
    return objects


def collection_scope(
    objects: Mapping[str, TopLevel], collection_uris: Iterable[str] = ()
) -> dict[str, TopLevel | None]:
    """Find the records reachable from the selected collections, by URI."""
    roots = set(collection_uris)
    for uri in sorted(roots):
        if uri not in objects:
            raise ValueError(f"SBOL collection not found: {uri}")
        if not isinstance(objects[uri], sbol3.Collection):
            raise TypeError(f"Expected an SBOL Collection at {uri}")
    if not roots:
        roots = {
            uri for uri, obj in objects.items() if isinstance(obj, sbol3.Collection)
        } or set(objects)

    pending = list(roots)
    scope: dict[str, TopLevel | None] = {}
    while pending:
        uri = pending.pop()
        if uri in scope:
            continue
        obj = objects.get(uri)
        scope[uri] = obj
        if isinstance(obj, sbol3.Collection):
            pending.extend(map(str, obj.members))
        elif isinstance(obj, sbol3.Implementation) and obj.built:
            pending.append(str(obj.built))
        elif isinstance(obj, sbol3.Component):
            pending.extend(
                str(feature.instance_of)
                for feature in obj.features
                if isinstance(feature, sbol3.SubComponent) and feature.instance_of
            )
    return dict(sorted(scope.items()))


def reference_uri(value: str | None) -> str | None:
    return str(value) if value is not None else None


def sorted_uris(values: Iterable[str]) -> tuple[str, ...]:
    return tuple(sorted(set(map(str, values))))


def role_accession(role: str) -> str:
    for prefix in ("http://", "https://"):
        for namespace in (
            "identifiers.org/",
            "identifiers.org/so/",
            "purl.obolibrary.org/obo/",
        ):
            if role.startswith(prefix + namespace):
                accession = role.removeprefix(prefix + namespace).replace("SO_", "SO:")
                if accession.startswith("SO:"):
                    return accession
    return role


def has_plasmid_role(roles: Iterable[str]) -> bool:
    return bool(_PLASMID_ROLES.intersection(map(role_accession, roles)))


def read_feature(feature: Feature, objects: Mapping[str, TopLevel]) -> FeatureRecord:
    roles = tuple(feature.roles)
    definition_uri = None
    if isinstance(feature, sbol3.SubComponent):
        definition_uri = reference_uri(feature.instance_of)
        target = objects.get(definition_uri) if definition_uri is not None else None
        if isinstance(target, sbol3.Component) and (
            feature.role_integration == sbol3.SBOL3_NS + "mergeRoles"
            or (feature.role_integration is None and not roles)
        ):
            roles += tuple(target.roles)
    locations = (
        feature.locations
        if isinstance(
            feature,
            (sbol3.SubComponent, sbol3.LocalSubComponent, sbol3.SequenceFeature),
        )
        else ()
    )
    create = (
        partial(ComponentOccurrence, definition=definition_uri)
        if isinstance(feature, sbol3.SubComponent)
        else FeatureRecord
    )
    return create(
        identity=identity_of(feature),
        name=feature.name,
        roles=sorted_uris(roles),
        orientation=feature.orientation,
        location_uris=sorted_uris(map(identity_of, locations)),
    )


def component_order(
    components: Collection[str],
    precedes: list[tuple[str | None, str | None]],
) -> tuple[ComponentOrder, list[str]]:
    by_identity = sorted(components)
    order: TopologicalSorter[str] = TopologicalSorter({uri: () for uri in components})
    for before, after in precedes:
        if (
            before is None
            or after is None
            or before not in components
            or after not in components
        ):
            return "unresolved", by_identity
        order.add(after, before)
    try:
        order.prepare()
    except CycleError:
        return "cyclic", by_identity

    ordered: list[str] = []
    while order.is_active():
        ready = order.get_ready()
        if len(ready) != 1:
            return "unspecified", by_identity
        uri = ready[0]
        ordered.append(uri)
        order.done(uri)
    return "specified", ordered


@dataclass(frozen=True, slots=True)
class Binding:
    identity: str
    namespace: str | None = None
    source: Identified | None = field(default=None, repr=False, compare=False)


def catalog_bindings(
    namespace: str,
    prefix: str,
    entries: Iterable[tuple[design.Component, str, tuple[str, ...]]],
) -> dict[DomainObject, Binding]:
    """Associate a catalog's Python definitions and occurrences with SBOL identities."""
    bindings: dict[DomainObject, Binding] = {}
    for component, display_id, feature_ids in entries:
        identity = f"{prefix}/{display_id}"
        bindings[component] = Binding(identity, namespace)
        for occurrence, feature_id in zip(
            component.occurrences, feature_ids, strict=True
        ):
            bindings[occurrence] = Binding(f"{identity}/{feature_id}")
    return bindings
