from dataclasses import asdict, replace
from pathlib import Path

import pytest
import sbol3
from rdflib import URIRef

from buildcompiler import design, sbol
from buildcompiler.catalog import PartKit
from buildcompiler.kits.moclo import SBOL_PRESET, load_catalog
from buildcompiler.sbol.reader import toplevel_component
from buildcompiler.sbol.walk import WalkNode

FIXTURES = Path(__file__).parent / "test_files"
EXAMPLE = "https://example.org/domain"


def test_transcription_unit_keeps_an_authored_part_series():
    terminator = design.Part.terminator("B0015")
    unit = design.TranscriptionUnit(
        "Unit",
        design.Part.promoter("J23100"),
        design.Part.rbs("B0034"),
        design.Part.cds("E0040m_gfp"),
        terminator,
        terminator,
        design.Part(
            name="Fusion_Site_A", roles=("https://identifiers.org/SO:0001953",)
        ),
    )

    assert [part.name for part in unit] == [
        "J23100",
        "B0034",
        "E0040m_gfp",
        "B0015",
        "B0015",
        "Fusion_Site_A",
    ]
    assert unit[3] is terminator
    assert unit[4] is terminator
    assert unit.features[0].part is unit[0]
    assert unit.promoter is not None and unit.promoter.name == "J23100"
    assert unit.promoter is unit[0]
    assert unit.terminator is None
    assert unit.identity is None

    exported = sbol.Writer(namespace=EXAMPLE).write_design(unit)
    restored_document = sbol3.Document()
    restored_document.read_string(
        exported.document.write_string(sbol3.TURTLE), sbol3.TURTLE
    )
    restored = sbol.Reader(restored_document).read_design(exported.objective_uri)

    assert isinstance(restored, design.TranscriptionUnit)
    assert [part.name for part in restored] == [
        "J23100",
        "B0034",
        "E0040m_gfp",
        "B0015",
        "B0015",
        "Fusion_Site_A",
    ]
    assert restored[3] is restored[4]
    assert restored.promoter is not None and restored.promoter.name == "J23100"
    assert restored.terminator is None
    assert restored.identity == exported.objective_uri
    assert restored.features[0].identity


def test_python_circuit_round_trips_shared_parts_and_occurrences():
    sequence = design.Sequence(elements="N", encoding=sbol3.IUPAC_DNA_ENCODING)
    part = design.Part(name="Shared", sequences=(sequence,))
    other = design.Part(name="Shared")
    first = design.Feature(part=part, name="First")
    repeated = design.Feature(part=part, name="Repeated")
    distinct = design.Feature(part=other, name="Distinct")
    unit = design.TranscriptionUnit("Unit", first, repeated, distinct)
    objective = design.Circuit("Objective", design.Feature(part=unit))

    writer = sbol.Writer(namespace=EXAMPLE)
    exported = writer.write_design(objective)
    restored_document = sbol3.Document()
    restored_document.read_string(
        exported.document.write_string(sbol3.TURTLE), sbol3.TURTLE
    )
    reader = sbol.Reader(restored_document)
    restored = reader.read_design(exported.objective_uri)

    assert isinstance(restored, design.Circuit)
    (restored_unit,) = restored.transcription_units
    assert isinstance(restored_unit, design.TranscriptionUnit)
    left, right, third = restored_unit.features
    assert [item.name for item in (left, right, third)] == [
        "First",
        "Repeated",
        "Distinct",
    ]
    assert left is not right
    assert left.part is right.part
    assert left.part is not third.part
    assert isinstance(left.part, design.Part)
    (restored_sequence,) = left.part.sequences
    assert restored_sequence.elements == sequence.elements
    assert restored_sequence.encoding == sequence.encoding
    assert reader.bindings[left].identity == exported.bindings[first].identity
    assert reader.bindings[right].identity == exported.bindings[repeated].identity
    assert reader.issues == ()

    exported_again = sbol.Writer(
        namespace=f"{EXAMPLE}/another", bindings=reader.bindings
    ).write_design(restored)
    assert exported_again.objective_uri == exported.objective_uri
    assert exported_again.bindings[left].identity == exported.bindings[first].identity
    assert (
        exported_again.bindings[restored_sequence].identity
        == exported.bindings[sequence].identity
    )


