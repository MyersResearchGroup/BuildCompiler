"""Index the parts and implementation records in exported SBOL 2 kits."""

from collections import defaultdict
from collections.abc import Iterable
from typing import TypedDict

import sbol2

from .sbol import index_top_levels, sorted_uris


class KitDefinition(TypedDict):
    display_id: str | None
    name: str | None
    types: list[str]
    roles: list[str]
    contains: list[str]
    implementations: list[str]


class KitIndex(TypedDict):
    collections: dict[str, list[str]]
    definitions: dict[str, KitDefinition]
    implementations: dict[str, str | None]
    unresolved: list[str]


class KitMatch(TypedDict):
    listed_definition: bool
    implementations: list[str]
    containing_definitions: list[str]


def match_definitions(kit: KitIndex, identities: Iterable[str]) -> dict[str, KitMatch]:
    """Look up kit records and direct containers for each referenced definition."""
    definitions = kit["definitions"]
    containers: dict[str, list[str]] = defaultdict(list)
    for identity, record in sorted(definitions.items()):
        for child in record["contains"]:
            containers[child].append(identity)

    matches: dict[str, KitMatch] = {}
    for identity in sorted(set(identities)):
        record = definitions.get(identity)
        matches[identity] = {
            "listed_definition": record is not None,
            "implementations": list(record["implementations"]) if record else [],
            "containing_definitions": containers[identity],
        }
    return matches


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

    collections: dict[str, list[str]] = {}
    definitions: dict[str, KitDefinition] = {}
    implementations: dict[str, str | None] = {}
    by_built: dict[str, list[str]] = defaultdict(list)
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
            implementations[identity] = obj.built or None
            if obj.built:
                by_built[obj.built].append(identity)
                pending.append(obj.built)
        elif isinstance(obj, (sbol2.ComponentDefinition, sbol2.ModuleDefinition)):
            if isinstance(obj, sbol2.ComponentDefinition):
                children = obj.components
                types = sorted_uris(obj.types)
            else:
                children = [*obj.modules, *obj.functionalComponents]
                types = []
            contains = sorted_uris(
                [child.definition for child in children if child.definition]
            )
            definitions[identity] = {
                "display_id": obj.displayId,
                "name": obj.name,
                "types": types,
                "roles": sorted_uris(obj.roles),
                "contains": contains,
                "implementations": [],
            }
            pending.extend(contains)

    for identity, definition in definitions.items():
        definition["implementations"] = sorted(by_built[identity])
    return {
        "collections": dict(sorted(collections.items())),
        "definitions": dict(sorted(definitions.items())),
        "implementations": dict(sorted(implementations.items())),
        "unresolved": sorted(unresolved),
    }
