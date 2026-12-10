import pytest
import sbol3

from build_planner import IssueKind, sbol
from build_planner.catalog import PartKit
from build_planner.design import (
    Circuit,
    Definition,
    Feature,
    Part,
    Plasmid,
    TranscriptionUnit,
)
from build_planner.inventory import CompetentCells, Holding, Inventory
from build_planner.kits import basic, moclo
from build_planner.planner import BuildPlanner, Plan, PlanError


def _unit(*parts: Part, name: str = "Unit") -> TranscriptionUnit:
    return TranscriptionUnit(name, *parts)


def test_plan_reuses_an_objective_record_loaded_from_sbol():
    document = sbol3.Document()
    root = sbol3.Component("https://example.org/design", sbol3.SBO_DNA)
    record = sbol3.Implementation("https://example.org/record", built=root)
    stock = sbol3.Collection("https://example.org/stock", members=[record.identity])
    document.add([root, record, stock])
    inventory = sbol.Reader(document).read_inventory(stock.identity)
    objective = sbol.Reader(document).read_design(root.identity)
    result = BuildPlanner().plan(objective, inventory=inventory)

    assert result.objectives == (objective,)
    assert result.catalog is None
    assert result.assemblies == ()
    assert inventory.holdings[0].item is not objective
    assert inventory.holdings[0].item.identity == objective.identity
    assert inventory.holdings[0].identity == record.identity


def test_concrete_part_matches_stock_by_full_uri():
    uri = "https://example.org/required/Part"
    requested = Part(name="Part", identity=uri)
    member = Part(name="Part", identity=uri)
    decoy = Part(name="Part", identity="https://example.org/other/Part")
    vector = Plasmid(name="Vector")
    objective = _unit(requested)
    kit = PartKit(
        name="Catalog",
        components=(decoy, member, vector),
        acceptors=(vector,),
    )
    planner = BuildPlanner(kit)

    (entry,) = planner.plan(objective, inventory=Inventory.entire(kit)).assemblies
    assert entry.parts == (requested,)
    with pytest.raises(PlanError) as missing:
        planner.plan(objective, inventory=Inventory(Holding(decoy), Holding(vector)))
    assert [issue.kind for issue in missing.value.issues] == [IssueKind.MISSING_PART]
    with pytest.raises(PlanError) as depleted:
        planner.plan(objective, inventory=Inventory.entire(kit, Holding(requested, 0)))
    assert [issue.kind for issue in depleted.value.issues] == [IssueKind.SHORT_STOCK]


@pytest.mark.parametrize("counted", [False, True])
def test_a_named_catalog_leaf_cannot_replace_a_composite(counted: bool):
    part = Part(name="Part")
    unit = _unit(part)
    namesake = Part(name=unit.name)
    vector = Plasmid(name="Vector")
    kit = PartKit(
        name="Catalog", components=(part, namesake, vector), acceptors=(vector,)
    )
    overrides = (Holding(unit, 0),) if counted else ()
    bench = Inventory.entire(kit, *overrides)
    plan = BuildPlanner(kit).plan(Circuit("Design", unit), inventory=bench)

    first, second = plan.assemblies
    assert first.product is unit
    assert second.parts == (unit,)


def test_unresolved_plan_reports_each_path_to_a_missing_child():
    known_part = Part(name="Part")
    known = Feature(part=known_part)
    missing = Feature(part=None, ref="https://example.org/missing")
    unit = TranscriptionUnit("Unit", known, missing)
    left = Feature(part=unit)
    right = Feature(part=unit)
    objective = Circuit("Design", left, right)

    with pytest.raises(PlanError) as caught:
        BuildPlanner().plan(objective, inventory=Inventory(Holding(known_part)))

    assert [(issue.kind, issue.path) for issue in caught.value.issues] == [
        (IssueKind.MISSING_COMPONENT, (left, missing)),
        (IssueKind.MISSING_COMPONENT, (right, missing)),
    ]


