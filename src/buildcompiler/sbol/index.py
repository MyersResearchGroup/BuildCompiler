"""Index collection membership, definitions, and implementation records."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

import sbol3

from ..design import DesignComponent, Plasmid, features_of
from ..kits import KitPreset
from .reader import Reader
from .records import collection_scope, index_top_levels, reference_uri, sorted_uris


@dataclass(frozen=True, slots=True)
class RecordedBuild:
    """An SBOL implementation record and the component URI it built."""

    identity: str
    built: str | None


@dataclass(frozen=True, slots=True)
class Match:
    """A definition, when the index has it, and the members that contain it."""

    definition: DesignComponent | None
    containers: tuple[DesignComponent, ...]

    @property
    def plasmids(self) -> tuple[Plasmid, ...]:
        return tuple(item for item in self.containers if isinstance(item, Plasmid))


@dataclass(frozen=True, slots=True)
class CollectionIndex:
    """Documents indexed as shared design objects plus the URIs that did not resolve."""

    collections: Mapping[str, tuple[str, ...]]
    members: Mapping[str, DesignComponent]
    implementations: Mapping[str, RecordedBuild]
    unresolved: tuple[str, ...]
    kits: Mapping[str, KitPreset]

    def for_kit(self, identity: str) -> CollectionIndex:
        """Restrict the index to records reachable from one kit's collections."""
        kit = self.kits[identity]
        visited: set[str] = set()
        pending = list(kit.collections)
        while pending:
            uri = pending.pop()
            if uri in visited:
                continue
            visited.add(uri)
            if uri in self.collections:
                pending.extend(self.collections[uri])
            elif uri in self.members:
                pending.extend(_child_uris(self.members[uri]))
            elif uri in self.implementations:
                built = self.implementations[uri].built
                if built is not None:
                    pending.append(built)
        implementations = {
            uri: record
            for uri, record in self.implementations.items()
            if uri in visited
        }
        return CollectionIndex(
            collections={
                uri: members
                for uri, members in self.collections.items()
                if uri in visited
            },
            members={
                uri: member for uri, member in self.members.items() if uri in visited
            },
            implementations=implementations,
            unresolved=tuple(uri for uri in self.unresolved if uri in visited),
            kits={identity: kit},
        )

    def match_definitions(self, identities: Iterable[str]) -> dict[str, Match]:
        """Look up exact SBOL identities and their direct containers."""
        containers: dict[str, dict[int, DesignComponent]] = defaultdict(dict)
        for member in self.members.values():
            for child in _child_uris(member):
                containers[child][id(member)] = member
        return {
            identity: Match(
                self.members.get(identity),
                tuple(
                    sorted(
                        containers[identity].values(),
                        key=lambda item: item.identity or "",
                    )
                ),
            )
            for identity in sorted(set(identities))
        }

    def builds_of(self, identity: str) -> tuple[RecordedBuild, ...]:
        """Implementation records whose built component is this URI."""
        return tuple(
            sorted(
                (
                    record
                    for record in self.implementations.values()
                    if record.built == identity
                ),
                key=lambda record: record.identity,
            )
        )


def index_collections(
    document: sbol3.Document,
    *reference_documents: sbol3.Document,
    collection_identities: Iterable[str] = (),
    kits: Iterable[KitPreset] = (),
) -> CollectionIndex:
    """Index collection members, their definitions, and implementation records.

    The first document wins when a URI is repeated. Kit collection roots are
    included. With no roots and no kits, every collection is indexed, or every
    top-level record when a document has no collections.
    """
    objects = index_top_levels(document, *reference_documents)
    roots = set(collection_identities)
    kits_by_identity: dict[str, KitPreset] = {}
    for kit in kits:
        if kits_by_identity.setdefault(kit.identity, kit) != kit:
            raise ValueError(f"Conflicting declarations for kit: {kit.identity}")
        roots.update(kit.collections)
    scope = collection_scope(objects, roots)
    reader = Reader(document, *reference_documents)
    collections: dict[str, tuple[str, ...]] = {}
    members: dict[str, DesignComponent] = {}
    implementations: dict[str, RecordedBuild] = {}
    unresolved: list[str] = []
    for identity, obj in scope.items():
        if obj is None:
            unresolved.append(identity)
        elif isinstance(obj, sbol3.Collection):
            collections[identity] = sorted_uris(obj.members)
        elif isinstance(obj, sbol3.Implementation):
            implementations[identity] = RecordedBuild(
                identity, reference_uri(obj.built)
            )
        elif isinstance(obj, sbol3.Component):
            members[identity] = reader.read_design(identity)
    return CollectionIndex(
        collections=collections,
        members=members,
        implementations=implementations,
        unresolved=tuple(unresolved),
        kits=dict(sorted(kits_by_identity.items())),
    )


def _child_uris(member: DesignComponent) -> tuple[str, ...]:
    uris: list[str] = []
    for feature in features_of(member):
        if feature.part is not None and feature.part.identity:
            uris.append(feature.part.identity)
        elif feature.ref:
            uris.append(feature.ref)
    return tuple(uris)
