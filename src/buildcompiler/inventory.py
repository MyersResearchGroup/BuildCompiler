"""Index the parts and implementation records in exported SBOL 2 kits."""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from operator import attrgetter

import sbol2

from .sbol import index_top_levels, sorted_uris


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
    contains: tuple[str, ...]
    implementations: tuple[KitImplementation, ...] = ()


@dataclass(frozen=True)
class KitMatch:
    definition: KitDefinition | None
    containing_definitions: tuple[KitDefinition, ...]


@dataclass(frozen=True)
class KitIndex:
    collections: Mapping[str, tuple[str, ...]]
    definitions: Mapping[str, KitDefinition]
    implementations: Mapping[str, KitImplementation]
    unresolved: tuple[str, ...]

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
    document: sbol2.Document,
    *reference_documents: sbol2.Document,
    collection_identities: Iterable[str] = (),
) -> KitIndex:
    """Index collection members, their definitions, and structural references.

    With no explicit collection selection, use all collections in the exports.
    For exports without collections, use the documents' top-level records.
    """
    objects = index_top_levels(document, *reference_documents)
    roots = set(collection_identities)
    for identity in sorted(roots):
        if identity not in objects:
            raise ValueError(f"SBOL collection not found: {identity}")
        if not isinstance(objects[identity], sbol2.Collection):
            raise TypeError(f"Expected an SBOL Collection at {identity}")
    if not roots:
        roots = {
            uri for uri, obj in objects.items() if isinstance(obj, sbol2.Collection)
        } or set(objects)

    collections: dict[str, tuple[str, ...]] = {}
    definitions: dict[str, KitDefinition] = {}
    implementations: dict[str, KitImplementation] = {}
    by_built: dict[str, list[KitImplementation]] = defaultdict(list)
    unresolved: set[str] = set()
    visited: set[str] = set()
    pending = list(roots)
    while pending:
        identity = pending.pop()
        if identity in visited:
            continue
        visited.add(identity)
        obj = objects.get(identity)
        if obj is None:
            unresolved.add(identity)
        elif isinstance(obj, sbol2.Collection):
            collections[identity] = sorted_uris(obj.members)
            pending.extend(collections[identity])
        elif isinstance(obj, sbol2.Implementation):
            implementation = KitImplementation(identity, obj.built or None)
            implementations[identity] = implementation
            if implementation.built:
                by_built[implementation.built].append(implementation)
                pending.append(implementation.built)
        elif isinstance(obj, (sbol2.ComponentDefinition, sbol2.ModuleDefinition)):
            if isinstance(obj, sbol2.ComponentDefinition):
                children = obj.components
                types = sorted_uris(obj.types)
            else:
                children = [*obj.modules, *obj.functionalComponents]
                types = ()
            contains = sorted_uris(
                [child.definition for child in children if child.definition]
            )
            definitions[identity] = KitDefinition(
                identity=identity,
                display_id=obj.displayId,
                name=obj.name,
                types=types,
                roles=sorted_uris(obj.roles),
                contains=contains,
            )
            pending.extend(contains)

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
    )
