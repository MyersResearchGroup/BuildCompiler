from pathlib import Path

import pytest
import sbol3
from rdflib import URIRef

from buildcompiler import design, sbol
from buildcompiler.kits.moclo import SBOL_PRESET, load_catalog
from buildcompiler.sbol.design import reconstruct_design

FIXTURES = Path(__file__).parent / "test_files"
EXAMPLE = "https://example.org/domain"


def test_transcription_unit_keeps_an_authored_part_series():
    terminator = design.Part.terminator("B0015")
    unit = design.TranscriptionUnit(
        name="Unit",
        parts=(
            design.Part.promoter("J23100"),
            design.Part.rbs("B0034"),
            design.Part.cds("E0040m_gfp"),
            terminator,
            terminator,
            design.Part(
                name="Fusion_Site_A",
                roles=("https://identifiers.org/SO:0001953",),
            ),
        ),
    )

    assert [part.component.name for part in unit.parts if part.component] == [
        "J23100",
        "B0034",
        "E0040m_gfp",
        "B0015",
        "B0015",
        "Fusion_Site_A",
    ]
    assert unit.parts[3].component is terminator
    assert unit.parts[4].component is terminator
    assert unit.promoter is not None and unit.promoter.name == "J23100"
    assert unit.terminator is None

    exported = sbol.Writer(namespace=EXAMPLE).write_design(unit)
    restored_document = sbol3.Document()
    restored_document.read_string(
        exported.document.write_string(sbol3.TURTLE), sbol3.TURTLE
    )
    restored = sbol.Reader(restored_document).read_design(exported.objective_uri)

    assert isinstance(restored, design.TranscriptionUnit)
    assert [part.component.name for part in restored.parts if part.component] == [
        "J23100",
        "B0034",
        "E0040m_gfp",
        "B0015",
        "B0015",
        "Fusion_Site_A",
    ]
    assert restored.parts[3].component is restored.parts[4].component
    assert restored.promoter is not None and restored.promoter.name == "J23100"
    assert restored.terminator is None


def test_python_circuit_round_trips_shared_parts_and_occurrences():
    sequence = design.Sequence(elements="N", encoding=sbol3.IUPAC_DNA_ENCODING)
    part = design.Part(name="Shared", sequences=(sequence,))
    other = design.Part(name="Shared")
    first = design.Occurrence(component=part, name="First")
    repeated = design.Occurrence(component=part, name="Repeated")
    distinct = design.Occurrence(component=other, name="Distinct")
    unit = design.TranscriptionUnit(name="Unit", parts=(first, repeated, distinct))
    objective = design.Circuit(
        name="Objective",
        transcription_units=(design.Occurrence(component=unit),),
    )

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
    left, right, third = restored_unit.parts
    assert [item.name for item in (left, right, third)] == [
        "First",
        "Repeated",
        "Distinct",
    ]
    assert left is not right
    assert left.component is right.component
    assert left.component is not third.component
    assert isinstance(left.component, design.Part)
    (restored_sequence,) = left.component.sequences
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


def test_design_catalog_and_inventory_share_component_objects():
    objective_doc = sbol3.Document.open(FIXTURES / "moclo_parts_circuit.ttl")
    stock_doc = sbol3.Document.open(FIXTURES / "impl_test_collection.ttl")
    stock_root = next(
        obj for obj in stock_doc.objects if isinstance(obj, sbol3.Collection)
    )
    reader = sbol.Reader(objective_doc, load_catalog(), stock_doc)

    kit = reader.read_kit(SBOL_PRESET)
    objective = reader.read_design(reconstruct_design(objective_doc).identity)
    inventory = reader.read_inventory(stock_root.identity)

    assert len(kit.components) == 109
    assert len(kit.plasmids) == 30
    assert len(objective.occurrences) == 4
    assert all(item.component in kit.components for item in objective.occurrences)
    assert len(inventory.implementations) == 35
    assert all(
        record.component in kit.components for record in inventory.implementations
    )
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
    assert all(child.component is None for child in model.occurrences)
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

    unresolved = design.Composite(children=(design.Occurrence(component=None),))
    with pytest.raises(ValueError, match="Cannot export unresolved occurrence"):
        writer.write_design(unresolved)

    second_export = writer.write_design(second)
    assert set(first_export.bindings) == {first}
    assert set(second_export.bindings) == {second}
    assert first_export.objective_uri == second_export.objective_uri
    assert len(second_export.document.objects) == 1


def test_reexport_preserves_location_metadata_through_source_bindings():
    source = sbol3.Document.open(FIXTURES / "ExampleLvl2_design.ttl")
    reader = sbol.Reader(source)
    model = reader.read_design(reconstruct_design(source).identity)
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
