"""Read SBOL documents into shared Python domain objects."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, replace
from types import MappingProxyType

import sbol3
from sbol3.identified import Identified
from sbol3.toplevel import TopLevel

from ..catalog import Catalog, PartKit, target_key
from ..design import (
    Annotation,
    Circuit,
    Definition,
    DesignComponent,
    Feature,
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
    has_plasmid_role,
    identity_of,
    read_feature,
    reference_uri,
    sorted_uris,
)
from .walk import WalkNode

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


def design_roots(document: sbol3.Document) -> tuple[str, ...]:
    """Return the URIs of the DNA constructs this document describes.

    A construct is a DNA component that places other components. One inside
    another is part of that larger construct, so only the outermost are
    returned. A canvas document holds a functional module beside the DNA it
    describes: the module places the same parts to carry the interactions
    between their products. It is not DNA, and it is not a construct.
    """
    constructs = {
        identity_of(record): record
        for record in document.objects
        if isinstance(record, sbol3.Component)
        and str(sbol3.SBO_DNA) in {str(item) for item in record.types}
        and any(isinstance(feature, sbol3.SubComponent) for feature in record.features)
    }
    placed = {
        reference_uri(feature.instance_of)
        for record in constructs.values()
        for feature in record.features
        if isinstance(feature, sbol3.SubComponent)
    }
    return tuple(sorted(uri for uri in constructs if uri not in placed))


def toplevel_component(document: sbol3.Document) -> str:
    """Return the URI of the one construct this document describes."""
    roots = design_roots(document)
    if len(roots) == 1:
        return roots[0]
    raise ValueError(
        f"Expected one top-level design; supply a design URI. Found {list(roots)}"
    )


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

        self._cyclic_features = cyclic_features(self._records)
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

    def walk(self, objective_uri: str | None = None) -> Iterator[WalkNode]:
        """Walk a design with access to all definitions in these documents."""
        return WalkNode(
            self.read_design(objective_uri), resolve=self.resolve_component
        ).walk()

    def resolve_component(self, uri: str) -> DesignComponent | None:
        """Resolve a definition URI in these documents."""
        if isinstance(self._records.get(uri), sbol3.Component):
            return self._read_component(uri)
        return None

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
        namespace = record.namespace if isinstance(record, sbol3.TopLevel) else None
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
            elements=record.elements,
            encoding=record.encoding,
            identity=uri,
        )
        self._sequences[uri] = sequence
        self._bind(sequence, record)
        return sequence

    def _read_component(self, uri: str) -> DesignComponent:
        pending = [(uri, False)]
        while pending:
            identity, finishing = pending.pop()
            if identity in self._components:
                continue
            record = self._records[identity]
            if not isinstance(record, sbol3.Component):
                raise TypeError(f"Expected an SBOL Component at {identity}")
            if finishing:
                self._components[identity] = self._read_definition(record)
                continue
            pending.append((identity, True))
            for feature in sorted(record.features, key=identity_of, reverse=True):
                if (
                    isinstance(feature, sbol3.SubComponent)
                    and identity_of(feature) not in self._cyclic_features
                ):
                    target = reference_uri(feature.instance_of)
                    if target is not None and isinstance(
                        self._records.get(target), sbol3.Component
                    ):
                        pending.append((target, False))
        return self._components[uri]

    def _read_definition(self, record: sbol3.Component) -> DesignComponent:
        identity = identity_of(record)
        annotations: list[Annotation] = []
        features: dict[str, Feature] = {}
        for feature in sorted(record.features, key=identity_of):
            feature_uri = identity_of(feature)
            parsed = read_feature(feature, self._records)
            if isinstance(parsed, ComponentOccurrence):
                target = parsed.definition
                cyclic = feature_uri in self._cyclic_features
                component = (
                    self._components.get(target)
                    if target is not None and not cyclic
                    else None
                )
                if component is None:
                    message = (
                        "Cyclic component reference"
                        if cyclic
                        else "Unresolved component reference"
                    )
                    self._issues.append(ImportIssue(feature_uri, message, target))
                placed = Feature(
                    part=component,
                    identity=feature_uri,
                    name=parsed.name,
                    orientation=parsed.orientation,
                    roles=parsed.roles,
                    locations=parsed.location_uris,
                    ref=target,
                    source_locations=parsed.source_location_uris,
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

        edges = sorted(
            (
                (reference_uri(edge.subject), reference_uri(edge.object))
                for edge in record.constraints
                if edge.restriction == sbol3.SBOL_PRECEDES
            ),
            key=lambda edge: (edge[0] or "", edge[1] or ""),
        )
        sequences = tuple(
            sequence
            for key in record.sequences
            if (sequence := self._sequence(identity, str(key))) is not None
        )
        kind = _kind(self._kinds.get(identity), record.roles)
        model = kind(
            name=record.name,
            features=tuple(features.values()),
            annotations=tuple(annotations),
            sequences=sequences,
            types=sorted_uris(record.types),
            roles=sorted_uris(record.roles),
            identity=identity,
            display_id=record.display_id,
            precedence=tuple(edges),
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
        child_uris = {target_key(feature, {}) for feature in root.features}
        unknown = units - child_uris
        if unknown:
            raise ValueError(
                "Transcription units must be direct children of the circuit: "
                f"{sorted(unknown)}"
            )
        replaced: dict[Feature, Feature] = {}
        selected: list[Feature] = []
        for feature in features_of(root):
            target = target_key(feature, {})
            if not isinstance(target, str) or target not in units:
                selected.append(feature)
                continue
            unit = self._as_unit(feature.part, target)
            placed = replace(feature, part=unit)
            self._copy_binding(feature, placed)
            replaced[feature] = placed
            selected.append(placed)
        precedence = tuple(
            (
                replaced.get(before, before) if isinstance(before, Feature) else before,
                replaced.get(after, after) if isinstance(after, Feature) else after,
            )
            for before, after in (root.precedence or ())
        )
        circuit = Circuit(
            root.name,
            features=tuple(selected),
            identity=root.identity,
            display_id=root.display_id,
            types=root.types,
            roles=root.roles,
            sequences=root.sequences,
            annotations=root.annotations,
            precedence=precedence if root.precedence is not None else None,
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
            unit = TranscriptionUnit(identity=uri, precedence=None)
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
                precedence=node.precedence,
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


def cyclic_features(records: Mapping[str, TopLevel]) -> set[str]:
    """Choose URI-only back edges independently of the requested root."""
    edges: dict[str, list[tuple[str, str]]] = {}
    for uri, record in records.items():
        if isinstance(record, sbol3.Component):
            edges[uri] = [
                (identity_of(feature), target)
                for feature in sorted(record.features, key=identity_of)
                if isinstance(feature, sbol3.SubComponent)
                and (target := reference_uri(feature.instance_of)) is not None
                and isinstance(records.get(target), sbol3.Component)
            ]

    result: set[str] = set()
    seen: set[str] = set()
    active: set[str] = set()
    for root in sorted(edges):
        if root in seen:
            continue
        seen.add(root)
        active.add(root)
        pending = [(root, iter(edges[root]))]
        while pending:
            uri, children = pending[-1]
            child = next(children, None)
            if child is None:
                pending.pop()
                active.remove(uri)
                continue
            feature, target = child
            if target in active:
                result.add(feature)
            elif target not in seen:
                seen.add(target)
                active.add(target)
                pending.append((target, iter(edges[target])))
    return result


def _feature_by_identity(
    node: DesignComponent | None, uri: str | None
) -> Feature | None:
    if node is None or uri is None:
        return None
    pending = list(reversed(node.features))
    seen: set[Feature] = set()
    while pending:
        feature = pending.pop()
        if feature in seen:
            continue
        if feature.identity == uri:
            return feature
        seen.add(feature)
        if feature.part is not None:
            pending.extend(reversed(feature.part.features))
    return None
