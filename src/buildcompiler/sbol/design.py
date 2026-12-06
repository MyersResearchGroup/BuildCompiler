"""Recover part occurrences and combinatorial declarations from an SBOL design."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from typing import Literal

import sbol3
from sbol3.toplevel import TopLevel

from .records import (
    ComponentOccurrence,
    ComponentOrder,
    component_order,
    identity_of,
    index_top_levels,
    read_feature,
    reference_uri,
    sorted_uris,
)

OccurrencePath = tuple[str, ...]
OccurrenceResolution = Literal["resolved", "missing_reference", "unresolved", "cycle"]


@dataclass(frozen=True)
class DesignDefinition:
    identity: str
    display_id: str | None
    roles: tuple[str, ...]
    order: ComponentOrder
    components: tuple[ComponentOccurrence, ...]
    precedes: tuple[tuple[str | None, str | None], ...]


@dataclass(frozen=True)
class DesignOccurrence:
    """A position in the authored SBOL hierarchy, identified by its feature path."""

    path: OccurrencePath
    definition_uri: str | None
    resolution: OccurrenceResolution
    child_order: ComponentOrder | None = None

    @property
    def depth(self) -> int:
        return len(self.path)


@dataclass(frozen=True, slots=True, eq=False)
class Occurrence:
    """A navigable occurrence in a design's authored hierarchy."""

    definition_uri: str | None
    _definitions: Mapping[str, DesignDefinition] = field(repr=False)
    parent: Occurrence | None = field(default=None, repr=False)
    feature: ComponentOccurrence | None = None

    @property
    def definition(self) -> DesignDefinition | None:
        if self.definition_uri is None:
            return None
        return self._definitions.get(self.definition_uri)

    @property
    def resolution(self) -> OccurrenceResolution:
        if self.definition_uri is None:
            return "missing_reference"
        ancestor = self.parent
        while ancestor is not None:
            if ancestor.definition_uri == self.definition_uri:
                return "cycle"
            ancestor = ancestor.parent
        return "resolved" if self.definition is not None else "unresolved"

    @property
    def path(self) -> OccurrencePath:
        features: list[str] = []
        node: Occurrence | None = self
        while node is not None:
            if node.feature is not None:
                features.append(node.feature.identity)
            node = node.parent
        return tuple(reversed(features))

    @property
    def depth(self) -> int:
        return len(self.path)

    @property
    def children(self) -> tuple[Occurrence, ...]:
        """Return direct child occurrences in the design's recorded order."""
        definition = self.definition
        if definition is None or self.resolution == "cycle":
            return ()
        return tuple(
            Occurrence(child.definition, self._definitions, parent=self, feature=child)
            for child in definition.components
        )

    def walk(self) -> Iterator[Occurrence]:
        """Yield this occurrence and its descendants in preorder."""
        pending: list[Occurrence] = [self]
        while pending:
            node = pending.pop()
            yield node
            pending.extend(reversed(node.children))


@dataclass(frozen=True, kw_only=True)
class PartOccurrence(ComponentOccurrence):
    part: DesignDefinition | None


@dataclass(frozen=True)
class TranscriptionUnit:
    identity: str
    order: ComponentOrder | None
    parts: tuple[PartOccurrence, ...]


@dataclass(frozen=True)
class TranscriptionUnitOccurrence:
    identity: str | None
    unit: TranscriptionUnit


@dataclass(frozen=True)
class Circuit:
    identity: str
    order: ComponentOrder
    transcription_units: tuple[TranscriptionUnitOccurrence, ...]


@dataclass(frozen=True)
class VariableFeatureDeclaration:
    feature: str | None
    cardinality: str | None
    variants: tuple[str, ...]
    variant_collections: tuple[str, ...]
    variant_derivations: tuple[str, ...]


@dataclass(frozen=True)
class Derivation:
    template: str | None
    variables: Mapping[str, VariableFeatureDeclaration]


@dataclass(frozen=True)
class Design:
    identity: str
    root_uri: str | None
    definitions: Mapping[str, DesignDefinition]
    derivations: Mapping[str, Derivation]
    unresolved: tuple[str, ...]

    @property
    def root(self) -> Occurrence:
        """Return the root occurrence, or the unresolved root reference."""
        return Occurrence(self.root_uri, self.definitions)

    def walk_occurrences(self) -> Iterator[DesignOccurrence]:
        """Yield flat, serializable records for the authored hierarchy."""
        for node in self.root.walk():
            resolution = node.resolution
            definition = node.definition if resolution == "resolved" else None
            yield DesignOccurrence(
                node.path,
                node.definition_uri,
                resolution,
                definition.order if definition is not None else None,
            )

    def as_circuit(self, *, transcription_units: Iterable[str]) -> Circuit:
        """Interpret selected SBOL definitions as units in the recorded circuit.

        Select the root for a standalone unit, or select definitions referred to
        by direct occurrences in a composite root.
        """
        root = self.root.definition
        if root is None:
            raise ValueError("Circuit requires a resolved root definition")

        units = set(transcription_units)
        if not units:
            raise ValueError("Select at least one transcription unit definition URI")
        if root.identity in units:
            if len(units) != 1:
                raise ValueError(
                    "Select the root as a standalone unit or select its children"
                )
            return Circuit(
                identity=root.identity,
                order="specified",
                transcription_units=(
                    TranscriptionUnitOccurrence(None, self._unit(root.identity)),
                ),
            )

        unknown = units - {child.definition for child in root.components}
        if unknown:
            raise ValueError(
                f"Transcription units must be direct children of the circuit: {sorted(unknown)}"
            )
        unit_definitions = {uri: self._unit(uri) for uri in units}
        return Circuit(
            identity=root.identity,
            order=root.order,
            transcription_units=tuple(
                TranscriptionUnitOccurrence(
                    child.identity, unit_definitions[child.definition]
                )
                for child in root.components
                if child.definition is not None and child.definition in units
            ),
        )

    def _unit(self, uri: str) -> TranscriptionUnit:
        definition = self.definitions.get(uri)
        components = definition.components if definition is not None else ()
        return TranscriptionUnit(
            identity=uri,
            order=definition.order if definition is not None else None,
            parts=tuple(
                PartOccurrence(
                    identity=child.identity,
                    definition=child.definition,
                    name=child.name,
                    roles=child.roles,
                    orientation=child.orientation,
                    location_uris=child.location_uris,
                    part=self.definitions.get(child.definition)
                    if child.definition is not None
                    else None,
                )
                for child in components
            ),
        )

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


