"""CIDAR MoClo catalog membership."""

from collections.abc import Mapping
from typing import Final

from ...catalog import Catalog, PartKit
from ...design import DesignComponent, is_component
from ...vocab import Role
from . import parts, plasmids
from .sbol import SBOL_BINDINGS

PARTS_CATALOG: Final = Catalog(
    name="CIDAR MoClo Parts",
    members=(
        parts.amp_region,
        parts.Arabinose,
        parts.AraC_u43_Arabinose,
        parts.AraC_u43_Arabinose_complex_formation,
        parts.aTc,
        parts.B0015,
        parts.B0032,
        parts.B0033,
        parts.B0034,
        parts.BCD12,
        parts.BCD2,
        parts.BCD8,
        parts.C0012m_LacI,
        parts.C0012m_lacI,
        parts.C0012m_lacI_C0012m_LacI,
        parts.C0040_tetR,
        parts.C0040_TetR,
        parts.C0040_tetR_C0040_TetR,
        parts.C0062_luxR,
        parts.C0062_LuxR,
        parts.C0062_luxR_C0062_LuxR,
        parts.C0080_araC,
        parts.C0080_AraC,
        parts.C0080_araC_C0080_AraC,
        parts.C6_HSL,
        parts.cre,
        parts.CRE,
        parts.cre_CRE,
        parts.dva_backbone_core,
        parts.dvk_backbone_core,
        parts.E0030_YFP,
        parts.E0030_yfp,
        parts.E0030_yfp_E0030_YFP,
        parts.E0040m_gfp,
        parts.E0040m_GFP,
        parts.E0040m_gfp_E0040m_GFP,
        parts.E1010m_RFP,
        parts.E1010m_rfp,
        parts.E1010m_rfp_E1010m_RFP,
        parts.ebfp2,
        parts.eBFP2,
        parts.ebfp2_eBFP2,
        parts.Fusion_Site_A,
        parts.Fusion_Site_B,
        parts.Fusion_Site_C,
        parts.Fusion_Site_D,
        parts.Fusion_Site_E,
        parts.Fusion_Site_F,
        parts.Fusion_Site_G,
        parts.Fusion_Site_H,
        parts.I13453_pBAD,
        parts.IPTG,
        parts.J23100,
        parts.J23102,
        parts.J23103,
        parts.J23106,
        parts.J23107,
        parts.J23116,
        parts.kan_region,
        parts.LacI_u43_IPTG,
        parts.LacI_u43_IPTG_complex_formation,
        parts.LacZ_cassette,
        parts.LacZ_cassette2,
        parts.LuxR_u43_C6_HSL,
        parts.LuxR_u43_C6_HSL_complex_formation,
        parts.NfMLZo6X,
        parts.origin_of_replication_pSB1A2,
        parts.R0010_pLacI,
        parts.R0040_pTet,
        parts.R0063_pLuxR_pR,
        parts.TetR_u43_aTc,
        parts.TetR_u43_aTc_complex_formation,
    ),
)

PLASMIDS_CATALOG: Final = Catalog(
    name="CIDAR MoClo Plasmids Kit",
    members=(
        parts.amp_region,
        parts.B0015,
        parts.B0032,
        parts.B0033,
        parts.B0034,
        plasmids.DVA_AB,
        parts.DVA_AF,
        parts.DVA_AF2,
        parts.dva_backbone_core,
        plasmids.DVA_BC,
        plasmids.DVA_CD,
        plasmids.DVA_DF,
        plasmids.DVA_DG,
        plasmids.DVA_DH,
        plasmids.DVA_FB,
        plasmids.DVA_GB,
        parts.DVK_AE,
        parts.dvk_backbone_core,
        parts.DVK_EF,
        parts.DVK_FG,
        parts.DVK_GH,
        parts.E0030_yfp,
        parts.E0040m_gfp,
        parts.E1010m_rfp,
        parts.Fusion_Site_A,
        parts.Fusion_Site_B,
        parts.Fusion_Site_C,
        parts.Fusion_Site_D,
        parts.Fusion_Site_E,
        parts.Fusion_Site_F,
        parts.Fusion_Site_G,
        parts.Fusion_Site_H,
        parts.J23100,
        parts.J23106,
        parts.J23116,
        parts.kan_region,
        parts.LacZ_cassette,
        parts.LacZ_cassette2,
        parts.module1,
        parts.origin_of_replication_pSB1A2,
        plasmids.pB0015_DE,
        plasmids.pB0015_DF,
        plasmids.pB0015_DG,
        plasmids.pB0015_DH,
        plasmids.pB0032_BC,
        plasmids.pB0033_BC,
        plasmids.pB0034_BC,
        plasmids.pE0030_CD,
        plasmids.pE0040_CD,
        plasmids.pE1010_CD,
        plasmids.pJ23100_AB,
        plasmids.pJ23100_EB,
        plasmids.pJ23100_FB,
        plasmids.pJ23100_GB,
        plasmids.pJ23106_AB,
        plasmids.pJ23106_EB,
        plasmids.pJ23106_FB,
        plasmids.pJ23106_GB,
        plasmids.pJ23116_AB,
        plasmids.pJ23116_EB,
        plasmids.pJ23116_FB,
        plasmids.pJ23116_GB,
    ),
)

