"""Python objects for part kits and inventory records."""

from dataclasses import dataclass

from .structure import Component, Plasmid


@dataclass(frozen=True, slots=True)
class Catalog:
    """The directly declared members of a named catalog."""

    name: str
    members: tuple[Component, ...]


@dataclass(frozen=True, slots=True)
class PartKit:
    name: str
    components: tuple[Component, ...]
    catalogs: tuple[Catalog, ...] = ()

    @property
    def plasmids(self) -> tuple[Plasmid, ...]:
        return tuple(
            component for component in self.components if isinstance(component, Plasmid)
        )


@dataclass(frozen=True, slots=True, eq=False, kw_only=True)
class Implementation:
    component: Component | None
    name: str | None = None


@dataclass(frozen=True, slots=True)
class Inventory:
    implementations: tuple[Implementation, ...]