def test_plan_assembles_nested_products_from_kit_parts():
    promoter = Part(name="Promoter")
    coding = Part(name="CDS")
    unit = _unit(promoter, coding)
    objective = Circuit("Design", unit)
    level1 = Plasmid(name="Level1")
    level2 = Plasmid(name="Level2")
    kit = PartKit(
        name="Catalog",
        components=(promoter, coding, level1, level2),
        acceptors=(level1, level2),
    )
    result = BuildPlanner(kit).plan(objective, inventory=Inventory.entire(kit))

    assert [item.level for item in result.assemblies] == [1, 2]
    unit_plan, circuit_plan = result.assemblies
    assert unit_plan.product.name == "Unit"
    assert unit_plan.backbone is level1
    assert unit_plan.parts == (promoter, coding)
    assert circuit_plan.product is objective
    assert circuit_plan.backbone is level2
    assert circuit_plan.parts == (unit,)
    assert result.at(1) == (unit_plan,)


def test_plan_uses_a_vector_child_as_the_backbone():
    insert = Part(name="Insert")
    vector = Definition(name="Vector", roles=("https://identifiers.org/SO:0000755",))
    decoy = Plasmid(name="Decoy")
    objective = TranscriptionUnit(
        "Construct", Feature(part=insert), Feature(part=vector)
    )
    kit = PartKit(
        name="Catalog",
        components=(insert, vector, decoy),
        acceptors=(decoy,),
    )

    result = BuildPlanner(kit).plan(objective, inventory=Inventory.entire(kit))

    (entry,) = result.assemblies
    assert entry.level == 1
    assert entry.backbone is vector
    assert entry.parts == (insert,)


def test_plan_reuses_a_recorded_intermediate_and_a_shared_unit():
    promoter = Part(name="Promoter")
    unit = _unit(promoter)
    objective = Circuit("Design", unit, unit)
    vector = Plasmid(name="Vector")
    kit = PartKit(name="Catalog", components=(promoter, vector), acceptors=(vector,))
    recorded = BuildPlanner(kit).plan(
        objective, inventory=Inventory.entire(kit, Holding(unit, 2))
    )
    shared = BuildPlanner(kit).plan(objective, inventory=Inventory.entire(kit))

    (entry,) = recorded.assemblies
    assert entry.level == 1
    assert entry.parts == (unit, unit)
    assert [item.level for item in shared.assemblies] == [1, 2]
    assert shared.assemblies[0].parts == (promoter,)
    assert shared.assemblies[1].parts == (unit, unit)


def test_plan_reports_a_missing_part_or_backbone():
    promoter = Part(name="Promoter")
    unit = _unit(promoter, name="Unit")
    vector = Plasmid(name="Vector")
    missing_part = PartKit(name="Catalog", components=(vector,), acceptors=(vector,))
    missing_backbone = PartKit(name="Catalog", components=(promoter,))
    with pytest.raises(PlanError) as missing:
        BuildPlanner(missing_part).plan(unit, inventory=Inventory.entire(missing_part))
    with pytest.raises(PlanError) as backbone:
        BuildPlanner(missing_backbone).plan(
            unit, inventory=Inventory.entire(missing_backbone)
        )

    assert missing.value.issues[0].kind is IssueKind.MISSING_PART
    assert backbone.value.issues[0].kind is IssueKind.MISSING_BACKBONE


def test_plan_builds_a_cidar_circuit_and_leaves_basic_unresolved():
    unit = _unit(
        Part.promoter("J23100"),
        Part.rbs("B0034"),
        Part.cds("E0040m_gfp"),
        Part.terminator("B0015"),
    )
    objective = Circuit("Objective", unit)
    with pytest.raises(PlanError) as basic_error:
        BuildPlanner(basic.BASIC_SEVA).plan(
            objective, inventory=Inventory.entire(basic.BASIC_SEVA)
        )
    cidar_result = BuildPlanner(moclo.CIDAR_MOCLO).plan(
        objective, inventory=Inventory.entire(moclo.CIDAR_MOCLO)
    )
    either = BuildPlanner(basic.BASIC_SEVA, moclo.CIDAR_MOCLO).plan(
        objective, inventory=Inventory.entire(moclo.CIDAR_MOCLO)
    )
    with pytest.raises(PlanError) as empty:
        BuildPlanner().plan(objective, inventory=Inventory())

    assert any(
        issue.kind is IssueKind.MISSING_PART for issue in basic_error.value.issues
    )
    assert any(issue.kind is IssueKind.MISSING_PART for issue in empty.value.issues)
    assert either.catalog is moclo.CIDAR_MOCLO
    assert [entry.level for entry in cidar_result.assemblies] == [1, 2]
    unit_plan, circuit_plan = cidar_result.assemblies
    assert unit.promoter is not None and unit.promoter.name == "J23100"
    assert unit.promoter is not moclo.parts.J23100
    assert unit_plan.parts[0] is moclo.parts.J23100
    assert [part.name for part in unit_plan.parts] == [
        "J23100",
        "B0034",
        "E0040m_gfp",
        "B0015",
    ]
    assert circuit_plan.product.name == "Objective"
    assert circuit_plan.parts == (unit,)
    assert unit_plan.backbone is moclo.parts.dva_backbone_core
    assert circuit_plan.backbone is moclo.parts.dvk_backbone_core


