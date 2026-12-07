"""Read SBOL documents into shared Python domain objects."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import cast

import sbol3
from sbol3.identified import Identified
from sbol3.toplevel import TopLevel

from ..catalog import Catalog, PartKit
from ..design import (
    Annotation,
    Circuit,
    Definition,
    DesignComponent,
    Feature,
    Order,
    Part,
    Plasmid,
    Sequence,
    TranscriptionUnit,
    features_of,
    is_component,
    is_vector,
    role_accession,
)
from ..inventory import Holding, Inventory
from ..kits import KitPreset
from .derivation import Derivation, VariantSite
from .records import (
    COMPONENT_KIND,
    Binding,
    ComponentOccurrence,
    DomainObject,
    collection_scope,
    component_order,
    has_plasmid_role,
    identity_of,
    read_feature,
    reference_uri,
    sorted_uris,
)

_PART_ROLES = frozenset(
    {
        "SO:0000167",
        "SO:0000139",
        "SO:0000316",
        "SO:0000141",
        "SO:0001953",
        "SO:0001687",
    }
)


@dataclass(frozen=True, slots=True)
class ImportIssue:
    identity: str
    message: str
    reference: str | None = None


def toplevel_component(document: sbol3.Document) -> str:
    """Return the URI of the unique composite that no other component uses."""
    return identity_of(_extract_toplevel(document))


class Reader:
    """Read a set of documents into a shared graph of Python objects."""

    def __init__(self, document: sbol3.Document, *references: sbol3.Document) -> None:
        self._primary = document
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

        self._components: dict[str, DesignComponent] = {}
        self._sequences: dict[str, Sequence] = {}
        self._holdings: dict[str, Holding] = {}
        self._units: dict[str, TranscriptionUnit] = {}
        self._bindings: dict[DomainObject, Binding] = {}
        self._issues: list[ImportIssue] = []

    @property
    def bindings(self) -> Mapping[DomainObject, Binding]:
        return MappingProxyType(self._bindings)

    @property
    def issues(self) -> tuple[ImportIssue, ...]:
        return tuple(self._issues)

    def read_design(
        self,
        objective_uri: str | None = None,
        *,
        transcription_units: Iterable[str] = (),
    ) -> DesignComponent:
        """Read a component, optionally selecting which children are units.

        With no URI, the first document must contain one top-level composite.
        ``transcription_units`` names definition URIs. Naming the root wraps it
        as the single unit of a new circuit. The unit retains the source URI.
        Naming direct children keeps every feature and types those children
        as transcription units.
        """
        if objective_uri is None:
            objective_uri = toplevel_component(self._primary)
        if not isinstance(self._records.get(objective_uri), sbol3.Component):
            raise TypeError(f"Expected an SBOL Component at {objective_uri}")
        root = self._read_component(objective_uri)
        selected = tuple(transcription_units)
        if not selected:
            return root
        return self._select_units(root, selected)

    def read_derivation(self, derivation_uri: str) -> Derivation:
        """Read a combinatorial derivation and the template component it varies."""
        record = self._records.get(derivation_uri)
        if not isinstance(record, sbol3.CombinatorialDerivation):
            raise TypeError(f"Expected a combinatorial derivation at {derivation_uri}")
        template_uri = reference_uri(record.template)
        template = (
            self._read_component(template_uri)
            if template_uri is not None
            and isinstance(self._records.get(template_uri), sbol3.Component)
            else None
        )
        sites: list[VariantSite] = []
        for variable in sorted(record.variable_features, key=identity_of):
            feature_uri = reference_uri(variable.variable)
            feature = _feature_by_identity(template, feature_uri)
            if feature is None:
                feature = Feature(identity=feature_uri, ref=feature_uri)
            variant_uris = sorted_uris(variable.variants)
            variants: list[DesignComponent] = []
            for uri in variant_uris:
                if isinstance(self._records.get(uri), sbol3.Component):
                    variants.append(self._read_component(uri))
            sites.append(
                VariantSite(
                    feature=feature,
                    variants=tuple(variants),
                    variant_uris=variant_uris,
                    cardinality=variable.cardinality or None,
                    identity=identity_of(variable),
                    variant_collection_uris=sorted_uris(variable.variant_collections),
                    variant_derivation_uris=sorted_uris(variable.variant_derivations),
                )
            )
        return Derivation(derivation_uri, template, tuple(sites), template_uri)

    def read_kit(self, preset: KitPreset) -> PartKit:
        """Read the definitions reachable from the preset's collection roots."""
        scope = collection_scope(self._records, preset.collections)
        self._report_unresolved(preset.identity, scope)
        catalogs = tuple(
            self._catalog(uri, record, scope)
            for uri, record in scope.items()
            if isinstance(record, sbol3.Collection)
        )
        components = tuple(
            self._read_component(uri)
            for uri, record in scope.items()
            if isinstance(record, sbol3.Component)
        )
        vectors = tuple(item for item in components if is_vector(item))
        plasmids = tuple(item for item in components if isinstance(item, Plasmid))
        return PartKit(
            name=preset.identity.rsplit("/", 1)[-1],
            components=components,
            catalogs=catalogs,
            acceptors=vectors or plasmids,
            identities={
                item: self._bindings[item].identity
                for item in components
                if item in self._bindings
            },
        )

    def read_inventory(self, collection_uri: str) -> Inventory:
        """Read implementation records reachable from the selected collection."""
        scope = collection_scope(self._records, (collection_uri,))
        self._report_unresolved(collection_uri, scope)
        holdings: list[Holding] = []
        for uri, record in scope.items():
            if not isinstance(record, sbol3.Implementation):
                continue
            existing = self._holdings.get(uri)
            if existing is not None:
                holdings.append(existing)
                continue
            target = reference_uri(record.built)
            component = (
                self._read_component(target)
                if target is not None
                and isinstance(self._records.get(target), sbol3.Component)
                else None
            )
            if component is None or not is_component(component):
                self._issues.append(
                    ImportIssue(uri, "Unresolved implementation target", target)
                )
                continue
            holding = Holding(item=component, identity=uri)
            self._holdings[uri] = holding
            self._bind(holding, record)
            holdings.append(holding)
        return Inventory(*holdings)

    def _catalog(
        self,
        uri: str,
        record: sbol3.Collection,
        scope: Mapping[str, TopLevel | None],
    ) -> Catalog:
        return Catalog(
            name=record.name or record.display_id or uri,
            members=tuple(
                self._read_component(member)
                for member in sorted_uris(record.members)
                if isinstance(scope.get(member), sbol3.Component)
            ),
        )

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

    def _sequence(self, owner: str, uri: str) -> Sequence | None:
        if uri in self._sequences:
            return self._sequences[uri]
        record = self._records.get(uri)
        if not isinstance(record, sbol3.Sequence):
            self._issues.append(
                ImportIssue(owner, "Unresolved sequence reference", uri)
            )
            return None
        sequence = Sequence(
            name=record.name,
            elements=cast(str | None, record.elements),
            encoding=cast(str | None, record.encoding),
            identity=uri,
        )
        self._sequences[uri] = sequence
        self._bind(sequence, record)
        return sequence

    def _read_component(self, uri: str) -> DesignComponent:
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
    ) -> DesignComponent:
        identity = identity_of(record)
        annotations: list[Annotation] = []
        features: dict[str, Feature] = {}
        for feature in sorted(record.features, key=identity_of):
            feature_uri = identity_of(feature)
            parsed = read_feature(feature, self._records)
            if isinstance(parsed, ComponentOccurrence):
                target = parsed.definition
                cyclic = feature_uri in cyclic_features
                component = (
                    self._components.get(target)
                    if target is not None and not cyclic
                    else None
                )
                if component is None and not cyclic:
                    self._issues.append(
                        ImportIssue(
                            feature_uri, "Unresolved component reference", target
                        )
                    )
                placed = Feature(
                    part=component,
                    identity=feature_uri,
                    name=parsed.name,
                    orientation=parsed.orientation,
                    roles=parsed.roles,
                    locations=parsed.location_uris,
                    ref=target,
                )
                self._bind(placed, feature)
                features[feature_uri] = placed
            else:
                note = Annotation(
                    name=parsed.name,
                    roles=parsed.roles,
                    orientation=parsed.orientation,
                    identity=feature_uri,
                    locations=parsed.location_uris,
                )
                self._bind(note, feature)
                annotations.append(note)

        annotation_ids = {note.identity for note in annotations if note.identity}
        edges = sorted(
            (
                (reference_uri(edge.subject), reference_uri(edge.object))
                for edge in record.constraints
                if edge.restriction == sbol3.SBOL_PRECEDES
                and reference_uri(edge.subject) not in annotation_ids
                and reference_uri(edge.object) not in annotation_ids
            ),
            key=lambda edge: (edge[0] or "", edge[1] or ""),
        )
        status, ordered = component_order(features.keys(), edges)
        placed_features = tuple(features[item] for item in ordered)
        constraints = tuple(
            (features[before], features[after])
            for before, after in edges
            if before is not None
            and after is not None
            and before in features
            and after in features
        )
        sequences = tuple(
            sequence
            for key in cast(Iterable[str], record.sequences)
            if (sequence := self._sequence(identity, str(key))) is not None
        )
        model = _construct(
            _kind(self._kinds.get(identity), record.roles),
            name=record.name,
            features=placed_features,
            annotations=tuple(annotations),
            sequences=sequences,
            types=sorted_uris(record.types),
            roles=sorted_uris(record.roles),
            identity=identity,
            display_id=record.display_id,
            order=Order(status),
            precedes=tuple(edges),
            constraints=constraints,
        )
        self._bind(model, record)
        return model

    def _select_units(
        self, root: DesignComponent, transcription_units: tuple[str, ...]
    ) -> Circuit:
        units = set(transcription_units)
        if not units:
            raise ValueError("Select at least one transcription unit definition URI")
        if root.identity in units:
            if len(units) != 1:
                raise ValueError(
                    "Select the root as a standalone unit or select its children"
                )
            unit = self._as_unit(root, root.identity)
            return Circuit(root.name, unit)
        child_uris = {
            feature.part.identity if feature.part is not None else feature.ref
            for feature in features_of(root)
        }
        unknown = units - {uri for uri in child_uris if uri is not None}
        if unknown:
            raise ValueError(
                "Transcription units must be direct children of the circuit: "
                f"{sorted(unknown)}"
            )
        replaced: dict[Feature, Feature] = {}
        selected: list[Feature] = []
        for feature in features_of(root):
            target = feature.part.identity if feature.part is not None else feature.ref
            if target not in units:
                selected.append(feature)
                continue
            unit = self._as_unit(feature.part, target)
            placed = Feature(
                part=unit,
                identity=feature.identity,
                name=feature.name,
                orientation=feature.orientation,
                roles=feature.roles,
                locations=feature.locations,
                ref=feature.ref,
            )
            self._copy_binding(feature, placed)
            replaced[feature] = placed
            selected.append(placed)
        constraints = tuple(
            (replaced.get(before, before), replaced.get(after, after))
            for before, after in (root.constraints or ())
        )
        circuit = Circuit(
            root.name,
            features=tuple(selected),
            identity=root.identity,
            display_id=root.display_id,
            order=root.order,
            types=root.types,
            roles=root.roles,
            sequences=root.sequences,
            annotations=root.annotations,
            precedes=root.precedes,
            constraints=constraints,
        )
        self._copy_binding(root, circuit)
        return circuit

    def _copy_binding(self, source: DomainObject, target: DomainObject) -> None:
        binding = self._bindings.get(source)
        if binding is not None:
            self._bindings[target] = binding

    def _as_unit(
        self, node: DesignComponent | None, uri: str | None
    ) -> TranscriptionUnit:
        key = (node.identity if node is not None and node.identity else uri) or ""
        cached = self._units.get(key)
        if cached is not None:
            return cached
        if isinstance(node, TranscriptionUnit):
            self._units[key] = node
            return node
        if node is None:
            unit = TranscriptionUnit(identity=uri, order=Order.UNSPECIFIED, features=())
        else:
            unit = TranscriptionUnit(
                node.name,
                features=node.features,
                annotations=node.annotations,
                sequences=node.sequences,
                types=node.types,
                roles=node.roles,
                identity=node.identity,
                display_id=node.display_id,
                order=node.order,
                precedes=node.precedes,
                constraints=node.constraints if node.constraints is not None else (),
            )
            self._copy_binding(node, unit)
        if key:
            self._units[key] = unit
        return unit


