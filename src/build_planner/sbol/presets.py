"""Which SBOL collections a kit is read from."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["KitPreset"]


@dataclass(frozen=True, slots=True)
class KitPreset:
    """The SBOL collection roots used to read a kit from documents."""

    identity: str
    collections: tuple[str, ...]
    standard_uri: str | None = None

    def __post_init__(self) -> None:
        if not self.identity:
            raise ValueError("A part kit requires an identity")
        if not self.collections or not all(self.collections):
            raise ValueError("A part kit requires at least one SBOL collection URI")
        object.__setattr__(self, "collections", tuple(sorted(set(self.collections))))
