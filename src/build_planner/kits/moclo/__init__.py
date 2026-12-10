"""CIDAR MoClo kit."""

from . import parts, plasmids
from .catalog import CIDAR_MOCLO, PARTS_CATALOG, PLASMIDS_CATALOG
from .parts import *
from .plasmids import *
from .sbol import (
    PARTS_COLLECTION,
    PLASMIDS_COLLECTION,
    SBOL_BINDINGS,
    SBOL_PRESET,
    load_catalog,
)

__all__ = [
    "CIDAR_MOCLO",
    "PARTS_CATALOG",
    "PARTS_COLLECTION",
    "PLASMIDS_CATALOG",
    "PLASMIDS_COLLECTION",
    "SBOL_BINDINGS",
    "SBOL_PRESET",
    "load_catalog",
    "parts",
    "plasmids",
]
__all__ += parts.__all__
__all__ += plasmids.__all__
