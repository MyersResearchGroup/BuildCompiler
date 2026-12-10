"""CIDAR MoClo plasmid definitions."""

from typing import Final

from ...design import Feature, Plasmid
from ...vocab import CIRCULAR_DNA, SO_ENGINEERED_PLASMID
from . import parts

__all__ = [
    "DVA_AB",
    "DVA_BC",
    "DVA_CD",
    "DVA_DF",
    "DVA_DG",
    "DVA_DH",
    "DVA_FB",
    "DVA_GB",
    "pB0015_DE",
    "pB0015_DF",
    "pB0015_DG",
    "pB0015_DH",
    "pB0032_BC",
    "pB0033_BC",
    "pB0034_BC",
    "pE0030_CD",
    "pE0040_CD",
    "pE1010_CD",
    "pJ23100_AB",
    "pJ23100_EB",
    "pJ23100_FB",
    "pJ23100_GB",
    "pJ23106_AB",
    "pJ23106_EB",
    "pJ23106_FB",
    "pJ23106_GB",
    "pJ23116_AB",
    "pJ23116_EB",
    "pJ23116_FB",
    "pJ23116_GB",
]

DVA_AB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/DVA_AB",
    name=" DVA_AB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_A),
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.LacZ_cassette2),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

DVA_BC: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/DVA_BC",
    name=" DVA_BC",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_C),
        Feature(part=parts.LacZ_cassette2),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

DVA_CD: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/DVA_CD",
    name=" DVA_CD",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_C),
        Feature(part=parts.Fusion_Site_D),
        Feature(part=parts.LacZ_cassette2),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

DVA_DF: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/DVA_DF",
    name=" DVA_DF",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_D),
        Feature(part=parts.Fusion_Site_F),
        Feature(part=parts.LacZ_cassette2),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

DVA_DG: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/DVA_DG",
    name=" DVA_DG",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_D),
        Feature(part=parts.Fusion_Site_G),
        Feature(part=parts.LacZ_cassette2),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

DVA_DH: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/DVA_DH",
    name=" DVA_DH",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_D),
        Feature(part=parts.Fusion_Site_H),
        Feature(part=parts.LacZ_cassette2),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

DVA_FB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/DVA_FB",
    name=" DVA_FB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_F),
        Feature(part=parts.LacZ_cassette2),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

DVA_GB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/DVA_GB",
    name=" DVA_GB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_G),
        Feature(part=parts.LacZ_cassette2),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pB0015_DE: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pB0015_DE",
    name="pB0015_DE",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.B0015),
        Feature(part=parts.Fusion_Site_D),
        Feature(part=parts.Fusion_Site_E),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pB0015_DF: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pB0015_DF",
    name="pB0015_DF",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.B0015),
        Feature(part=parts.Fusion_Site_D),
        Feature(part=parts.Fusion_Site_F),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pB0015_DG: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pB0015_DG",
    name="pB0015_DG",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.B0015),
        Feature(part=parts.Fusion_Site_D),
        Feature(part=parts.Fusion_Site_G),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pB0015_DH: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pB0015_DH",
    name="pB0015_DH",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.B0015),
        Feature(part=parts.Fusion_Site_D),
        Feature(part=parts.Fusion_Site_H),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pB0032_BC: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pB0032_BC",
    name="pB0032_BC",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.B0032),
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_C),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pB0033_BC: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pB0033_BC",
    name="pB0033_BC",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.B0033),
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_C),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pB0034_BC: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pB0034_BC",
    name="pB0034_BC",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.B0034),
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_C),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pE0030_CD: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pE0030_CD",
    name="pE0030_CD",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.E0030_yfp),
        Feature(part=parts.Fusion_Site_C),
        Feature(part=parts.Fusion_Site_D),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pE0040_CD: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pE0040_CD",
    name="pE0040_CD",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.E0040m_gfp),
        Feature(part=parts.Fusion_Site_C),
        Feature(part=parts.Fusion_Site_D),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pE1010_CD: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pE1010_CD",
    name="pE1010_CD",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.E1010m_rfp),
        Feature(part=parts.Fusion_Site_C),
        Feature(part=parts.Fusion_Site_D),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23100_AB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pJ23100_AB",
    name="pJ23100_AB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_A),
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.J23100),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23100_EB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pJ23100_EB",
    name="pJ23100_EB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_E),
        Feature(part=parts.J23100),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23100_FB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pJ23100_FB",
    name="pJ23100_FB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_F),
        Feature(part=parts.J23100),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23100_GB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pJ23100_GB",
    name="pJ23100_GB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_G),
        Feature(part=parts.J23100),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23106_AB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pJ23106_AB",
    name="pJ23106_AB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_A),
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.J23106),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23106_EB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pJ23106_EB",
    name="pJ23106_EB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_E),
        Feature(part=parts.J23106),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23106_FB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pJ23106_FB",
    name="pJ23106_FB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_F),
        Feature(part=parts.J23106),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23106_GB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pJ23106_GB",
    name="pJ23106_GB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_G),
        Feature(part=parts.J23106),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23116_AB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pJ23116_AB",
    name="pJ23116_AB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_A),
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.J23116),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23116_EB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pJ23116_EB",
    name="pJ23116_EB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_E),
        Feature(part=parts.J23116),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23116_FB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pJ23116_FB",
    name="pJ23116_FB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_F),
        Feature(part=parts.J23116),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)

pJ23116_GB: Final = Plasmid(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/pJ23116_GB",
    name="pJ23116_GB",
    types=CIRCULAR_DNA,
    roles=(SO_ENGINEERED_PLASMID,),
    features=(
        Feature(part=parts.Fusion_Site_B),
        Feature(part=parts.Fusion_Site_G),
        Feature(part=parts.J23116),
        Feature(part=parts.dva_backbone_core),
    ),
    precedence=(),
)
