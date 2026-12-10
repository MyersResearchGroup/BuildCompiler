"""Reusable definitions in the CIDAR MoClo catalogs."""

from typing import Final

from ...design import Definition, Feature, Part
from ...vocab import (
    CIRCULAR_DNA,
    DNA,
    SBO_COMPLEX,
    SBO_FUNCTIONAL_ENTITY,
    SBO_PROTEIN,
    SBO_SIMPLE_CHEMICAL,
    SO_CDS,
    SO_ENGINEERED_REGION,
    SO_FUSION_SITE,
    SO_ORIGIN_OF_REPLICATION,
    SO_PROMOTER,
    SO_RBS,
    SO_SEQUENCE_FEATURE,
    SO_TERMINATOR,
    SO_VECTOR,
)
from . import sequences

__all__ = [
    "B0015",
    "B0032",
    "B0033",
    "B0034",
    "BCD2",
    "BCD8",
    "BCD12",
    "C6_HSL",
    "CODING_SEQUENCES",
    "CRE",
    "DVA_AF",
    "DVA_AF2",
    "DVK_AE",
    "DVK_EF",
    "DVK_FG",
    "DVK_GH",
    "E0030_YFP",
    "FUSION_SITES",
    "IPTG",
    "J23100",
    "J23102",
    "J23103",
    "J23106",
    "J23107",
    "J23116",
    "PROMOTERS",
    "RIBOSOME_BINDING_SITES",
    "TERMINATORS",
    "AraC_u43_Arabinose",
    "AraC_u43_Arabinose_complex_formation",
    "Arabinose",
    "C0012m_LacI",
    "C0012m_lacI",
    "C0012m_lacI_C0012m_LacI",
    "C0040_TetR",
    "C0040_tetR",
    "C0040_tetR_C0040_TetR",
    "C0062_LuxR",
    "C0062_luxR",
    "C0062_luxR_C0062_LuxR",
    "C0080_AraC",
    "C0080_araC",
    "C0080_araC_C0080_AraC",
    "E0030_yfp",
    "E0030_yfp_E0030_YFP",
    "E0040m_GFP",
    "E0040m_gfp",
    "E0040m_gfp_E0040m_GFP",
    "E1010m_RFP",
    "E1010m_rfp",
    "E1010m_rfp_E1010m_RFP",
    "Fusion_Site_A",
    "Fusion_Site_B",
    "Fusion_Site_C",
    "Fusion_Site_D",
    "Fusion_Site_E",
    "Fusion_Site_F",
    "Fusion_Site_G",
    "Fusion_Site_H",
    "I13453_pBAD",
    "LacI_u43_IPTG",
    "LacI_u43_IPTG_complex_formation",
    "LacZ_cassette",
    "LacZ_cassette2",
    "LuxR_u43_C6_HSL",
    "LuxR_u43_C6_HSL_complex_formation",
    "NfMLZo6X",
    "R0010_pLacI",
    "R0040_pTet",
    "R0063_pLuxR_pR",
    "TetR_u43_aTc",
    "TetR_u43_aTc_complex_formation",
    "aTc",
    "amp_region",
    "cre",
    "cre_CRE",
    "dva_backbone_core",
    "dvk_backbone_core",
    "eBFP2",
    "ebfp2",
    "ebfp2_eBFP2",
    "kan_region",
    "module1",
    "origin_of_replication_pSB1A2",
]

AraC_u43_Arabinose: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/AraC_u43_Arabinose",
    name="AraC+Arabinose",
    types=(SBO_COMPLEX,),
)

Arabinose: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/Arabinose",
    name="Arabinose",
    types=(SBO_SIMPLE_CHEMICAL,),
)

C0080_AraC: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/C0080_AraC",
    name="C0080_AraC",
    types=(SBO_PROTEIN,),
)

B0015: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/B0015",
    name="B0015",
    types=DNA,
    roles=(SO_TERMINATOR,),
    sequences=(sequences.B0015,),
)

B0032: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/B0032",
    name="B0032",
    types=DNA,
    roles=(SO_RBS,),
    sequences=(sequences.B0032,),
)

B0033: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/B0033",
    name="B0033",
    types=DNA,
    roles=(SO_RBS,),
    sequences=(sequences.B0033,),
)

