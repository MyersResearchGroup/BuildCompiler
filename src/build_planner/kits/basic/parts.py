"""BASIC part records matched by name and role.

These records are the BASIC realizations of named parts. They are separate
objects from the parts in any other kit. BASIC SEVA plasmids remain the
acceptors.
"""

from typing import Final

from ...design import Part

_DNA = ("https://identifiers.org/SBO:0000251",)

_PROMOTER = ("https://identifiers.org/SO:0000167",)

_RIBOSOME_BINDING_SITE = ("https://identifiers.org/SO:0000139",)

_CODING_SEQUENCE = ("https://identifiers.org/SO:0000316",)

_TERMINATOR = ("https://identifiers.org/SO:0000141",)

J23100: Final = Part(name="J23100", types=_DNA, roles=_PROMOTER)

J23106: Final = Part(name="J23106", types=_DNA, roles=_PROMOTER)

B0034: Final = Part(name="B0034", types=_DNA, roles=_RIBOSOME_BINDING_SITE)

B0032: Final = Part(name="B0032", types=_DNA, roles=_RIBOSOME_BINDING_SITE)

E0040m_gfp: Final = Part(name="E0040m_gfp", types=_DNA, roles=_CODING_SEQUENCE)

E1010m_rfp: Final = Part(name="E1010m_rfp", types=_DNA, roles=_CODING_SEQUENCE)

B0015: Final = Part(name="B0015", types=_DNA, roles=_TERMINATOR)

PARTS: Final = (
    J23100,
    J23106,
    B0034,
    B0032,
    E0040m_gfp,
    E1010m_rfp,
    B0015,
)
