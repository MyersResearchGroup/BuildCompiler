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


@dataclass(frozen=True, slots=True, kw_only=True)
class Stock:
    """How much of one kit part is left."""

    component: Component
    amount: int

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise ValueError("A stock amount is zero or greater")


@dataclass(frozen=True, slots=True)
class Inventory:
    """Kits on hand, counted stocks, and built implementation records."""

    implementations: tuple[Implementation, ...] = ()
    kits: tuple[PartKit, ...] = ()
    stocks: tuple[Stock, ...] = ()
