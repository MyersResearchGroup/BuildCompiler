"""Reusable definitions in the CIDAR MoClo catalogs."""

from typing import Final

from ...design import Component, Composite, Occurrence, Part

_DNA = ("https://identifiers.org/SBO:0000251",)

_PROMOTER = ("https://identifiers.org/SO:0000167",)

_RIBOSOME_BINDING_SITE = ("https://identifiers.org/SO:0000139",)

_CODING_SEQUENCE = ("https://identifiers.org/SO:0000316",)

_FUSION_SITE = ("https://identifiers.org/SO:0001953",)

AraC_u43_Arabinose: Final = Component(
    name="AraC+Arabinose", types=("https://identifiers.org/SBO:0000253",)
)

Arabinose: Final = Component(
    name="Arabinose", types=("https://identifiers.org/SBO:0000247",)
)

C0080_AraC: Final = Component(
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

C0012m_LacI: Final = Component(
    name="C0012m_LacI", types=("https://identifiers.org/SBO:0000252",)
)

C0012m_laclI: Final = Part(name="C0012m_laclI", types=_DNA, roles=_CODING_SEQUENCE)

C0040_TetR: Final = Component(
    name="C0040_TetR", types=("https://identifiers.org/SBO:0000252",)
)

C0040_tetR: Final = Part(name="C0040_tetR", types=_DNA, roles=_CODING_SEQUENCE)

C0062_LuxR: Final = Component(
    name="C0062_LuxR", types=("https://identifiers.org/SBO:0000252",)
)

C0062_luxR: Final = Part(name="C0062_luxR", types=_DNA, roles=_CODING_SEQUENCE)

C0080_araC: Final = Part(name="C0080_araC", types=_DNA, roles=_CODING_SEQUENCE)

C6_HSL: Final = Component(name="C6_HSL", types=("https://identifiers.org/SBO:0000247",))

CRE: Final = Component(name="CRE", types=("https://identifiers.org/SBO:0000252",))

E0030_YFP: Final = Component(
    name="E0030_YFP", types=("https://identifiers.org/SBO:0000252",)
)

E0030_yfp: Final = Part(name="E0030_yfp", types=_DNA, roles=_CODING_SEQUENCE)

E0040m_GFP: Final = Component(
    name="E0040m_GFP", types=("https://identifiers.org/SBO:0000252",)
)

E0040m_gfp: Final = Part(name="E0040m_gfp", types=_DNA, roles=_CODING_SEQUENCE)

E1010m_RFP: Final = Component(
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

IPTG: Final = Component(name="IPTG", types=("https://identifiers.org/SBO:0000247",))

J23100: Final = Part(name="J23100", types=_DNA, roles=_PROMOTER)

J23102: Final = Part(name="J23102", types=_DNA, roles=_PROMOTER)

J23103: Final = Part(name="J23103", types=_DNA, roles=_PROMOTER)

J23106: Final = Part(name="J23106", types=_DNA, roles=_PROMOTER)

J23107: Final = Part(name="J23107", types=_DNA, roles=_PROMOTER)

J23116: Final = Part(name="J23116", types=_DNA, roles=_PROMOTER)

LacI_u43_IPTG: Final = Component(
    name="LacI+IPTG", types=("https://identifiers.org/SBO:0000253",)
)

LacZ_cassette: Final = Component(
    name="LacZ_cassette", types=_DNA, roles=("https://identifiers.org/SO:0000804",)
)

LacZ_cassette2: Final = Component(
    name="LacZ_cassette2", types=_DNA, roles=("https://identifiers.org/SO:0000804",)
)

LuxR_u43_C6_HSL: Final = Component(
    name="LuxR+C6_HSL", types=("https://identifiers.org/SBO:0000253",)
)

R0010_pLacI: Final = Part(name="R0010_pLacI", types=_DNA, roles=_PROMOTER)

R0040_pTet: Final = Part(name="R0040_pTet", types=_DNA, roles=_PROMOTER)

R0063_pLuxR_pR: Final = Part(name="R0063_pLuxR-pR", types=_DNA, roles=_PROMOTER)

TetR_u43_aTc: Final = Component(
    name="TetR+aTc", types=("https://identifiers.org/SBO:0000253",)
)

aTc: Final = Component(name="aTc", types=("https://identifiers.org/SBO:0000247",))

amp_region: Final = Component(
    types=_DNA,
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C17449",
    ),
)

cre: Final = Part(name="cre", types=_DNA, roles=_CODING_SEQUENCE)

origin_of_replication_pSB1A2: Final = Component(
    types=_DNA, roles=("https://identifiers.org/SO:0000296",)
)

kan_region: Final = Component(
    types=_DNA,
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C17449",
    ),
)

eBFP2: Final = Component(name="eBFP2", types=("https://identifiers.org/SBO:0000252",))

ebfp2: Final = Part(name="ebfp2", types=_DNA, roles=_CODING_SEQUENCE)

AraC_u43_Arabinose_complex_formation: Final = Composite(
    types=("https://identifiers.org/SBO:0000241",),
    children=(
        Occurrence(component=AraC_u43_Arabinose),
        Occurrence(component=Arabinose),
        Occurrence(component=C0080_AraC),
    ),
    precedence=(),
)

C0012m_laclI_C0012m_LacI: Final = Composite(
    types=("https://identifiers.org/SBO:0000241",),
    children=(
        Occurrence(component=C0012m_LacI),
        Occurrence(component=C0012m_laclI),
    ),
    precedence=(),
)

C0040_tetR_C0040_TetR: Final = Composite(
    types=("https://identifiers.org/SBO:0000241",),
    children=(
        Occurrence(component=C0040_TetR),
        Occurrence(component=C0040_tetR),
    ),
    precedence=(),
)

