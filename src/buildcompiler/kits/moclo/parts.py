"""Reusable definitions in the CIDAR MoClo catalogs."""

from typing import Final

from ...design import Definition, Feature, Part

_DNA = ("https://identifiers.org/SBO:0000251",)

_PROMOTER = ("https://identifiers.org/SO:0000167",)

_RIBOSOME_BINDING_SITE = ("https://identifiers.org/SO:0000139",)

_CODING_SEQUENCE = ("https://identifiers.org/SO:0000316",)

_FUSION_SITE = ("https://identifiers.org/SO:0001953",)

AraC_u43_Arabinose: Final = Definition(
    name="AraC+Arabinose", types=("https://identifiers.org/SBO:0000253",)
)

Arabinose: Final = Definition(
    name="Arabinose", types=("https://identifiers.org/SBO:0000247",)
)

C0080_AraC: Final = Definition(
    name="C0080_AraC", types=("https://identifiers.org/SBO:0000252",)
)

B0015: Final = Part(
    name="B0015", types=_DNA, roles=("https://identifiers.org/SO:0000141",)
)

B0032: Final = Part(name="B0032", types=_DNA, roles=_RIBOSOME_BINDING_SITE)

B0033: Final = Part(name="B0033", types=_DNA, roles=_RIBOSOME_BINDING_SITE)

B0034: Final = Part(name="B0034", types=_DNA, roles=_RIBOSOME_BINDING_SITE)

BCD12: Final = Part(name="BCD12", types=_DNA, roles=_RIBOSOME_BINDING_SITE)

BCD2: Final = Part(name="BCD2", types=_DNA, roles=_RIBOSOME_BINDING_SITE)

BCD8: Final = Part(name="BCD8", types=_DNA, roles=_RIBOSOME_BINDING_SITE)

C0012m_LacI: Final = Definition(
    name="C0012m_LacI", types=("https://identifiers.org/SBO:0000252",)
)

C0012m_laclI: Final = Part(name="C0012m_laclI", types=_DNA, roles=_CODING_SEQUENCE)

C0040_TetR: Final = Definition(
    name="C0040_TetR", types=("https://identifiers.org/SBO:0000252",)
)

C0040_tetR: Final = Part(name="C0040_tetR", types=_DNA, roles=_CODING_SEQUENCE)

C0062_LuxR: Final = Definition(
    name="C0062_LuxR", types=("https://identifiers.org/SBO:0000252",)
)

C0062_luxR: Final = Part(name="C0062_luxR", types=_DNA, roles=_CODING_SEQUENCE)

C0080_araC: Final = Part(name="C0080_araC", types=_DNA, roles=_CODING_SEQUENCE)

C6_HSL: Final = Definition(
    name="C6_HSL", types=("https://identifiers.org/SBO:0000247",)
)

CRE: Final = Definition(name="CRE", types=("https://identifiers.org/SBO:0000252",))

E0030_YFP: Final = Definition(
    name="E0030_YFP", types=("https://identifiers.org/SBO:0000252",)
)

E0030_yfp: Final = Part(name="E0030_yfp", types=_DNA, roles=_CODING_SEQUENCE)

E0040m_GFP: Final = Definition(
    name="E0040m_GFP", types=("https://identifiers.org/SBO:0000252",)
)

E0040m_gfp: Final = Part(name="E0040m_gfp", types=_DNA, roles=_CODING_SEQUENCE)

E1010m_RFP: Final = Definition(
    name="E1010m_RFP", types=("https://identifiers.org/SBO:0000252",)
)

E1010m_rfp: Final = Part(name="E1010m_rfp", types=_DNA, roles=_CODING_SEQUENCE)

Fusion_Site_A: Final = Part(name="Fusion_Site_A", types=_DNA, roles=_FUSION_SITE)

Fusion_Site_B: Final = Part(name="Fusion_Site_B", types=_DNA, roles=_FUSION_SITE)

Fusion_Site_C: Final = Part(name="Fusion_Site_C", types=_DNA, roles=_FUSION_SITE)

Fusion_Site_D: Final = Part(name="Fusion_Site_D", types=_DNA, roles=_FUSION_SITE)

Fusion_Site_E: Final = Part(name="Fusion_Site_E", types=_DNA, roles=_FUSION_SITE)

Fusion_Site_F: Final = Part(name="Fusion_Site_F", types=_DNA, roles=_FUSION_SITE)

