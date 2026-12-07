import sbol3
from lab.experiments.cloning.types import BSAI

from buildcompiler import sbol
from buildcompiler.design import (
    Circuit,
    Component,
    Composite,
    Implementation,
    Inventory,
    Occurrence,
    Part,
    PartKit,
    Plasmid,
    Stock,
    TranscriptionUnit,
)
from buildcompiler.kits import basic, moclo
from buildcompiler.planner import (
    BuildPlan,
    BuildPlanner,
    IssueKind,
    UnresolvedBuild,
)


def test_plan_reuses_an_objective_record_loaded_from_sbol():
    document = sbol3.Document()
    root = sbol3.Component("https://example.org/design", sbol3.SBO_DNA)
    record = sbol3.Implementation("https://example.org/record", built=root)
    stock = sbol3.Collection("https://example.org/stock", members=[record.identity])
    document.add([root, record, stock])
    reader = sbol.Reader(document)
    inventory = reader.read_inventory(stock.identity)
    objective = reader.read_design(root.identity)
    result = BuildPlanner(inventory).plan(objective)

    assert isinstance(result, BuildPlan)
    assert result.objective is objective
    assert result.kit is None
    assert result.protocols == ()
    (evidence,) = result.evidence
    assert evidence.component is objective
    assert evidence.path == ()
    assert evidence.implementations == inventory.implementations
    assert evidence.in_kit is False


def test_unresolved_plan_keeps_each_path_to_shared_evidence():
    part = Part(name="Part")
    known = Occurrence(component=part)
    missing: Occurrence[Component] = Occurrence(component=None)
    unit = TranscriptionUnit(parts=(known, missing))
    left = Occurrence(component=unit)
    right = Occurrence(component=unit)
    objective = Circuit(name="Design", transcription_units=(left, right))
    part_record = Implementation(component=part)
    other_record = Implementation(component=Circuit(name="Design"))
    kit = PartKit(name="Catalog", components=(part, objective))
    planner = BuildPlanner(Inventory((part_record, other_record), kits=(kit,)))

    result = planner.plan(objective)

    assert isinstance(result, UnresolvedBuild)
    assert result.objective is objective
    assert result.kit is kit
    assert [(issue.kind, issue.path) for issue in result.issues] == [
        (IssueKind.MISSING_OBJECTIVE_RECORD, ()),
        (IssueKind.MISSING_COMPONENT, (left, missing)),
        (IssueKind.MISSING_COMPONENT, (right, missing)),
    ]
    assert [(item.path, item.implementations) for item in result.evidence] == [
        ((), ()),
        ((left, known), (part_record,)),
        ((right, known), (part_record,)),
    ]
    assert all(item.in_kit for item in result.evidence)


def test_plan_assembles_nested_products_from_kit_parts():
    promoter = Part(name="Promoter")
    coding = Part(name="CDS")
    unit = TranscriptionUnit(
        name="Unit",
        parts=(Occurrence(component=promoter), Occurrence(component=coding)),
    )
    objective = Circuit(
        name="Design", transcription_units=(Occurrence(component=unit),)
    )
    level1 = Plasmid(name="Level1")
    level2 = Plasmid(name="Level2")
    kit = PartKit(name="Catalog", components=(promoter, coding, level1, level2))

    result = BuildPlanner(Inventory(kits=(kit,))).plan(objective)

    assert isinstance(result, BuildPlan)
    assert [entry.level for entry in result.protocols] == [1, 2]
    unit_plan, circuit_plan = result.protocols
    assert unit_plan.assembly is not None and circuit_plan.assembly is not None
    assert unit_plan.protocol.name == "Level 1 assembly of Unit"
    assert unit_plan.deck is not None and circuit_plan.deck is not None
    assert unit_plan.assembly.product.name == "Unit"
    assert unit_plan.assembly.backbone.name == "Level1"
    assert [part.name for part in unit_plan.assembly.parts] == ["Promoter", "CDS"]
    assert circuit_plan.assembly.product.name == "Design"
    assert circuit_plan.assembly.backbone.name == "Level2"
    assert [part.name for part in circuit_plan.assembly.parts] == ["Unit"]
    assert unit_plan.assembly.restriction_enzyme is BSAI
    assert [(item.path, item.in_kit) for item in result.evidence] == [
        ((objective.occurrences[0], unit.parts[0]), True),
        ((objective.occurrences[0], unit.parts[1]), True),
    ]


