from typing import assert_type

import sbol3

from buildcompiler.design import Part
from buildcompiler.design import Plasmid as PlasmidDefinition
from buildcompiler.kits import basic, loop, moclo
from buildcompiler.sbol.inventory import Plasmid, index_collections
from buildcompiler.sbol.provenance import ActivityRecord, trace_process
from buildcompiler.sbol.records import index_top_levels, sorted_uris


def test_named_kit_constants_are_python_objects():
    assert_type(moclo.J23100, Part)
    assert_type(moclo.pJ23100_AB, PlasmidDefinition)
    assert_type(basic.BASIC_SEVA_15a_10, PlasmidDefinition)
    assert_type(loop.pOdd_1, PlasmidDefinition)
    assert moclo.parts.J23100 is moclo.J23100
    assert moclo.plasmids.pJ23100_AB is moclo.pJ23100_AB
    assert basic.plasmids.BASIC_SEVA_15a_10 is basic.BASIC_SEVA_15a_10
    assert loop.plasmids.pOdd_1 is loop.pOdd_1

    assert moclo.J23100 in moclo.PROMOTERS
    assert moclo.pJ23100_AB in moclo.CIDAR_MOCLO.plasmids
    assert any(item.component is moclo.J23100 for item in moclo.pJ23100_AB.contents)
    assert basic.BASIC_SEVA_15a_10 in basic.BASIC_SEVA.plasmids
    assert loop.pOdd_1 in loop.OPENPLANT_LOOP.plasmids


def test_native_kit_catalogs_match_their_sbol_snapshots():
    for catalog_module, kit in (
        (moclo, moclo.CIDAR_MOCLO),
        (basic, basic.BASIC_SEVA),
        (loop, loop.OPENPLANT_LOOP),
    ):
        objects = index_top_levels(catalog_module.load_catalog())
        bindings = catalog_module.SBOL_BINDINGS
        for catalog, collection_uri in zip(
            kit.catalogs, catalog_module.SBOL_PRESET.collections, strict=True
        ):
            collection = objects[collection_uri]
            assert isinstance(collection, sbol3.Collection)
            assert catalog.name == collection.name
            assert {bindings[member].identity for member in catalog.members} == set(
                map(str, collection.members)
            )
        assert {bindings[item].identity for item in kit.components} == {
            identity
            for identity, item in objects.items()
            if isinstance(item, sbol3.Component)
        }
        for component in kit.components:
            record = objects[bindings[component].identity]
            assert isinstance(record, sbol3.Component)
            assert component.name == record.name
            assert component.types == sorted_uris(record.types)
            assert component.roles == sorted_uris(record.roles)
            features = {item.identity: item for item in record.features}
            assert {bindings[item].identity for item in component.occurrences} == set(
                features
            )
            for occurrence in component.occurrences:
                feature = features[bindings[occurrence].identity]
                assert isinstance(feature, sbol3.SubComponent)
                assert occurrence.name == feature.name
                assert occurrence.roles == sorted_uris(feature.roles)
                assert occurrence.orientation == feature.orientation
                assert occurrence.component is not None
                assert bindings[occurrence.component].identity == str(
                    feature.instance_of
                )


def test_colocated_catalogs_compose():
    presets = (moclo.SBOL_PRESET, basic.SBOL_PRESET, loop.SBOL_PRESET)
    documents = (moclo.load_catalog(), basic.load_catalog(), loop.load_catalog())
    index = index_collections(*documents, kits=presets)
    cidar = index.for_kit(moclo.SBOL_PRESET.identity)
    assert set(cidar.collections) == {moclo.PARTS_COLLECTION, moclo.PLASMIDS_COLLECTION}
    assert len(cidar.definitions) == 109
    plasmids = [obj for obj in cidar.definitions.values() if isinstance(obj, Plasmid)]
    assert len(plasmids) == 30
    assert all(not item.recognition_sites for item in plasmids)
    assert not index.unresolved
    assert len(index.for_kit(basic.SBOL_PRESET.identity).definitions) == 30
    assert len(index.for_kit(loop.SBOL_PRESET.identity).definitions) == 8
    assert moclo.load_catalog() is not documents[0]


def test_annotations_on_richer_records_take_precedence():
    catalog = moclo.load_catalog()
    index = index_collections(catalog, kits=(moclo.SBOL_PRESET,))
    original = next(
        item for item in index.definitions.values() if isinstance(item, Plasmid)
    )
    document = sbol3.Document()
    replacement = sbol3.Component(
        original.identity, sbol3.SBO_DNA, roles=list(original.roles)
    )
    sequence = sbol3.Sequence("https://example.org/sequence")
    replacement.features.append(
        sbol3.SequenceFeature(
            sbol3.Range(sequence, 1, 1),
            roles=["http://purl.obolibrary.org/obo/SO_0001687"],
        )
    )
    document.add([replacement, sequence])
    local = index_collections(document, catalog, kits=(moclo.SBOL_PRESET,))
    (site,) = local.definitions[original.identity].recognition_sites
    assert site.identity == replacement.features[0].identity
    assert len(site.location_uris) == 1
    assert isinstance(document.find(site.location_uris[0]), sbol3.Range)
    assert not index.definitions[original.identity].recognition_sites


def test_site_roles_on_occurrences_follow_role_integration():
    document = sbol3.Document()
    definition = sbol3.Component(
        "https://example.org/site",
        sbol3.SBO_DNA,
        roles=["https://identifiers.org/SO:0001687"],
    )
    owner = sbol3.Component("https://example.org/carrier", sbol3.SBO_DNA)
    inherited = sbol3.SubComponent(definition)
    merged = sbol3.SubComponent(
        definition,
        roles=["https://identifiers.org/SO:0000110"],
        role_integration="http://sbols.org/v3#mergeRoles",
    )
    overridden = sbol3.SubComponent(
        definition,
        roles=["https://identifiers.org/SO:0000110"],
        role_integration="http://sbols.org/v3#overrideRoles",
    )
    owner.features.extend([inherited, merged, overridden])
    document.add([definition, owner])

    record = index_collections(document).definitions[owner.identity]
    assert {site.identity for site in record.recognition_sites} == {
        inherited.identity,
        merged.identity,
    }
    assert (
        tuple(item.definition for item in record.components)
        == (definition.identity,) * 3
    )


def test_provenance_references_resolve_across_documents():
    prior = "https://example.org/prior"
    missing = "https://example.org/missing"
    result_uri = "https://example.org/record"
    document = sbol3.Document()
    document.read_string(
        f"<{result_uri}> a <http://www.w3.org/ns/prov#Activity>, <http://sbols.org/v3#TopLevel> ; "
        f"<http://www.w3.org/ns/prov#wasInformedBy> <{prior}>, <{missing}> .",
        sbol3.TURTLE,
    )
    references = sbol3.Document()
    references.add(sbol3.Activity(prior))

    trace = trace_process(document, result_uri, references)
    record = trace.records[result_uri]
    assert isinstance(record, ActivityRecord)
    assert record.informed_by == (missing, prior)
    assert prior in trace.records
    assert trace.unresolved == (missing,)
