"""Write Python designs as SBOL documents."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from itertools import pairwise
from typing import cast
from urllib.parse import urlsplit

import sbol3
from rdflib import RDF, Graph, URIRef
from rdflib import Literal as RdfLiteral

from ..design import (
    Annotation,
    DesignComponent,
    Feature,
    Sequence,
    annotations_of,
    features_of,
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

_Placed = Feature | Annotation


@dataclass(frozen=True, slots=True)
class ExportedDesign:
    document: sbol3.Document
    objective_uri: str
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
        namespace = self._namespace
        bindings = self._bindings
        graph = Graph()
        written: dict[DomainObject, Binding] = {}
        reserved = {binding.identity for binding in bindings.values()}
        owners: dict[str, DomainObject] = {}
        source_graphs: dict[sbol3.Document, Graph] = {}
        components = tuple(_components(objective))
        for component in components:
            for node in (
                component,
                *component.features,
                *component.annotations,
                *component.sequences,
            ):
                if node.identity is not None:
                    reserved.add(node.identity)

        def mint(prefix: str, name: str) -> str:
            base = f"{prefix}/{name}"
            identity = base
            suffix = 2
            while identity in reserved:
                identity = f"{base}_{suffix}"
                suffix += 1
            reserved.add(identity)
            return identity

        def claim(
            model: DomainObject, prefix: str, name: str, namespace: str | None = None
        ) -> URIRef:
            binding = bindings.get(model)
            if binding is None:
                identity = getattr(model, "identity", None)
                if isinstance(identity, str):
                    binding = Binding(identity)
            if binding is None:
                binding = Binding(mint(prefix, name), namespace)
            reserved.add(binding.identity)
            if owners.setdefault(binding.identity, model) is not model:
                raise ValueError(
                    f"Multiple Python objects claim SBOL identity {binding.identity}"
                )
            written[model] = binding
            return URIRef(binding.identity)

        def add_top_level(
            model: DesignComponent | Sequence, default_name: str
        ) -> URIRef:
            binding = written.get(model)
            if binding is not None:
                return URIRef(binding.identity)
            label = (
                re.sub(r"[^a-zA-Z0-9_]+", "_", model.name or "").strip("_")
                or default_name
            )
            if label[0].isdigit():
                label = f"_{label}"
            subject = claim(model, namespace, label, namespace)
            bound_namespace = written[model].namespace
            if bound_namespace is None:
                bound_namespace = str(subject).rsplit("/", 1)[0]
            graph.add((subject, SBOL.hasNamespace, URIRef(bound_namespace)))
            if model.name is not None:
                graph.add((subject, SBOL.name, RdfLiteral(model.name)))
            return subject

        def add_sequence(sequence: Sequence) -> URIRef:
            subject = add_top_level(sequence, "sequence")
            graph.add((subject, RDF.type, SBOL.Sequence))
            if sequence.elements is not None:
                graph.add((subject, SBOL.elements, RdfLiteral(sequence.elements)))
            if sequence.encoding is not None:
                graph.add((subject, SBOL.encoding, URIRef(sequence.encoding)))
            return subject

        def add_component(component: DesignComponent) -> None:
            owner = add_top_level(component, "component")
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
                graph.add((owner, SBOL.hasSequence, add_sequence(sequence)))

            feature_uris: dict[Feature, URIRef] = {}
            for index, feature in enumerate(features_of(component), start=1):
                target = feature.part
                if target is None:
                    raise ValueError(f"Cannot export unresolved occurrence in {owner}")
                feature_uri = add_annotation(owner, feature, index)
                feature_uris[feature] = feature_uri
                graph.add((feature_uri, RDF.type, SBOL.SubComponent))
                graph.add(
                    (feature_uri, SBOL.instanceOf, add_top_level(target, "component"))
                )
                if feature.roles:
                    original = written[feature].source
                    integration = (
                        original.role_integration
                        if isinstance(original, sbol3.SubComponent)
                        else None
                    )
                    graph.add(
                        (
                            feature_uri,
                            SBOL.roleIntegration,
                            URIRef(integration or str(SBOL.overrideRoles)),
                        )
                    )
            for index, annotation in enumerate(
                annotations_of(component), start=len(feature_uris) + 1
            ):
                feature_uri = add_annotation(owner, annotation, index)
                source = written[annotation].source
                if isinstance(source, sbol3.SequenceFeature):
                    graph.add((feature_uri, RDF.type, SBOL.SequenceFeature))
                elif source is None or isinstance(source, sbol3.LocalSubComponent):
                    graph.add((feature_uri, RDF.type, SBOL.LocalSubComponent))
                    choices = (
                        sorted_uris(cast(Iterable[str], source.types))
                        if source is not None
                        else types[:1]
                    )
                    for type_uri in choices:
                        graph.add((feature_uri, SBOL.type, URIRef(type_uri)))
                else:
                    raise ValueError(
                        f"Cannot export {type(source).__name__} feature {feature_uri}"
                    )

            edges = component.constraints
            if edges is None:
                edges = tuple(pairwise(features_of(component)))
            for index, (before, after) in enumerate(edges, start=1):
                if before not in feature_uris or after not in feature_uris:
                    raise ValueError(
                        f"Order at {owner} must reference its direct features"
                    )
                constraint = URIRef(mint(str(owner), f"constraint_{index}"))
                graph.add((owner, SBOL.hasConstraint, constraint))
                graph.add((constraint, RDF.type, SBOL.Constraint))
                graph.add((constraint, SBOL.restriction, SBOL.precedes))
                graph.add((constraint, SBOL.subject, feature_uris[before]))
                graph.add((constraint, SBOL.object, feature_uris[after]))

        def add_annotation(owner: URIRef, model: _Placed, index: int) -> URIRef:
            if model in written:
                raise ValueError(
                    "Use a distinct feature or annotation object for each placement"
                )
            feature = claim(model, str(owner), f"feature_{index}")
            graph.add((owner, SBOL.hasFeature, feature))
            if model.name is not None:
                graph.add((feature, SBOL.name, RdfLiteral(model.name)))
            for role in model.roles:
                graph.add((feature, SBOL.role, URIRef(role)))
            if model.orientation is not None:
                graph.add((feature, SBOL.orientation, URIRef(model.orientation)))
            original = written[model].source
            if original is not None and original.document is not None:
                source = source_graphs.get(original.document)
                if source is None:
                    source = original.document.graph()
                    source_graphs[original.document] = source
                for predicate in (SBOL.hasLocation, SBOL.sourceLocation):
                    for location in source.objects(
                        URIRef(identity_of(original)), predicate
                    ):
                        graph.add((feature, predicate, location))
                        for triple in source.triples((location, None, None)):
                            graph.add(triple)
            return feature

        objective_uri = add_top_level(objective, "component")
        for component in components:
            add_component(component)

        document = sbol3.Document()
        triples = graph.serialize(format="nt").splitlines()
        document.read_string("\n".join(sorted(triples)), sbol3.NTRIPLES)
        return ExportedDesign(document, str(objective_uri), written)


def _components(objective: DesignComponent) -> Iterator[DesignComponent]:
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