def test_plan_builds_the_same_circuit_on_basic_and_moclo():
    unit = _unit(
        Part.promoter("J23100"),
        Part.rbs("B0034"),
        Part.cds("E0040m_gfp"),
        Part.terminator("B0015"),
    )
    objective = Circuit("Objective", unit)
    basic_plan = BuildPlanner(basic.BASIC).plan(
        objective, inventory=Inventory.entire(basic.BASIC)
    )
    moclo_plan = BuildPlanner(moclo.CIDAR_MOCLO).plan(
        objective, inventory=Inventory.entire(moclo.CIDAR_MOCLO)
    )

    assert basic_plan.catalog is basic.BASIC
    assert moclo_plan.catalog is moclo.CIDAR_MOCLO
    assert [entry.level for entry in basic_plan.assemblies] == [1, 2]
    assert [entry.level for entry in moclo_plan.assemblies] == [1, 2]
    basic_unit = basic_plan.assemblies[0]
    moclo_unit = moclo_plan.assemblies[0]
    assert [part.name for part in basic_unit.parts] == [
        part.name for part in moclo_unit.parts
    ]
    assert [part.name for part in basic_unit.parts] == [
        "J23100",
        "B0034",
        "E0040m_gfp",
        "B0015",
    ]
    assert unit.promoter is not None
    assert unit.promoter is not basic.parts.J23100
    assert basic_unit.parts[0] is basic.parts.J23100
    assert moclo_unit.parts[0] is moclo.parts.J23100
    assert basic.parts.J23100 is not moclo.parts.J23100
    assert basic_unit.backbone.name == "BASIC_SEVA_15a.10"
    assert moclo_unit.backbone is moclo.parts.dva_backbone_core


def test_plan_limits_each_placement_to_the_stock_on_hand():
    terminator = Part.terminator("B0015")
    gfp = _unit(
        Part.promoter("J23100"),
        Part.rbs("B0034"),
        Part.cds("E0040m_gfp"),
        terminator,
        name="GFP",
    )
    rfp = _unit(
        Part.promoter("J23106"),
        Part.rbs("B0032"),
        Part.cds("E1010m_rfp"),
        terminator,
        name="RFP",
    )
    circuit = Circuit("Objective", gfp, rfp)
    kit = moclo.CIDAR_MOCLO

    with pytest.raises(PlanError) as short:
        BuildPlanner(kit).plan(
            circuit, inventory=Inventory.entire(kit, Holding(moclo.parts.B0015, 1))
        )
    covered = BuildPlanner(kit).plan(
        circuit, inventory=Inventory.entire(kit, Holding(moclo.parts.B0015, 2))
    )
    uncounted = BuildPlanner(kit).plan(circuit, inventory=Inventory.entire(kit))

    assert any(
        issue.kind is IssueKind.SHORT_STOCK and "B0015" in issue.message
        for issue in short.value.issues
    )
    assert [entry.level for entry in covered.assemblies] == [1, 1, 2]
    assert [entry.level for entry in uncounted.assemblies] == [1, 1, 2]


