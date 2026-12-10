"""OpenPlant Loop plasmid definitions."""

from typing import Final

from ...design import Plasmid
from ...vocab import DNA, SO_PLASMID

__all__ = [
    "pEven_1",
    "pEven_2",
    "pEven_3",
    "pEven_4",
    "pOdd_1",
    "pOdd_2",
    "pOdd_3",
    "pOdd_4",
]

pEven_1: Final = Plasmid(name="pEven 1", types=DNA, roles=(SO_PLASMID,))

pEven_2: Final = Plasmid(name="pEven 2", types=DNA, roles=(SO_PLASMID,))

pEven_3: Final = Plasmid(name="pEven 3", types=DNA, roles=(SO_PLASMID,))

pEven_4: Final = Plasmid(name="pEven 4", types=DNA, roles=(SO_PLASMID,))

pOdd_1: Final = Plasmid(name="pOdd 1", types=DNA, roles=(SO_PLASMID,))

pOdd_2: Final = Plasmid(name="pOdd 2", types=DNA, roles=(SO_PLASMID,))

pOdd_3: Final = Plasmid(name="pOdd 3", types=DNA, roles=(SO_PLASMID,))

pOdd_4: Final = Plasmid(name="pOdd 4", types=DNA, roles=(SO_PLASMID,))
