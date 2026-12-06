import sbol3

from buildcompiler import sbol
from buildcompiler.design import (
    Circuit,
    Component,
    Implementation,
    Inventory,
    Occurrence,
    Part,
    PartKit,
    TranscriptionUnit,
)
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
    kit = PartKit(name="Catalog", components=())

    result = BuildPlanner(inventory).plan(objective, kit)

    assert isinstance(result, BuildPlan)
    assert result.objective is objective
    assert result.kit is kit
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
    planner = BuildPlanner(Inventory((part_record, other_record)))
    kit = PartKit(name="Catalog", components=(part, objective))

    result = planner.plan(objective, kit)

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