def extract_toplevel_definition(doc: sbol3.Document) -> sbol3.Component:
    """Find the unique composite definition that is unused by other definitions."""
    definitions = [obj for obj in doc.objects if isinstance(obj, sbol3.Component)]
    children = {
        identity_of(obj): [
            feature
            for feature in obj.features
            if isinstance(feature, sbol3.SubComponent)
        ]
        for obj in definitions
    }
    used = {
        reference_uri(feature.instance_of)
        for features in children.values()
        for feature in features
    }
    candidates = sorted(
        (
            obj
            for obj in definitions
            if children[identity_of(obj)] and obj.identity not in used
        ),
        key=identity_of,
    )
    if len(candidates) == 1:
        return candidates[0]
    identities = [obj.identity for obj in candidates]
    raise ValueError(
        f"Expected one top-level design; supply a design URI. Found {identities}"
    )


def _read_definition(
    definition: sbol3.Component, objects: Mapping[str, TopLevel]
) -> DesignDefinition:
    components = {
        feature.identity: feature
        for child in definition.features
        if isinstance(child, sbol3.SubComponent)
        and isinstance(feature := read_feature(child, objects), ComponentOccurrence)
    }
    local_features = {
        identity_of(child) for child in definition.features
    } - components.keys()
    precedes = sorted(
        {
            (reference_uri(constraint.subject), reference_uri(constraint.object))
            for constraint in definition.constraints
            if constraint.restriction == sbol3.SBOL_PRECEDES
            and reference_uri(constraint.subject) not in local_features
            and reference_uri(constraint.object) not in local_features
        },
        key=lambda edge: (edge[0] or "", edge[1] or ""),
    )
    order, identities = component_order(components.keys(), precedes)
    return DesignDefinition(
        identity=identity_of(definition),
        display_id=definition.display_id,
        roles=sorted_uris(definition.roles),
        order=order,
        components=tuple(components[uri] for uri in identities),
        precedes=tuple(precedes),
    )


def _read_derivation(derivation: sbol3.CombinatorialDerivation) -> Derivation:
    return Derivation(
        template=reference_uri(derivation.template),
        variables={
            identity_of(variable): VariableFeatureDeclaration(
                feature=reference_uri(variable.variable),
                cardinality=variable.cardinality or None,
                variants=sorted_uris(variable.variants),
                variant_collections=sorted_uris(variable.variant_collections),
                variant_derivations=sorted_uris(variable.variant_derivations),
            )
            for variable in sorted(derivation.variable_features, key=identity_of)
        },
    )


def reconstruct_design(
    document: sbol3.Document,
    identity: str | None = None,
    *reference_documents: sbol3.Document,
) -> Design:
    """Read a design's structure and combinatorial declarations.

    The identity can select a component definition or a combinatorial derivation.
    When omitted, the design document must have one top-level composite.
    """
    objects = index_top_levels(document, *reference_documents)
    if identity is None:
        identity = identity_of(extract_toplevel_definition(document))
    selected = objects.get(identity)
    if selected is None:
        raise ValueError(f"SBOL design or derivation not found: {identity}")
    if isinstance(selected, sbol3.CombinatorialDerivation):
        root = reference_uri(selected.template)
    elif isinstance(selected, sbol3.Component):
        root = identity_of(selected)
    else:
        raise TypeError(
            f"Expected an SBOL Component or CombinatorialDerivation at {identity}"
        )

    definitions: dict[str, DesignDefinition] = {}
    unresolved: set[str] = set()
    pending = [root] if root else []
    while pending:
        uri = pending.pop()
        if uri in definitions or uri in unresolved:
            continue
        obj = objects.get(uri)
        if not isinstance(obj, sbol3.Component):
            unresolved.add(uri)
            continue
        definition = _read_definition(obj, objects)
        definitions[uri] = definition
        pending.extend(
            child.definition for child in definition.components if child.definition
        )

    if isinstance(selected, sbol3.CombinatorialDerivation):
        derivations = {identity: _read_derivation(selected)}
    else:
        derivations = {
            uri: _read_derivation(obj)
            for uri, obj in sorted(objects.items())
            if isinstance(obj, sbol3.CombinatorialDerivation)
            and obj.template is not None
            and str(obj.template) in definitions
        }

    return Design(
        identity=identity,
        root_uri=root or None,
        definitions=dict(sorted(definitions.items())),
        derivations=derivations,
        unresolved=tuple(sorted(unresolved)),
    )
