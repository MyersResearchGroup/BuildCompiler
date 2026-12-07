"""Python objects for circuits, transcription units, and component placements."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Generic, TypeVar, cast

ComponentT_co = TypeVar("ComponentT_co", bound="Component", covariant=True)


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class Sequence:
    elements: str | None
    encoding: str | None
    name: str | None = None


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class Annotation:
    name: str | None = None
    roles: tuple[str, ...] = ()
    orientation: str | None = None


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class Occurrence(Annotation, Generic[ComponentT_co]):
    component: ComponentT_co | None


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class Component:
    name: str | None = None
    sequences: tuple[Sequence, ...] = ()
    types: tuple[str, ...] = ()
    roles: tuple[str, ...] = ()
    annotations: tuple[Annotation, ...] = ()
    # None makes the authored tuple order explicit. A tuple holds recorded edges.
    precedence: (
        tuple[tuple[Occurrence[Component], Occurrence[Component]], ...] | None
    ) = None

    @property
    def occurrences(self) -> tuple[Occurrence[Component], ...]:
        return ()


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class Composite(Component):
    children: tuple[Occurrence[Component], ...] = ()

    @property
    def occurrences(self) -> tuple[Occurrence[Component], ...]:
        return self.children


_PROMOTER = "https://identifiers.org/SO:0000167"
_RIBOSOME_BINDING_SITE = "https://identifiers.org/SO:0000139"
_CODING_SEQUENCE = "https://identifiers.org/SO:0000316"
_TERMINATOR = "https://identifiers.org/SO:0000141"


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class Part(Composite):
    """A part described by its role and name, before a kit realizes it."""

    @classmethod
    def promoter(cls, name: str | None = None) -> Part:
        return cls(name=name, roles=(_PROMOTER,))

    @classmethod
    def rbs(cls, name: str | None = None) -> Part:
        return cls(name=name, roles=(_RIBOSOME_BINDING_SITE,))

    @classmethod
    def cds(cls, name: str | None = None) -> Part:
        return cls(name=name, roles=(_CODING_SEQUENCE,))

    @classmethod
    def terminator(cls, name: str | None = None) -> Part:
        return cls(name=name, roles=(_TERMINATOR,))


def _init_component(
    component: Component,
    *,
    name: str | None,
    sequences: tuple[Sequence, ...],
    types: tuple[str, ...],
    roles: tuple[str, ...],
    annotations: tuple[Annotation, ...],
    precedence: tuple[tuple[Occurrence[Component], Occurrence[Component]], ...] | None,
) -> None:
    object.__setattr__(component, "name", name)
    object.__setattr__(component, "sequences", sequences)
    object.__setattr__(component, "types", types)
    object.__setattr__(component, "roles", roles)
    object.__setattr__(component, "annotations", annotations)
    object.__setattr__(component, "precedence", precedence)


def _place(value: object) -> Occurrence[Component]:
    if isinstance(value, Occurrence):
        return cast(Occurrence[Component], value)
    if isinstance(value, Component):
        return Occurrence(component=value)
    raise TypeError(
        f"Expected a component or an occurrence, got {type(value).__name__}"
    )


def _by_role(parts: tuple[Occurrence[Component], ...], role: str) -> Component | None:
    found = [
        part.component
        for part in parts
        if part.component is not None and role in part.component.roles
    ]
    if len(found) == 1:
        return found[0]
    return None


def _place_unit(value: object) -> Occurrence[TranscriptionUnit]:
    if isinstance(value, TranscriptionUnit):
        return Occurrence(component=value)
    if not isinstance(value, Occurrence):
        raise TypeError("A circuit contains transcription units")
    occurrence = cast(Occurrence[Component], value)
    if occurrence.component is not None and not isinstance(
        occurrence.component, TranscriptionUnit
    ):
        raise TypeError("A circuit contains transcription units")
    return cast(Occurrence[TranscriptionUnit], occurrence)


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class TranscriptionUnit(Component):
    """An ordered series of parts.

    promoter, rbs, cds, and terminator are the part with that role when the
    series contains one. Repeated and other roles stay in parts.
    """

    parts: tuple[Occurrence[Component], ...] = field(init=False, default=())

    def __init__(
        self,
        *,
        name: str | None = None,
        sequences: tuple[Sequence, ...] = (),
        types: tuple[str, ...] = (),
        roles: tuple[str, ...] = (),
        annotations: tuple[Annotation, ...] = (),
        precedence: (
            tuple[tuple[Occurrence[Component], Occurrence[Component]], ...] | None
        ) = None,
        parts: tuple[Component | Occurrence[Component], ...] = (),
    ) -> None:
        _init_component(
            self,
            name=name,
            sequences=sequences,
            types=types,
            roles=roles,
            annotations=annotations,
            precedence=precedence,
        )
        object.__setattr__(self, "parts", tuple(_place(part) for part in parts))

    @property
    def occurrences(self) -> tuple[Occurrence[Component], ...]:
        return self.parts

    @property
    def promoter(self) -> Component | None:
        return _by_role(self.parts, _PROMOTER)

    @property
    def rbs(self) -> Component | None:
        return _by_role(self.parts, _RIBOSOME_BINDING_SITE)

    @property
    def cds(self) -> Component | None:
        return _by_role(self.parts, _CODING_SEQUENCE)

    @property
    def terminator(self) -> Component | None:
        return _by_role(self.parts, _TERMINATOR)


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class Circuit(Component):
    """An ordered series of transcription units."""

    transcription_units: tuple[TranscriptionUnit, ...] = field(init=False, default=())
    _unit_occurrences: tuple[Occurrence[TranscriptionUnit], ...] = field(
        init=False, default=(), repr=False
    )

    def __init__(
        self,
        *,
        name: str | None = None,
        sequences: tuple[Sequence, ...] = (),
        types: tuple[str, ...] = (),
        roles: tuple[str, ...] = (),
        annotations: tuple[Annotation, ...] = (),
        precedence: (
            tuple[tuple[Occurrence[Component], Occurrence[Component]], ...] | None
        ) = None,
        transcription_units: tuple[
            TranscriptionUnit | Occurrence[TranscriptionUnit], ...
        ] = (),
    ) -> None:
        _init_component(
            self,
            name=name,
            sequences=sequences,
            types=types,
            roles=roles,
            annotations=annotations,
            precedence=precedence,
        )
        placed = tuple(_place_unit(unit) for unit in transcription_units)
        object.__setattr__(self, "_unit_occurrences", placed)
        object.__setattr__(
            self,
            "transcription_units",
            tuple(
                unit.component
                for unit in placed
                if isinstance(unit.component, TranscriptionUnit)
            ),
        )

    @property
    def occurrences(self) -> tuple[Occurrence[Component], ...]:
        return self._unit_occurrences


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class Plasmid(Component):
    contents: tuple[Occurrence[Component], ...] = ()

    @property
    def occurrences(self) -> tuple[Occurrence[Component], ...]:
        return self.contents
