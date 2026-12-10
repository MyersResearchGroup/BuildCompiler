"""OpenPlant Loop SBOL bindings and archived catalog."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Final

from ...sbol.presets import KitPreset
from ...sbol.records import Binding, DomainObject, catalog_bindings
from .._resources import catalog_loader
from . import plasmids

_NAMESPACE = "https://github.com/MyersResearchGroup/BuildPlanner/kits/loop"

_VERSION_URI = f"{_NAMESPACE}/1"

CATALOG_COLLECTION: Final = f"{_VERSION_URI}/openplant_loop"

SBOL_PRESET: Final = KitPreset(
    "https://github.com/MyersResearchGroup/BuildPlanner/kits/loop/openplant_loop",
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


load_catalog: Final = catalog_loader(__name__.rpartition(".")[0], "openplant_loop.ttl")
