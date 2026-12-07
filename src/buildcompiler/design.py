"""One design model for authoring and for SBOL import.

A part is a role and a name. A transcription unit is an ordered series of
parts. A circuit is an ordered series of transcription units. Identity, feature
URIs, and order status are empty on objects built in Python and filled when a
document is read.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum
from itertools import pairwise
from typing import TypeAlias, TypeGuard

_DNA = ("https://identifiers.org/SBO:0000251",)
_VECTOR_ROLE = "https://identifiers.org/SO:0000755"
_PLASMID_ROLES = frozenset(
    {
        "https://identifiers.org/SO:0000155",
        "https://identifiers.org/SO:0000637",
    }
)


class Order(StrEnum):
    SPECIFIED = "specified"
    UNSPECIFIED = "unspecified"
    CYCLIC = "cyclic"
    UNRESOLVED = "unresolved"


class Role(StrEnum):
    PROMOTER = "https://identifiers.org/SO:0000167"
    RBS = "https://identifiers.org/SO:0000139"
    CDS = "https://identifiers.org/SO:0000316"
    TERMINATOR = "https://identifiers.org/SO:0000141"


def role_uri(role: Role | str) -> str:
    """Return the identifiers.org form of a Sequence Ontology role."""
    accession = role_accession(str(role))
    if accession.startswith("SO:"):
        return f"https://identifiers.org/{accession}"
    return accession


def role_accession(role: str) -> str:
    for scheme in ("http://", "https://"):
        for namespace in (
            "identifiers.org/so/",
            "identifiers.org/",
            "purl.obolibrary.org/obo/",
        ):
            prefix = scheme + namespace
            if role.startswith(prefix):
                accession = role.removeprefix(prefix).replace("SO_", "SO:")
                if accession.startswith("SO:"):
                    return accession
    return role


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


class Feature:
    """One position in a design.

    ``part`` is missing when the document named a component this read could not
    resolve. ``ref`` is that URI. ``identity`` is this feature's own SBOL URI.
    """

    identity: str | None
    locations: tuple[str, ...]
    name: str | None
    orientation: str | None
    part: DesignComponent | None
    ref: str | None
    roles: tuple[str, ...]

    __slots__ = (
        "identity",
        "locations",
        "name",
        "orientation",
        "part",
        "ref",
        "roles",
    )

    def __init__(
        self,
        part: DesignComponent | None = None,
        *,
        component: DesignComponent | None = None,
        identity: str | None = None,
        name: str | None = None,
        orientation: str | None = None,
        roles: tuple[str, ...] = (),
        locations: tuple[str, ...] = (),
        ref: str | None = None,
    ) -> None:
        chosen = part if part is not None else component
        object.__setattr__(self, "part", chosen)
        object.__setattr__(self, "identity", identity)
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "orientation", orientation)
        object.__setattr__(self, "roles", tuple(roles))
        object.__setattr__(self, "locations", tuple(locations))
        object.__setattr__(self, "ref", ref)

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError(f"cannot assign to field {name!r}")

    def __eq__(self, other: object) -> bool:
        return self is other

    def __hash__(self) -> int:
        return id(self)

    @property
    def component(self) -> DesignComponent | None:
        return self.part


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
    for item in Role:
        if item.value == uri:
            return item
    return uri


@dataclass(frozen=True, slots=True, eq=False)
class Part:
    """A part described by its role and name, before a catalog realizes it."""

    name: str | None = None
    role: Role | str | None = None
    sequences: tuple[Sequence, ...] = ()
    identity: str | None = None
    display_id: str | None = None
    types: tuple[str, ...] = ()
    roles: tuple[str, ...] = ()
    features: tuple[Feature, ...] = ()
    annotations: tuple[Annotation, ...] = ()
    order: Order = Order.SPECIFIED
    precedes: tuple[tuple[str | None, str | None], ...] = ()
    constraints: tuple[tuple[Feature, Feature], ...] | None = None

    def __post_init__(self) -> None:
        if self.role is not None and not self.roles:
            object.__setattr__(self, "roles", (role_uri(self.role),))
        elif self.role is None and len(self.roles) == 1:
            object.__setattr__(self, "role", _as_role(self.roles[0]))
        if self.role is not None and not self.types:
            object.__setattr__(self, "types", _DNA)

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


@dataclass(frozen=True, slots=True, eq=False)
class Definition:
    """A catalog record that is not a DNA part, unit, circuit, or plasmid."""

    name: str | None = None
    types: tuple[str, ...] = ()
    roles: tuple[str, ...] = ()
    features: tuple[Feature, ...] = ()
    annotations: tuple[Annotation, ...] = ()
    sequences: tuple[Sequence, ...] = ()
    identity: str | None = None
    display_id: str | None = None
    order: Order = Order.SPECIFIED
    precedes: tuple[tuple[str | None, str | None], ...] = ()
    constraints: tuple[tuple[Feature, Feature], ...] | None = None


def _place(value: DesignComponent | Feature) -> Feature:
    if isinstance(value, Feature):
        return value
    return Feature(part=value)


def _materialize(
    features: tuple[Feature, ...],
    constraints: tuple[tuple[Feature, Feature], ...] | None,
    order: Order,
) -> tuple[tuple[Feature, Feature], ...] | None:
    if constraints is not None or order is not Order.SPECIFIED or len(features) < 2:
        return constraints
    return tuple(pairwise(features))


def _by_role(parts: tuple[Part, ...], role: Role) -> Part | None:
    found = [part for part in parts if has_role(part, role)]
    if len(found) == 1:
        return found[0]
    return None


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class TranscriptionUnit:
    """An ordered series of parts."""

    name: str | None = None
    features: tuple[Feature, ...] = ()
    annotations: tuple[Annotation, ...] = ()
    sequences: tuple[Sequence, ...] = ()
    types: tuple[str, ...] = ()
    roles: tuple[str, ...] = ()
    identity: str | None = None
    display_id: str | None = None
    order: Order = Order.SPECIFIED
    precedes: tuple[tuple[str | None, str | None], ...] = ()
    constraints: tuple[tuple[Feature, Feature], ...] | None = None

    def __init__(
        self,
        name: str | None = None,
        *parts: Part | Feature,
        features: tuple[Feature, ...] | None = None,
        annotations: tuple[Annotation, ...] = (),
        sequences: tuple[Sequence, ...] = (),
        types: tuple[str, ...] = (),
        roles: tuple[str, ...] = (),
        identity: str | None = None,
        display_id: str | None = None,
        order: Order = Order.SPECIFIED,
        precedes: tuple[tuple[str | None, str | None], ...] = (),
        constraints: tuple[tuple[Feature, Feature], ...] | None = None,
    ) -> None:
        if features is not None and parts:
            raise TypeError("Pass parts positionally or features=, not both")
        placed = (
            features if features is not None else tuple(_place(part) for part in parts)
        )
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "features", placed)
        object.__setattr__(self, "annotations", annotations)
        object.__setattr__(self, "sequences", sequences)
        object.__setattr__(self, "types", types)
        object.__setattr__(self, "roles", roles)
        object.__setattr__(self, "identity", identity)
        object.__setattr__(self, "display_id", display_id)
        object.__setattr__(self, "order", order)
        object.__setattr__(self, "precedes", precedes)
        object.__setattr__(
            self, "constraints", _materialize(placed, constraints, order)
        )

    def __iter__(self) -> Iterator[Part]:
        return iter(self.parts)

    def __len__(self) -> int:
        return len(self.parts)

    def __getitem__(self, index: int) -> Part:
        return self.parts[index]

    @property
    def parts(self) -> tuple[Part, ...]:
        return tuple(
            feature.part for feature in self.features if isinstance(feature.part, Part)
        )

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


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class Circuit:
    """An ordered series of transcription units."""

    name: str | None = None
    features: tuple[Feature, ...] = ()
    annotations: tuple[Annotation, ...] = ()
    sequences: tuple[Sequence, ...] = ()
    types: tuple[str, ...] = ()
    roles: tuple[str, ...] = ()
    identity: str | None = None
    display_id: str | None = None
    order: Order = Order.SPECIFIED
    precedes: tuple[tuple[str | None, str | None], ...] = ()
    constraints: tuple[tuple[Feature, Feature], ...] | None = None

    def __init__(
        self,
        name: str | None = None,
        *units: TranscriptionUnit | Feature,
        features: tuple[Feature, ...] | None = None,
        annotations: tuple[Annotation, ...] = (),
        sequences: tuple[Sequence, ...] = (),
        types: tuple[str, ...] = (),
        roles: tuple[str, ...] = (),
        identity: str | None = None,
        display_id: str | None = None,
        order: Order = Order.SPECIFIED,
        precedes: tuple[tuple[str | None, str | None], ...] = (),
        constraints: tuple[tuple[Feature, Feature], ...] | None = None,
    ) -> None:
        if features is not None and units:
            raise TypeError("Pass units positionally or features=, not both")
        placed_list: list[Feature] = []
        if features is None:
            for unit in units:
                if isinstance(unit, Feature):
                    if unit.part is not None and not isinstance(
                        unit.part, TranscriptionUnit
                    ):
                        raise TypeError("A circuit contains transcription units")
                    placed_list.append(unit)
                else:
                    placed_list.append(Feature(part=unit))
        placed = features if features is not None else tuple(placed_list)
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "features", placed)
        object.__setattr__(self, "annotations", annotations)
        object.__setattr__(self, "sequences", sequences)
        object.__setattr__(self, "types", types)
        object.__setattr__(self, "roles", roles)
        object.__setattr__(self, "identity", identity)
        object.__setattr__(self, "display_id", display_id)
        object.__setattr__(self, "order", order)
        object.__setattr__(self, "precedes", precedes)
        object.__setattr__(
            self, "constraints", _materialize(placed, constraints, order)
        )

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


@dataclass(frozen=True, slots=True, eq=False)
class Plasmid:
    name: str | None = None
    types: tuple[str, ...] = ()
    roles: tuple[str, ...] = ()
    features: tuple[Feature, ...] = ()
    annotations: tuple[Annotation, ...] = ()
    sequences: tuple[Sequence, ...] = ()
    identity: str | None = None
    display_id: str | None = None
    order: Order = Order.SPECIFIED
    precedes: tuple[tuple[str | None, str | None], ...] = ()
    constraints: tuple[tuple[Feature, Feature], ...] | None = None

    @property
    def parts(self) -> tuple[Part, ...]:
        return tuple(
            feature.part for feature in self.features if isinstance(feature.part, Part)
        )


DesignComponent: TypeAlias = Part | Definition | Plasmid | TranscriptionUnit | Circuit


def is_component(value: object) -> TypeGuard[DesignComponent]:
    return isinstance(value, (Part, Definition, Plasmid, TranscriptionUnit, Circuit))


def features_of(node: object) -> tuple[Feature, ...]:
    return node.features if is_component(node) else ()


def roles_of(node: object) -> tuple[str, ...]:
    if is_component(node) or isinstance(node, (Feature, Annotation)):
        return tuple(map(role_uri, node.roles))
    return ()


def has_role(node: object, role: Role | str) -> bool:
    accession = role_accession(role_uri(role))
    return any(role_accession(item) == accession for item in roles_of(node))


def is_plasmid_role(node: object) -> bool:
    accessions = {role_accession(role) for role in roles_of(node)}
    return bool(accessions & {role_accession(role) for role in _PLASMID_ROLES})


def is_vector(node: object) -> bool:
    return has_role(node, _VECTOR_ROLE)


def features_with_role(node: object, role: str) -> tuple[Feature, ...]:
    accession = role_accession(role)
    return tuple(
        feature
        for feature in features_of(node)
        if any(role_accession(item) == accession for item in feature.roles)
    )


def annotations_of(node: object) -> tuple[Annotation, ...]:
    return node.annotations if is_component(node) else ()


def recognition_sites(node: object) -> tuple[Feature | Annotation, ...]:
    """Features and annotations whose roles include a recognition site."""
    accession = role_accession("SO:0001687")
    sites: list[Feature | Annotation] = []
    for feature in features_of(node):
        if any(role_accession(item) == accession for item in feature.roles):
            sites.append(feature)
    for note in annotations_of(node):
        if any(role_accession(item) == accession for item in note.roles):
            sites.append(note)
    return tuple(sites)
