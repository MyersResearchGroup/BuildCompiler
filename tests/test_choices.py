"""Choose kit members for the parts a design leaves open."""

from pathlib import Path

import pytest

from build_planner import (
    BuildPlanner,
    Circuit,
    Holding,
    Inventory,
    IssueKind,
    Part,
    PlanError,
    Role,
    TranscriptionUnit,
)
from build_planner.design import DesignComponent
from build_planner.kits import moclo
from build_planner.sbol import Reader, design_roots, read_sbol

KIT = moclo.CIDAR_MOCLO
PARTS = moclo.parts
FILES = Path(__file__).parent / "test_files"


def bench(**amounts: int) -> Inventory:
    """A bench holding the named CIDAR parts."""
    return Inventory(
        *(Holding(getattr(PARTS, name), amount) for name, amount in amounts.items())
    )


def stocked(**amounts: int) -> Inventory:
    """The parts the toggle draws on, four of each, with any override."""
    return bench(
        **{
            "R0040_pTet": 4,
            "R0010_pLacI": 4,
            "C0012m_laclI": 4,
            "C0040_tetR": 4,
            "E0040m_gfp": 4,
            "B0015": 4,
            "dva_backbone_core": 4,
            **amounts,
        }
    )


def canvas_designs(name: str) -> dict[str, DesignComponent]:
    source = read_sbol((FILES / name).read_text())
    reader = Reader(source.document)
    designs = (reader.read_design(uri) for uri in design_roots(source.document))
    return {(design.name or "").strip(): design for design in designs}


def unit(*parts: Part) -> TranscriptionUnit:
    return TranscriptionUnit("unit", *parts)


def plan(*objectives: DesignComponent, inventory: Inventory, strict: bool = False):
    return BuildPlanner(KIT).plan(*objectives, inventory=inventory, strict=strict)


def test_a_named_part_takes_the_member_that_name_identifies() -> None:
    design = unit(Part("pTet", Role.PROMOTER), Part("GFP", Role.CDS))
    result = plan(design, inventory=stocked(B0034=4))
    assert {choice.member for choice in result.choices} == {
        PARTS.R0040_pTet,
        PARTS.E0040m_gfp,
    }
    assert all(choice.named for choice in result.choices)


def test_a_part_named_for_its_role_takes_the_role() -> None:
    """A design that says only "RBS" names no part, so its role resolves it."""
    design = unit(Part("RBS", Role.RBS))
    (choice,) = plan(design, inventory=stocked(B0034=4)).choices
    assert choice.member is PARTS.B0034
    assert not choice.named


def test_alternatives_are_recorded_for_review() -> None:
    design = unit(Part("RBS", Role.RBS))
    result = plan(design, inventory=stocked(B0032=4, B0034=4, BCD2=4))
    (choice,) = result.choices
    assert set(choice.alternatives) | {choice.member} == {
        PARTS.B0032,
        PARTS.B0034,
        PARTS.BCD2,
    }
    assert result.undetermined == (choice,)


def test_a_determined_choice_needs_no_review() -> None:
    """Two promoters are held, but the design names which one it wants."""
    result = plan(unit(Part("pTet", Role.PROMOTER)), inventory=stocked())
    assert [choice.member for choice in result.choices] == [PARTS.R0040_pTet]
    assert result.undetermined == ()


def test_strict_refuses_a_choice_the_design_does_not_make() -> None:
    design = unit(Part("RBS", Role.RBS))
    with pytest.raises(PlanError) as caught:
        plan(design, inventory=stocked(B0032=4, B0034=4), strict=True)
    (issue,) = caught.value.issues
    assert issue.kind is IssueKind.AMBIGUOUS_PART
    assert "B0032" in issue.message and "B0034" in issue.message


def test_strict_allows_a_choice_the_bench_makes() -> None:
    design = unit(Part("RBS", Role.RBS))
    assert plan(design, inventory=stocked(B0034=4), strict=True).assemblies


def test_two_sites_sharing_one_holding_take_different_members() -> None:
    """One of each is enough for two sites, but only if they take one each."""
    design = unit(Part("RBS", Role.RBS), Part("RBS", Role.RBS))
    result = plan(design, inventory=stocked(B0032=1, B0034=1))
    assert {choice.member for choice in result.choices} == {PARTS.B0032, PARTS.B0034}


def test_one_part_placed_twice_is_one_choice() -> None:
    """A design element is one part, however many times it is placed."""
    shared = Part("RBS", Role.RBS)
    design = Circuit("circuit", unit(shared), unit(shared))
    (choice,) = plan(design, inventory=stocked(B0034=4, dvk_backbone_core=4)).choices
    assert choice.uses == 2


def test_a_part_no_member_supplies_is_refused() -> None:
    design = unit(Part("pTet", Role.PROMOTER), Part("RBS", Role.RBS))
    with pytest.raises(PlanError) as caught:
        plan(design, inventory=stocked())
    (issue,) = caught.value.issues
    assert issue.kind is IssueKind.MISSING_PART
    assert "RBS" in issue.message


def test_sites_asking_the_same_question_are_reported_once() -> None:
    design = unit(Part("RBS", Role.RBS), Part("RBS", Role.RBS))
    with pytest.raises(PlanError) as caught:
        plan(design, inventory=stocked())
    (issue,) = caught.value.issues
    assert "draws it 2 times" in issue.message


def test_a_bench_too_thin_names_what_runs_out() -> None:
    design = unit(Part("RBS", Role.RBS), Part("RBS", Role.RBS))
    with pytest.raises(PlanError) as caught:
        plan(design, inventory=stocked(B0034=1))
    (issue,) = caught.value.issues
    assert issue.kind is IssueKind.SHORT_STOCK
    assert issue.message == (
        "This plan uses 2 of RBS and the bench holds 1 between B0034."
    )


