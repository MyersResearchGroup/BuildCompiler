"""Recover part occurrences and combinatorial declarations from an SBOL design."""

from collections import defaultdict
from graphlib import CycleError, TopologicalSorter

import sbol2

from ._sbol import top_levels, uris
from .inventory import KitIndex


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


def _ordered_components(
    definition: sbol2.ComponentDefinition,
) -> tuple[str, list[sbol2.Component], list[tuple[str, str]]]:
    components = {obj.identity: obj for obj in definition.components}
    precedes = sorted(
        {
            (constraint.subject, constraint.object)
            for constraint in definition.sequenceConstraints
            if constraint.restriction == sbol2.SBOL_RESTRICTION_PRECEDES
        }
    )
    recorded = [components[uri] for uri in sorted(components)]
    if any(
        before not in components or after not in components
        for before, after in precedes
    ):
        return "unresolved", recorded, precedes
    order = TopologicalSorter({uri: () for uri in components})
    for before, after in precedes:
        order.add(after, before)
    try:
        order.prepare()
    except CycleError:
        return "cyclic", recorded, precedes

    ordered = []
    while order.is_active():
        ready = order.get_ready()
        if len(ready) != 1:
            return "unspecified", recorded, precedes
        uri = ready[0]
        ordered.append(components[uri])
        order.done(uri)
    return "specified", ordered, precedes


def reconstruct_design(
    document: sbol2.Document,
    identity: str | None = None,
    *reference_documents: sbol2.Document,
    kit: KitIndex | None = None,
) -> dict:
    """Describe a design's recorded structure and optional exact-URI kit matches.

    The identity can select a component definition or a combinatorial derivation.
    When omitted, the design document must have one top-level composite.
    """
    objects = top_levels(document, *reference_documents)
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

    definitions: dict[str, dict] = {}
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
        order, children, precedes = _ordered_components(obj)
        definitions[uri] = {
            "display_id": obj.displayId,
            "roles": uris(obj.roles),
            "order": order,
            "components": [
                {"identity": child.identity, "definition": child.definition or None}
                for child in children
            ],
            "precedes": [list(edge) for edge in precedes],
        }
        references = [child.definition for child in children if child.definition]
        part_uris.update(references)
        pending.extend(references)

    derivations = {}
    for uri, obj in sorted(objects.items()):
        if not isinstance(obj, sbol2.CombinatorialDerivation):
            continue
        if isinstance(selected, sbol2.CombinatorialDerivation):
            if uri != identity:
                continue
        elif obj.masterTemplate not in definitions:
            continue
        variables = {}
        for variable in sorted(obj.variableComponents, key=lambda item: item.identity):
            variants = uris(variable.variants)
            part_uris.update(variants)
            variables[variable.identity] = {
                "component": variable.variable or None,
                "operator": variable.repeat or None,
                "variants": variants,
                "variant_collections": uris(variable.variantCollections),
                "variant_derivations": uris(variable.variantDerivations),
            }
        derivations[uri] = {
            "template": obj.masterTemplate or None,
            "variables": variables,
        }

    matches = {}
    if kit is not None:
        containers: dict[str, list[str]] = defaultdict(list)
        for uri, record in sorted(kit["definitions"].items()):
            for child in record["contains"]:
                containers[child].append(uri)
        for uri in sorted(part_uris):
            record = kit["definitions"].get(uri)
            matches[uri] = {
                "listed_definition": record is not None,
                "implementations": list(record["implementations"]) if record else [],
                "containing_definitions": containers[uri],
            }
    return {
        "design": root or None,
        "definitions": dict(sorted(definitions.items())),
        "derivations": derivations,
        "kit_matches": matches,
        "unresolved": sorted(unresolved),
    }
