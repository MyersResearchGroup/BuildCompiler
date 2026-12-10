"""Realize an abstract design against a kit and a bench."""

from pathlib import Path

from build_planner import (
    BuildPlanner,
    Circuit,
    Holding,
    Inventory,
    IssueKind,
    Part,
    Role,
    TranscriptionUnit,
    resolve,
    resolve_all,
)
from build_planner.design import DesignComponent, Order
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
    return bench(
        R0040_pTet=4,
        R0010_pLacI=4,
        C0012m_laclI=4,
        C0040_tetR=4,
        E0040m_gfp=4,
        B0015=4,
        dva_backbone_core=4,
        **amounts,
    )


def canvas_designs(name: str) -> dict[str, DesignComponent]:
    source = read_sbol((FILES / name).read_text())
    reader = Reader(source.document)
    designs = (reader.read_design(uri) for uri in design_roots(source.document))
    return {(design.name or "").strip(): design for design in designs}


def unit(*parts: Part) -> TranscriptionUnit:
    return TranscriptionUnit("unit", *parts)


def test_a_named_part_takes_the_member_that_name_identifies() -> None:
    design = unit(Part("pTet", Role.PROMOTER), Part("GFP", Role.CDS))
    outcome = resolve(design, KIT, stocked(B0034=4))
    assert outcome.resolved
    assert [choice.member for choice in outcome.choices] == [
        PARTS.R0040_pTet,
        PARTS.E0040m_gfp,
    ]
    assert all(choice.named for choice in outcome.choices)


def test_a_part_named_for_its_role_takes_the_role() -> None:
    """A design that says only "RBS" names no part, so its role resolves it."""
    design = unit(Part("RBS", Role.RBS))
    outcome = resolve(design, KIT, stocked(B0034=4))
    (choice,) = outcome.choices
    assert choice.member is PARTS.B0034
    assert not choice.named


def test_alternatives_are_recorded_for_review() -> None:
    design = unit(Part("RBS", Role.RBS))
    outcome = resolve(design, KIT, stocked(B0032=4, B0034=4, BCD2=4))
    (choice,) = outcome.choices
    assert set(choice.alternatives) | {choice.member} == {
        PARTS.B0032,
        PARTS.B0034,
        PARTS.BCD2,
    }
    assert outcome.undetermined == (choice,)


def test_a_determined_choice_needs_no_review() -> None:
    """Two promoters are held, but the design names which one it wants."""
    design = unit(Part("pTet", Role.PROMOTER))
    outcome = resolve(design, KIT, stocked())
    assert [choice.member for choice in outcome.choices] == [PARTS.R0040_pTet]
    assert outcome.undetermined == ()


def test_strict_refuses_a_choice_the_design_does_not_make() -> None:
    design = unit(Part("RBS", Role.RBS))
    outcome = resolve(design, KIT, stocked(B0032=4, B0034=4), strict=True)
    assert not outcome.resolved
    (issue,) = outcome.issues
    assert issue.kind is IssueKind.AMBIGUOUS_PART
    assert "B0032" in issue.message and "B0034" in issue.message


def test_strict_allows_a_choice_the_bench_makes() -> None:
    design = unit(Part("RBS", Role.RBS))
    assert resolve(design, KIT, stocked(B0034=4), strict=True).resolved


def test_two_sites_sharing_one_holding_take_different_members() -> None:
    """One of each is enough for two sites, but only if they take one each."""
    design = unit(Part("RBS", Role.RBS), Part("RBS", Role.RBS))
    outcome = resolve(design, KIT, stocked(B0032=1, B0034=1))
    assert outcome.resolved
    chosen = {choice.member for choice in outcome.choices}
    assert chosen == {PARTS.B0032, PARTS.B0034}


def test_one_part_placed_twice_is_one_choice() -> None:
    """A design element is one part, however many times it is placed."""
    shared = Part("RBS", Role.RBS)
    design = Circuit("circuit", unit(shared), unit(shared))
    outcome = resolve(design, KIT, stocked(B0034=4))
    (choice,) = outcome.choices
    assert choice.uses == 2


def test_a_part_no_member_supplies_is_refused() -> None:
    design = unit(Part("pTet", Role.PROMOTER), Part("RBS", Role.RBS))
    outcome = resolve(design, KIT, stocked())
    (issue,) = outcome.issues
    assert issue.kind is IssueKind.MISSING_PART
    assert "RBS" in issue.message


def test_sites_asking_the_same_question_are_reported_once() -> None:
    design = unit(Part("RBS", Role.RBS), Part("RBS", Role.RBS))
    outcome = resolve(design, KIT, stocked())
    (issue,) = outcome.issues
    assert "draws it 2 times" in issue.message