C0062_luxR_C0062_LuxR: Final = Composite(
    types=("https://identifiers.org/SBO:0000241",),
    children=(
        Occurrence(component=C0062_LuxR),
        Occurrence(component=C0062_luxR),
    ),
    precedence=(),
)

C0080_araC_C0080_AraC: Final = Composite(
    types=("https://identifiers.org/SBO:0000241",),
    children=(
        Occurrence(component=C0080_AraC),
        Occurrence(component=C0080_araC),
    ),
    precedence=(),
)

E0030_yfp_E0030_YFP: Final = Composite(
    types=("https://identifiers.org/SBO:0000241",),
    children=(
        Occurrence(component=E0030_YFP),
        Occurrence(component=E0030_yfp),
    ),
    precedence=(),
)

E0040m_gfp_E0040m_GFP: Final = Composite(
    types=("https://identifiers.org/SBO:0000241",),
    children=(
        Occurrence(component=E0040m_GFP),
        Occurrence(component=E0040m_gfp),
    ),
    precedence=(),
)

E1010m_rfp_E1010m_RFP: Final = Composite(
    types=("https://identifiers.org/SBO:0000241",),
    children=(
        Occurrence(component=E1010m_RFP),
        Occurrence(component=E1010m_rfp),
    ),
    precedence=(),
)

LacI_u43_IPTG_complex_formation: Final = Composite(
    types=("https://identifiers.org/SBO:0000241",),
    children=(
        Occurrence(component=C0012m_LacI),
        Occurrence(component=IPTG),
        Occurrence(component=LacI_u43_IPTG),
    ),
    precedence=(),
)

NfMLZo6X: Final = Composite(
    name=" ",
    types=_DNA,
    roles=("https://identifiers.org/SO:0000110",),
    children=(Occurrence(component=LacZ_cassette2),),
    precedence=(),
)

LuxR_u43_C6_HSL_complex_formation: Final = Composite(
    types=("https://identifiers.org/SBO:0000241",),
    children=(
        Occurrence(component=C0062_LuxR),
        Occurrence(component=C6_HSL),
        Occurrence(component=LuxR_u43_C6_HSL),
    ),
    precedence=(),
)

TetR_u43_aTc_complex_formation: Final = Composite(
    types=("https://identifiers.org/SBO:0000241",),
    children=(
        Occurrence(component=C0040_TetR),
        Occurrence(component=TetR_u43_aTc),
        Occurrence(component=aTc),
    ),
    precedence=(),
)

cre_CRE: Final = Composite(
    types=("https://identifiers.org/SBO:0000241",),
    children=(
        Occurrence(component=CRE),
        Occurrence(component=cre),
    ),
    precedence=(),
)

dva_backbone_core: Final = Composite(
    types=_DNA,
    roles=("https://identifiers.org/SO:0000755",),
    children=(
        Occurrence(component=amp_region),
        Occurrence(component=origin_of_replication_pSB1A2),
    ),
    precedence=(),
)

dvk_backbone_core: Final = Composite(
    types=_DNA,
    roles=("https://identifiers.org/SO:0000755",),
    children=(
        Occurrence(component=kan_region),
        Occurrence(component=origin_of_replication_pSB1A2),
    ),
    precedence=(),
)

ebfp2_eBFP2: Final = Composite(
    types=("https://identifiers.org/SBO:0000241",),
    children=(
        Occurrence(component=eBFP2),
        Occurrence(component=ebfp2),
    ),
    precedence=(),
)

DVA_AF: Final = Composite(
    name=" DVA_AF",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    children=(
        Occurrence(component=Fusion_Site_A),
        Occurrence(component=Fusion_Site_F),
        Occurrence(component=LacZ_cassette),
        Occurrence(component=dva_backbone_core),
    ),
    precedence=(),
)

DVA_AF2: Final = Composite(
    name=" DVA_AF2",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    children=(
        Occurrence(component=Fusion_Site_A),
        Occurrence(component=Fusion_Site_F),
        Occurrence(component=LacZ_cassette2),
        Occurrence(component=dva_backbone_core),
    ),
    precedence=(),
)

DVK_AE: Final = Composite(
    name=" DVK_AE",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    children=(
        Occurrence(component=Fusion_Site_A),
        Occurrence(component=Fusion_Site_E),
        Occurrence(component=LacZ_cassette),
        Occurrence(component=dvk_backbone_core),
    ),
    precedence=(),
)

DVK_EF: Final = Composite(
    name="DVK_EF",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    children=(
        Occurrence(component=Fusion_Site_E),
        Occurrence(component=Fusion_Site_F),
        Occurrence(component=LacZ_cassette),
        Occurrence(component=dvk_backbone_core),
    ),
    precedence=(),
)

DVK_FG: Final = Composite(
    name="DVK_FG",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    children=(
        Occurrence(component=Fusion_Site_F),
        Occurrence(component=Fusion_Site_G),
        Occurrence(component=LacZ_cassette),
        Occurrence(component=dvk_backbone_core),
    ),
    precedence=(),
)

DVK_GH: Final = Composite(
    name="DVK_GH",
    types=("https://identifiers.org/SBO:0000251", "https://identifiers.org/SO:0000988"),
    roles=(
        "https://identifiers.org/SO:0000804",
        "https://identifiers.org/ncit/NCIT:C1919",
    ),
    children=(
        Occurrence(component=Fusion_Site_G),
        Occurrence(component=Fusion_Site_H),
        Occurrence(component=LacZ_cassette),
        Occurrence(component=dvk_backbone_core),
    ),
    precedence=(),
)

module1: Final = Composite(
    types=("https://identifiers.org/SBO:0000241",),
    children=(Occurrence(component=DVA_AF2),),
    precedence=(),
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