def test_plan_uses_a_vector_child_as_the_backbone():
    insert = Part(name="Insert")
    vector = Composite(
        name="Vector",
        roles=("https://identifiers.org/SO:0000755",),
    )
    decoy = Plasmid(name="Decoy")
    objective = Composite(
        name="Construct",
        children=(
            Occurrence(component=insert),
            Occurrence(component=vector),
        ),
    )
    kit = PartKit(name="Catalog", components=(insert, vector, decoy))

    result = BuildPlanner(Inventory(kits=(kit,))).plan(objective)

    assert isinstance(result, BuildPlan)
    (entry,) = result.protocols
    assert entry.level == 1
    assert entry.assembly is not None
    assert entry.assembly.backbone.name == "Vector"
    assert [part.name for part in entry.assembly.parts] == ["Insert"]


def test_plan_reuses_a_recorded_intermediate_and_a_shared_unit():
    promoter = Part(name="Promoter")
    unit = TranscriptionUnit(name="Unit", parts=(Occurrence(component=promoter),))
    objective = Circuit(
        name="Design",
        transcription_units=(Occurrence(component=unit), Occurrence(component=unit)),
    )
    vector = Plasmid(name="Vector")
    kit = PartKit(name="Catalog", components=(promoter, vector))

    recorded = BuildPlanner(
        Inventory((Implementation(component=unit),), kits=(kit,))
    ).plan(objective)
    shared = BuildPlanner(Inventory(kits=(kit,))).plan(objective)

    assert isinstance(recorded, BuildPlan)
    (entry,) = recorded.protocols
    assert entry.level == 1
    assert entry.assembly is not None
    assert [part.name for part in entry.assembly.parts] == ["Unit", "Unit"]
    assert isinstance(shared, BuildPlan)
    assert [item.level for item in shared.protocols] == [1, 2]
    assert shared.protocols[0].assembly is not None
    assert [part.name for part in shared.protocols[0].assembly.parts] == ["Promoter"]
    assert shared.protocols[1].assembly is not None
    assert [part.name for part in shared.protocols[1].assembly.parts] == [
        "Unit",
        "Unit",
    ]


def test_plan_stays_unresolved_without_a_usable_part_or_backbone():
    promoter = Part(name="Promoter")
    unit = TranscriptionUnit(name="Unit", parts=(Occurrence(component=promoter),))
    vector = Plasmid(name="Vector")
    missing_part = BuildPlanner(
        Inventory(kits=(PartKit(name="Catalog", components=(vector,)),))
    ).plan(unit)
    missing_backbone = BuildPlanner(
        Inventory(kits=(PartKit(name="Catalog", components=(promoter,)),))
    ).plan(unit)

    assert isinstance(missing_part, UnresolvedBuild)
    assert isinstance(missing_backbone, UnresolvedBuild)
    assert missing_part.issues[0].kind is IssueKind.MISSING_OBJECTIVE_RECORD
    assert missing_backbone.issues[0].kind is IssueKind.MISSING_OBJECTIVE_RECORD