def test_a_bench_too_thin_names_what_runs_out() -> None:
    design = unit(Part("RBS", Role.RBS), Part("RBS", Role.RBS))
    outcome = resolve(design, KIT, stocked(B0034=1))
    (issue,) = outcome.issues
    assert issue.kind is IssueKind.SHORT_STOCK
    assert issue.message == (
        "This build needs 2 of RBS and the bench holds 1 between B0034."
    )


def test_a_part_the_kit_defines_is_left_alone() -> None:
    design = unit(PARTS.J23100, PARTS.B0034)
    outcome = resolve(design, KIT, stocked(J23100=4, B0034=4))
    assert outcome.choices == ()
    assert outcome.design is design


def test_resolving_keeps_the_design_in_order() -> None:
    design = unit(
        Part("pTet", Role.PROMOTER),
        Part("RBS", Role.RBS),
        Part("GFP", Role.CDS),
        Part("Ter", Role.TERMINATOR),
    )
    outcome = resolve(design, KIT, stocked(B0034=4))
    assert outcome.design.order is Order.SPECIFIED
    assert [feature.part.name for feature in outcome.design.features] == [  # type: ignore[union-attr]
        "R0040_pTet",
        "B0034",
        "E0040m_gfp",
        "B0015",
    ]


def test_resolving_keeps_what_the_document_said() -> None:
    design = canvas_designs("sbolcanvas_toggle.xml")["pTet_TU"]
    outcome = resolve(design, KIT, stocked(B0034=4))
    assert outcome.design.identity == design.identity
    assert outcome.design.name == design.name
    assert type(outcome.design) is type(design)


def test_a_canvas_design_resolves_and_plans() -> None:
    """The whole path: SBOL 2 from a canvas, then parts, then assemblies."""
    designs = canvas_designs("sbolcanvas_toggle.xml")
    inventory = stocked(B0034=8)
    for name in ("pTet_TU", "pLac_TU"):
        outcome = resolve(designs[name], KIT, inventory)
        assert outcome.resolved, outcome.issues
        plan = BuildPlanner(KIT).plan(outcome.design, inventory)
        (assembly,) = plan.assemblies
        assert assembly.level == 1
        assert assembly.backbone is PARTS.dva_backbone_core

    toggle = resolve(designs["pTet_TU"], KIT, inventory)
    assert sorted(choice.member.name or "" for choice in toggle.choices) == [
        "B0015",
        "B0034",
        "C0012m_laclI",
        "R0040_pTet",
    ]


def test_resolving_twice_decides_the_same_way() -> None:
    """A plan a reviewer can check is a plan that does not drift."""
    design = canvas_designs("sbolcanvas_toggle.xml")["pLac_TU"]
    inventory = stocked(B0032=4, B0034=4, BCD2=4)
    first = resolve(design, KIT, inventory)
    second = resolve(design, KIT, inventory)
    assert [choice.member for choice in first.choices] == [
        choice.member for choice in second.choices
    ]


def test_designs_built_together_share_one_bench() -> None:
    """Either unit alone fits on one B0034; the two of them do not."""
    designs = canvas_designs("sbolcanvas_toggle.xml")
    thin = stocked(B0034=1)
    assert resolve(designs["pTet_TU"], KIT, thin).resolved
    assert resolve(designs["pLac_TU"], KIT, thin).resolved is False

    together = resolve_all(designs.values(), KIT, thin)
    assert not together.resolved
    (issue,) = together.issues
    assert issue.kind is IssueKind.SHORT_STOCK


def test_designs_built_together_spend_each_holding_once() -> None:
    """The toggle draws three ribosome binding sites across its two units."""
    designs = canvas_designs("sbolcanvas_toggle.xml")
    enough = resolve_all(designs.values(), KIT, stocked(B0034=3))
    assert enough.resolved, enough.issues
    assert len(enough.designs) == 2
    assert (
        sum(choice.uses for choice in enough.choices if choice.member is PARTS.B0034)
        == 3
    )

    assert not resolve_all(designs.values(), KIT, stocked(B0034=2)).resolved


def test_one_part_shared_across_designs_is_one_choice() -> None:
    """Two designs placing one part object make one decision about it."""
    shared = Part("RBS", Role.RBS)
    build = resolve_all((unit(shared), unit(shared)), KIT, stocked(B0034=4))
    (choice,) = build.choices
    assert choice.uses == 2


def test_resolving_no_designs_decides_nothing() -> None:
    build = resolve_all((), KIT, stocked())
    assert build.designs == ()
    assert build.resolved