@pytest.mark.parametrize("use_bindings", [False, True])
def test_selected_root_exports_as_the_unit_of_a_fresh_circuit(use_bindings: bool):
    document = sbol3.Document()
    part = sbol3.Component(
        f"{EXAMPLE}/part",
        sbol3.SBO_DNA,
        roles=["https://identifiers.org/so/SO:0000167"],
    )
    root = sbol3.Component(f"{EXAMPLE}/Unit", sbol3.SBO_DNA, name="Unit")
    root.features.append(sbol3.SubComponent(part))
    root.features.append(sbol3.LocalSubComponent([sbol3.SBO_DNA]))
    document.add([root, part])
    reader = sbol.Reader(document)

    circuit = reader.read_design(root.identity, transcription_units=[root.identity])
    assert isinstance(circuit, design.Circuit)
    (unit,) = circuit.transcription_units
    assert circuit.identity is None
    assert unit.identity == root.identity
    assert unit.promoter is not None and unit.promoter.identity == part.identity
    assert circuit.annotations == ()
    assert len(unit.annotations) == 1
    assert [node.resolution for node in WalkNode(circuit).walk()] == ["resolved"] * 3

    bindings = reader.bindings if use_bindings else None
    exported = sbol.Writer(namespace=EXAMPLE, bindings=bindings).write_design(circuit)
    assert exported.objective_uri != root.identity
    restored = sbol.Reader(exported.document).read_design(exported.objective_uri)
    assert isinstance(restored, design.Circuit)
    (restored_unit,) = restored.transcription_units
    assert restored_unit.identity == root.identity
    assert len(restored_unit.annotations) == 1


def test_design_catalog_and_inventory_share_component_objects():
    objective_doc = sbol3.Document.open(FIXTURES / "moclo_parts_circuit.ttl")
    stock_doc = sbol3.Document.open(FIXTURES / "impl_test_collection.ttl")
    stock_root = next(
        obj for obj in stock_doc.objects if isinstance(obj, sbol3.Collection)
    )
    reader = sbol.Reader(objective_doc, load_catalog(), stock_doc)

    kit = reader.read_kit(SBOL_PRESET)
    objective = reader.read_design(toplevel_component(objective_doc))
    inventory = reader.read_inventory(stock_root.identity)

    assert len(kit.components) == 109
    assert len(kit.plasmids) == 30
    assert len(objective.features) == 4
    assert all(item.part in kit.components for item in objective.features)
    assert len(inventory.holdings) == 35
    assert all(record.item in kit.components for record in inventory.holdings)
    assert reader.issues == ()


def test_reader_keeps_incomplete_references_and_reports_cycles():
    document = sbol3.Document()
    source = sbol3.Component(f"{EXAMPLE}/Broken", sbol3.SBO_DNA)
    source.features.extend(
        [
            sbol3.SubComponent(source),
            sbol3.SubComponent(f"{EXAMPLE}/Missing"),
        ]
    )
    document.add(source)

    reader = sbol.Reader(document)
    model = reader.read_design(source.identity)
    assert all(child.part is None for child in model.features)
    assert {issue.reference for issue in reader.issues} == {
        source.identity,
        f"{EXAMPLE}/Missing",
    }
    with pytest.raises(ValueError, match="Cannot export unresolved occurrence"):
        sbol.Writer(namespace=EXAMPLE, bindings=reader.bindings).write_design(model)


def test_writer_starts_each_export_with_a_fresh_document():
    writer = sbol.Writer(namespace=EXAMPLE)
    first = design.Part(name="Part")
    second = design.Part(name="Part")
    first_export = writer.write_design(first)

    unresolved = design.Definition(features=(design.Feature(part=None),))
    with pytest.raises(ValueError, match="Cannot export unresolved occurrence"):
        writer.write_design(unresolved)

    second_export = writer.write_design(second)
    assert set(first_export.bindings) == {first}
    assert set(second_export.bindings) == {second}
    assert first_export.objective_uri == second_export.objective_uri
    assert len(second_export.document.objects) == 1


def test_feature_is_a_record_and_keeps_placement_identity():
    part = design.Part("Part", design.Role.PROMOTER, identity=f"{EXAMPLE}/part")
    first = design.Feature(component=part, ref=part.identity)
    second = design.Feature(part)
    unit = design.TranscriptionUnit("Unit", first, second)

    assert first.component is second.part
    assert len({first, second}) == 2
    assert asdict(unit)["features"][0]["part"]["roles"] == (design.Role.PROMOTER,)
    with pytest.raises(ValueError, match="differs from"):
        design.Feature(part, ref=f"{EXAMPLE}/other")


def test_catalog_containers_use_definition_uris():
    uri = f"{EXAMPLE}/part"
    part = design.Part(name="Part")
    carrier = design.Plasmid(features=(design.Feature(part), design.Feature(ref=uri)))
    anonymous = design.Part(name="Anonymous")
    kit = PartKit(
        name="Catalog",
        components=(part, carrier, anonymous),
        identities={part: uri},
    )

    assert kit.containers(design.Part(identity=uri)) == (carrier,)
    assert kit.containers(design.Part(identity=f"{EXAMPLE}/other/part")) == ()
    assert kit.containers(design.Part(name="Part")) == ()


