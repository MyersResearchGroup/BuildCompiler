"""OpenPlant Loop SBOL bindings and archived catalog."""

from collections.abc import Mapping
from importlib.resources import files
from types import MappingProxyType
from typing import Final

import sbol3

from ...sbol.records import Binding, DomainObject, catalog_bindings
from .. import KitPreset, load_catalog_resource
from . import plasmids

_NAMESPACE = "https://github.com/MyersResearchGroup/BuildCompiler/kits/loop"

_VERSION_URI = f"{_NAMESPACE}/1"

CATALOG_COLLECTION: Final = f"{_VERSION_URI}/openplant_loop"

SBOL_PRESET: Final = KitPreset(
    "https://github.com/MyersResearchGroup/BuildCompiler/kits/loop/openplant_loop",
    (CATALOG_COLLECTION,),
    "https://doi.org/10.1111/nph.15625",
)

SBOL_BINDINGS: Final[Mapping[DomainObject, Binding]] = MappingProxyType(
    {
        **catalog_bindings(
            _NAMESPACE,
            _VERSION_URI,
            (
                (plasmids.pEven_1, "pEven_1", ()),
                (plasmids.pEven_2, "pEven_2", ()),
                (plasmids.pEven_3, "pEven_3", ()),
                (plasmids.pEven_4, "pEven_4", ()),
                (plasmids.pOdd_1, "pOdd_1", ()),
                (plasmids.pOdd_2, "pOdd_2", ()),
                (plasmids.pOdd_3, "pOdd_3", ()),
                (plasmids.pOdd_4, "pOdd_4", ()),
            ),
        ),
    }
)


def load_catalog() -> sbol3.Document:
    return load_catalog_resource(
        files(__package__ or __name__).joinpath("openplant_loop.ttl")
    )
