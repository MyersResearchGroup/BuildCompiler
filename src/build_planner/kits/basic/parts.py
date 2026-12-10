"""BASIC part records matched by name and role.

These records are the BASIC realizations of named parts. They are separate
objects from the parts in any other kit. BASIC SEVA plasmids remain the
acceptors.
"""

from typing import Final

from ...design import Part
from ...vocab import DNA, SO_CDS, SO_PROMOTER, SO_RBS, SO_TERMINATOR

J23100: Final = Part(name="J23100", types=DNA, roles=(SO_PROMOTER,))

J23106: Final = Part(name="J23106", types=DNA, roles=(SO_PROMOTER,))

B0034: Final = Part(name="B0034", types=DNA, roles=(SO_RBS,))

B0032: Final = Part(name="B0032", types=DNA, roles=(SO_RBS,))

E0040m_gfp: Final = Part(name="E0040m_gfp", types=DNA, roles=(SO_CDS,))

E1010m_rfp: Final = Part(name="E1010m_rfp", types=DNA, roles=(SO_CDS,))

B0015: Final = Part(name="B0015", types=DNA, roles=(SO_TERMINATOR,))

PARTS: Final = (
    J23100,
    J23106,
    B0034,
    B0032,
    E0040m_gfp,
    E1010m_rfp,
    B0015,
)
