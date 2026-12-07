"""BASIC SEVA catalog membership."""

from typing import Final

from ...design import Catalog, Component, PartKit
from . import parts, plasmids
from .sbol import SBOL_BINDINGS

CATALOG: Final = Catalog(
    name="BASIC SEVA",
    members=(
        plasmids.BASIC_SEVA_15a_10,
        plasmids.BASIC_SEVA_16_10,
        plasmids.BASIC_SEVA_17_10,
        plasmids.BASIC_SEVA_17_pKD46_10,
        plasmids.BASIC_SEVA_19_10,
        plasmids.BASIC_SEVA_25a_10,
        plasmids.BASIC_SEVA_26_10,
        plasmids.BASIC_SEVA_27_10,
        plasmids.BASIC_SEVA_27_pKD46_10,
        plasmids.BASIC_SEVA_29_10,
        plasmids.BASIC_SEVA_35a_10,
        plasmids.BASIC_SEVA_36_10,
        plasmids.BASIC_SEVA_37_10,
        plasmids.BASIC_SEVA_37_pKD46_10,
        plasmids.BASIC_SEVA_39_10,
        plasmids.BASIC_SEVA_45a_10,
        plasmids.BASIC_SEVA_46_10,
        plasmids.BASIC_SEVA_47_10,
        plasmids.BASIC_SEVA_47_pKD46_10,
        plasmids.BASIC_SEVA_49_10,
        plasmids.BASIC_SEVA_5a5a_10,
        plasmids.BASIC_SEVA_5a6_10,
        plasmids.BASIC_SEVA_5a7_10,
        plasmids.BASIC_SEVA_5a7_pKD46_10,
        plasmids.BASIC_SEVA_5a9_10,
        plasmids.BASIC_SEVA_65a_10,
        plasmids.BASIC_SEVA_66_11,
        plasmids.BASIC_SEVA_67_10,
        plasmids.BASIC_SEVA_67_pKD46_10,
        plasmids.BASIC_SEVA_69_11,
    ),
)

BASIC_SEVA: Final = PartKit(
    name="BASIC SEVA",
    components=tuple(item for item in SBOL_BINDINGS if isinstance(item, Component)),
    catalogs=(CATALOG,),
)

PARTS_CATALOG: Final = Catalog(name="BASIC parts", members=parts.PARTS)

BASIC: Final = PartKit(
    name="BASIC",
    components=(*parts.PARTS, *BASIC_SEVA.components),
    catalogs=(PARTS_CATALOG, CATALOG),
)