B0034: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/B0034",
    name="B0034",
    types=DNA,
    roles=(SO_RBS,),
    sequences=(sequences.B0034,),
)

BCD12: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/BCD12",
    name="BCD12",
    types=DNA,
    roles=(SO_RBS,),
    sequences=(sequences.BCD12,),
)

BCD2: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/BCD2",
    name="BCD2",
    types=DNA,
    roles=(SO_RBS,),
    sequences=(sequences.BCD2,),
)

BCD8: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/BCD8",
    name="BCD8",
    types=DNA,
    roles=(SO_RBS,),
    sequences=(sequences.BCD8,),
)

C0012m_LacI: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/C0012m_LacI",
    name="C0012m_LacI",
    types=(SBO_PROTEIN,),
)

C0012m_lacI: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/C0012m_laclI",
    name="C0012m_lacI",
    types=DNA,
    roles=(SO_CDS,),
    sequences=(sequences.C0012m_lacI,),
)

C0040_TetR: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/C0040_TetR",
    name="C0040_TetR",
    types=(SBO_PROTEIN,),
)

C0040_tetR: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/C0040_tetR",
    name="C0040_tetR",
    types=DNA,
    roles=(SO_CDS,),
    sequences=(sequences.C0040_tetR,),
)

C0062_LuxR: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/C0062_LuxR",
    name="C0062_LuxR",
    types=(SBO_PROTEIN,),
)

C0062_luxR: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/C0062_luxR",
    name="C0062_luxR",
    types=DNA,
    roles=(SO_CDS,),
    sequences=(sequences.C0062_luxR,),
)

C0080_araC: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/C0080_araC",
    name="C0080_araC",
    types=DNA,
    roles=(SO_CDS,),
    sequences=(sequences.C0080_araC,),
)

C6_HSL: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/C6_HSL",
    name="C6_HSL",
    types=(SBO_SIMPLE_CHEMICAL,),
)

CRE: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/CRE",
    name="CRE",
    types=(SBO_PROTEIN,),
)

E0030_YFP: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/E0030_YFP",
    name="E0030_YFP",
    types=(SBO_PROTEIN,),
)

E0030_yfp: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/E0030_yfp",
    name="E0030_yfp",
    types=DNA,
    roles=(SO_CDS,),
    sequences=(sequences.E0030_yfp,),
)

E0040m_GFP: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/E0040m_GFP",
    name="E0040m_GFP",
    types=(SBO_PROTEIN,),
)

E0040m_gfp: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/E0040m_gfp",
    name="E0040m_gfp",
    types=DNA,
    roles=(SO_CDS,),
    sequences=(sequences.E0040m_gfp,),
)

E1010m_RFP: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/E1010m_RFP",
    name="E1010m_RFP",
    types=(SBO_PROTEIN,),
)

E1010m_rfp: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/E1010m_rfp",
    name="E1010m_rfp",
    types=DNA,
    roles=(SO_CDS,),
    sequences=(sequences.E1010m_rfp,),
)

Fusion_Site_A: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/Fusion_Site_A",
    name="Fusion_Site_A",
    types=DNA,
    roles=(SO_FUSION_SITE,),
    sequences=(sequences.Fusion_Site_A,),
)

Fusion_Site_B: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/Fusion_Site_B",
    name="Fusion_Site_B",
    types=DNA,
    roles=(SO_FUSION_SITE,),
    sequences=(sequences.Fusion_Site_B,),
)

Fusion_Site_C: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/Fusion_Site_C",
    name="Fusion_Site_C",
    types=DNA,
    roles=(SO_FUSION_SITE,),
    sequences=(sequences.Fusion_Site_C,),
)

Fusion_Site_D: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/Fusion_Site_D",
    name="Fusion_Site_D",
    types=DNA,
    roles=(SO_FUSION_SITE,),
    sequences=(sequences.Fusion_Site_D,),
)

Fusion_Site_E: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/Fusion_Site_E",
    name="Fusion_Site_E",
    types=DNA,
    roles=(SO_FUSION_SITE,),
    sequences=(sequences.Fusion_Site_E,),
)

Fusion_Site_F: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/Fusion_Site_F",
    name="Fusion_Site_F",
    types=DNA,
    roles=(SO_FUSION_SITE,),
    sequences=(sequences.Fusion_Site_F,),
)