_RESISTANCES: Final[Mapping[DesignComponent, str]] = {
    parts.dva_backbone_core: "ampicillin",
    parts.dvk_backbone_core: "kanamycin",
}

# The names a design calls these parts by: the registry accession and the
# promoter or protein each one carries. A role word is not a display name,
# because it names no single part: the five RBSs in this kit would all answer
# to "RBS", so a design that says only "RBS" resolves through its role.
_DISPLAY_NAMES: Final[Mapping[DesignComponent, tuple[str, ...]]] = {
    # The kit's own records spell the lac repressor "laclI", which a design
    # drawn against them calls it, so that spelling still names this part.
    parts.C0012m_lacI: ("C0012m", "LacI", "C0012m_laclI"),
    parts.C0040_tetR: ("C0040", "TetR"),
    parts.C0062_luxR: ("C0062", "LuxR"),
    parts.C0080_araC: ("C0080", "AraC"),
    parts.E0030_yfp: ("E0030", "YFP"),
    parts.E0040m_gfp: ("E0040m", "E0040", "GFP"),
    parts.E1010m_rfp: ("E1010m", "E1010", "RFP"),
    parts.I13453_pBAD: ("I13453", "pBAD"),
    parts.R0010_pLacI: ("R0010", "pLac", "pLacI"),
    parts.R0040_pTet: ("R0040", "pTet", "pTetR"),
    parts.R0063_pLuxR_pR: ("R0063", "pLux", "pLuxR"),
    parts.ebfp2: ("BFP",),
}

# The fusion sites this standard joins parts on, each carrying the four-base
# overhang the collection's storage plasmids begin with.
_SITES: Final[Mapping[str, DesignComponent]] = {
    "A": parts.Fusion_Site_A,
    "B": parts.Fusion_Site_B,
    "C": parts.Fusion_Site_C,
    "D": parts.Fusion_Site_D,
    "E": parts.Fusion_Site_E,
    "F": parts.Fusion_Site_F,
    "G": parts.Fusion_Site_G,
    "H": parts.Fusion_Site_H,
}

# Where each part of a unit joins on. A promoter joins on the site its unit
# begins at, which its position decides, and the sites within a unit are the
# same wherever that unit sits.
_JUNCTIONS: Final[Mapping[str, str | None]] = {
    Role.PROMOTER: None,
    Role.RBS: "B",
    Role.CDS: "C",
    Role.TERMINATOR: "D",
}

# The sites a unit occupies at each position. The collection supplies
# promoters beginning at A, E, F and G and terminators ending at E, F, G and
# H, which is what caps a circuit at four units.
_SPANS: Final = (("A", "E"), ("E", "F"), ("F", "G"), ("G", "H"))

CIDAR_MOCLO: Final = PartKit(
    name="CIDAR MoClo",
    components=tuple(item for item in SBOL_BINDINGS if is_component(item)),
    catalogs=(
        PARTS_CATALOG,
        PLASMIDS_CATALOG,
    ),
    acceptors=(parts.dva_backbone_core, parts.dvk_backbone_core),
    resistances=_RESISTANCES,
    display_names=_DISPLAY_NAMES,
    sites=_SITES,
    junctions=_JUNCTIONS,
    spans=_SPANS,
)
