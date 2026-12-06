"""CIDAR MoClo plasmid definitions."""

from typing import Final

from ...design import Occurrence, Plasmid
from . import parts

_ENGINEERED_PLASMID = ("https://identifiers.org/SO:0000637",)

DVA_AB: Final = Plasmid(
    name=" DVA_AB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_A),
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.LacZ_cassette2),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

DVA_BC: Final = Plasmid(
    name=" DVA_BC",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_C),
        Occurrence(component=parts.LacZ_cassette2),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

DVA_CD: Final = Plasmid(
    name=" DVA_CD",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_C),
        Occurrence(component=parts.Fusion_Site_D),
        Occurrence(component=parts.LacZ_cassette2),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

DVA_DF: Final = Plasmid(
    name=" DVA_DF",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_D),
        Occurrence(component=parts.Fusion_Site_F),
        Occurrence(component=parts.LacZ_cassette2),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

DVA_DG: Final = Plasmid(
    name=" DVA_DG",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_D),
        Occurrence(component=parts.Fusion_Site_G),
        Occurrence(component=parts.LacZ_cassette2),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

DVA_DH: Final = Plasmid(
    name=" DVA_DH",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_D),
        Occurrence(component=parts.Fusion_Site_H),
        Occurrence(component=parts.LacZ_cassette2),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

DVA_FB: Final = Plasmid(
    name=" DVA_FB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_F),
        Occurrence(component=parts.LacZ_cassette2),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

DVA_GB: Final = Plasmid(
    name=" DVA_GB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_G),
        Occurrence(component=parts.LacZ_cassette2),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pB0015_DE: Final = Plasmid(
    name="pB0015_DE",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.B0015),
        Occurrence(component=parts.Fusion_Site_D),
        Occurrence(component=parts.Fusion_Site_E),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pB0015_DF: Final = Plasmid(
    name="pB0015_DF",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.B0015),
        Occurrence(component=parts.Fusion_Site_D),
        Occurrence(component=parts.Fusion_Site_F),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pB0015_DG: Final = Plasmid(
    name="pB0015_DG",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.B0015),
        Occurrence(component=parts.Fusion_Site_D),
        Occurrence(component=parts.Fusion_Site_G),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pB0015_DH: Final = Plasmid(
    name="pB0015_DH",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.B0015),
        Occurrence(component=parts.Fusion_Site_D),
        Occurrence(component=parts.Fusion_Site_H),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pB0032_BC: Final = Plasmid(
    name="pB0032_BC",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.B0032),
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_C),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pB0033_BC: Final = Plasmid(
    name="pB0033_BC",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.B0033),
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_C),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pB0034_BC: Final = Plasmid(
    name="pB0034_BC",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.B0034),
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_C),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pE0030_CD: Final = Plasmid(
    name="pE0030_CD",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.E0030_yfp),
        Occurrence(component=parts.Fusion_Site_C),
        Occurrence(component=parts.Fusion_Site_D),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pE0040_CD: Final = Plasmid(
    name="pE0040_CD",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.E0040m_gfp),
        Occurrence(component=parts.Fusion_Site_C),
        Occurrence(component=parts.Fusion_Site_D),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pE1010_CD: Final = Plasmid(
    name="pE1010_CD",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.E1010m_rfp),
        Occurrence(component=parts.Fusion_Site_C),
        Occurrence(component=parts.Fusion_Site_D),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23100_AB: Final = Plasmid(
    name="pJ23100_AB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_A),
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.J23100),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23100_EB: Final = Plasmid(
    name="pJ23100_EB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_E),
        Occurrence(component=parts.J23100),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23100_FB: Final = Plasmid(
    name="pJ23100_FB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_F),
        Occurrence(component=parts.J23100),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23100_GB: Final = Plasmid(
    name="pJ23100_GB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_G),
        Occurrence(component=parts.J23100),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23106_AB: Final = Plasmid(
    name="pJ23106_AB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_A),
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.J23106),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23106_EB: Final = Plasmid(
    name="pJ23106_EB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_E),
        Occurrence(component=parts.J23106),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23106_FB: Final = Plasmid(
    name="pJ23106_FB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_F),
        Occurrence(component=parts.J23106),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23106_GB: Final = Plasmid(
    name="pJ23106_GB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_G),
        Occurrence(component=parts.J23106),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23116_AB: Final = Plasmid(
    name="pJ23116_AB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_A),
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.J23116),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23116_EB: Final = Plasmid(
    name="pJ23116_EB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_E),
        Occurrence(component=parts.J23116),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23116_FB: Final = Plasmid(
    name="pJ23116_FB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_F),
        Occurrence(component=parts.J23116),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23116_GB: Final = Plasmid(
    name="pJ23116_GB",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=_ENGINEERED_PLASMID,
    contents=(
        Occurrence(component=parts.Fusion_Site_B),
        Occurrence(component=parts.Fusion_Site_G),
        Occurrence(component=parts.J23116),
        Occurrence(component=parts.dva_backbone_core),
    ),
    precedence=(),
)