Fusion_Site_G: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/Fusion_Site_G",
    name="Fusion_Site_G",
    types=DNA,
    roles=(SO_FUSION_SITE,),
    sequences=(sequences.Fusion_Site_G,),
)

Fusion_Site_H: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/Fusion_Site_H",
    name="Fusion_Site_H",
    types=DNA,
    roles=(SO_FUSION_SITE,),
    sequences=(sequences.Fusion_Site_H,),
)

I13453_pBAD: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/I13453_pBAD",
    name="I13453_pBAD",
    types=DNA,
    roles=(SO_PROMOTER,),
    sequences=(sequences.I13453_pBAD,),
)

IPTG: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/IPTG",
    name="IPTG",
    types=(SBO_SIMPLE_CHEMICAL,),
)

J23100: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/J23100",
    name="J23100",
    types=DNA,
    roles=(SO_PROMOTER,),
    sequences=(sequences.J23100,),
)

J23102: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/J23102",
    name="J23102",
    types=DNA,
    roles=(SO_PROMOTER,),
    sequences=(sequences.J23102,),
)

J23103: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/J23103",
    name="J23103",
    types=DNA,
    roles=(SO_PROMOTER,),
    sequences=(sequences.J23103,),
)

J23106: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/J23106",
    name="J23106",
    types=DNA,
    roles=(SO_PROMOTER,),
    sequences=(sequences.J23106,),
)

J23107: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/J23107",
    name="J23107",
    types=DNA,
    roles=(SO_PROMOTER,),
    sequences=(sequences.J23107,),
)

J23116: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/J23116",
    name="J23116",
    types=DNA,
    roles=(SO_PROMOTER,),
    sequences=(sequences.J23116,),
)

LacI_u43_IPTG: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/LacI_u43_IPTG",
    name="LacI+IPTG",
    types=(SBO_COMPLEX,),
)

LacZ_cassette: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/LacZ_cassette",
    name="LacZ_cassette",
    types=DNA,
    roles=(SO_ENGINEERED_REGION,),
)

LacZ_cassette2: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/LacZ_cassette2",
    name="LacZ_cassette2",
    types=DNA,
    roles=(SO_ENGINEERED_REGION,),
)

LuxR_u43_C6_HSL: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/LuxR_u43_C6_HSL",
    name="LuxR+C6_HSL",
    types=(SBO_COMPLEX,),
)

R0010_pLacI: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/R0010_pLacI",
    name="R0010_pLacI",
    types=DNA,
    roles=(SO_PROMOTER,),
    sequences=(sequences.R0010_pLacI,),
)

R0040_pTet: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/R0040_pTet",
    name="R0040_pTet",
    types=DNA,
    roles=(SO_PROMOTER,),
    sequences=(sequences.R0040_pTet,),
)

R0063_pLuxR_pR: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/R0063_pLuxR_pR",
    name="R0063_pLuxR-pR",
    types=DNA,
    roles=(SO_PROMOTER,),
    sequences=(sequences.R0063_pLuxR_pR,),
)

TetR_u43_aTc: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/TetR_u43_aTc",
    name="TetR+aTc",
    types=(SBO_COMPLEX,),
)

aTc: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/aTc",
    name="aTc",
    types=(SBO_SIMPLE_CHEMICAL,),
)

amp_region: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/amp_region",
    types=DNA,
    roles=(
        SO_ENGINEERED_REGION,
        "https://identifiers.org/ncit/NCIT:C17449",
    ),
)

cre: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/cre",
    name="cre",
    types=DNA,
    roles=(SO_CDS,),
    sequences=(sequences.cre,),
)

origin_of_replication_pSB1A2: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/origin_of_replication_pSB1A2",
    types=DNA,
    roles=(SO_ORIGIN_OF_REPLICATION,),
)

kan_region: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/kan_region",
    types=DNA,
    roles=(
        SO_ENGINEERED_REGION,
        "https://identifiers.org/ncit/NCIT:C17449",
    ),
)

eBFP2: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/eBFP2",
    name="eBFP2",
    types=(SBO_PROTEIN,),
)

ebfp2: Final = Part(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/ebfp2",
    name="ebfp2",
    types=DNA,
    roles=(SO_CDS,),
    sequences=(sequences.ebfp2,),
)

