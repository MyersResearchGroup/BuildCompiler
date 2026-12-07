import json
from dataclasses import asdict
from itertools import pairwise
from pathlib import Path

import pytest
import sbol3

from build_planner.design import Circuit, Order, Plasmid
from build_planner.kits import KitPreset
from build_planner.sbol.index import CollectionIndex, index_collections
from build_planner.sbol.provenance import (
    ActivityRecord,
    ComponentRecord,
    ImplementationRecord,
    trace_process,
)
from build_planner.sbol.reader import Reader
from build_planner.sbol.walk import WalkNode

FIXTURES = Path(__file__).parent / "test_files"


def load(filename: str) -> sbol3.Document:
    return sbol3.Document.open(FIXTURES / filename)


@pytest.fixture(scope="module")
def kit() -> CollectionIndex:
    return index_collections(
        load("CIDARMoCloParts_collection.ttl"),
        load("CIDARMoCloPlasmidsKit_collection.ttl"),
        load("impl_test_collection.ttl"),
    )


def test_kit_joins_exports_by_identity(kit: CollectionIndex):
    assert len(kit.collections) == 3
    assert len(kit.members) == 109
    assert len(kit.implementations) == 35
    assert kit.unresolved == ()
    for implementation in kit.implementations.values():
        assert implementation.built is not None
        assert implementation in kit.builds_of(implementation.built)
    payload = {uri: asdict(record) for uri, record in kit.implementations.items()}
    assert len(json.loads(json.dumps(payload))) == 35


def test_selected_collection_preserves_missing_members_and_excludes_other_kits():
    first = sbol3.Document()
    second = sbol3.Document()
    outer = sbol3.Collection("https://example.org/outer")
    nested = sbol3.Collection("https://example.org/nested")
    other = sbol3.Collection("https://example.org/other")
    part = sbol3.Component("https://example.org/part", sbol3.SBO_DNA)
    same_label = sbol3.Component("https://example.org/different_part", sbol3.SBO_DNA)
    same_label.name = part.display_id
    missing = "https://example.org/missing"
    outer.members[:] = [nested.identity, missing]
    nested.members[:] = [outer.identity, part.identity]
    other.members[:] = [same_label.identity]
    first.add(outer)
    for obj in (nested, other, part, same_label):
        second.add(obj)

    result = index_collections(first, second, collection_identities=[outer.identity])

    assert set(result.collections) == {outer.identity, nested.identity}
    assert set(result.members) == {part.identity}
    assert result.builds_of(part.identity) == ()
    assert result.unresolved == (missing,)
    matches = result.match_definitions((part.identity, same_label.identity))
    assert matches[part.identity].definition is result.members[part.identity]
    assert matches[same_label.identity].definition is None
    with pytest.raises(ValueError, match="collection not found"):
        index_collections(first, second, collection_identities=[missing])


def test_part_kits_share_catalogs_and_keep_implementation_evidence_scoped():
    document = sbol3.Document()
    part = sbol3.Component("https://example.org/shared_part", sbol3.SBO_DNA)
    plasmid = sbol3.Component("https://example.org/shared_plasmid", sbol3.SBO_DNA)
    plasmid.roles[:] = ["http://identifiers.org/so/SO:0000637"]
    plasmid.features.append(sbol3.SubComponent(part))
    shared = sbol3.Collection("https://example.org/shared_catalog")
    shared.members[:] = [part.identity, plasmid.identity]

    moclo_record = sbol3.Implementation("https://example.org/moclo_record")
    basic_record = sbol3.Implementation("https://example.org/basic_record")
    moclo_record.built = basic_record.built = plasmid.identity
    stock = sbol3.Collection("https://example.org/moclo_stock")
    missing = "https://example.org/missing-record"
    stock.members[:] = [moclo_record.identity, missing]
    moclo_sources = sbol3.Collection("https://example.org/moclo_sources")
    moclo_sources.members[:] = [stock.identity, shared.identity]
    basic_sources = sbol3.Collection("https://example.org/basic_sources")
    basic_sources.members[:] = [basic_record.identity]
    for obj in (
        part,
        plasmid,
        shared,
        moclo_record,
        basic_record,
        stock,
        moclo_sources,
        basic_sources,
    ):
        document.add(obj)

    moclo = KitPreset("urn:kit:moclo", (moclo_sources.identity,), "urn:standard:moclo")
    basic = KitPreset(
        "urn:kit:basic", (shared.identity, basic_sources.identity), "urn:standard:basic"
    )
    loop = KitPreset("urn:kit:loop", (shared.identity,), "urn:standard:loop")
    combined = index_collections(document, kits=[moclo, basic, loop])

    assert combined.kits == {kit.identity: kit for kit in (moclo, basic, loop)}
    assert len(combined.builds_of(plasmid.identity)) == 2
    expected_stock = {
        moclo.identity: (moclo_record.identity,),
        basic.identity: (basic_record.identity,),
        loop.identity: (),
    }
    for kit in (moclo, basic, loop):
        scoped = combined.for_kit(kit.identity)
        match = scoped.match_definitions([part.identity])[part.identity]
        assert scoped.kits == {kit.identity: kit}
        assert [item.identity for item in match.plasmids] == [plasmid.identity]
        assert (
            tuple(item.identity for item in scoped.builds_of(plasmid.identity))
            == expected_stock[kit.identity]
        )
    assert combined.for_kit(moclo.identity).unresolved == (missing,)
    assert combined.for_kit(basic.identity).unresolved == ()


