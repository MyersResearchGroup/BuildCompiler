"""Read SBOL documents into shared Python domain objects."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from functools import partial
from types import MappingProxyType
from typing import cast

import sbol3
from sbol3.identified import Identified
from sbol3.toplevel import TopLevel

from .. import design
from ..kits import KitPreset
from .records import (
    COMPONENT_KIND,
    Binding,
    DomainObject,
    collection_scope,
    component_order,
    has_plasmid_role,
    identity_of,
    reference_uri,
    sorted_uris,
)


@dataclass(frozen=True, slots=True)
class ImportIssue:
    identity: str
    message: str
    reference: str | None = None


class Reader:
    """Read a set of documents into a shared graph of Python objects."""

    def __init__(self, document: sbol3.Document, *references: sbol3.Document) -> None:
        self._records: dict[str, TopLevel] = {}
        self._kinds: dict[str, str] = {}
        for source in (document, *references):
            kinds = {
                str(subject): str(kind)
                for subject, kind in source.graph().subject_objects(COMPONENT_KIND)
            }
            for record in source.objects:
                uri = identity_of(record)
                if uri not in self._records:
                    self._records[uri] = record
                    if uri in kinds:
                        self._kinds[uri] = kinds[uri]

        self._components: dict[str, design.Component] = {}
        self._sequences: dict[str, design.Sequence] = {}
        self._implementations: dict[str, design.Implementation] = {}
        self._bindings: dict[DomainObject, Binding] = {}
        self._issues: list[ImportIssue] = []

    @property
    def bindings(self) -> Mapping[DomainObject, Binding]:
        return MappingProxyType(self._bindings)

    @property
    def issues(self) -> tuple[ImportIssue, ...]:
        return tuple(self._issues)

    def read_design(self, objective_uri: str) -> design.Component:
        """Read the selected SBOL component and its authored children."""
        if not isinstance(self._records[objective_uri], sbol3.Component):
            raise TypeError(f"Expected an SBOL Component at {objective_uri}")
        return self._read_component(objective_uri)

    def read_kit(self, preset: KitPreset) -> design.PartKit:
        """Read the definitions reachable from the preset's collection roots."""
        scope = collection_scope(self._records, preset.collections)
        self._report_unresolved(preset.identity, scope)
        catalogs = tuple(
            design.Catalog(
                name=record.name or record.display_id or uri,
                members=tuple(
                    self._read_component(member)
                    for member in sorted_uris(record.members)
                    if isinstance(scope.get(member), sbol3.Component)
                ),
            )
            for uri, record in scope.items()
            if isinstance(record, sbol3.Collection)
        )
        return design.PartKit(
            name=preset.identity.rsplit("/", 1)[-1],
            components=tuple(
                self._read_component(uri)
                for uri, record in scope.items()
                if isinstance(record, sbol3.Component)
            ),
            catalogs=catalogs,
        )

    def read_inventory(self, collection_uri: str) -> design.Inventory:
        """Read implementation records reachable from the selected stock collection."""
        scope = collection_scope(self._records, (collection_uri,))
        self._report_unresolved(collection_uri, scope)
        implementations: list[design.Implementation] = []
        for uri, record in scope.items():
            if not isinstance(record, sbol3.Implementation):
                continue
            existing = self._implementations.get(uri)
            if existing is not None:
                implementations.append(existing)
                continue
            target = reference_uri(record.built)
            component = (
                self._read_component(target)
                if target is not None
                and isinstance(self._records.get(target), sbol3.Component)
                else None
            )
            if component is None:
                self._issues.append(
                    ImportIssue(uri, "Unresolved implementation target", target)
                )
            implementation = design.Implementation(
                component=component, name=record.name
            )
            self._implementations[uri] = implementation
            self._bind(implementation, record)
            implementations.append(implementation)
        return design.Inventory(tuple(implementations))

    def _report_unresolved(
        self, owner: str, scope: Mapping[str, TopLevel | None]
    ) -> None:
        for uri, record in scope.items():
            if record is None:
                issue = ImportIssue(owner, "Unresolved collection reference", uri)
                if issue not in self._issues:
                    self._issues.append(issue)

    def _bind(self, model: DomainObject, record: Identified) -> None:
        namespace = (
            cast(str | None, record.namespace)
            if isinstance(record, sbol3.TopLevel)
            else None
        )
        self._bindings[model] = Binding(identity_of(record), namespace, record)

    def _sequence(self, owner: str, uri: str) -> design.Sequence | None:
        if uri in self._sequences:
            return self._sequences[uri]
        record = self._records.get(uri)
        if not isinstance(record, sbol3.Sequence):
            self._issues.append(
                ImportIssue(owner, "Unresolved sequence reference", uri)
            )
            return None
        sequence = design.Sequence(
            name=record.name,
            elements=cast(str | None, record.elements),
            encoding=cast(str | None, record.encoding),
        )
        self._sequences[uri] = sequence
        self._bind(sequence, record)
        return sequence

    def _read_component(self, uri: str) -> design.Component:
        # Visit children before their parents. An active target closes a cycle.
        pending = [(uri, False)]
        active: set[str] = set()
        cyclic_features: set[str] = set()
        while pending:
            identity, finishing = pending.pop()
            if identity in self._components:
                continue
            record = self._records[identity]
            if not isinstance(record, sbol3.Component):
                raise TypeError(f"Expected an SBOL Component at {identity}")
            if finishing:
                self._components[identity] = self._read_definition(
                    record, cyclic_features
                )
                active.remove(identity)
                continue

            active.add(identity)
            pending.append((identity, True))
            for feature in sorted(record.features, key=identity_of, reverse=True):
                if not isinstance(feature, sbol3.SubComponent):
                    continue
                target = reference_uri(feature.instance_of)
                if target in active:
                    cyclic_features.add(identity_of(feature))
                    self._issues.append(
                        ImportIssue(
                            identity_of(feature), "Cyclic component reference", target
                        )
                    )
                elif target is not None and isinstance(
                    self._records.get(target), sbol3.Component
                ):
                    pending.append((target, False))

        return self._components[uri]

    def _read_definition(
        self, record: sbol3.Component, cyclic_features: set[str]
    ) -> design.Component:
        identity = identity_of(record)
        annotations: list[design.Annotation] = []
        children: dict[str, design.Occurrence[design.Component]] = {}
        for feature in sorted(record.features, key=identity_of):
            feature_uri = identity_of(feature)
            if isinstance(feature, sbol3.SubComponent):
                target = reference_uri(feature.instance_of)
                component = (
                    self._components.get(target)
                    if target is not None and feature_uri not in cyclic_features
                    else None
                )
                if component is None and feature_uri not in cyclic_features:
                    self._issues.append(
                        ImportIssue(
                            feature_uri, "Unresolved component reference", target
                        )
                    )
                child = design.Occurrence(
                    component=component,
                    name=feature.name,
                    roles=sorted_uris(feature.roles),
                    orientation=feature.orientation,
                )
                self._bind(child, feature)
                children[feature_uri] = child
            else:
                annotation = design.Annotation(
                    name=feature.name,
                    roles=sorted_uris(feature.roles),
                    orientation=feature.orientation,
                )
                self._bind(annotation, feature)
                annotations.append(annotation)

        edges = [
            (reference_uri(edge.subject), reference_uri(edge.object))
            for edge in record.constraints
            if edge.restriction == sbol3.SBOL_PRECEDES
        ]
        _, ordered = component_order(children.keys(), edges)
        occurrences = tuple(children[item] for item in ordered)
        precedence = tuple(
            (children[before], children[after])
            for before, after in edges
            if before is not None
            and after is not None
            and before in children
            and after in children
        )
        kind = self._kinds.get(identity)
        if kind == "circuit" and all(
            item.component is None
            or isinstance(item.component, design.TranscriptionUnit)
            for item in occurrences
        ):
            create = partial(
                design.Circuit,
                transcription_units=cast(
                    "tuple[design.Occurrence[design.TranscriptionUnit], ...]",
                    occurrences,
                ),
            )
        elif kind == "transcription_unit":
            create = partial(design.TranscriptionUnit, parts=occurrences)
        elif kind == "part":
            create = partial(design.Part, children=occurrences)
        elif kind == "plasmid" or has_plasmid_role(record.roles):
            create = partial(design.Plasmid, contents=occurrences)
        else:
            create = partial(design.Composite, children=occurrences)
        model = create(
            name=record.name,
            sequences=tuple(
                sequence
                for key in cast(Iterable[str], record.sequences)
                if (sequence := self._sequence(identity, str(key))) is not None
            ),
            types=sorted_uris(record.types),
            roles=sorted_uris(record.roles),
            annotations=tuple(annotations),
            precedence=precedence,
        )
        self._bind(model, record)
        return model