AraC_u43_Arabinose_complex_formation: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/AraC_u43_Arabinose_complex_formation",
    types=(SBO_FUNCTIONAL_ENTITY,),
    features=(
        Feature(part=AraC_u43_Arabinose),
        Feature(part=Arabinose),
        Feature(part=C0080_AraC),
    ),
    precedence=(),
)

C0012m_lacI_C0012m_LacI: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/C0012m_laclI_C0012m_LacI",
    types=(SBO_FUNCTIONAL_ENTITY,),
    features=(
        Feature(part=C0012m_LacI),
        Feature(part=C0012m_lacI),
    ),
    precedence=(),
)

C0040_tetR_C0040_TetR: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/C0040_tetR_C0040_TetR",
    types=(SBO_FUNCTIONAL_ENTITY,),
    features=(
        Feature(part=C0040_TetR),
        Feature(part=C0040_tetR),
    ),
    precedence=(),
)

C0062_luxR_C0062_LuxR: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/C0062_luxR_C0062_LuxR",
    types=(SBO_FUNCTIONAL_ENTITY,),
    features=(
        Feature(part=C0062_LuxR),
        Feature(part=C0062_luxR),
    ),
    precedence=(),
)

C0080_araC_C0080_AraC: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/C0080_araC_C0080_AraC",
    types=(SBO_FUNCTIONAL_ENTITY,),
    features=(
        Feature(part=C0080_AraC),
        Feature(part=C0080_araC),
    ),
    precedence=(),
)

E0030_yfp_E0030_YFP: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/E0030_yfp_E0030_YFP",
    types=(SBO_FUNCTIONAL_ENTITY,),
    features=(
        Feature(part=E0030_YFP),
        Feature(part=E0030_yfp),
    ),
    precedence=(),
)

E0040m_gfp_E0040m_GFP: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/E0040m_gfp_E0040m_GFP",
    types=(SBO_FUNCTIONAL_ENTITY,),
    features=(
        Feature(part=E0040m_GFP),
        Feature(part=E0040m_gfp),
    ),
    precedence=(),
)

E1010m_rfp_E1010m_RFP: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/E1010m_rfp_E1010m_RFP",
    types=(SBO_FUNCTIONAL_ENTITY,),
    features=(
        Feature(part=E1010m_RFP),
        Feature(part=E1010m_rfp),
    ),
    precedence=(),
)

LacI_u43_IPTG_complex_formation: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/LacI_u43_IPTG_complex_formation",
    types=(SBO_FUNCTIONAL_ENTITY,),
    features=(
        Feature(part=C0012m_LacI),
        Feature(part=IPTG),
        Feature(part=LacI_u43_IPTG),
    ),
    precedence=(),
)

NfMLZo6X: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/NfMLZo6X",
    name=" ",
    types=DNA,
    roles=(SO_SEQUENCE_FEATURE,),
    features=(Feature(part=LacZ_cassette2),),
    precedence=(),
)

LuxR_u43_C6_HSL_complex_formation: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/LuxR_u43_C6_HSL_complex_formation",
    types=(SBO_FUNCTIONAL_ENTITY,),
    features=(
        Feature(part=C0062_LuxR),
        Feature(part=C6_HSL),
        Feature(part=LuxR_u43_C6_HSL),
    ),
    precedence=(),
)

TetR_u43_aTc_complex_formation: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/TetR_u43_aTc_complex_formation",
    types=(SBO_FUNCTIONAL_ENTITY,),
    features=(
        Feature(part=C0040_TetR),
        Feature(part=TetR_u43_aTc),
        Feature(part=aTc),
    ),
    precedence=(),
)

cre_CRE: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/cre_CRE",
    types=(SBO_FUNCTIONAL_ENTITY,),
    features=(
        Feature(part=CRE),
        Feature(part=cre),
    ),
    precedence=(),
)

dva_backbone_core: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/dva_backbone_core",
    types=DNA,
    roles=(SO_VECTOR,),
    features=(
        Feature(part=amp_region),
        Feature(part=origin_of_replication_pSB1A2),
    ),
    precedence=(),
    sequences=(sequences.dva_backbone_core,),
)

