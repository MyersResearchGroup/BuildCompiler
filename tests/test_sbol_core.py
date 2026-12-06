import json
from dataclasses import asdict
from pathlib import Path

import pytest
import sbol2

from buildcompiler import KitIndex, index_collections, reconstruct_design, trace_process
from buildcompiler.design import ComponentOccurrence
from buildcompiler.provenance import ActivityRecord, ImplementationRecord, ModuleRecord

FIXTURES = Path(__file__).parent / "test_files"


def load(filename: str) -> sbol2.Document:
    document = sbol2.Document()
    document.read(FIXTURES / filename)
    return document


@pytest.fixture(scope="module")
def kit() -> KitIndex:
    return index_collections(
        load("CIDARMoCloParts_collection.xml"),
        load("CIDARMoCloPlasmidsKit_collection.xml"),
        load("impl_test_collection.xml"),
    )


def test_kit_joins_exports_by_identity(kit: KitIndex):
    assert len(kit.collections) == 3
    assert len(kit.definitions) == 109
    assert len(kit.implementations) == 35
    assert kit.unresolved == ()
    for implementation in kit.implementations.values():
        assert implementation.built is not None
        assert implementation in kit.definitions[implementation.built].implementations
    assert len(json.loads(json.dumps(asdict(kit)))["implementations"]) == 35


def test_selected_collection_preserves_missing_members_and_excludes_other_kits():
    first = sbol2.Document()
    second = sbol2.Document()
    outer = sbol2.Collection("outer")
    nested = sbol2.Collection("nested")
    other = sbol2.Collection("other")
    part = sbol2.ComponentDefinition("part")
    same_label = sbol2.ComponentDefinition("different_part")
    same_label.name = part.displayId
    missing = "https://example.org/missing"
    outer.members = [nested.identity, missing]
    nested.members = [outer.identity, part.identity]
    other.members = [same_label.identity]
    first.add(outer)
    for obj in (nested, other, part, same_label):
        second.add(obj)

    result = index_collections(first, second, collection_identities=[outer.identity])

    assert set(result.collections) == {outer.identity, nested.identity}
    assert set(result.definitions) == {part.identity}
    assert result.definitions[part.identity].implementations == ()
    assert result.unresolved == (missing,)
    matches = result.match_definitions((part.identity, same_label.identity))
    assert matches[part.identity].definition is result.definitions[part.identity]
    assert matches[same_label.identity].definition is None
    with pytest.raises(ValueError, match="collection not found"):
        index_collections(first, second, collection_identities=[missing])


def test_archived_design_reconstructs_order_and_kit_records(kit: KitIndex):
    document = load("moclo_parts_circuit.xml")
    before = document.writeString()

    result = reconstruct_design(document)
    matches = kit.match_definitions(result.referenced_definitions)

    target = result.root_uri
    assert target is not None
    root = result.definitions[target]
    parts: list[str] = []
    for item in root.components:
        definition = item.definition
        assert definition is not None
        parts.append(definition)
    assert [result.definitions[uri].display_id for uri in parts] == [
        "J23100",
        "B0034",
        "E0030_yfp",
        "B0015",
    ]
    assert root.order == "specified"
    assert set(parts) == set(matches)
    for uri in parts:
        match = matches[uri]
        assert match.definition is kit.definitions[uri]
        assert match.containing_definitions
        assert all(
            uri in container.contains for container in match.containing_definitions
        )
    assert any(
        container.implementations
        for uri in parts
        for container in matches[uri].containing_definitions
    )
    assert result.unresolved == ()
    assert document.writeString() == before


def test_nested_design_and_combinatorial_declarations(kit: KitIndex):
    nested = reconstruct_design(load("ExampleLvl2_design.xml"))
    target = nested.root_uri
    assert target is not None
    root = nested.definitions[target]
    assert len(root.components) == 2
    for item in root.components:
        definition = item.definition
        assert definition is not None
        assert len(nested.definitions[definition].components) > 1

    document = load("combinatorial_1.xml")
    derivation = next(iter(document.combinatorialderivations))
    result = reconstruct_design(document, derivation.identity)

    assert result.identity == derivation.identity
    assert result.root_uri == derivation.masterTemplate
    recorded = result.derivations[derivation.identity]
    variable = next(iter(derivation.variableComponents))
    assert recorded.variables[variable.identity].component == variable.variable
    assert recorded.variables[variable.identity].variants == tuple(
        sorted(variable.variants)
    )
    matches = kit.match_definitions(result.referenced_definitions)
    assert all(matches[uri].definition is not None for uri in variable.variants)