def test_part_kit_rejects_conflicting_declarations():
    document = sbol3.Document()
    collection = sbol3.Collection("https://example.org/catalog")
    document.add(collection)
    with pytest.raises(ValueError, match="requires at least one"):
        KitPreset("urn:kit:empty", ())

    first = KitPreset("urn:kit:shared", (collection.identity,), "urn:standard:first")
    second = KitPreset("urn:kit:shared", (collection.identity,), "urn:standard:second")
    with pytest.raises(ValueError, match="Conflicting declarations"):
        index_collections(document, kits=[first, second])


def test_archived_design_reconstructs_order_and_kit_records(kit: CollectionIndex):
    document = load("moclo_parts_circuit.ttl")
    before = document.write_string(sbol3.SORTED_NTRIPLES)

    root = Reader(document).read_design()
    assert root.identity is not None
    parts = [
        feature.part.identity
        for feature in root.features
        if feature.part is not None and feature.part.identity is not None
    ]
    matches = kit.match_definitions(parts)
    assert [feature.part.display_id for feature in root.features if feature.part] == [
        "J23100",
        "B0034",
        "E0030_yfp",
        "B0015",
    ]
    assert root.order is Order.SPECIFIED
    standalone = Reader(document).read_design(
        root.identity, transcription_units=(root.identity,)
    )
    assert isinstance(standalone, Circuit)
    (unit,) = standalone.transcription_units
    assert standalone.identity is None
    assert standalone.order is Order.SPECIFIED
    assert standalone.features[0].identity is None
    assert unit.identity == root.identity
    assert unit.order is root.order
    assert [part.identity for part in unit.parts] == parts
    assert set(parts) == set(matches)
    for uri in parts:
        match = matches[uri]
        assert match.definition is kit.members[uri]
        assert match.containers
        assert all(
            any(
                (feature.part.identity if feature.part is not None else feature.ref)
                == uri
                for feature in container.features
            )
            for container in match.containers
        )
    assert any(
        kit.builds_of(container.identity)
        for uri in parts
        for container in matches[uri].containers
        if container.identity is not None
    )
    assert any(match.plasmids for match in matches.values())
    assert document.write_string(sbol3.SORTED_NTRIPLES) == before


def test_nested_design_and_combinatorial_declarations(kit: CollectionIndex):
    document = load("ExampleLvl2_design.ttl")
    root = Reader(document).read_design()
    assert len(root.features) == 2
    child_uris: list[str] = []
    for feature in root.features:
        assert feature.part is not None and feature.part.identity is not None
        child_uris.append(feature.part.identity)
        assert len(feature.part.features) > 1
    circuit = Reader(document).read_design(
        root.identity, transcription_units=tuple(child_uris)
    )
    assert isinstance(circuit, Circuit)
    assert circuit.identity == root.identity
    assert circuit.order is root.order
    assert [item.identity for item in circuit.features] == [
        item.identity for item in root.features
    ]
    assert [item.identity for item in circuit.transcription_units] == child_uris
    assert all(len(item.parts) == 4 for item in circuit.transcription_units)

    document = load("combinatorial_1.ttl")
    derivation = next(
        obj
        for obj in document.objects
        if isinstance(obj, sbol3.CombinatorialDerivation)
    )
    recorded = Reader(document).read_derivation(derivation.identity)

    assert recorded.identity == derivation.identity
    assert recorded.template_uri == derivation.template
    assert recorded.template is not None
    assert recorded.template.identity == derivation.template
    variable = next(iter(derivation.variable_features))
    (site,) = recorded.sites
    assert site.feature.identity == str(variable.variable)
    assert site.variant_uris == tuple(sorted(str(uri) for uri in variable.variants))
    root_occurrence = next(WalkNode(recorded.template).walk())
    assert root_occurrence.path == ()
    assert root_occurrence.definition_uri == derivation.template
    assert root_occurrence.resolution == "resolved"
    matches = kit.match_definitions(str(uri) for uri in variable.variants)
    assert all(matches[str(uri)].definition is not None for uri in variable.variants)


