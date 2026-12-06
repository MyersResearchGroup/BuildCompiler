"""Recover part occurrences and combinatorial declarations from an SBOL design."""

from graphlib import CycleError, TopologicalSorter
from operator import attrgetter
from typing import Literal, TypedDict

import sbol2

from .inventory import KitIndex, KitMatch, match_definitions
from .sbol import index_top_levels, sorted_uris

ComponentOrder = Literal["specified", "unspecified", "cyclic", "unresolved"]


class ComponentOccurrence(TypedDict):
    identity: str
    definition: str | None


class DesignDefinition(TypedDict):
    display_id: str | None
    roles: list[str]
    order: ComponentOrder
    components: list[ComponentOccurrence]
    precedes: list[list[str | None]]


class VariableComponent(TypedDict):
    component: str | None
    operator: str | None
    variants: list[str]
    variant_collections: list[str]
    variant_derivations: list[str]


class Derivation(TypedDict):
    template: str | None
    variables: dict[str, VariableComponent]


class Design(TypedDict):
    design: str | None
    definitions: dict[str, DesignDefinition]
    derivations: dict[str, Derivation]
    kit_matches: dict[str, KitMatch]
    unresolved: list[str]


def extract_toplevel_definition(doc: sbol2.Document) -> sbol2.ComponentDefinition:
    """Find the unique composite definition that is unused by other definitions."""
    definitions = list(doc.componentDefinitions)
    used = {child.definition for obj in definitions for child in obj.components}
    candidates = sorted(
        (obj for obj in definitions if obj.components and obj.identity not in used),
        key=lambda obj: obj.identity,
    )
    if len(candidates) == 1:
        return candidates[0]
    identities = [obj.identity for obj in candidates]
    raise ValueError(
        f"Expected one top-level design; supply a design URI. Found {identities}"
    )


def _component_order(
    components: dict[str, sbol2.Component],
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


def _read_definition(definition: sbol2.ComponentDefinition) -> DesignDefinition:
    components = {child.identity: child for child in definition.components}
    precedes = sorted(
        {
            (constraint.subject, constraint.object)
            for constraint in definition.sequenceConstraints
            if constraint.restriction == sbol2.SBOL_RESTRICTION_PRECEDES
        },
        key=lambda edge: (edge[0] or "", edge[1] or ""),
    )
    order, identities = _component_order(components, precedes)
    return {
        "display_id": definition.displayId,
        "roles": sorted_uris(definition.roles),
        "order": order,
        "components": [
            {"identity": uri, "definition": components[uri].definition or None}
            for uri in identities
        ],
        "precedes": [list(edge) for edge in precedes],
    }


def _read_derivation(derivation: sbol2.CombinatorialDerivation) -> Derivation:
    return {
        "template": derivation.masterTemplate or None,
        "variables": {
            variable.identity: {
                "component": variable.variable or None,
                "operator": variable.repeat or None,
                "variants": sorted_uris(variable.variants),
                "variant_collections": sorted_uris(variable.variantCollections),
                "variant_derivations": sorted_uris(variable.variantDerivations),
            }
            for variable in sorted(
                derivation.variableComponents, key=attrgetter("identity")
            )
        },
    }


def reconstruct_design(
    document: sbol2.Document,
    identity: str | None = None,
    *reference_documents: sbol2.Document,
    kit: KitIndex | None = None,
) -> Design:
    """Describe a design's recorded structure and optional exact-URI kit matches.

    The identity can select a component definition or a combinatorial derivation.
    When omitted, the design document must have one top-level composite.
    """
    objects = index_top_levels(document, *reference_documents)
    if identity is None:
        identity = extract_toplevel_definition(document).identity
    selected = objects.get(identity)
    if selected is None:
        raise ValueError(f"SBOL design or derivation not found: {identity}")
    if isinstance(selected, sbol2.CombinatorialDerivation):
        root = selected.masterTemplate
    elif isinstance(selected, sbol2.ComponentDefinition):
        root = selected.identity
    else:
        raise TypeError(
            f"Expected an SBOL ComponentDefinition or CombinatorialDerivation at {identity}"
        )

    definitions: dict[str, DesignDefinition] = {}
    unresolved: set[str] = set()
    part_uris: set[str] = set()
    pending = [root] if root else []
    while pending:
        uri = pending.pop()
        if uri in definitions or uri in unresolved:
            continue
        obj = objects.get(uri)
        if not isinstance(obj, sbol2.ComponentDefinition):
            unresolved.add(uri)
            continue
        definition = _read_definition(obj)
        definitions[uri] = definition
        references = [
            child["definition"]
            for child in definition["components"]
            if child["definition"]
        ]
        part_uris.update(references)
        pending.extend(references)

    if isinstance(selected, sbol2.CombinatorialDerivation):
        derivations = {identity: _read_derivation(selected)}
    else:
        derivations = {
            uri: _read_derivation(obj)
            for uri, obj in sorted(objects.items())
            if isinstance(obj, sbol2.CombinatorialDerivation)
            and obj.masterTemplate is not None
            and obj.masterTemplate in definitions
        }

    matches = {}
    if kit is not None:
        part_uris.update(
            variant
            for derivation in derivations.values()
            for variable in derivation["variables"].values()
            for variant in variable["variants"]
        )
        matches = match_definitions(kit, part_uris)
    return {
        "design": root or None,
        "definitions": dict(sorted(definitions.items())),
        "derivations": derivations,
        "kit_matches": matches,
        "unresolved": sorted(unresolved),
    }
