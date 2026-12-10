"""One design model for authoring and for SBOL import.

A part is a role and a name. A transcription unit is an ordered series of
parts. A circuit is an ordered series of transcription units. A placement can also
preserve a URI from an SBOL document.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import KW_ONLY, dataclass, replace
from enum import Enum, StrEnum
from graphlib import CycleError, TopologicalSorter
from itertools import pairwise
from typing import Literal, Self, TypeAlias, TypedDict, TypeGuard, Unpack

from .vocab import (
    DNA,
    PLASMID_ROLES,
    SO_RECOGNITION_SITE,
    SO_VECTOR,
    Role,
    accessions,
    role_accession,
    role_uri,
)


class Order(StrEnum):
    SPECIFIED = "specified"
    UNSPECIFIED = "unspecified"
    CYCLIC = "cyclic"
    UNRESOLVED = "unresolved"


@dataclass(frozen=True, slots=True, eq=False)
class Sequence:
    elements: str | None
    encoding: str | None
    identity: str | None = None
    name: str | None = None


@dataclass(frozen=True, slots=True, eq=False)
class Annotation:
    """A feature that is not a component placement."""

    name: str | None = None
    roles: tuple[str, ...] = ()
    orientation: str | None = None
    identity: str | None = None
    locations: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True, eq=False)
class Feature:
    """One position in a design.

    ``part`` is missing when the document named a component this read could not
    resolve. ``ref`` is that URI. ``identity`` is this feature's own SBOL URI.
    """

    part: DesignComponent | None = None
    _: KW_ONLY
    identity: str | None = None
    name: str | None = None
    orientation: str | None = None
    roles: tuple[str, ...] = ()
    locations: tuple[str, ...] = ()
    ref: str | None = None
    source_locations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        placed = self.part.identity if self.part is not None else None
        if self.ref is not None and placed is not None and self.ref != placed:
            raise ValueError(f"Feature reference {self.ref} differs from {placed}")

    @property
    def target(self) -> str | None:
        """The URI of the definition this feature places, when one is known."""
        if self.ref is not None:
            return self.ref
        return self.part.identity if self.part is not None else None


def _sequences(sequence: str | Sequence | None) -> tuple[Sequence, ...]:
    if sequence is None:
        return ()
    if isinstance(sequence, Sequence):
        return (sequence,)
    return (
        Sequence(
            elements=sequence, encoding="https://identifiers.org/edam:format_1207"
        ),
    )


def _as_role(role: str) -> Role | str:
    uri = role_uri(role)
    try:
        return Role(uri)
    except ValueError:
        return uri


Endpoint: TypeAlias = Feature | Annotation | str | None
Precedence: TypeAlias = tuple[tuple[Endpoint, Endpoint], ...]


class _Chain(Enum):
    """The default precedence: each feature before the next, as given."""

    FEATURES = "features"


CHAIN = _Chain.FEATURES
PrecedenceInput: TypeAlias = Precedence | Literal[_Chain.FEATURES] | None


def order_features(
    features: tuple[Feature, ...], precedence: Precedence | None
) -> tuple[Order, tuple[Feature, ...]]:
    """Determine whether the recorded edges give a unique order."""
    if precedence is None:
        return Order.UNSPECIFIED, features
    if not precedence:
        status = Order.SPECIFIED if len(features) < 2 else Order.UNSPECIFIED
        return status, features
    members = set(features)
    graph: TopologicalSorter[Feature] = TopologicalSorter(
        {feature: () for feature in features}
    )
    for before, after in precedence:
        if isinstance(before, Annotation) or isinstance(after, Annotation):
            continue
        if (
            not isinstance(before, Feature)
            or not isinstance(after, Feature)
            or before not in members
            or after not in members
        ):
            return Order.UNRESOLVED, features
        graph.add(after, before)
    try:
        graph.prepare()
    except CycleError:
        return Order.CYCLIC, features

    ordered: list[Feature] = []
    while graph.is_active():
        ready = graph.get_ready()
        if len(ready) != 1:
            return Order.UNSPECIFIED, features
        feature = ready[0]
        ordered.append(feature)
        graph.done(feature)
    return Order.SPECIFIED, tuple(ordered)


def endpoint_uri(endpoint: Endpoint) -> str | None:
    return (
        endpoint.identity if isinstance(endpoint, (Feature, Annotation)) else endpoint
    )


class ComponentFields(TypedDict, total=False):
    """The keywords every component accepts beside its name and features."""

    types: tuple[str, ...]
    roles: tuple[str, ...]
    annotations: tuple[Annotation, ...]
    sequences: tuple[Sequence, ...]
    identity: str | None
    display_id: str | None
    precedence: PrecedenceInput


@dataclass(frozen=True, slots=True, eq=False, init=False)
class Component:
    """Common definition data and the precedence declared for its placements.

    ``precedence`` lists the recorded "before, after" edges between features,
    each end a feature, an annotation, or the URI of one. It defaults to each
    feature before the next as given; ``None`` records no order at all. The
    features are stored in the order the edges determine, when they determine
    one.
    """

    name: str | None
    types: tuple[str, ...]
    roles: tuple[str, ...]
    features: tuple[Feature, ...]
    annotations: tuple[Annotation, ...]
    sequences: tuple[Sequence, ...]
    identity: str | None
    display_id: str | None
    precedence: Precedence | None

    def __init__(
        self,
        name: str | None = None,
        *,
        types: tuple[str, ...] = (),
        roles: tuple[str, ...] = (),
        features: tuple[Feature, ...] = (),
        annotations: tuple[Annotation, ...] = (),
        sequences: tuple[Sequence, ...] = (),
        identity: str | None = None,
        display_id: str | None = None,
        precedence: PrecedenceInput = CHAIN,
    ) -> None:
        edges = tuple(pairwise(features)) if precedence is CHAIN else precedence
        if edges is not None:
            by_uri = {
                item.identity: item
                for item in (*features, *annotations)
                if item.identity is not None
            }
            edges = tuple(
                (_endpoint(before, by_uri), _endpoint(after, by_uri))
                for before, after in edges
            )
        _, ordered = order_features(features, edges)
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "types", types)
        object.__setattr__(self, "roles", roles)
        object.__setattr__(self, "features", ordered)
        object.__setattr__(self, "annotations", annotations)
        object.__setattr__(self, "sequences", sequences)
        object.__setattr__(self, "identity", identity)
        object.__setattr__(self, "display_id", display_id)
        object.__setattr__(self, "precedence", edges)

    @property
    def order(self) -> Order:
        return order_features(self.features, self.precedence)[0]

    @property
    def precedes(self) -> tuple[tuple[str | None, str | None], ...]:
        return tuple(
            (endpoint_uri(before), endpoint_uri(after))
            for before, after in self.precedence or ()
        )

    @property
    def constraints(self) -> tuple[tuple[Feature, Feature], ...] | None:
        if self.precedence is None:
            return None
        members = set(self.features)
        return tuple(
            (before, after)
            for before, after in self.precedence
            if isinstance(before, Feature)
            and isinstance(after, Feature)
            and before in members
            and after in members
        )

    @property
    def parts(self) -> tuple[Part, ...]:
        """The parts this component places directly, in feature order."""
        return tuple(
            feature.part for feature in self.features if isinstance(feature.part, Part)
        )

    def with_features(self, replaced: Mapping[Feature, Feature]) -> Self:
        """A copy with these features swapped in, precedence edges included."""
        if not replaced:
            return self

        def swap(endpoint: Endpoint) -> Endpoint:
            if isinstance(endpoint, Feature):
                return replaced.get(endpoint, endpoint)
            return endpoint

        return replace(
            self,
            features=tuple(replaced.get(item, item) for item in self.features),
            precedence=None
            if self.precedence is None
            else tuple(
                (swap(before), swap(after)) for before, after in self.precedence
            ),
        )


def _endpoint(
    endpoint: Endpoint, features: Mapping[str, Feature | Annotation]
) -> Endpoint:
    return features.get(endpoint, endpoint) if isinstance(endpoint, str) else endpoint


@dataclass(frozen=True, slots=True, eq=False, init=False)
class Part(Component):
    """A part described by its roles and name, before a catalog realizes it."""

    def __init__(
        self,
        name: str | None = None,
        role: Role | str | None = None,
        *,
        features: tuple[Feature, ...] = (),
        **fields: Unpack[ComponentFields],
    ) -> None:
        roles = fields.get("roles", ())
        if role is not None:
            uri = role_uri(role)
            if roles and uri not in map(role_uri, roles):
                raise ValueError("role must agree with roles")
            fields["roles"] = roles = roles or (uri,)
        if (role is not None or len(roles) == 1) and not fields.get("types"):
            fields["types"] = DNA
        Component.__init__(self, name, features=features, **fields)

    @property
    def role(self) -> Role | str | None:
        return _as_role(self.roles[0]) if len(self.roles) == 1 else None

    @classmethod
    def promoter(cls, name: str, *, sequence: str | Sequence | None = None) -> Part:
        return cls(name, Role.PROMOTER, sequences=_sequences(sequence))

    @classmethod
    def rbs(cls, name: str, *, sequence: str | Sequence | None = None) -> Part:
        return cls(name, Role.RBS, sequences=_sequences(sequence))

    @classmethod
    def cds(cls, name: str, *, sequence: str | Sequence | None = None) -> Part:
        return cls(name, Role.CDS, sequences=_sequences(sequence))

    @classmethod
    def terminator(cls, name: str, *, sequence: str | Sequence | None = None) -> Part:
        return cls(name, Role.TERMINATOR, sequences=_sequences(sequence))

    @property
    def sequence(self) -> Sequence | None:
        return self.sequences[0] if self.sequences else None


@dataclass(frozen=True, slots=True, eq=False, init=False)
class Definition(Component):
    """A general component definition."""


def _placed(
    items: tuple[Component | Feature, ...],
    features: tuple[Feature, ...] | None,
    kind: type[Component],
) -> tuple[Feature, ...]:
    """Place positional children, or take ``features=`` when given instead."""
    if features is not None:
        if items:
            raise TypeError("Pass children positionally or features=, not both")
        return features
    placed: list[Feature] = []
    for item in items:
        feature = item if isinstance(item, Feature) else Feature(item)
        if feature.part is not None and not isinstance(feature.part, kind):
            raise TypeError(f"Expected a {kind.__name__}, not {feature.part!r}")
        placed.append(feature)
    return tuple(placed)


def _by_role(parts: tuple[Part, ...], role: Role) -> Part | None:
    found = [part for part in parts if has_role(part, role)]
    return found[0] if len(found) == 1 else None


@dataclass(frozen=True, slots=True, eq=False, init=False)
class TranscriptionUnit(Component):
    """An ordered series of parts."""

    def __init__(
        self,
        name: str | None = None,
        *parts: Part | Feature,
        features: tuple[Feature, ...] | None = None,
        **fields: Unpack[ComponentFields],
    ) -> None:
        placed = _placed(parts, features, Component)
        Component.__init__(self, name, features=placed, **fields)

    def __iter__(self) -> Iterator[Part]:
        return iter(self.parts)

    def __len__(self) -> int:
        return len(self.parts)

    def __getitem__(self, index: int) -> Part:
        return self.parts[index]

    @property
    def promoter(self) -> Part | None:
        return _by_role(self.parts, Role.PROMOTER)

    @property
    def rbs(self) -> Part | None:
        return _by_role(self.parts, Role.RBS)

    @property
    def cds(self) -> Part | None:
        return _by_role(self.parts, Role.CDS)

    @property
    def terminator(self) -> Part | None:
        return _by_role(self.parts, Role.TERMINATOR)


@dataclass(frozen=True, slots=True, eq=False, init=False)
class Circuit(Component):
    """An ordered series of transcription units."""

    def __init__(
        self,
        name: str | None = None,
        *units: TranscriptionUnit | Feature,
        features: tuple[Feature, ...] | None = None,
        **fields: Unpack[ComponentFields],
    ) -> None:
        placed = _placed(units, features, TranscriptionUnit)
        Component.__init__(self, name, features=placed, **fields)

    def __iter__(self) -> Iterator[TranscriptionUnit]:
        return iter(self.transcription_units)

    def __len__(self) -> int:
        return len(self.transcription_units)

    def __getitem__(self, index: int) -> TranscriptionUnit:
        return self.transcription_units[index]

    @property
    def transcription_units(self) -> tuple[TranscriptionUnit, ...]:
        return tuple(
            feature.part
            for feature in self.features
            if isinstance(feature.part, TranscriptionUnit)
        )


@dataclass(frozen=True, slots=True, eq=False, init=False)
class Plasmid(Component):
    """A circular DNA molecule: an acceptor, or what an assembly builds."""


DesignComponent: TypeAlias = Component


def is_component(value: object) -> TypeGuard[DesignComponent]:
    return isinstance(value, Component)


def iter_components(
    root: DesignComponent, *, leaves: bool = False
) -> Iterator[DesignComponent]:
    """Yield the components under ``root`` in preorder, each object once.

    With ``leaves``, yield only the components that place nothing, once for
    every placement, which is how a design spends its parts.
    """
    pending = [root]
    seen: set[DesignComponent] = set()
    while pending:
        node = pending.pop()
        children = [
            feature.part for feature in node.features if feature.part is not None
        ]
        if leaves:
            if not children:
                yield node
        elif node in seen:
            continue
        else:
            seen.add(node)
            yield node
        pending.extend(reversed(children))


Roled: TypeAlias = Component | Feature | Annotation


def has_role(node: Roled, role: Role | str) -> bool:
    return role_accession(role) in accessions(node.roles)


def is_plasmid_role(node: Roled) -> bool:
    return not PLASMID_ROLES.isdisjoint(accessions(node.roles))


def is_vector(node: Roled) -> bool:
    return has_role(node, SO_VECTOR)


def features_with_role(node: DesignComponent, role: str) -> tuple[Feature, ...]:
    return tuple(feature for feature in node.features if has_role(feature, role))


def recognition_sites(node: DesignComponent) -> tuple[Feature | Annotation, ...]:
    """Features and annotations whose roles include a recognition site."""
    return tuple(
        item
        for item in (*node.features, *node.annotations)
        if has_role(item, SO_RECOGNITION_SITE)
    )
