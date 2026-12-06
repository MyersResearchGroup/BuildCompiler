"""Index the parts and implementation records in exported SBOL 3 kits."""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from operator import attrgetter

import sbol3

from ..kits import KitPreset
from .records import (
    ComponentOccurrence,
    FeatureRecord,
    collection_scope,
    has_plasmid_role,
    identity_of,
    index_top_levels,
    read_feature,
    reference_uri,
    role_accession,
    sorted_uris,
)


@dataclass(frozen=True)
class KitImplementation:
    identity: str
    built: str | None


@dataclass(frozen=True)
class KitDefinition:
    identity: str
    display_id: str | None
    name: str | None
    types: tuple[str, ...]
    roles: tuple[str, ...]
    features: tuple[FeatureRecord, ...]
    implementations: tuple[KitImplementation, ...] = ()

    @property
    def components(self) -> tuple[ComponentOccurrence, ...]:
        return tuple(
            feature
            for feature in self.features
            if isinstance(feature, ComponentOccurrence)
        )

    def features_with_role(self, role: str) -> tuple[FeatureRecord, ...]:
        accession = role_accession(role)
        return tuple(
            feature
            for feature in self.features
            if accession in map(role_accession, feature.roles)
        )

    @property
    def recognition_sites(self) -> tuple[FeatureRecord, ...]:
        return self.features_with_role("SO:0001687")

    @property
    def contains(self) -> tuple[str, ...]:
        return tuple(
            sorted({child.definition for child in self.components if child.definition})
        )


@dataclass(frozen=True)
class Plasmid(KitDefinition):
    """A kit definition explicitly annotated as a plasmid in the SBOL export."""


@dataclass(frozen=True)
class KitMatch:
    definition: KitDefinition | None
    containing_definitions: tuple[KitDefinition, ...]

    @property
    def plasmids(self) -> tuple[Plasmid, ...]:
        """Return plasmids with a direct occurrence of the matched definition."""
        return tuple(
            container
            for container in self.containing_definitions
            if isinstance(container, Plasmid)
        )


@dataclass(frozen=True)
class KitIndex:
    collections: Mapping[str, tuple[str, ...]]
    definitions: Mapping[str, KitDefinition]
    implementations: Mapping[str, KitImplementation]
    unresolved: tuple[str, ...]
    kits: Mapping[str, KitPreset] = field(default_factory=dict[str, KitPreset])

    def for_kit(self, identity: str) -> "KitIndex":
        """Restrict the index to the records reachable from one kit's collections."""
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
            elif uri in self.definitions:
                pending.extend(self.definitions[uri].contains)
            elif uri in self.implementations:
                built = self.implementations[uri].built
                if built is not None:
                    pending.append(built)

        implementations = {
            uri: record
            for uri, record in self.implementations.items()
            if uri in visited
        }
        return KitIndex(
            collections={
                uri: members
                for uri, members in self.collections.items()
                if uri in visited
            },
            definitions={
                uri: replace(
                    definition,
                    implementations=tuple(
                        item
                        for item in definition.implementations
                        if item.identity in implementations
                    ),
                )
                for uri, definition in self.definitions.items()
                if uri in visited
            },
            implementations=implementations,
            unresolved=tuple(uri for uri in self.unresolved if uri in visited),
            kits={identity: kit},
        )

    def match_definitions(self, identities: Iterable[str]) -> dict[str, KitMatch]:
        """Look up exact SBOL identities and their recorded direct containers."""
        containers: dict[str, list[KitDefinition]] = defaultdict(list)
        for definition in sorted(self.definitions.values(), key=attrgetter("identity")):
            for child in definition.contains:
                containers[child].append(definition)
        return {
            identity: KitMatch(
                self.definitions.get(identity), tuple(containers[identity])
            )
            for identity in sorted(set(identities))
        }


def index_collections(
    document: sbol3.Document,
    *reference_documents: sbol3.Document,
    collection_identities: Iterable[str] = (),
    kits: Iterable[KitPreset] = (),
) -> KitIndex:
    """Index collection members, their definitions, and structural references.

    Include the collection roots named by each supplied kit. With no explicit
    roots or kits, use all collections in the exports.
    For exports without collections, use the documents' top-level records.
    """
    objects = index_top_levels(document, *reference_documents)
    roots = set(collection_identities)
    kits_by_identity: dict[str, KitPreset] = {}
    for kit in kits:
        if kits_by_identity.setdefault(kit.identity, kit) != kit:
            raise ValueError(f"Conflicting declarations for kit: {kit.identity}")
        roots.update(kit.collections)
    collections: dict[str, tuple[str, ...]] = {}
    definitions: dict[str, KitDefinition] = {}
    implementations: dict[str, KitImplementation] = {}
    by_built: dict[str, list[KitImplementation]] = defaultdict(list)
    unresolved: set[str] = set()
    for identity, obj in collection_scope(objects, roots).items():
        if obj is None:
            unresolved.add(identity)
        elif isinstance(obj, sbol3.Collection):
            collections[identity] = sorted_uris(obj.members)
        elif isinstance(obj, sbol3.Implementation):
            implementation = KitImplementation(identity, reference_uri(obj.built))
            implementations[identity] = implementation
            if implementation.built:
                by_built[implementation.built].append(implementation)
        elif isinstance(obj, sbol3.Component):
            roles = sorted_uris(obj.roles)
            definition_type = Plasmid if has_plasmid_role(roles) else KitDefinition
            definition = definition_type(
                identity=identity,
                display_id=obj.display_id,
                name=obj.name,
                types=sorted_uris(obj.types),
                roles=roles,
                features=tuple(
                    read_feature(feature, objects)
                    for feature in sorted(obj.features, key=identity_of)
                ),
            )
            definitions[identity] = definition

    for identity, records in by_built.items():
        if identity in definitions:
            definitions[identity] = replace(
                definitions[identity],
                implementations=tuple(sorted(records, key=attrgetter("identity"))),
            )
    return KitIndex(
        collections=dict(sorted(collections.items())),
        definitions=dict(sorted(definitions.items())),
        implementations=dict(sorted(implementations.items())),
        unresolved=tuple(sorted(unresolved)),
        kits=dict(sorted(kits_by_identity.items())),
    )