def test_a_part_the_kit_defines_is_left_alone() -> None:
    design = unit(PARTS.J23100, PARTS.B0034)
    result = plan(design, inventory=stocked(J23100=4, B0034=4))
    assert result.choices == ()
    assert result.assemblies[0].parts == (PARTS.J23100, PARTS.B0034)


def test_chosen_members_keep_the_design_in_order() -> None:
    design = unit(
        Part("pTet", Role.PROMOTER),
        Part("RBS", Role.RBS),
        Part("GFP", Role.CDS),
        Part("Ter", Role.TERMINATOR),
    )
    (assembly,) = plan(design, inventory=stocked(B0034=4)).assemblies
    assert [part.name for part in assembly.parts] == [
        "R0040_pTet",
        "B0034",
        "E0040m_gfp",
        "B0015",
    ]


def test_planning_twice_decides_the_same_way() -> None:
    """A plan a reviewer can check is a plan that does not drift."""
    design = canvas_designs("sbolcanvas_toggle.xml")["pLac_TU"]
    inventory = stocked(B0032=4, B0034=4, BCD2=4)
    first = plan(design, inventory=inventory)
    second = plan(design, inventory=inventory)
    assert [choice.member for choice in first.choices] == [
        choice.member for choice in second.choices
    ]


def test_a_canvas_design_plans_from_its_parts() -> None:
    """The whole path: SBOL 2 from a canvas, then parts, then assemblies."""
    designs = canvas_designs("sbolcanvas_toggle.xml")
    for name in ("pTet_TU", "pLac_TU"):
        (assembly,) = plan(designs[name], inventory=stocked(B0034=8)).assemblies
        assert assembly.level == 1
        assert assembly.backbone is PARTS.dva_backbone_core

    result = plan(designs["pTet_TU"], inventory=stocked(B0034=8))
    assert sorted(choice.member.name or "" for choice in result.choices) == [
        "B0015",
        "B0034",
        "C0012m_laclI",
        "R0040_pTet",
    ]


def test_objectives_planned_together_share_one_bench() -> None:
    """Either unit alone fits on two B0034; the two of them need three."""
    designs = canvas_designs("sbolcanvas_toggle.xml")
    thin = stocked(B0034=2)
    assert plan(designs["pTet_TU"], inventory=thin).assemblies
    assert plan(designs["pLac_TU"], inventory=thin).assemblies

    with pytest.raises(PlanError) as caught:
        plan(*designs.values(), inventory=thin)
    (issue,) = caught.value.issues
    assert issue.kind is IssueKind.SHORT_STOCK


def test_objectives_planned_together_spend_each_holding_once() -> None:
    """The toggle draws three ribosome binding sites across its two units."""
    designs = tuple(canvas_designs("sbolcanvas_toggle.xml").values())
    enough = plan(*designs, inventory=stocked(B0034=3))
    assert len(enough.objectives) == 2
    assert (
        sum(choice.uses for choice in enough.choices if choice.member is PARTS.B0034)
        == 3
    )

    with pytest.raises(PlanError):
        plan(*designs, inventory=stocked(B0034=2))


def test_one_part_shared_across_objectives_is_one_choice() -> None:
    """Two objectives placing one part object make one decision about it."""
    shared = Part("RBS", Role.RBS)
    result = plan(unit(shared), unit(shared), inventory=stocked(B0034=4))
    (choice,) = result.choices
    assert choice.uses == 2


def test_planning_no_objectives_is_refused() -> None:
    with pytest.raises(ValueError):
        plan(inventory=stocked())


def test_a_held_unit_is_taken_whole_and_not_looked_into() -> None:
    """The bench holds the unit, so what it is made of is not this plan's business.

    An unknown part inside it decides nothing and spends nothing, and the
    design above it still builds.
    """
    held = unit(Part("pMystery", Role.PROMOTER), Part("GFP", Role.CDS))
    objective = Circuit("circuit", held)
    inventory = Inventory(*stocked(dvk_backbone_core=4).holdings, Holding(held, 2))
    result = plan(objective, inventory=inventory)

    (assembly,) = result.assemblies
    assert assembly.parts == (held,)
    assert result.choices == ()


def test_a_held_unit_does_not_charge_the_bench_for_its_parts() -> None:
    """One J23100 is enough: the unit that holds the other is already built."""
    held = unit(Part("pTet", Role.PROMOTER), Part("GFP", Role.CDS))
    objective = Circuit("circuit", held, unit(Part("J23100", Role.PROMOTER)))
    inventory = Inventory(
        *stocked(J23100=1, dvk_backbone_core=4).holdings, Holding(held, 2)
    )
    (choice,) = plan(objective, inventory=inventory).choices
    assert choice.member is PARTS.J23100
    assert choice.uses == 1


def test_a_shortage_reads_the_same_way_however_the_part_is_reached() -> None:
    """One ledger, so a concrete part and an open one report alike."""
    thin = stocked(B0015=1, J23100=4, dvk_backbone_core=4)
    concrete = Circuit("circuit", unit(PARTS.B0015), unit(PARTS.J23100, PARTS.B0015))
    through_open = Circuit(
        "circuit", unit(PARTS.B0015), unit(PARTS.J23100, Part("B0015", Role.TERMINATOR))
    )
    messages: list[str] = []
    for objective in (concrete, through_open):
        with pytest.raises(PlanError) as caught:
            plan(objective, inventory=thin)
        (issue,) = caught.value.issues
        assert issue.kind is IssueKind.SHORT_STOCK
        assert issue.path != ()
        messages.append(issue.message)
    assert messages[0] == messages[1]
    assert messages[0] == "This plan uses 2 of B0015 and the bench holds 1."