Fusion_Site_G: Final = Part(name="Fusion_Site_G", types=_DNA, roles=_FUSION_SITE)

Fusion_Site_H: Final = Part(name="Fusion_Site_H", types=_DNA, roles=_FUSION_SITE)

I13453_pBAD: Final = Part(name="I13453_pBAD", types=_DNA, roles=_PROMOTER)

IPTG: Final = Definition(name="IPTG", types=("https://identifiers.org/SBO:0000247",))

J23100: Final = Part(name="J23100", types=_DNA, roles=_PROMOTER)

J23102: Final = Part(name="J23102", types=_DNA, roles=_PROMOTER)

J23103: Final = Part(name="J23103", types=_DNA, roles=_PROMOTER)

J23106: Final = Part(name="J23106", types=_DNA, roles=_PROMOTER)

J23107: Final = Part(name="J23107", types=_DNA, roles=_PROMOTER)

J23116: Final = Part(name="J23116", types=_DNA, roles=_PROMOTER)

LacI_u43_IPTG: Final = Definition(
    name="LacI+IPTG", types=("https://identifiers.org/SBO:0000253",)
)

LacZ_cassette: Final = Definition(
    name="LacZ_cassette", types=_DNA, roles=("https://identifiers.org/SO:0000804",)
)

LacZ_cassette2: Final = Definition(
    name="LacZ_cassette2", types=_DNA, roles=("https://identifiers.org/SO:0000804",)
)

LuxR_u43_C6_HSL: Final = Definition(
    name="LuxR+C6_HSL", types=("https://identifiers.org/SBO:0000253",)
)

R0010_pLacI: Final = Part(name="R0010_pLacI", types=_DNA, roles=_PROMOTER)

R0040_pTet: Final = Part(name="R0040_pTet", types=_DNA, roles=_PROMOTER)

R0063_pLuxR_pR: Final = Part(name="R0063_pLuxR-pR", types=_DNA, roles=_PROMOTER)

TetR_u43_aTc: Final = Definition(
    name="TetR+aTc", types=("https://identifiers.org/SBO:0000253",)
)

aTc: Final = Definition(name="aTc", types=("https://identifiers.org/SBO:0000247",))

amp_region: Final = Definition(
    types=_DNA,
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C17449",
    ),
)

cre: Final = Part(name="cre", types=_DNA, roles=_CODING_SEQUENCE)

origin_of_replication_pSB1A2: Final = Definition(
    types=_DNA, roles=("https://identifiers.org/SO:0000296",)
)

kan_region: Final = Definition(
    types=_DNA,
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C17449",
    ),
)

eBFP2: Final = Definition(name="eBFP2", types=("https://identifiers.org/SBO:0000252",))

ebfp2: Final = Part(name="ebfp2", types=_DNA, roles=_CODING_SEQUENCE)

AraC_u43_Arabinose_complex_formation: Final = Definition(
    types=("https://identifiers.org/SBO:0000241",),
    features=(
        Feature(part=AraC_u43_Arabinose),
        Feature(part=Arabinose),
        Feature(part=C0080_AraC),
    ),
    constraints=(),
)

C0012m_laclI_C0012m_LacI: Final = Definition(
    types=("https://identifiers.org/SBO:0000241",),
    features=(
        Feature(part=C0012m_LacI),
        Feature(part=C0012m_laclI),
    ),
    constraints=(),
)

C0040_tetR_C0040_TetR: Final = Definition(
    types=("https://identifiers.org/SBO:0000241",),
    features=(
        Feature(part=C0040_TetR),
        Feature(part=C0040_tetR),
    ),
    constraints=(),
)

C0062_luxR_C0062_LuxR: Final = Definition(
    types=("https://identifiers.org/SBO:0000241",),
    features=(
        Feature(part=C0062_LuxR),
        Feature(part=C0062_luxR),
    ),
    constraints=(),
)

C0080_araC_C0080_AraC: Final = Definition(
    types=("https://identifiers.org/SBO:0000241",),
    features=(
        Feature(part=C0080_AraC),
        Feature(part=C0080_araC),
    ),
    constraints=(),
)

E0030_yfp_E0030_YFP: Final = Definition(
    types=("https://identifiers.org/SBO:0000241",),
    features=(
        Feature(part=E0030_YFP),
        Feature(part=E0030_yfp),
    ),
    constraints=(),
)

E0040m_gfp_E0040m_GFP: Final = Definition(
    types=("https://identifiers.org/SBO:0000241",),
    features=(
        Feature(part=E0040m_GFP),
        Feature(part=E0040m_gfp),
    ),
    constraints=(),
)

