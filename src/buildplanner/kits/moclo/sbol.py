"""CIDAR MoClo SBOL bindings and archived catalog."""

from collections.abc import Mapping
from importlib.resources import files
from types import MappingProxyType
from typing import Final

import sbol3

from ...sbol.records import Binding, DomainObject, catalog_bindings
from .. import KitPreset, load_catalog_resource
from . import parts, plasmids

_PARTS_NAMESPACE = "https://synbiohub.org/user/Gon/CIDARMoCloParts"

_PLASMIDS_NAMESPACE = "https://synbiohub.org/user/Gon/CIDARMoCloPlasmidsKit"

_PARTS_URI = f"{_PARTS_NAMESPACE}/1"

_PLASMIDS_URI = f"{_PLASMIDS_NAMESPACE}/1"

PARTS_COLLECTION: Final = f"{_PARTS_URI}/CIDARMoCloParts_collection"

PLASMIDS_COLLECTION: Final = f"{_PLASMIDS_URI}/CIDARMoCloPlasmidsKit_collection"

SBOL_PRESET: Final = KitPreset(
    "https://github.com/MyersResearchGroup/BuildCompiler/kits/moclo/cidar_moclo",
    (
        PARTS_COLLECTION,
        PLASMIDS_COLLECTION,
    ),
    "https://doi.org/10.1021/acssynbio.5b00124",
)