def test_derivation_keeps_unresolved_template_and_variant_links():
    template = "https://example.org/missing_template"
    feature = f"{template}/feature"
    direct = "https://example.org/variant"
    collection = "https://example.org/collection"
    nested = "https://example.org/nested"
    derivation = sbol3.CombinatorialDerivation(
        "https://example.org/derivation", template
    )
    variable = sbol3.VariableFeature(
        sbol3.SBOL_ONE,
        feature,
        variants=[direct],
        variant_collections=[collection],
        variant_derivations=[nested],
    )
    derivation.variable_features.append(variable)
    document = sbol3.Document()
    document.add(derivation)

    result = Reader(document).read_derivation(derivation.identity)

    assert result.template is None
    assert result.template_uri == template
    (site,) = result.sites
    assert site.identity == variable.identity
    assert site.feature.identity == feature
    assert site.variants == ()
    assert site.variant_uris == (direct,)
    assert site.variant_collection_uris == (collection,)
    assert site.variant_derivation_uris == (nested,)


def test_circuit_keeps_unit_occurrences_and_explicit_selection():
    document = sbol3.Document()
    root = sbol3.Component("https://example.org/circuit", sbol3.SBO_DNA)
    unit_uri = "https://example.org/units/unit"
    first = sbol3.SubComponent(unit_uri)
    second = sbol3.SubComponent(unit_uri)
    other = sbol3.SubComponent("https://example.org/other")
    root.features.extend((first, second, other))
    document.add(root)

    reader = Reader(document)
    circuit = reader.read_design(root.identity, transcription_units=[unit_uri])

    assert isinstance(circuit, Circuit)
    assert [item.identity for item in circuit.features[:2]] == [
        first.identity,
        second.identity,
    ]
    assert all(
        item.identity == unit_uri
        and item.order is Order.UNSPECIFIED
        and item.parts == ()
        for item in circuit.transcription_units
    )
    assert circuit.transcription_units[0] is circuit.transcription_units[1]
    assert circuit.order is Order.UNSPECIFIED
    assert len(circuit.features) == 3
    standalone = reader.read_design(root.identity, transcription_units=[root.identity])
    assert isinstance(standalone, Circuit)
    assert standalone.order is Order.SPECIFIED
    assert standalone.transcription_units[0].order is Order.UNSPECIFIED
    with pytest.raises(ValueError, match="direct children"):
        reader.read_design(
            root.identity, transcription_units=["https://example.org/units/unrelated"]
        )


def test_plasmid_records_keep_parts_and_implementations_separate():
    document = sbol3.Document()
    part = sbol3.Component("https://example.org/part", sbol3.SBO_DNA)
    plasmid = sbol3.Component("https://example.org/plasmid", sbol3.SBO_DNA)
    generic = sbol3.Component("https://example.org/region", sbol3.SBO_DNA)
    plasmid.roles[:] = ["https://identifiers.org/so/SO:0000637"]
    generic.roles[:] = ["https://identifiers.org/so/SO:0000804"]
    for container in (plasmid, generic):
        container.features.append(sbol3.SubComponent(part))
    plasmid.features.append(sbol3.SubComponent(part))
    implementation = sbol3.Implementation("https://example.org/implementation")
    implementation.built = plasmid.identity
    for obj in (part, plasmid, generic, implementation):
        document.add(obj)

    kit = index_collections(document)
    match = kit.match_definitions([part.identity])[part.identity]

    assert [item.identity for item in match.containers] == sorted(
        (plasmid.identity, generic.identity)
    )
    assert match.plasmids == (kit.members[plasmid.identity],)
    (carrier,) = match.plasmids
    assert isinstance(carrier, Plasmid)
    assert tuple(
        feature.part.identity if feature.part is not None else feature.ref
        for feature in carrier.features
    ) == (part.identity, part.identity)
    assert kit.builds_of(plasmid.identity) == (
        kit.implementations[implementation.identity],
    )
    assert kit.builds_of(part.identity) == ()


