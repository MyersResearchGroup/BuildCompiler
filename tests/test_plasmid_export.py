"""Write the plasmids a plan builds, and read them back."""

from pathlib import Path

import pytest
import sbol3
from sbol_utilities.convert import downgrade

from build_planner import BuildPlanner, Holding, Inventory, Plan
from build_planner.design import DesignComponent
from build_planner.kits import moclo
from build_planner.sbol import Reader, Writer, design_roots, read_sbol

KIT = moclo.CIDAR_MOCLO
PARTS = moclo.parts
FILES = Path(__file__).parent / "test_files"
NAMESPACE = "https://buildplanner.local/built"


def bench() -> Inventory:
    return Inventory(
        Holding(PARTS.R0040_pTet, 4),
        Holding(PARTS.R0010_pLacI, 4),
        Holding(PARTS.C0012m_laclI, 4),
        Holding(PARTS.C0040_tetR, 4),
        Holding(PARTS.E0040m_gfp, 4),
        Holding(PARTS.B0034, 8),
        Holding(PARTS.B0015, 4),
        Holding(PARTS.dva_backbone_core, 4),
    )


def canvas_designs() -> tuple[tuple[DesignComponent, ...], Reader]:
    source = read_sbol((FILES / "sbolcanvas_toggle.xml").read_text())
    reader = Reader(source.document)
    designs = tuple(reader.read_design(uri) for uri in design_roots(source.document))
    return designs, reader


def toggle_plans() -> tuple[tuple[Plan, ...], Reader]:
    designs, reader = canvas_designs()
    on_hand = bench()
    plans = tuple(
        BuildPlanner(KIT).plan(design, inventory=on_hand) for design in designs
    )
    return plans, reader


def only_product(plan: Plan):
    """The plasmid of a plan's single objective."""
    (objective,) = plan.objectives
    return plan.products[objective]


def test_a_built_plasmid_writes_valid_sbol3() -> None:
    plans, reader = toggle_plans()
    plasmid = only_product(plans[0])
    assert plasmid is not None
    writer = Writer(namespace=NAMESPACE, bindings=reader.bindings)
    exported = writer.write_design(plasmid)
    assert list(exported.document.validate()) == []
    record = exported.document.find(exported.objective_uri)
    assert isinstance(record, sbol3.Component)
    assert "https://identifiers.org/SO:0000988" in [str(item) for item in record.types]
    assert "https://identifiers.org/SO:0000637" in [str(role) for role in record.roles]


def test_a_written_plasmid_places_every_part_and_the_backbone() -> None:
    plans, reader = toggle_plans()
    plasmid = only_product(plans[0])
    assert plasmid is not None
    exported = Writer(namespace=NAMESPACE, bindings=reader.bindings).write_design(
        plasmid
    )
    record = exported.document.find(exported.objective_uri)
    assert isinstance(record, sbol3.Component)
    assert len(record.features) == len(plasmid.features)


def test_both_plasmids_share_one_document_and_one_copy_of_a_part() -> None:
    """Both units use B0034, which the document records once."""
    plans, reader = toggle_plans()
    plasmids = [only_product(plan) for plan in plans]
    assert all(plasmid is not None for plasmid in plasmids)
    writer = Writer(namespace=NAMESPACE, bindings=reader.bindings)
    exported = writer.write_designs(*[p for p in plasmids if p is not None])

    assert len(exported.objective_uris) == 2
    assert list(exported.document.validate()) == []
    shared = exported.bindings[PARTS.B0034].identity
    components = [
        obj for obj in exported.document.objects if isinstance(obj, sbol3.Component)
    ]
    assert sum(1 for obj in components if obj.identity == shared) == 1


def test_writing_nothing_is_refused() -> None:
    with pytest.raises(ValueError):
        Writer(namespace=NAMESPACE).write_designs()


def test_a_written_plasmid_reads_back_as_the_same_structure() -> None:
    plans, reader = toggle_plans()
    plasmid = only_product(plans[0])
    assert plasmid is not None
    exported = Writer(namespace=NAMESPACE, bindings=reader.bindings).write_design(
        plasmid
    )
    reread = Reader(exported.document).read_design(exported.objective_uri)

    assert sorted(
        (feature.part.name or "") for feature in reread.features if feature.part
    ) == sorted(
        (feature.part.name or "") for feature in plasmid.features if feature.part
    )


def test_a_built_plasmid_downgrades_for_a_canvas_round_trip() -> None:
    """SBOLCanvas reads SBOL 2, so a result it can reopen must downgrade."""
    plans, reader = toggle_plans()
    plasmid = only_product(plans[0])
    assert plasmid is not None
    exported = Writer(namespace=NAMESPACE, bindings=reader.bindings).write_design(
        plasmid
    )
    result = downgrade(exported.document.graph())
    assert result.report.warnings == []

    source = read_sbol(result.graph.serialize(format="xml"))
    assert source.upgraded
    assert len(design_roots(source.document)) == 1
