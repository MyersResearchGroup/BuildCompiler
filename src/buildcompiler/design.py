"""Recover part occurrences and combinatorial declarations from an SBOL design."""

from collections.abc import Mapping
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from operator import attrgetter
from typing import Literal

import sbol2

from .sbol import index_top_levels, sorted_uris

ComponentOrder = Literal["specified", "unspecified", "cyclic", "unresolved"]


@dataclass(frozen=True)
class ComponentOccurrence:
    identity: str
    definition: str | None


@dataclass(frozen=True)
class DesignDefinition:
    identity: str
    display_id: str | None
    roles: tuple[str, ...]
    order: ComponentOrder
    components: tuple[ComponentOccurrence, ...]
    precedes: tuple[tuple[str | None, str | None], ...]


@dataclass(frozen=True)
class VariableComponent:
    component: str | None
    operator: str | None
    variants: tuple[str, ...]
    variant_collections: tuple[str, ...]
    variant_derivations: tuple[str, ...]


@dataclass(frozen=True)
class Derivation:
    template: str | None
    variables: Mapping[str, VariableComponent]


@dataclass(frozen=True)
class Design:
    identity: str
    root_uri: str | None
    definitions: Mapping[str, DesignDefinition]
    derivations: Mapping[str, Derivation]
    unresolved: tuple[str, ...]

    @property
    def referenced_definitions(self) -> tuple[str, ...]:
        """Return the URIs named by component occurrences and direct variants."""
        references = {
            component.definition
            for definition in self.definitions.values()
            for component in definition.components
            if component.definition
        }
        references.update(
            variant
            for derivation in self.derivations.values()
            for variable in derivation.variables.values()
            for variant in variable.variants
        )
        return tuple(sorted(references))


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
    return DesignDefinition(
        identity=definition.identity,
        display_id=definition.displayId,
        roles=sorted_uris(definition.roles),
        order=order,
        components=tuple(
            ComponentOccurrence(uri, components[uri].definition or None)
            for uri in identities
        ),
        precedes=tuple(precedes),
    )


def _read_derivation(derivation: sbol2.CombinatorialDerivation) -> Derivation:
    return Derivation(
        template=derivation.masterTemplate or None,
        variables={
            variable.identity: VariableComponent(
                component=variable.variable or None,
                operator=variable.repeat or None,
                variants=sorted_uris(variable.variants),
                variant_collections=sorted_uris(variable.variantCollections),
                variant_derivations=sorted_uris(variable.variantDerivations),
            )
            for variable in sorted(
                derivation.variableComponents, key=attrgetter("identity")
            )
        },
    )


def reconstruct_design(
    document: sbol2.Document,
    identity: str | None = None,
    *reference_documents: sbol2.Document,
) -> Design:
    """Read a design's structure and combinatorial declarations.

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
        pending.extend(
            child.definition for child in definition.components if child.definition
        )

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

    return Design(
        identity=identity,
        root_uri=root or None,
        definitions=dict(sorted(definitions.items())),
        derivations=derivations,
        unresolved=tuple(sorted(unresolved)),
    )
