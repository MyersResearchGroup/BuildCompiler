"""OpenPlant Loop plasmid definitions."""

from typing import Final

from ...design import Plasmid

_DNA = ("https://identifiers.org/SBO:0000251",)

_PLASMID = ("https://identifiers.org/SO:0000155",)

pEven_1: Final = Plasmid(name="pEven 1", types=_DNA, roles=_PLASMID)

pEven_2: Final = Plasmid(name="pEven 2", types=_DNA, roles=_PLASMID)

pEven_3: Final = Plasmid(name="pEven 3", types=_DNA, roles=_PLASMID)

pEven_4: Final = Plasmid(name="pEven 4", types=_DNA, roles=_PLASMID)

pOdd_1: Final = Plasmid(name="pOdd 1", types=_DNA, roles=_PLASMID)

pOdd_2: Final = Plasmid(name="pOdd 2", types=_DNA, roles=_PLASMID)

pOdd_3: Final = Plasmid(name="pOdd 3", types=_DNA, roles=_PLASMID)

pOdd_4: Final = Plasmid(name="pOdd 4", types=_DNA, roles=_PLASMID)