SBOL_BINDINGS: Final[Mapping[DomainObject, Binding]] = MappingProxyType(
    {
        **catalog_bindings(
            _PARTS_NAMESPACE,
            _PARTS_URI,
            (
                (parts.amp_region, "amp_region", ()),
                (parts.Arabinose, "Arabinose", ()),
                (parts.AraC_u43_Arabinose, "AraC_u43_Arabinose", ()),
                (
                    parts.AraC_u43_Arabinose_complex_formation,
                    "AraC_u43_Arabinose_complex_formation",
                    ("AraC_u43_Arabinose", "Arabinose", "C0080_AraC"),
                ),
                (parts.aTc, "aTc", ()),
                (parts.B0015, "B0015", ()),
                (parts.B0032, "B0032", ()),
                (parts.B0033, "B0033", ()),
                (parts.B0034, "B0034", ()),
                (parts.BCD12, "BCD12", ()),
                (parts.BCD2, "BCD2", ()),
                (parts.BCD8, "BCD8", ()),
                (parts.C0012m_LacI, "C0012m_LacI", ()),
                (parts.C0012m_laclI, "C0012m_laclI", ()),
                (
                    parts.C0012m_laclI_C0012m_LacI,
                    "C0012m_laclI_C0012m_LacI",
                    ("C0012m_LacI", "C0012m_laclI"),
                ),
                (parts.C0040_tetR, "C0040_tetR", ()),
                (parts.C0040_TetR, "C0040_TetR", ()),
                (
                    parts.C0040_tetR_C0040_TetR,
                    "C0040_tetR_C0040_TetR",
                    ("C0040_TetR", "C0040_tetR"),
                ),
                (parts.C0062_luxR, "C0062_luxR", ()),
                (parts.C0062_LuxR, "C0062_LuxR", ()),
                (
                    parts.C0062_luxR_C0062_LuxR,
                    "C0062_luxR_C0062_LuxR",
                    ("C0062_LuxR", "C0062_luxR"),
                ),
                (parts.C0080_araC, "C0080_araC", ()),
                (parts.C0080_AraC, "C0080_AraC", ()),
                (
                    parts.C0080_araC_C0080_AraC,
                    "C0080_araC_C0080_AraC",
                    ("C0080_AraC", "C0080_araC"),
                ),
                (parts.C6_HSL, "C6_HSL", ()),
                (parts.CRE, "CRE", ()),
                (parts.cre, "cre", ()),
                (parts.cre_CRE, "cre_CRE", ("CRE", "cre")),
                (
                    parts.dva_backbone_core,
                    "dva_backbone_core",
                    ("Component_amp", "Component_ori"),
                ),
                (
                    parts.dvk_backbone_core,
                    "dvk_backbone_core",
                    ("Component_kan", "Component_ori"),
                ),
                (parts.E0030_YFP, "E0030_YFP", ()),
                (parts.E0030_yfp, "E0030_yfp", ()),
                (
                    parts.E0030_yfp_E0030_YFP,
                    "E0030_yfp_E0030_YFP",
                    ("E0030_YFP", "E0030_yfp"),
                ),
                (parts.E0040m_GFP, "E0040m_GFP", ()),
                (parts.E0040m_gfp, "E0040m_gfp", ()),
                (
                    parts.E0040m_gfp_E0040m_GFP,
                    "E0040m_gfp_E0040m_GFP",
                    ("E0040m_GFP", "E0040m_gfp"),
                ),
                (parts.E1010m_RFP, "E1010m_RFP", ()),
                (parts.E1010m_rfp, "E1010m_rfp", ()),
                (
                    parts.E1010m_rfp_E1010m_RFP,
                    "E1010m_rfp_E1010m_RFP",
                    ("E1010m_RFP", "E1010m_rfp"),
                ),
                (parts.eBFP2, "eBFP2", ()),
                (parts.ebfp2, "ebfp2", ()),
                (parts.ebfp2_eBFP2, "ebfp2_eBFP2", ("eBFP2", "ebfp2")),
                (parts.Fusion_Site_A, "Fusion_Site_A", ()),
                (parts.Fusion_Site_B, "Fusion_Site_B", ()),
                (parts.Fusion_Site_C, "Fusion_Site_C", ()),
                (parts.Fusion_Site_D, "Fusion_Site_D", ()),
                (parts.Fusion_Site_E, "Fusion_Site_E", ()),
                (parts.Fusion_Site_F, "Fusion_Site_F", ()),
                (parts.Fusion_Site_G, "Fusion_Site_G", ()),
                (parts.Fusion_Site_H, "Fusion_Site_H", ()),
                (parts.I13453_pBAD, "I13453_pBAD", ()),
                (parts.IPTG, "IPTG", ()),
                (parts.J23100, "J23100", ()),
                (parts.J23102, "J23102", ()),
                (parts.J23103, "J23103", ()),
                (parts.J23106, "J23106", ()),
                (parts.J23107, "J23107", ()),
                (parts.J23116, "J23116", ()),
                (parts.kan_region, "kan_region", ()),
                (parts.LacI_u43_IPTG, "LacI_u43_IPTG", ()),
                (
                    parts.LacI_u43_IPTG_complex_formation,
                    "LacI_u43_IPTG_complex_formation",
                    ("C0012m_LacI", "IPTG", "LacI_u43_IPTG"),
                ),
                (parts.LacZ_cassette, "LacZ_cassette", ()),
                (parts.LacZ_cassette2, "LacZ_cassette2", ()),
                (parts.LuxR_u43_C6_HSL, "LuxR_u43_C6_HSL", ()),
                (
                    parts.LuxR_u43_C6_HSL_complex_formation,
                    "LuxR_u43_C6_HSL_complex_formation",
                    ("C0062_LuxR", "C6_HSL", "LuxR_u43_C6_HSL"),
                ),
                (parts.NfMLZo6X, "NfMLZo6X", ("LacZ_cassette2_1",)),
                (
                    parts.origin_of_replication_pSB1A2,
                    "origin_of_replication_pSB1A2",
                    (),
                ),
                (parts.R0010_pLacI, "R0010_pLacI", ()),
                (parts.R0040_pTet, "R0040_pTet", ()),
                (parts.R0063_pLuxR_pR, "R0063_pLuxR_pR", ()),
                (parts.TetR_u43_aTc, "TetR_u43_aTc", ()),
                (
                    parts.TetR_u43_aTc_complex_formation,
                    "TetR_u43_aTc_complex_formation",
                    ("C0040_TetR", "TetR_u43_aTc", "aTc"),
                ),
            ),
        ),
        **catalog_bindings(
            _PLASMIDS_NAMESPACE,
            _PLASMIDS_URI,
            (
                (
                    plasmids.DVA_AB,
                    "DVA_AB",
                    (
                        "Fusion_Site_A_2",
                        "Fusion_Site_B_4",
                        "LacZ_cassette2_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    parts.DVA_AF,
                    "DVA_AF",
                    (
                        "Fusion_Site_A_2",
                        "Fusion_Site_F_4",
                        "LacZ_cassette_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    parts.DVA_AF2,
                    "DVA_AF2",
                    (
                        "Fusion_Site_A_2",
                        "Fusion_Site_F_4",
                        "LacZ_cassette2_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.DVA_BC,
                    "DVA_BC",
                    (
                        "Fusion_Site_B_2",
                        "Fusion_Site_C_4",
                        "LacZ_cassette2_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.DVA_CD,
                    "DVA_CD",
                    (
                        "Fusion_Site_C_2",
                        "Fusion_Site_D_4",
                        "LacZ_cassette2_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.DVA_DF,
                    "DVA_DF",
                    (
                        "Fusion_Site_D_2",
                        "Fusion_Site_F_4",
                        "LacZ_cassette2_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.DVA_DG,
                    "DVA_DG",
                    (
                        "Fusion_Site_D_2",
                        "Fusion_Site_G_4",
                        "LacZ_cassette2_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.DVA_DH,
                    "DVA_DH",
                    (
                        "Fusion_Site_D_2",
                        "Fusion_Site_H_4",
                        "LacZ_cassette2_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.DVA_FB,
                    "DVA_FB",
                    (
                        "Fusion_Site_B_4",
                        "Fusion_Site_F_2",
                        "LacZ_cassette2_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.DVA_GB,
                    "DVA_GB",
                    (
                        "Fusion_Site_B_4",
                        "Fusion_Site_G_2",
                        "LacZ_cassette2_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    parts.DVK_AE,
                    "DVK_AE",
                    (
                        "Fusion_Site_A_2",
                        "Fusion_Site_E_4",
                        "LacZ_cassette_3",
                        "dvk_backbone_core_5",
                    ),
                ),
                (
                    parts.DVK_EF,
                    "DVK_EF",
                    (
                        "Fusion_Site_E_2",
                        "Fusion_Site_F_4",
                        "LacZ_cassette_3",
                        "dvk_backbone_core_5",
                    ),
                ),
                (
                    parts.DVK_FG,
                    "DVK_FG",
                    (
                        "Fusion_Site_F_2",
                        "Fusion_Site_G_4",
                        "LacZ_cassette_3",
                        "dvk_backbone_core_5",
                    ),
                ),
                (
                    parts.DVK_GH,
                    "DVK_GH",
                    (
                        "Fusion_Site_G_2",
                        "Fusion_Site_H_4",
                        "LacZ_cassette_3",
                        "dvk_backbone_core_5",
                    ),
                ),
                (parts.module1, "module1", ("DVA_AF2_50",)),
                (
                    plasmids.pB0015_DE,
                    "pB0015_DE",
                    (
                        "B0015_3",
                        "Fusion_Site_D_2",
                        "Fusion_Site_E_4",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pB0015_DF,
                    "pB0015_DF",
                    (
                        "B0015_3",
                        "Fusion_Site_D_2",
                        "Fusion_Site_F_4",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pB0015_DG,
                    "pB0015_DG",
                    (
                        "B0015_3",
                        "Fusion_Site_D_2",
                        "Fusion_Site_G_4",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pB0015_DH,
                    "pB0015_DH",
                    (
                        "B0015_3",
                        "Fusion_Site_D_2",
                        "Fusion_Site_H_4",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pB0032_BC,
                    "pB0032_BC",
                    (
                        "B0032_3",
                        "Fusion_Site_B_2",
                        "Fusion_Site_C_4",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pB0033_BC,
                    "pB0033_BC",
                    (
                        "B0033_3",
                        "Fusion_Site_B_2",
                        "Fusion_Site_C_4",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pB0034_BC,
                    "pB0034_BC",
                    (
                        "B0034_3",
                        "Fusion_Site_B_2",
                        "Fusion_Site_C_4",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pE0030_CD,
                    "pE0030_CD",
                    (
                        "E0030_yfp_3",
                        "Fusion_Site_C_2",
                        "Fusion_Site_D_4",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pE0040_CD,
                    "pE0040_CD",
                    (
                        "E0040m_gfp_3",
                        "Fusion_Site_C_2",
                        "Fusion_Site_D_4",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pE1010_CD,
                    "pE1010_CD",
                    (
                        "E1010m_rfp_3",
                        "Fusion_Site_C_2",
                        "Fusion_Site_D_4",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pJ23100_AB,
                    "pJ23100_AB",
                    (
                        "Fusion_Site_A_2",
                        "Fusion_Site_B_4",
                        "J23100_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pJ23100_EB,
                    "pJ23100_EB",
                    (
                        "Fusion_Site_B_4",
                        "Fusion_Site_E_2",
                        "J23100_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pJ23100_FB,
                    "pJ23100_FB",
                    (
                        "Fusion_Site_B_4",
                        "Fusion_Site_F_2",
                        "J23100_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pJ23100_GB,
                    "pJ23100_GB",
                    (
                        "Fusion_Site_B_4",
                        "Fusion_Site_G_2",
                        "J23100_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pJ23106_AB,
                    "pJ23106_AB",
                    (
                        "Fusion_Site_A_2",
                        "Fusion_Site_B_4",
                        "J23106_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pJ23106_EB,
                    "pJ23106_EB",
                    (
                        "Fusion_Site_B_4",
                        "Fusion_Site_E_2",
                        "J23106_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pJ23106_FB,
                    "pJ23106_FB",
                    (
                        "Fusion_Site_B_4",
                        "Fusion_Site_F_2",
                        "J23106_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pJ23106_GB,
                    "pJ23106_GB",
                    (
                        "Fusion_Site_B_4",
                        "Fusion_Site_G_2",
                        "J23106_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pJ23116_AB,
                    "pJ23116_AB",
                    (
                        "Fusion_Site_A_2",
                        "Fusion_Site_B_4",
                        "J23116_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pJ23116_EB,
                    "pJ23116_EB",
                    (
                        "Fusion_Site_B_4",
                        "Fusion_Site_E_2",
                        "J23116_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pJ23116_FB,
                    "pJ23116_FB",
                    (
                        "Fusion_Site_B_4",
                        "Fusion_Site_F_2",
                        "J23116_3",
                        "dva_backbone_core_5",
                    ),
                ),
                (
                    plasmids.pJ23116_GB,
                    "pJ23116_GB",
                    (
                        "Fusion_Site_B_4",
                        "Fusion_Site_G_2",
                        "J23116_3",
                        "dva_backbone_core_5",
                    ),
                ),
            ),
        ),
    }
)


def load_catalog() -> sbol3.Document:
    return load_catalog_resource(
        files(__package__ or __name__).joinpath("cidar_catalog.ttl")
    )
