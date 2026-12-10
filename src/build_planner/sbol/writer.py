"""Write Python designs as SBOL documents."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Mapping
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
    """Write Python designs as SBOL documents in a chosen namespace."""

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
                for component in walk_components(objective)
            )
        )
        bindings, reserved = self.assign_bindings(components)
        graph = Graph()
        source_graphs: dict[sbol3.Document, Graph] = {}
        for model in bindings:
            if isinstance(model, Sequence):
                self.write_sequence(graph, model, bindings[model])
        for component in components:
            self.write_component(graph, component, bindings, reserved, source_graphs)

        document = sbol3.Document()
        triples = graph.serialize(format="nt").splitlines()
        document.read_string("\n".join(sorted(triples)), sbol3.NTRIPLES)
        return ExportedDesigns(
            document,
            tuple(bindings[objective].identity for objective in objectives),
            bindings,
        )

    def assign_bindings(
        self, components: tuple[DesignComponent, ...]
    ) -> tuple[dict[DomainObject, Binding], set[str]]:
        reserved = {binding.identity for binding in self._bindings.values()}
        for component in components:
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

        bindings: dict[DomainObject, Binding] = {}
        for component in components:
            owner = self.bind_top_level(component, bindings, reserved)
            for sequence in component.sequences:
                self.bind_top_level(sequence, bindings, reserved)
            for index, feature in enumerate(
                (*component.features, *component.annotations), start=1
            ):
                if feature in bindings:
                    raise ValueError(
                        "Use a distinct feature or annotation object for each placement"
                    )
                bindings[feature] = self.binding_for(
                    feature, owner.identity, f"feature_{index}", reserved
                )
                if isinstance(feature, Feature):
                    if feature.part is None:
                        raise ValueError(
                            f"Cannot export unresolved occurrence in {owner.identity}"
                        )
                    self.bind_top_level(feature.part, bindings, reserved)

        claimed: set[str] = set()
        for binding in bindings.values():
            if binding.identity in claimed:
                raise ValueError(
                    f"Multiple Python objects claim SBOL identity {binding.identity}"
                )
            claimed.add(binding.identity)
        return bindings, reserved

    def bind_top_level(
        self,
        model: DesignComponent | Sequence,
        bindings: dict[DomainObject, Binding],
        reserved: set[str],
    ) -> Binding:
        binding = bindings.get(model)
        if binding is None:
            default_name = "sequence" if isinstance(model, Sequence) else "component"
            label = (
                re.sub(r"[^a-zA-Z0-9_]+", "_", model.name or "").strip("_")
                or default_name
            )
            if label[0].isdigit():
                label = f"_{label}"
            binding = self.binding_for(
                model, self._namespace, label, reserved, namespace=self._namespace
            )
            bindings[model] = binding
        return binding

    def binding_for(
        self,
        model: DesignRecord,
        prefix: str,
        name: str,
        reserved: set[str],
        *,
        namespace: str | None = None,
    ) -> Binding:
        binding = self._bindings.get(model)
        if binding is not None:
            if model.identity is not None and model.identity != binding.identity:
                raise ValueError(
                    f"SBOL binding {binding.identity} differs from {model.identity}"
                )
            return binding
        if model.identity is not None:
            return Binding(model.identity)
        return Binding(mint(prefix, name, reserved), namespace)

    @staticmethod
    def write_top_level(graph: Graph, binding: Binding, name: str | None) -> URIRef:
        subject = URIRef(binding.identity)
        namespace = binding.namespace or binding.identity.rsplit("/", 1)[0]
        graph.add((subject, SBOL.hasNamespace, URIRef(namespace)))
        if name is not None:
            graph.add((subject, SBOL.name, RdfLiteral(name)))
        return subject

    def write_sequence(
        self, graph: Graph, sequence: Sequence, binding: Binding
    ) -> None:
        subject = self.write_top_level(graph, binding, sequence.name)
        graph.add((subject, RDF.type, SBOL.Sequence))
        if sequence.elements is not None:
            graph.add((subject, SBOL.elements, RdfLiteral(sequence.elements)))
        if sequence.encoding is not None:
            graph.add((subject, SBOL.encoding, URIRef(sequence.encoding)))

    def write_component(
        self,
        graph: Graph,
        component: DesignComponent,
        bindings: Mapping[DomainObject, Binding],
        reserved: set[str],
        source_graphs: dict[sbol3.Document, Graph],
    ) -> None:
        owner = self.write_top_level(graph, bindings[component], component.name)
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
            subject = self.write_placement(
                graph, owner, feature, binding, source_graphs
            )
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
            subject = self.write_placement(
                graph, owner, annotation, binding, source_graphs
            )
            self.write_annotation_type(graph, subject, binding, types)

        self.write_precedence(graph, owner, component, feature_uris, reserved)

    @staticmethod
    def write_annotation_type(
        graph: Graph, subject: URIRef, binding: Binding, types: tuple[str, ...]
    ) -> None:
        source = binding.source
        if isinstance(source, sbol3.SequenceFeature):
            graph.add((subject, RDF.type, SBOL.SequenceFeature))
        elif source is None or isinstance(source, sbol3.LocalSubComponent):
            graph.add((subject, RDF.type, SBOL.LocalSubComponent))
            choices = (
                sorted_uris(cast(Iterable[str], source.types))
                if source is not None
                else types[:1]
            )
            for type_uri in choices:
                graph.add((subject, SBOL.type, URIRef(type_uri)))
        else:
            raise ValueError(f"Cannot export {type(source).__name__} feature {subject}")

    @staticmethod
    def write_precedence(
        graph: Graph,
        owner: URIRef,
        component: DesignComponent,
        feature_uris: Mapping[Placed, URIRef],
        reserved: set[str],
    ) -> None:
        for index, (before, after) in enumerate(component.precedence or (), start=1):
            subject = precedence_uri(before, owner, feature_uris)
            target = precedence_uri(after, owner, feature_uris)
            constraint = URIRef(mint(str(owner), f"constraint_{index}", reserved))
            graph.add((owner, SBOL.hasConstraint, constraint))
            graph.add((constraint, RDF.type, SBOL.Constraint))
            graph.add((constraint, SBOL.restriction, SBOL.precedes))
            graph.add((constraint, SBOL.subject, subject))
            graph.add((constraint, SBOL.object, target))

    def write_placement(
        self,
        graph: Graph,
        owner: URIRef,
        placement: Placed,
        binding: Binding,
        source_graphs: dict[sbol3.Document, Graph],
    ) -> URIRef:
        subject = URIRef(binding.identity)
        graph.add((owner, SBOL.hasFeature, subject))
        if placement.name is not None:
            graph.add((subject, SBOL.name, RdfLiteral(placement.name)))
        for role in placement.roles:
            graph.add((subject, SBOL.role, URIRef(role)))
        if placement.orientation is not None:
            graph.add((subject, SBOL.orientation, URIRef(placement.orientation)))
        self.write_locations(graph, subject, placement, binding, source_graphs)
        return subject

    @staticmethod
    def write_locations(
        graph: Graph,
        subject: URIRef,
        placement: Placed,
        binding: Binding,
        source_graphs: dict[sbol3.Document, Graph],
    ) -> None:
        source_locations = (
            placement.source_locations if isinstance(placement, Feature) else ()
        )
        locations = (
            (SBOL.hasLocation, placement.locations),
            (SBOL.sourceLocation, source_locations),
        )
        if not (placement.locations or source_locations):
            return
        original = binding.source
        if original is None or original.document is None:
            raise ValueError(
                f"Exporting locations for {subject} requires source bindings"
            )
        source = source_graphs.get(original.document)
        if source is None:
            source = original.document.graph()
            source_graphs[original.document] = source
        original_uri = URIRef(identity_of(original))
        for predicate, uris in locations:
            for uri in uris:
                location = URIRef(uri)
                if (original_uri, predicate, location) not in source:
                    raise ValueError(f"No source location {location} for {subject}")
                graph.add((subject, predicate, location))
                for triple in source.triples((location, None, None)):
                    graph.add(triple)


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


def walk_components(objective: DesignComponent) -> Iterator[DesignComponent]:
    pending = [objective]
    visited: set[DesignComponent] = set()
    while pending:
        component = pending.pop()
        if component in visited:
            continue
        visited.add(component)
        yield component
        pending.extend(
            feature.part
            for feature in reversed(component.features)
            if feature.part is not None
        )
