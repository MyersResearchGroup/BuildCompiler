"""Python objects for authored designs and component occurrences."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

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


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class Part(Composite):
    pass


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class TranscriptionUnit(Component):
    parts: tuple[Occurrence[Component], ...] = ()

    @property
    def occurrences(self) -> tuple[Occurrence[Component], ...]:
        return self.parts


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class Circuit(Component):
    transcription_units: tuple[Occurrence[TranscriptionUnit], ...] = ()

    @property
    def occurrences(self) -> tuple[Occurrence[Component], ...]:
        return self.transcription_units


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class Plasmid(Component):
    contents: tuple[Occurrence[Component], ...] = ()

    @property
    def occurrences(self) -> tuple[Occurrence[Component], ...]:
        return self.contents