@pytest.mark.parametrize("unresolved", [False, True])
def test_export_preserves_recorded_precedence(unresolved: bool):
    first = design.Feature(design.Part(name="First"))
    second = design.Feature(design.Part(name="Second"))
    missing = f"{EXAMPLE}/absent"
    unit = design.TranscriptionUnit(
        "Unit", first, second, precedence=((missing, second),) if unresolved else None
    )

    unit = replace(unit, name="Renamed")
    output = sbol.Writer(namespace=EXAMPLE).write_design(unit)
    restored = sbol.Reader(output.document).read_design(output.objective_uri)

    if unresolved:
        assert restored.order is design.Order.UNRESOLVED
        assert restored.precedes == ((missing, output.bindings[second].identity),)
    else:
        assert restored.order is design.Order.UNSPECIFIED
        assert restored.precedes == ()


def test_export_preserves_annotation_precedence_without_ordering_parts():
    first = design.Feature(design.Part(name="First"))
    second = design.Feature(design.Part(name="Second"))
    note = design.Annotation(name="Note")
    unit = design.TranscriptionUnit(
        "Unit", first, second, annotations=(note,), precedence=((note, first),)
    )

    output = sbol.Writer(namespace=EXAMPLE).write_design(unit)
    restored = sbol.Reader(output.document).read_design(output.objective_uri)

    assert restored.order is design.Order.UNSPECIFIED
    assert restored.precedes == (
        (output.bindings[note].identity, output.bindings[first].identity),
    )


def test_reader_walk_handles_cycles_independent_of_read_order():
    left = sbol3.Component(f"{EXAMPLE}/left", sbol3.SBO_DNA)
    right = sbol3.Component(f"{EXAMPLE}/right", sbol3.SBO_DNA)
    left.features.append(sbol3.SubComponent(right))
    right.features.append(sbol3.SubComponent(left))
    document = sbol3.Document()
    document.add([left, right])

    for first, second in ((left, right), (right, left)):
        reader = sbol.Reader(document)
        reader.read_design(first.identity)
        nodes = tuple(reader.walk(second.identity))
        assert [(node.definition_uri, node.resolution) for node in nodes] == [
            (second.identity, "resolved"),
            (first.identity, "resolved"),
            (second.identity, "cycle"),
        ]
        assert nodes[-1].definition is nodes[0].definition

    reader = sbol.Reader(document)
    assert [
        (node.definition_uri, node.resolution) for node in reader.walk(right.identity)
    ] == [
        (right.identity, "resolved"),
        (left.identity, "resolved"),
        (right.identity, "cycle"),
    ]


def test_reexport_preserves_location_metadata_through_source_bindings():
    source = sbol3.Document.open(FIXTURES / "ExampleLvl2_design.ttl")
    reader = sbol.Reader(source)
    model = reader.read_design(toplevel_component(source))
    with pytest.raises(ValueError, match="requires source bindings"):
        sbol.Writer(namespace=EXAMPLE).write_design(model)
    output = sbol.Writer(namespace=EXAMPLE, bindings=reader.bindings).write_design(
        model
    )

    predicate = URIRef(sbol3.SBOL_LOCATION)
    originals = set(source.graph().triples((None, predicate, None)))
    restored = output.document.graph()
    assert originals
    assert originals == set(restored.triples((None, predicate, None)))
    for _, _, location in originals:
        assert set(source.graph().triples((location, None, None))) == set(
            restored.triples((location, None, None))
        )


def test_export_preserves_source_locations_on_placements():
    sequence = sbol3.Sequence(
        f"{EXAMPLE}/sequence", elements="a", encoding=sbol3.IUPAC_DNA_ENCODING
    )
    part = sbol3.Component(
        f"{EXAMPLE}/part", sbol3.SBO_DNA, sequences=[sequence.identity]
    )
    root = sbol3.Component(f"{EXAMPLE}/root", sbol3.SBO_DNA)
    root.features.append(
        sbol3.SubComponent(part, source_locations=[sbol3.Range(sequence, 1, 1)])
    )
    document = sbol3.Document()
    document.add([sequence, part, root])
    reader = sbol.Reader(document)
    model = reader.read_design(root.identity)
    (placement,) = model.features
    assert placement.source_locations
    assert placement.locations == ()

    with pytest.raises(ValueError, match="requires source bindings"):
        sbol.Writer(namespace=EXAMPLE).write_design(model)
    exported = sbol.Writer(namespace=EXAMPLE, bindings=reader.bindings).write_design(
        model
    )
    restored = sbol.Reader(exported.document).read_design(root.identity)
    assert restored.features[0].source_locations == placement.source_locations