def test_competent_cells_do_not_change_the_assembly_plan():
    unit = _unit(Part.promoter("J23100"), name="Unit")
    kit = basic.BASIC
    bench = Inventory.entire(kit)
    with_cells = Inventory.entire(
        kit,
        cells=(
            CompetentCells(basic.BASIC_SEVA_15a_10, strain="NEB Stable", amount=10),
        ),
    )
    plain = BuildPlanner(kit).plan(unit, inventory=bench)
    cells = BuildPlanner(kit).plan(unit, inventory=with_cells)

    assert with_cells.cells[0].strain == "NEB Stable"
    assert [(item.level, item.parts, item.backbone) for item in plain.assemblies] == [
        (item.level, item.parts, item.backbone) for item in cells.assemblies
    ]


def test_a_holding_of_a_unit_suppresses_that_assembly():
    terminator = Part.terminator("B0015")
    gfp = _unit(
        Part.promoter("J23100"),
        Part.rbs("B0034"),
        Part.cds("E0040m_gfp"),
        terminator,
        name="GFP",
    )
    rfp = _unit(
        Part.promoter("J23106"),
        Part.rbs("B0032"),
        Part.cds("E1010m_rfp"),
        terminator,
        name="RFP",
    )
    circuit = Circuit("Objective", gfp, rfp)
    plan = BuildPlanner(moclo.CIDAR_MOCLO).plan(
        circuit, inventory=Inventory.entire(moclo.CIDAR_MOCLO, Holding(gfp, 1))
    )

    assert [item.product.name for item in plan.assemblies] == ["RFP", "Objective"]
    assert gfp not in [item.product for item in plan.assemblies]


def _reporter_circuit() -> Circuit:
    return Circuit(
        "Objective",
        _unit(
            Part.promoter("J23100"),
            Part.rbs("B0034"),
            Part.cds("E0040m_gfp"),
            Part.terminator("B0015"),
        ),
    )


def _markers(plan: Plan) -> list[str | None]:
    kit = plan.catalog
    assert kit is not None
    return [kit.resistances.get(entry.backbone) for entry in plan.assemblies]


def test_consecutive_levels_select_on_different_antibiotics():
    objective = _reporter_circuit()
    for kit in (basic.BASIC, moclo.CIDAR_MOCLO):
        plan = BuildPlanner(kit).plan(objective, inventory=Inventory.entire(kit))
        markers = _markers(plan)

        assert markers == ["ampicillin", "kanamycin"]
        assert len(set(markers)) == len(markers)


def test_a_requested_marker_chooses_the_acceptor():
    objective = _reporter_circuit()
    plan = BuildPlanner(basic.BASIC).plan(
        objective,
        inventory=Inventory.entire(basic.BASIC),
        selection=("kanamycin", "gentamicin"),
    )

    assert _markers(plan) == ["kanamycin", "gentamicin"]


def test_an_unstocked_marker_reports_what_was_wanted():
    objective = _reporter_circuit()
    kanamycin = tuple(
        item
        for item, marker in basic.BASIC.resistances.items()
        if marker == "kanamycin"
    )
    inventory = Inventory.entire(basic.BASIC)
    without = Inventory(
        *(holding for holding in inventory.holdings if holding.item not in kanamycin)
    )
    with pytest.raises(PlanError) as error:
        BuildPlanner(basic.BASIC).plan(
            objective, inventory=without, selection=("kanamycin", None)
        )

    issue = error.value.issues[0]
    assert issue.kind is IssueKind.MISSING_BACKBONE
    assert "kanamycin" in issue.message


def test_a_kit_without_resistances_keeps_the_positional_acceptor():
    promoter = Part.promoter("Promoter")
    unit = _unit(promoter, name="Unit")
    first, second = Plasmid(name="First"), Plasmid(name="Second")
    kit = PartKit(
        name="Catalog",
        components=(promoter, first, second),
        acceptors=(first, second),
    )
    plan = BuildPlanner(kit).plan(unit, inventory=Inventory.entire(kit))

    assert plan.assemblies[0].backbone is first


