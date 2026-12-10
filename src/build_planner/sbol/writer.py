"""Write Python designs as SBOL documents."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import cast
from urllib.parse import urlsplit

import sbol3
from rdflib import RDF, Graph, URIRef
from rdflib import Literal as RdfLiteral

from ..design import (
    Annotation,
    DesignComponent,
    Endpoint,
    Feature,
    Sequence,
    iter_components,
)
from .records import (
    COMPONENT_KIND,
    COMPONENT_KINDS,
    SBOL,
    Binding,
    DomainObject,
    identity_of,
    sorted_uris,
)

Placed = Feature | Annotation
DesignRecord = DesignComponent | Sequence | Placed


@dataclass(frozen=True, slots=True)
class ExportedDesign:
    document: sbol3.Document
    objective_uri: str
    bindings: Mapping[DomainObject, Binding]


@dataclass(frozen=True, slots=True)
class ExportedDesigns:
    """One document holding several designs, each named by its own URI.

    A build yields a plasmid per assembly, and they share the parts they are
    built from, so one document records them together with one copy of each
    part.
    """

    document: sbol3.Document
    objective_uris: tuple[str, ...]
    bindings: Mapping[DomainObject, Binding]


class Writer:
    """Write Python designs as SBOL documents in a chosen namespace.

    ``bindings`` gives objects the identities a reader assigned them, so that
    a design read from SBOL is written back under its own URIs.
    """

    def __init__(
        self, *, namespace: str, bindings: Mapping[DomainObject, Binding] | None = None
    ) -> None:
        namespace = namespace.rstrip("/")
        parsed = urlsplit(namespace)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("SBOL export requires an absolute HTTP(S) namespace")
        self._namespace = namespace
        self._bindings = dict(bindings or {})

    def write_design(self, objective: DesignComponent) -> ExportedDesign:
        """Return a fresh SBOL document and the identities assigned to its objects."""
        exported = self.write_designs(objective)
        return ExportedDesign(
            exported.document, exported.objective_uris[0], exported.bindings
        )

    def write_designs(self, *objectives: DesignComponent) -> ExportedDesigns:
        """Write several designs into one document, sharing their parts.

        A part two designs both place is written once, under one identity, so
        the document records that they are built from the same part.
        """
        if not objectives:
            raise ValueError("SBOL export needs a design to write")
        components = tuple(
            dict.fromkeys(
                component
                for objective in objectives
                for component in iter_components(objective)
            )
        )
        emission = _Emission(self._namespace, self._bindings, components)
        return ExportedDesigns(
            emission.document(),
            tuple(emission.bindings[objective].identity for objective in objectives),
            emission.bindings,
        )


class _Emission:
    """One document being written: its identities, and the triples so far."""

    def __init__(
        self,
        namespace: str,
        seeded: Mapping[DomainObject, Binding],
        components: tuple[DesignComponent, ...],
    ) -> None:
        self.namespace = namespace
        self.seeded = seeded
        self.components = components
        self.graph = Graph()
        self.source_graphs: dict[sbol3.Document, Graph] = {}
        self.reserved = self._reserved()
        self.bindings: dict[DomainObject, Binding] = {}
        self._assign()

    def document(self) -> sbol3.Document:
        for model, binding in self.bindings.items():
            if isinstance(model, Sequence):
                self._write_sequence(model, binding)
        for component in self.components:
            self._write_component(component)
        document = sbol3.Document()
        triples = self.graph.serialize(format="nt").splitlines()
        document.read_string("\n".join(sorted(triples)), sbol3.NTRIPLES)
        return document

    def _reserved(self) -> set[str]:
        """Every URI the designs or the seeded bindings already claim."""
        reserved = {binding.identity for binding in self.seeded.values()}
        for component in self.components:
            for node in (
                component,
                *component.features,
                *component.annotations,
                *component.sequences,
            ):
                if node.identity is not None:
                    reserved.add(node.identity)
            for edge in component.precedence or ():
                reserved.update(
                    endpoint for endpoint in edge if isinstance(endpoint, str)
                )
        return reserved

    def _assign(self) -> None:
        for component in self.components:
            owner = self._bind_top_level(component)
            for sequence in component.sequences:
                self._bind_top_level(sequence)
            for index, feature in enumerate(
                (*component.features, *component.annotations), start=1
            ):
                if feature in self.bindings:
                    raise ValueError(
                        "Use a distinct feature or annotation object for each placement"
                    )
                self.bindings[feature] = self._binding_for(
                    feature, owner.identity, f"feature_{index}"
                )
                if isinstance(feature, Feature):
                    if feature.part is None:
                        raise ValueError(
                            f"Cannot export unresolved occurrence in {owner.identity}"
                        )
                    self._bind_top_level(feature.part)

        claimed: set[str] = set()
        for binding in self.bindings.values():
            if binding.identity in claimed:
                raise ValueError(
                    f"Multiple Python objects claim SBOL identity {binding.identity}"
                )
            claimed.add(binding.identity)

    def _bind_top_level(self, model: DesignComponent | Sequence) -> Binding:
        binding = self.bindings.get(model)
        if binding is None:
            default_name = "sequence" if isinstance(model, Sequence) else "component"
            label = (
                re.sub(r"[^a-zA-Z0-9_]+", "_", model.name or "").strip("_")
                or default_name
            )
            if label[0].isdigit():
                label = f"_{label}"
            binding = self._binding_for(
                model, self.namespace, label, namespace=self.namespace
            )
            self.bindings[model] = binding
        return binding

    def _binding_for(
        self,
        model: DesignRecord,
        prefix: str,
        name: str,
        *,
        namespace: str | None = None,
    ) -> Binding:
        binding = self.seeded.get(model)
        if binding is not None:
            if model.identity is not None and model.identity != binding.identity:
                raise ValueError(
                    f"SBOL binding {binding.identity} differs from {model.identity}"
                )
            return binding
        if model.identity is not None:
            return Binding(model.identity)
        return Binding(mint(prefix, name, self.reserved), namespace)

    def _write_top_level(self, binding: Binding, name: str | None) -> URIRef:
        subject = URIRef(binding.identity)
        namespace = binding.namespace or binding.identity.rsplit("/", 1)[0]
        self.graph.add((subject, SBOL.hasNamespace, URIRef(namespace)))
        if name is not None:
            self.graph.add((subject, SBOL.name, RdfLiteral(name)))
        return subject

    def _write_sequence(self, sequence: Sequence, binding: Binding) -> None:
        subject = self._write_top_level(binding, sequence.name)
        self.graph.add((subject, RDF.type, SBOL.Sequence))
        if sequence.elements is not None:
            self.graph.add((subject, SBOL.elements, RdfLiteral(sequence.elements)))
        if sequence.encoding is not None:
            self.graph.add((subject, SBOL.encoding, URIRef(sequence.encoding)))

    def _write_component(self, component: DesignComponent) -> None:
        graph, bindings = self.graph, self.bindings
        owner = self._write_top_level(bindings[component], component.name)
        graph.add((owner, RDF.type, SBOL.Component))
        types = component.types or (
            (sbol3.SBO_DNA,)
            if type(component) in COMPONENT_KINDS.values()
            else (sbol3.SBO_FUNCTIONAL_ENTITY,)
        )
        for type_uri in types:
            graph.add((owner, SBOL.type, URIRef(type_uri)))
        for role in component.roles:
            graph.add((owner, SBOL.role, URIRef(role)))
        for kind, cls in COMPONENT_KINDS.items():
            if type(component) is cls:
                graph.add((owner, COMPONENT_KIND, RdfLiteral(kind)))
                break
        for sequence in component.sequences:
            graph.add((owner, SBOL.hasSequence, URIRef(bindings[sequence].identity)))

        feature_uris: dict[Placed, URIRef] = {
            feature: URIRef(bindings[feature].identity)
            for feature in (*component.features, *component.annotations)
        }
        for feature in component.features:
            target = feature.part
            if target is None:
                raise ValueError(f"Cannot export unresolved occurrence in {owner}")
            binding = bindings[feature]
            subject = self._write_placement(owner, feature, binding)
            graph.add((subject, RDF.type, SBOL.SubComponent))
            target_uri = bindings[target].identity
            if feature.ref is not None and feature.ref != target_uri:
                raise ValueError(
                    f"Feature reference {feature.ref} differs from {target_uri}"
                )
            graph.add((subject, SBOL.instanceOf, URIRef(target_uri)))
            if feature.roles:
                source = binding.source
                integration = (
                    source.role_integration
                    if isinstance(source, sbol3.SubComponent)
                    else None
                )
                graph.add(
                    (
                        subject,
                        SBOL.roleIntegration,
                        URIRef(integration or str(SBOL.overrideRoles)),
                    )
                )

        for annotation in component.annotations:
            binding = bindings[annotation]
            subject = self._write_placement(owner, annotation, binding)
            self._write_annotation_type(subject, binding, types)

        self._write_precedence(owner, component, feature_uris)

    def _write_annotation_type(
        self, subject: URIRef, binding: Binding, types: tuple[str, ...]
    ) -> None:
        source = binding.source
        if isinstance(source, sbol3.SequenceFeature):
            self.graph.add((subject, RDF.type, SBOL.SequenceFeature))
        elif source is None or isinstance(source, sbol3.LocalSubComponent):
            self.graph.add((subject, RDF.type, SBOL.LocalSubComponent))
            choices = (
                sorted_uris(cast(Iterable[str], source.types))
                if source is not None
                else types[:1]
            )
            for type_uri in choices:
                self.graph.add((subject, SBOL.type, URIRef(type_uri)))
        else:
            raise ValueError(f"Cannot export {type(source).__name__} feature {subject}")

    def _write_precedence(
        self,
        owner: URIRef,
        component: DesignComponent,
        feature_uris: Mapping[Placed, URIRef],
    ) -> None:
        for index, (before, after) in enumerate(component.precedence or (), start=1):
            subject = precedence_uri(before, owner, feature_uris)
            target = precedence_uri(after, owner, feature_uris)
            constraint = URIRef(mint(str(owner), f"constraint_{index}", self.reserved))
            self.graph.add((owner, SBOL.hasConstraint, constraint))
            self.graph.add((constraint, RDF.type, SBOL.Constraint))
            self.graph.add((constraint, SBOL.restriction, SBOL.precedes))
            self.graph.add((constraint, SBOL.subject, subject))
            self.graph.add((constraint, SBOL.object, target))

    def _write_placement(
        self, owner: URIRef, placement: Placed, binding: Binding
    ) -> URIRef:
        subject = URIRef(binding.identity)
        self.graph.add((owner, SBOL.hasFeature, subject))
        if placement.name is not None:
            self.graph.add((subject, SBOL.name, RdfLiteral(placement.name)))
        for role in placement.roles:
            self.graph.add((subject, SBOL.role, URIRef(role)))
        if placement.orientation is not None:
            self.graph.add((subject, SBOL.orientation, URIRef(placement.orientation)))
        self._write_locations(subject, placement, binding)
        return subject

    def _write_locations(
        self, subject: URIRef, placement: Placed, binding: Binding
    ) -> None:
        source_locations = (
            placement.source_locations if isinstance(placement, Feature) else ()
        )
        if not (placement.locations or source_locations):
            return
        original = binding.source
        if original is None or original.document is None:
            raise ValueError(
                f"Exporting locations for {subject} requires source bindings"
            )
        source = self.source_graphs.get(original.document)
        if source is None:
            source = self.source_graphs[original.document] = original.document.graph()
        original_uri = URIRef(identity_of(original))
        for predicate, uris in (
            (SBOL.hasLocation, placement.locations),
            (SBOL.sourceLocation, source_locations),
        ):
            for uri in uris:
                location = URIRef(uri)
                if (original_uri, predicate, location) not in source:
                    raise ValueError(f"No source location {location} for {subject}")
                self.graph.add((subject, predicate, location))
                for triple in source.triples((location, None, None)):
                    self.graph.add(triple)


def mint(prefix: str, name: str, reserved: set[str]) -> str:
    base = f"{prefix}/{name}"
    identity = base
    suffix = 2
    while identity in reserved:
        identity = f"{base}_{suffix}"
        suffix += 1
    reserved.add(identity)
    return identity


def precedence_uri(
    endpoint: Endpoint, owner: URIRef, features: Mapping[Placed, URIRef]
) -> URIRef:
    if isinstance(endpoint, str):
        return URIRef(endpoint)
    if endpoint is not None and endpoint in features:
        return features[endpoint]
    raise ValueError(f"Order at {owner} requires a feature or a referenced URI")