def _kind(tag: str | None, roles: Iterable[str]) -> type[DesignComponent]:
    if tag == "circuit":
        return Circuit
    if tag == "transcription_unit":
        return TranscriptionUnit
    if tag == "part":
        return Part
    if tag == "plasmid" or has_plasmid_role(roles):
        return Plasmid
    if _PART_ROLES.intersection(role_accession(role) for role in roles):
        return Part
    return Definition


def _construct(kind: type[DesignComponent], **kwargs: object) -> DesignComponent:
    if kind is Circuit:
        return Circuit(cast(str | None, kwargs.pop("name")), **kwargs)  # type: ignore[arg-type]
    if kind is TranscriptionUnit:
        return TranscriptionUnit(cast(str | None, kwargs.pop("name")), **kwargs)  # type: ignore[arg-type]
    return kind(**kwargs)  # type: ignore[operator]


def _feature_by_identity(
    node: DesignComponent | None, uri: str | None
) -> Feature | None:
    if node is None or uri is None:
        return None
    for feature in features_of(node):
        if feature.identity == uri:
            return feature
        found = _feature_by_identity(feature.part, uri)
        if found is not None:
            return found
    return None


def _extract_toplevel(document: sbol3.Document) -> sbol3.Component:
    definitions = [obj for obj in document.objects if isinstance(obj, sbol3.Component)]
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