E1010m_rfp_E1010m_RFP: Final = Definition(
    types=("https://identifiers.org/SBO:0000241",),
    features=(
        Feature(part=E1010m_RFP),
        Feature(part=E1010m_rfp),
    ),
    constraints=(),
)

LacI_u43_IPTG_complex_formation: Final = Definition(
    types=("https://identifiers.org/SBO:0000241",),
    features=(
        Feature(part=C0012m_LacI),
        Feature(part=IPTG),
        Feature(part=LacI_u43_IPTG),
    ),
    constraints=(),
)

NfMLZo6X: Final = Definition(
    name=" ",
    types=_DNA,
    roles=("https://identifiers.org/SO:0000110",),
    features=(Feature(part=LacZ_cassette2),),
    constraints=(),
)

LuxR_u43_C6_HSL_complex_formation: Final = Definition(
    types=("https://identifiers.org/SBO:0000241",),
    features=(
        Feature(part=C0062_LuxR),
        Feature(part=C6_HSL),
        Feature(part=LuxR_u43_C6_HSL),
    ),
    constraints=(),
)

TetR_u43_aTc_complex_formation: Final = Definition(
    types=("https://identifiers.org/SBO:0000241",),
    features=(
        Feature(part=C0040_TetR),
        Feature(part=TetR_u43_aTc),
        Feature(part=aTc),
    ),
    constraints=(),
)

cre_CRE: Final = Definition(
    types=("https://identifiers.org/SBO:0000241",),
    features=(
        Feature(part=CRE),
        Feature(part=cre),
    ),
    constraints=(),
)

dva_backbone_core: Final = Definition(
    types=_DNA,
    roles=("https://identifiers.org/SO:0000755",),
    features=(
        Feature(part=amp_region),
        Feature(part=origin_of_replication_pSB1A2),
    ),
    constraints=(),
)

dvk_backbone_core: Final = Definition(
    types=_DNA,
    roles=("https://identifiers.org/SO:0000755",),
    features=(
        Feature(part=kan_region),
        Feature(part=origin_of_replication_pSB1A2),
    ),
    constraints=(),
)

ebfp2_eBFP2: Final = Definition(
    types=("https://identifiers.org/SBO:0000241",),
    features=(
        Feature(part=eBFP2),
        Feature(part=ebfp2),
    ),
    constraints=(),
)

DVA_AF: Final = Definition(
    name=" DVA_AF",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    features=(
        Feature(part=Fusion_Site_A),
        Feature(part=Fusion_Site_F),
        Feature(part=LacZ_cassette),
        Feature(part=dva_backbone_core),
    ),
    constraints=(),
)

DVA_AF2: Final = Definition(
    name=" DVA_AF2",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    features=(
        Feature(part=Fusion_Site_A),
        Feature(part=Fusion_Site_F),
        Feature(part=LacZ_cassette2),
        Feature(part=dva_backbone_core),
    ),
    constraints=(),
)

DVK_AE: Final = Definition(
    name=" DVK_AE",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    features=(
        Feature(part=Fusion_Site_A),
        Feature(part=Fusion_Site_E),
        Feature(part=LacZ_cassette),
        Feature(part=dvk_backbone_core),
    ),
    constraints=(),
)

DVK_EF: Final = Definition(
    name="DVK_EF",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    features=(
        Feature(part=Fusion_Site_E),
        Feature(part=Fusion_Site_F),
        Feature(part=LacZ_cassette),
        Feature(part=dvk_backbone_core),
    ),
    constraints=(),
)

DVK_FG: Final = Definition(
    name="DVK_FG",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    features=(
        Feature(part=Fusion_Site_F),
        Feature(part=Fusion_Site_G),
        Feature(part=LacZ_cassette),
        Feature(part=dvk_backbone_core),
    ),
    constraints=(),
)

DVK_GH: Final = Definition(
    name="DVK_GH",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    features=(
        Feature(part=Fusion_Site_G),
        Feature(part=Fusion_Site_H),
        Feature(part=LacZ_cassette),
        Feature(part=dvk_backbone_core),
    ),
    constraints=(),
)

module1: Final = Definition(
    types=("https://identifiers.org/SBO:0000241",),
    features=(Feature(part=DVA_AF2),),
    constraints=(),
)

CODING_SEQUENCES: Final[tuple[Part, ...]] = (
    C0012m_laclI,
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