def test_design_preserves_repeated_occurrences_and_reports_unknown_order():
    document = sbol2.Document()
    design = sbol2.ComponentDefinition("design")
    first = design.components.create("a")
    second = design.components.create("b")
    missing = "https://example.org/part"
    first.definition = second.definition = missing
    document.add(design)

    result = reconstruct_design(document)

    assert result.unresolved == (missing,)
    root = result.definitions[design.identity]
    assert root.order == "unspecified"
    assert root.components == (
        ComponentOccurrence(first.identity, missing),
        ComponentOccurrence(second.identity, missing),
    )
    for name, before, after in (("ab", first, second), ("ba", second, first)):
        edge = design.sequenceConstraints.create(name)
        edge.subject = before.identity
        edge.object = after.identity
        edge.restriction = sbol2.SBOL_RESTRICTION_PRECEDES
    assert reconstruct_design(document).definitions[design.identity].order == "cyclic"

    incomplete_edge = design.sequenceConstraints.create("incomplete")
    incomplete_edge.object = first.identity
    incomplete = reconstruct_design(document).definitions[design.identity]
    assert incomplete.order == "unresolved"
    assert (None, first.identity) in incomplete.precedes


def test_trace_reads_historical_activity_and_legacy_module():
    document = load("transformation_activity_new.xml")
    assembly = next(
        obj for obj in document.activities if obj.displayId == "assemble_composite_1"
    )
    transformation = next(
        obj for obj in document.activities if obj.displayId == "transform_Ecoli_DH5a"
    )
    legacy = next(
        obj for obj in document.moduleDefinitions if obj.displayId == "assembly_plan"
    )

    result = trace_process(document, transformation.identity)

    records = result.records
    assert assembly.identity in records
    activity = records[transformation.identity]
    assert isinstance(activity, ActivityRecord)
    assert len(activity.usages) == 2
    associations = activity.associations
    assert len(associations) == 1
    plan = associations[0].plan
    assert plan is not None and plan in records
    module = records[legacy.identity]
    assert isinstance(module, ModuleRecord)
    assert len(module.interactions) == 6
    assert result.unresolved
    exported = json.loads(json.dumps(asdict(result)))
    assert exported["records"][transformation.identity]["kind"] == "Activity"


def test_trace_follows_shared_input_without_importing_other_histories():
    document = sbol2.Document()
    references = sbol2.Document()
    product = sbol2.ComponentDefinition("product")
    product_impl = sbol2.Implementation("product_impl")
    product_impl.built = product.identity
    activity = sbol2.Activity("recorded_activity")
    product_impl.wasGeneratedBy = [activity.identity]
    input_def = sbol2.ComponentDefinition("input")
    input_impl = sbol2.Implementation("used_input")
    input_impl.built = input_def.identity
    other_impl = sbol2.Implementation("unused_input")
    other_impl.built = input_def.identity
    usage = activity.usages.create("recorded_usage")
    usage.entity = input_impl.identity
    missing = "https://example.org/missing-activity"
    input_impl.wasGeneratedBy = [missing]
    for obj in (product, product_impl, activity):
        document.add(obj)
    for obj in (input_def, input_impl, other_impl):
        references.add(obj)

    result = trace_process(document, product.identity, references)

    assert result.records[product_impl.identity].generated_by == (activity.identity,)
    recorded_activity = result.records[activity.identity]
    assert isinstance(recorded_activity, ActivityRecord)
    assert recorded_activity.outputs == (product_impl.identity,)
    recorded_input = result.records[input_impl.identity]
    assert isinstance(recorded_input, ImplementationRecord)
    assert recorded_input.built == input_def.identity
    assert other_impl.identity not in result.records
    assert result.unresolved == (missing,)


def test_trace_keeps_links_to_nested_modules():
    document = sbol2.Document()
    parent = sbol2.ModuleDefinition("parent")
    child = sbol2.ModuleDefinition("child")
    missing = "https://example.org/missing-module"
    parent.modules.create("defined_module").definition = child.identity
    parent.modules.create("external_module").definition = missing
    for module in (parent, child):
        document.add(module)

    trace = trace_process(document, parent.identity)

    parent_record = trace.records[parent.identity]
    child_record = trace.records[child.identity]
    assert isinstance(parent_record, ModuleRecord)
    assert isinstance(child_record, ModuleRecord)
    assert parent_record.modules == tuple(sorted((child.identity, missing)))
    assert child_record.modules == ()
    assert trace.unresolved == (missing,)