def test_design_preserves_repeated_occurrences_and_reports_unknown_order():
    document = sbol3.Document()
    design = sbol3.Component("https://example.org/design", sbol3.SBO_DNA)
    missing = "https://example.org/part"
    first = sbol3.SubComponent(missing)
    second = sbol3.SubComponent(missing)
    design.features.extend((first, second))
    document.add(design)

    root = Reader(document).read_design()

    assert root.order is Order.UNSPECIFIED
    assert [(child.identity, child.ref) for child in root.features] == [
        (first.identity, missing),
        (second.identity, missing),
    ]
    for before, after in ((first, second), (second, first)):
        design.constraints.append(sbol3.Constraint(sbol3.SBOL_PRECEDES, before, after))
    assert Reader(document).read_design().order is Order.CYCLIC

    unknown_feature = "https://example.org/design/unknown"
    design.constraints.append(
        sbol3.Constraint(sbol3.SBOL_PRECEDES, unknown_feature, first)
    )
    incomplete = Reader(document).read_design()
    assert incomplete.order is Order.UNRESOLVED
    assert (unknown_feature, first.identity) in incomplete.precedes


def test_trace_reads_historical_activity_and_legacy_module():
    document = load("transformation_activity_new.ttl")
    assembly = next(
        obj
        for obj in document.objects
        if isinstance(obj, sbol3.Activity) and obj.display_id == "assemble_composite_1"
    )
    transformation = next(
        obj
        for obj in document.objects
        if isinstance(obj, sbol3.Activity) and obj.display_id == "transform_Ecoli_DH5a"
    )
    legacy = next(
        obj
        for obj in document.objects
        if isinstance(obj, sbol3.Component) and obj.display_id == "assembly_plan"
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
    assert isinstance(module, ComponentRecord)
    assert len(module.interactions) == 6
    assert result.unresolved
    exported = json.loads(json.dumps(asdict(result)))
    assert exported["records"][transformation.identity]["kind"] == "Activity"


def test_trace_follows_shared_input_without_importing_other_histories():
    document = sbol3.Document()
    references = sbol3.Document()
    product = sbol3.Component("https://example.org/product", sbol3.SBO_DNA)
    product_impl = sbol3.Implementation("https://example.org/product_impl")
    product_impl.built = product.identity
    activity = sbol3.Activity("https://example.org/recorded_activity")
    product_impl.generated_by[:] = [activity.identity]
    input_def = sbol3.Component("https://example.org/input", sbol3.SBO_DNA)
    input_impl = sbol3.Implementation("https://example.org/used_input")
    input_impl.built = input_def.identity
    other_impl = sbol3.Implementation("https://example.org/unused_input")
    other_impl.built = input_def.identity
    activity.usage.append(sbol3.Usage(input_impl.identity))
    missing = "https://example.org/missing-activity"
    input_impl.generated_by[:] = [missing]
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
    document = sbol3.Document()
    parent = sbol3.Component("https://example.org/parent", sbol3.SBO_FUNCTIONAL_ENTITY)
    child = sbol3.Component("https://example.org/child", sbol3.SBO_FUNCTIONAL_ENTITY)
    missing = "https://example.org/missing-module"
    parent.features.append(sbol3.SubComponent(child))
    parent.features.append(sbol3.SubComponent(missing))
    for module in (parent, child):
        document.add(module)

    trace = trace_process(document, parent.identity)

    parent_record = trace.records[parent.identity]
    child_record = trace.records[child.identity]
    assert isinstance(parent_record, ComponentRecord)
    assert isinstance(child_record, ComponentRecord)
    assert parent_record.components == tuple(sorted((child.identity, missing)))
    assert child_record.components == ()
    assert trace.unresolved == (missing,)


def test_walk_occurrences_preserves_order_and_repeated_subtrees():
    objective = sbol3.Component("https://example.org/objective", sbol3.SBO_DNA)
    unit = sbol3.Component("https://example.org/unit", sbol3.SBO_DNA)
    group = sbol3.Component("https://example.org/group", sbol3.SBO_DNA)
    part = sbol3.Component("https://example.org/part", sbol3.SBO_DNA)
    first = sbol3.SubComponent(unit)
    second = sbol3.SubComponent(unit)
    shallow = sbol3.SubComponent(part)
    group_occurrence = sbol3.SubComponent(group)
    part_occurrence = sbol3.SubComponent(part)
    objective.features.extend((first, second, shallow))
    unit.features.append(group_occurrence)
    group.features.append(part_occurrence)
    objective.constraints.extend(
        (
            sbol3.Constraint(sbol3.SBOL_PRECEDES, shallow, first),
            sbol3.Constraint(sbol3.SBOL_PRECEDES, first, second),
        )
    )
    document = sbol3.Document()
    document.add([objective, unit, group, part])

    design = Reader(document).read_design(objective.identity)
    occurrences = tuple(WalkNode(design).walk())
    assert [node.path for node in occurrences] == [
        (),
        (shallow.identity,),
        (first.identity,),
        (first.identity, group_occurrence.identity),
        (first.identity, group_occurrence.identity, part_occurrence.identity),
        (second.identity,),
        (second.identity, group_occurrence.identity),
        (second.identity, group_occurrence.identity, part_occurrence.identity),
    ]
    assert [node.depth for node in occurrences] == [0, 1, 1, 2, 3, 1, 2, 3]
    assert all(node.resolution == "resolved" for node in occurrences)
    assert occurrences[0].child_order == "specified"
    assert (
        occurrences[1].definition_uri == occurrences[4].definition_uri == part.identity
    )

    root = WalkNode(design)
    assert root.parent is None
    assert root.feature is None
    assert root.definition is design
    shallow_node, first_node, second_node = root.children()
    assert shallow_node.feature is not None
    assert shallow_node.feature.identity == shallow.identity
    assert first_node.parent is second_node.parent is root
    assert first_node.definition is second_node.definition
    assert first_node.children()[0].children()[0].path == occurrences[4].path
    assert [node.path for node in first_node.walk()] == [
        occurrence.path for occurrence in occurrences[2:5]
    ]


def test_walk_occurrences_reports_branch_failures():
    document = sbol3.Document()
    document.read_string(
        """
        @prefix ex: <https://example.org/> .
        @prefix sbol: <http://sbols.org/v3#> .
        ex:objective a sbol:Component ;
            sbol:type <https://identifiers.org/SBO:0000251> ;
            sbol:hasNamespace <https://example.org> ;
            sbol:hasFeature <https://example.org/objective/a_cycle>,
                <https://example.org/objective/b_no_ref>,
                <https://example.org/objective/c_unresolved>,
                <https://example.org/objective/d_resolved> .
        <https://example.org/objective/a_cycle> a sbol:SubComponent ;
            sbol:instanceOf ex:objective .
        <https://example.org/objective/b_no_ref> a sbol:SubComponent .
        <https://example.org/objective/c_unresolved> a sbol:SubComponent ;
            sbol:instanceOf ex:missing .
        <https://example.org/objective/d_resolved> a sbol:SubComponent ;
            sbol:instanceOf ex:part .
        ex:part a sbol:Component ;
            sbol:type <https://identifiers.org/SBO:0000251> ;
            sbol:hasNamespace <https://example.org> .
        """,
        sbol3.TURTLE,
    )

    design = Reader(document).read_design("https://example.org/objective")
    root, cycle, missing, unresolved, resolved = WalkNode(design).walk()
    assert root.child_order == "unspecified"
    assert cycle.path == ("https://example.org/objective/a_cycle",)
    assert cycle.resolution == "cycle"
    assert cycle.definition_uri == root.definition_uri
    assert missing.resolution == "missing_reference"
    assert missing.definition_uri is None
    assert unresolved.resolution == "unresolved"
    assert unresolved.definition_uri == "https://example.org/missing"
    assert resolved.resolution == "resolved"

    cycle_node, missing_node, unresolved_node, resolved_node = WalkNode(
        design
    ).children()
    assert cycle_node.definition is not None
    assert cycle_node.resolution == "cycle"
    assert (
        cycle_node.children()
        == missing_node.children()
        == unresolved_node.children()
        == ()
    )
    assert missing_node.definition is unresolved_node.definition is None
    assert resolved_node.definition is not None


def test_walk_occurrences_can_exceed_python_recursion_depth():
    document = sbol3.Document()
    definitions = [
        sbol3.Component(f"https://example.org/node_{index}", sbol3.SBO_DNA)
        for index in range(1_050)
    ]
    for parent, child in pairwise(definitions):
        parent.features.append(sbol3.SubComponent(child))
    document.add(definitions)

    design = Reader(document).read_design(definitions[0].identity)
    last = None
    for last in WalkNode(design).walk():
        pass
    assert last is not None
    assert last.depth == len(definitions) - 1
    assert last.definition_uri == definitions[-1].identity
