"""What is physically on the bench.

A catalog says what a standard defines. An inventory says which of those
objects are still on hand, how many uses remain, which constructs are already
built, and which plasmids have been made into competent cells.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from .catalog import ComponentKey, PartKit, component_key
from .design import DesignComponent, Plasmid

HoldingItem = DesignComponent


@dataclass(frozen=True, slots=True)
class Holding:
    """One material on the bench.

    ``amount`` is ``None`` when the material is on hand and not counted.
    ``amount`` is the number of uses left when it is counted.
    ``identity`` is the SBOL Implementation URI when this holding was imported.
    """

    item: HoldingItem
    amount: int | None = None
    identity: str | None = None

    def __post_init__(self) -> None:
        if self.amount is not None and self.amount < 0:
            raise ValueError("A holding amount is zero or greater")


@dataclass(frozen=True, slots=True)
class CompetentCells:
    """Cells made competent from a plasmid preparation.

    Assembly planning does not read cell stocks. They are recorded here so a
    later transformation plan can see which plasmid they came from.
    """

    plasmid: Plasmid
    strain: str | None = None
    amount: int | None = None
    identity: str | None = None

    def __post_init__(self) -> None:
        if self.amount is not None and self.amount < 0:
            raise ValueError("A competent-cell amount is zero or greater")


@dataclass(frozen=True, slots=True)
class Inventory:
    """Physical material. This is not a catalog."""

    holdings: tuple[Holding, ...] = ()
    cells: tuple[CompetentCells, ...] = ()

    def __init__(
        self,
        *holdings: Holding,
        cells: tuple[CompetentCells, ...] = (),
    ) -> None:
        object.__setattr__(self, "holdings", holdings)
        object.__setattr__(self, "cells", cells)

    @classmethod
    def entire(
        cls,
        catalog: PartKit,
        *overrides: Holding,
        cells: tuple[CompetentCells, ...] = (),
    ) -> Inventory:
        """Every catalog member on hand, with ``overrides`` replacing matches.

        An override whose item is not in the catalog is added. That is how an
        already-built unit sits beside a whole kit.
        """
        replaced = {
            component_key(holding.item, catalog.identities): holding
            for holding in overrides
        }
        holdings: list[Holding] = []
        seen: set[ComponentKey] = set()
        for member in catalog.components:
            key = component_key(member, catalog.identities)
            if key in seen:
                continue
            seen.add(key)
            override = replaced.get(key)
            holdings.append(override if override is not None else Holding(member))
        for holding in overrides:
            if component_key(holding.item, catalog.identities) not in seen:
                holdings.append(holding)
        return cls(*holdings, cells=cells)


def stock(
    inventory: Inventory, identities: Mapping[DesignComponent, str]
) -> dict[ComponentKey, int | None]:
    """Total the uses each holding has left, by component.

    A holding with no amount is unlimited, and one unlimited holding makes the
    total unlimited.
    """
    totals: dict[ComponentKey, int | None] = {}
    for holding in inventory.holdings:
        key = component_key(holding.item, identities)
        current = totals.get(key, 0)
        if holding.amount is None or current is None:
            totals[key] = None
        else:
            totals[key] = current + holding.amount
    return totals


@dataclass(frozen=True, slots=True)
class Bench:
    """What an inventory holds, keyed the way a kit identifies its members.

    An amount of ``None`` is unlimited. A component the bench does not hold
    has an amount of zero.
    """

    identities: Mapping[DesignComponent, str]
    amounts: Mapping[ComponentKey, int | None]

    @classmethod
    def of(
        cls, inventory: Inventory, identities: Mapping[DesignComponent, str]
    ) -> Bench:
        return cls(identities, stock(inventory, identities))

    def key(self, component: DesignComponent) -> ComponentKey:
        return component_key(component, self.identities)

    def holds(self, component: DesignComponent) -> bool:
        """Whether any holding names this component, exhausted or not."""
        return self.key(component) in self.amounts

    def amount(self, component: DesignComponent) -> int | None:
        return self.amounts.get(self.key(component), 0)

    def stocked(self, component: DesignComponent) -> bool:
        """Whether at least one use of this component is left."""
        return self.amount(component) != 0