dvk_backbone_core: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/dvk_backbone_core",
    types=DNA,
    roles=(SO_VECTOR,),
    features=(
        Feature(part=kan_region),
        Feature(part=origin_of_replication_pSB1A2),
    ),
    precedence=(),
    sequences=(sequences.dvk_backbone_core,),
)

ebfp2_eBFP2: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloParts/1/ebfp2_eBFP2",
    types=(SBO_FUNCTIONAL_ENTITY,),
    features=(
        Feature(part=eBFP2),
        Feature(part=ebfp2),
    ),
    precedence=(),
)

DVA_AF: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/DVA_AF",
    name=" DVA_AF",
    types=CIRCULAR_DNA,
    roles=(
        SO_ENGINEERED_REGION,
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    features=(
        Feature(part=Fusion_Site_A),
        Feature(part=Fusion_Site_F),
        Feature(part=LacZ_cassette),
        Feature(part=dva_backbone_core),
    ),
    precedence=(),
)

DVA_AF2: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/DVA_AF2",
    name=" DVA_AF2",
    types=CIRCULAR_DNA,
    roles=(
        SO_ENGINEERED_REGION,
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    features=(
        Feature(part=Fusion_Site_A),
        Feature(part=Fusion_Site_F),
        Feature(part=LacZ_cassette2),
        Feature(part=dva_backbone_core),
    ),
    precedence=(),
)

DVK_AE: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/DVK_AE",
    name=" DVK_AE",
    types=CIRCULAR_DNA,
    roles=(
        SO_ENGINEERED_REGION,
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    features=(
        Feature(part=Fusion_Site_A),
        Feature(part=Fusion_Site_E),
        Feature(part=LacZ_cassette),
        Feature(part=dvk_backbone_core),
    ),
    precedence=(),
)

DVK_EF: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/DVK_EF",
    name="DVK_EF",
    types=CIRCULAR_DNA,
    roles=(
        SO_ENGINEERED_REGION,
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    features=(
        Feature(part=Fusion_Site_E),
        Feature(part=Fusion_Site_F),
        Feature(part=LacZ_cassette),
        Feature(part=dvk_backbone_core),
    ),
    precedence=(),
)

DVK_FG: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/DVK_FG",
    name="DVK_FG",
    types=CIRCULAR_DNA,
    roles=(
        SO_ENGINEERED_REGION,
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    features=(
        Feature(part=Fusion_Site_F),
        Feature(part=Fusion_Site_G),
        Feature(part=LacZ_cassette),
        Feature(part=dvk_backbone_core),
    ),
    precedence=(),
)

DVK_GH: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/DVK_GH",
    name="DVK_GH",
    types=CIRCULAR_DNA,
    roles=(
        SO_ENGINEERED_REGION,
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    features=(
        Feature(part=Fusion_Site_G),
        Feature(part=Fusion_Site_H),
        Feature(part=LacZ_cassette),
        Feature(part=dvk_backbone_core),
    ),
    precedence=(),
)

module1: Final = Definition(
    identity="https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit/1/module1",
    types=(SBO_FUNCTIONAL_ENTITY,),
    features=(Feature(part=DVA_AF2),),
    precedence=(),
)

CODING_SEQUENCES: Final[tuple[Part, ...]] = (
    C0012m_lacI,
    C0040_tetR,
    C0062_luxR,
    C0080_araC,
    E0030_yfp,
    E0040m_gfp,
    E1010m_rfp,
    cre,
    ebfp2,
)

FUSION_SITES: Final[tuple[Part, ...]] = (
    Fusion_Site_A,
    Fusion_Site_B,
    Fusion_Site_C,
    Fusion_Site_D,
    Fusion_Site_E,
    Fusion_Site_F,
    Fusion_Site_G,
    Fusion_Site_H,
)

PROMOTERS: Final[tuple[Part, ...]] = (
    I13453_pBAD,
    J23100,
    J23102,
    J23103,
    J23106,
    J23107,
    J23116,
    R0010_pLacI,
    R0040_pTet,
    R0063_pLuxR_pR,
)

RIBOSOME_BINDING_SITES: Final[tuple[Part, ...]] = (
    B0032,
    B0033,
    B0034,
    BCD12,
    BCD2,
    BCD8,
)

TERMINATORS: Final[tuple[Part, ...]] = (B0015,)
