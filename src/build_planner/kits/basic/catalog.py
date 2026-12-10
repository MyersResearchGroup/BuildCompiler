"""BASIC SEVA catalog membership."""

from collections.abc import Mapping
from typing import Final

from ...catalog import Catalog, PartKit, component_identities
from ...design import DesignComponent, Plasmid, is_component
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

_ACCEPTORS: Final = tuple(item for item in SBOL_BINDINGS if isinstance(item, Plasmid))

_MARKERS: Final = {
    "1": "ampicillin",
    "2": "kanamycin",
    "3": "chloramphenicol",
    "4": "streptomycin",
    "5a": "tetracycline",
    "6": "gentamicin",
}

_ORIGINS: Final = frozenset({"5a", "6", "7", "7_pKD46", "9"})


def _resistance(name: str) -> str | None:
    """Read the marker off a SEVA code, which joins a marker to an origin."""
    code = name.removeprefix("BASIC_SEVA_").rpartition(".")[0]
    for marker, antibiotic in _MARKERS.items():
        if code.startswith(marker) and code[len(marker) :] in _ORIGINS:
            return antibiotic
    return None


_RESISTANCES: Final[Mapping[DesignComponent, str]] = {
    item: antibiotic
    for item in _ACCEPTORS
    if (antibiotic := _resistance(item.name or "")) is not None
}

BASIC_SEVA: Final = PartKit(
    name="BASIC SEVA",
    components=tuple(item for item in SBOL_BINDINGS if is_component(item)),
    catalogs=(CATALOG,),
    acceptors=_ACCEPTORS,
    resistances=_RESISTANCES,
    identities=component_identities(SBOL_BINDINGS),
)

PARTS_CATALOG: Final = Catalog(name="BASIC parts", members=parts.PARTS)

# The protein each coding sequence carries. The promoters and terminators in
# this kit are known by their registry accession, which is already their name.
_DISPLAY_NAMES: Final[Mapping[DesignComponent, tuple[str, ...]]] = {
    parts.E0040m_gfp: ("E0040m", "E0040", "GFP"),
    parts.E1010m_rfp: ("E1010m", "E1010", "RFP"),
}

BASIC: Final = PartKit(
    name="BASIC",
    components=(*parts.PARTS, *BASIC_SEVA.components),
    catalogs=(PARTS_CATALOG, CATALOG),
    acceptors=_ACCEPTORS,
    resistances=_RESISTANCES,
    display_names=_DISPLAY_NAMES,
    identities=component_identities(SBOL_BINDINGS),
)
