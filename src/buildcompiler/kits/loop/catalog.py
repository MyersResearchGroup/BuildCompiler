"""OpenPlant Loop catalog membership."""

from typing import Final

from ...catalog import Catalog, PartKit, component_identities
from ...design import is_component
from . import plasmids
from .sbol import SBOL_BINDINGS

CATALOG: Final = Catalog(
    name="OpenPlant Loop receiver catalog",
    members=(
        plasmids.pEven_1,
        plasmids.pEven_2,
        plasmids.pEven_3,
        plasmids.pEven_4,
        plasmids.pOdd_1,
        plasmids.pOdd_2,
        plasmids.pOdd_3,
        plasmids.pOdd_4,
    ),
)

OPENPLANT_LOOP: Final = PartKit(
    name="OpenPlant Loop",
    components=tuple(item for item in SBOL_BINDINGS if is_component(item)),
    catalogs=(CATALOG,),
    acceptors=CATALOG.members,
    identities=component_identities(SBOL_BINDINGS),
)
