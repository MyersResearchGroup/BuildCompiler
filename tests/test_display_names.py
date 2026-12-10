"""The names a design calls a kit's parts by."""

from build_planner.catalog import PartKit, display_key
from build_planner.design import Part, Role
from build_planner.kits import basic, moclo


def test_a_role_word_is_not_part_of_a_name() -> None:
    assert display_key("GFP_CDS") == display_key("GFP")
    assert display_key("pTet promoter") == display_key("pTet")
    assert display_key("B0015 terminator") == display_key("b0015")


def test_a_name_of_only_role_words_identifies_nothing() -> None:
    assert display_key("RBS") == ""
    assert display_key("Ter") == ""
    assert display_key("  CDS ") == ""


def test_spelling_does_not_distinguish_a_part() -> None:
    assert display_key("E0040m_gfp") == display_key("e0040m gfp")
    assert display_key("dva-backbone-core") == display_key("dva_backbone_core")


def test_canvas_names_reach_their_cidar_parts() -> None:
    """The names SBOLCanvas writes, mapped by the kit's own table."""
    kit = moclo.CIDAR_MOCLO
    resolved = {
        name: [
            member.name
            for member in kit.named(name)
            if isinstance(member, Part) and member.roles
        ]
        for name in ("pTet", "pLac", "GFP_CDS", "TetR_CDS", "LacI_CDS")
    }
    assert resolved == {
        "pTet": ["R0040_pTet"],
        "pLac": ["R0010_pLacI"],
        "GFP_CDS": ["E0040m_gfp"],
        "TetR_CDS": ["C0040_tetR"],
        "LacI_CDS": ["C0012m_lacI"],
    }


def test_a_registry_accession_reaches_its_part() -> None:
    assert [item.name for item in moclo.CIDAR_MOCLO.named("R0040")] == ["R0040_pTet"]


def test_a_role_word_alone_names_no_member() -> None:
    """Five RBSs would answer to "RBS", so the role resolves it, not the name."""
    assert moclo.CIDAR_MOCLO.named("RBS") == ()
    assert moclo.CIDAR_MOCLO.named("Ter") == ()


def test_a_catalog_name_still_reaches_its_part() -> None:
    assert moclo.parts.J23100 in moclo.CIDAR_MOCLO.named("J23100")
    assert basic.BASIC.named("GFP") == (basic.parts.E0040m_gfp,)


def test_display_names_name_members_of_their_kit() -> None:
    for kit in (moclo.CIDAR_MOCLO, basic.BASIC):
        assert set(kit.display_names) <= set(kit.components), kit.name


def test_no_display_name_is_a_role_word() -> None:
    """A display name that reduced to nothing could never match."""
    for kit in (moclo.CIDAR_MOCLO, basic.BASIC):
        for member, names in kit.display_names.items():
            assert all(display_key(name) for name in names), member.name


def test_one_display_name_names_one_part_of_a_role() -> None:
    """Two parts of one role must not answer to the same name."""
    kit = moclo.CIDAR_MOCLO
    for names in kit.display_names.values():
        for name in names:
            for role in Role:
                matched = [
                    member
                    for member in kit.named(name)
                    if any(str(item) == role.value for item in member.roles)
                ]
                assert len(matched) <= 1, (name, role)


def test_a_kit_without_a_table_matches_by_name() -> None:
    part = Part("J23100", Role.PROMOTER)
    kit = PartKit(name="bench", components=(part,))
    assert kit.named("J23100") == (part,)
    assert kit.named("pTet") == ()


def test_the_kits_own_spelling_of_the_lac_repressor_still_names_it() -> None:
    """Designs drawn against the kit's records call this part "C0012m_laclI"."""
    assert [item.name for item in moclo.CIDAR_MOCLO.named("C0012m_laclI")] == [
        "C0012m_lacI"
    ]