def test_plan_realizes_an_abstract_design_without_a_separate_call():
    """An abstract design is planned by plan() alone.

    Naming the part and its role is how a canvas describes a design, so the
    planner asks the catalog which member supplies it rather than requiring
    the caller to realize the design first.
    """
    objective = _unit(
        Part.promoter("pTet"),
        Part.rbs("RBS"),
        Part.cds("LacI_CDS"),
        Part.terminator("Ter"),
        name="pTet_TU",
    )
    bench = Inventory(
        Holding(moclo.parts.R0040_pTet, 4),
        Holding(moclo.parts.B0034, 4),
        Holding(moclo.parts.C0012m_lacI, 4),
        Holding(moclo.parts.B0015, 4),
        Holding(moclo.parts.dva_backbone_core, 4),
    )
    plan = BuildPlanner(moclo.CIDAR_MOCLO).plan(objective, inventory=bench)

    assert plan.objectives == (objective,)
    assert {choice.requested.name: choice.member.name for choice in plan.choices} == {
        "pTet": "R0040_pTet",
        "RBS": "B0034",
        "LacI_CDS": "C0012m_lacI",
        "Ter": "B0015",
    }
    (entry,) = plan.assemblies
    assert [part.name for part in entry.parts] == [
        "R0040_pTet",
        "B0034",
        "C0012m_lacI",
        "B0015",
    ]


def test_plan_reports_a_bench_too_thin_for_two_abstract_designs():
    """One bench is spent once across the whole design."""
    objective = Circuit(
        "Toggle",
        _unit(Part.promoter("pTet"), Part.rbs("RBS"), name="first"),
        _unit(Part.promoter("pLac"), Part.rbs("RBS"), name="second"),
    )
    bench = Inventory(
        Holding(moclo.parts.R0040_pTet, 4),
        Holding(moclo.parts.R0010_pLacI, 4),
        Holding(moclo.parts.B0034, 1),
        Holding(moclo.parts.dva_backbone_core, 4),
    )
    with pytest.raises(PlanError) as thin:
        BuildPlanner(moclo.CIDAR_MOCLO).plan(objective, inventory=bench)

    assert [issue.kind for issue in thin.value.issues] == [IssueKind.SHORT_STOCK]
    assert "uses 2 of RBS" in thin.value.issues[0].message


def test_plan_does_not_substitute_a_part_the_catalog_defines():
    """A design naming a member by URI is asking for that member."""
    uri = "https://example.org/required/Part"
    requested = Part(name="Part", identity=uri)
    member = Part(name="Part", identity=uri)
    twin = Part(name="Part", identity="https://example.org/other/Part")
    vector = Plasmid(name="Vector")
    kit = PartKit(
        name="Catalog",
        components=(twin, member, vector),
        acceptors=(vector,),
        display_names={twin: ("Part",), member: ("Part",)},
    )
    planner = BuildPlanner(kit)

    with pytest.raises(PlanError) as missing:
        planner.plan(
            _unit(requested), inventory=Inventory(Holding(twin), Holding(vector))
        )
    assert [issue.kind for issue in missing.value.issues] == [IssueKind.MISSING_PART]


def test_a_circuit_beyond_the_standard_s_positions_is_refused() -> None:
    """CIDAR MoClo joins four units, and a fifth has no sites to occupy.

    The kit supplies promoters opening at A, E, F and G and terminators
    closing at E, F, G and H, so a fifth unit has no span. Reporting that
    beats building a sequence whose junctions are guessed.
    """
    parts = moclo.parts
    unit = _unit(parts.R0040_pTet, parts.B0034, parts.E0040m_gfp, parts.B0015)
    bench = Inventory(
        Holding(parts.R0040_pTet, 20),
        Holding(parts.B0034, 20),
        Holding(parts.E0040m_gfp, 20),
        Holding(parts.B0015, 20),
        Holding(parts.dva_backbone_core, 20),
        Holding(parts.dvk_backbone_core, 20),
    )
    planner = BuildPlanner(moclo.CIDAR_MOCLO)
    four = Circuit("Four", *(_unit(*unit.parts, name=f"U{n}") for n in range(4)))
    assert len(planner.plan(four, inventory=bench).assemblies) == 5

    five = Circuit("Five", *(_unit(*unit.parts, name=f"U{n}") for n in range(5)))
    with pytest.raises(PlanError) as refused:
        planner.plan(five, inventory=bench)
    assert [issue.kind for issue in refused.value.issues] == [IssueKind.NO_SPAN]