def test_plan_builds_a_cidar_circuit_and_leaves_basic_unresolved():
    unit = TranscriptionUnit(
        name="Unit",
        parts=(
            Part.promoter("J23100"),
            Part.rbs("B0034"),
            Part.cds("E0040m_gfp"),
            Part.terminator("B0015"),
        ),
    )
    objective = Circuit(name="Objective", transcription_units=(unit,))
    basic_result = BuildPlanner(Inventory(kits=(basic.BASIC_SEVA,))).plan(objective)
    cidar_result = BuildPlanner(Inventory(kits=(moclo.CIDAR_MOCLO,))).plan(objective)
    either = BuildPlanner(Inventory(kits=(basic.BASIC_SEVA, moclo.CIDAR_MOCLO))).plan(
        objective
    )
    empty_fridge = BuildPlanner(Inventory(())).plan(objective)

    assert isinstance(basic_result, UnresolvedBuild)
    assert isinstance(empty_fridge, UnresolvedBuild)
    assert any(
        issue.kind is IssueKind.UNAVAILABLE_PART for issue in basic_result.issues
    )
    assert any(
        issue.kind is IssueKind.UNAVAILABLE_PART for issue in empty_fridge.issues
    )
    assert isinstance(cidar_result, BuildPlan)
    assert isinstance(either, BuildPlan)
    assert either.kit is moclo.CIDAR_MOCLO
    assert [entry.level for entry in cidar_result.protocols] == [1, 2]
    unit_plan, circuit_plan = cidar_result.protocols
    assert unit_plan.assembly is not None and circuit_plan.assembly is not None
    assert unit.promoter is not None and unit.promoter.name == "J23100"
    assert unit.promoter is not moclo.parts.J23100
    assert objective.transcription_units == (unit,)
    assert [part.name for part in unit_plan.assembly.parts] == [
        "J23100",
        "B0034",
        "E0040m_gfp",
        "B0015",
    ]
    assert circuit_plan.assembly.product.name == "Objective"
    assert [part.name for part in circuit_plan.assembly.parts] == ["Unit"]
    assert (
        unit_plan.assembly.backbone.identity != circuit_plan.assembly.backbone.identity
    )
    assert "SO:0000755" in unit_plan.assembly.backbone.roles[0]


def test_plan_builds_the_same_circuit_on_basic_and_moclo():
    unit = TranscriptionUnit(
        name="Unit",
        parts=(
            Part.promoter("J23100"),
            Part.rbs("B0034"),
            Part.cds("E0040m_gfp"),
            Part.terminator("B0015"),
        ),
    )
    objective = Circuit(name="Objective", transcription_units=(unit,))
    basic_plan = BuildPlanner(Inventory(kits=(basic.BASIC,))).plan(objective)
    moclo_plan = BuildPlanner(Inventory(kits=(moclo.CIDAR_MOCLO,))).plan(objective)

    assert isinstance(basic_plan, BuildPlan)
    assert isinstance(moclo_plan, BuildPlan)
    assert basic_plan.kit is basic.BASIC
    assert moclo_plan.kit is moclo.CIDAR_MOCLO
    assert [entry.level for entry in basic_plan.protocols] == [1, 2]
    assert [entry.level for entry in moclo_plan.protocols] == [1, 2]
    basic_unit = basic_plan.protocols[0].assembly
    moclo_unit = moclo_plan.protocols[0].assembly
    assert basic_unit is not None and moclo_unit is not None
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
    assert unit.promoter is not moclo.parts.J23100
    assert basic.parts.J23100 is not moclo.parts.J23100
    assert basic_unit.backbone.name == "BASIC_SEVA_15a.10"
    assert moclo_unit.backbone.roles
    assert "SO:0000755" in moclo_unit.backbone.roles[0]
    assert basic_unit.backbone.identity != moclo_unit.backbone.identity


def test_plan_limits_each_placement_to_the_stock_on_hand():
    terminator = Part.terminator("B0015")
    gfp = TranscriptionUnit(
        name="GFP",
        parts=(
            Part.promoter("J23100"),
            Part.rbs("B0034"),
            Part.cds("E0040m_gfp"),
            terminator,
        ),
    )
    rfp = TranscriptionUnit(
        name="RFP",
        parts=(
            Part.promoter("J23106"),
            Part.rbs("B0032"),
            Part.cds("E1010m_rfp"),
            terminator,
        ),
    )
    circuit = Circuit(name="Objective", transcription_units=(gfp, rfp))
    kit = moclo.CIDAR_MOCLO
    stock = Stock(component=moclo.parts.B0015, amount=1)

    short = BuildPlanner(Inventory(kits=(kit,), stocks=(stock,))).plan(circuit)
    covered = BuildPlanner(
        Inventory(kits=(kit,), stocks=(Stock(component=moclo.parts.B0015, amount=2),))
    ).plan(circuit)
    uncounted = BuildPlanner(Inventory(kits=(kit,))).plan(circuit)

    assert isinstance(short, UnresolvedBuild)
    assert any(
        issue.kind is IssueKind.UNAVAILABLE_PART and "B0015" in issue.message
        for issue in short.issues
    )
    assert isinstance(covered, BuildPlan)
    assert isinstance(uncounted, BuildPlan)
    assert [entry.level for entry in covered.protocols] == [1, 1, 2]
