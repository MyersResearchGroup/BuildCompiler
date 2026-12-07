from collections import Counter
from typing import assert_type

import sbol3

from build_planner.design import Part, Plasmid, recognition_sites
from build_planner.kits import basic, loop, moclo
from build_planner.sbol.index import index_collections
from build_planner.sbol.provenance import ActivityRecord, trace_process
from build_planner.sbol.records import index_top_levels, sorted_uris


def test_named_kit_constants_are_python_objects():
    assert_type(moclo.J23100, Part)
    assert_type(moclo.pJ23100_AB, Plasmid)
    assert_type(basic.BASIC_SEVA_15a_10, Plasmid)
    assert_type(loop.pOdd_1, Plasmid)
    assert moclo.parts.J23100 is moclo.J23100
    assert moclo.plasmids.pJ23100_AB is moclo.pJ23100_AB
    assert basic.plasmids.BASIC_SEVA_15a_10 is basic.BASIC_SEVA_15a_10
    assert loop.plasmids.pOdd_1 is loop.pOdd_1

    assert moclo.J23100 in moclo.PROMOTERS
    assert moclo.pJ23100_AB in moclo.CIDAR_MOCLO.plasmids
    assert any(item.component is moclo.J23100 for item in moclo.pJ23100_AB.features)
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
            assert {bindings[item].identity for item in component.features} == set(
                features
            )
            for occurrence in component.features:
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
    assert len(cidar.members) == 109
    plasmids = [obj for obj in cidar.members.values() if isinstance(obj, Plasmid)]
    assert len(plasmids) == 30
    assert all(not recognition_sites(item) for item in plasmids)
    assert not index.unresolved
    assert len(index.for_kit(basic.SBOL_PRESET.identity).members) == 30
    assert len(index.for_kit(loop.SBOL_PRESET.identity).members) == 8
    assert moclo.load_catalog() is not documents[0]


def test_annotations_on_richer_records_take_precedence():
    catalog = moclo.load_catalog()
    index = index_collections(catalog, kits=(moclo.SBOL_PRESET,))
    original = next(
        item for item in index.members.values() if isinstance(item, Plasmid)
    )
    assert original.identity is not None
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
    (site,) = recognition_sites(local.members[original.identity])
    assert site.identity == replacement.features[0].identity
    assert len(site.locations) == 1
    assert isinstance(document.find(site.locations[0]), sbol3.Range)
    assert not recognition_sites(index.members[original.identity])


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

    record = index_collections(document).members[owner.identity]
    assert {site.identity for site in recognition_sites(record)} == {
        inherited.identity,
        merged.identity,
    }
    assert tuple(
        feature.part.identity if feature.part is not None else feature.ref
        for feature in record.features
    ) == ((definition.identity,) * 3)


def test_provenance_references_resolve_across_documents():
    prior = "https://example.org/prior"
    missing = "https://example.org/missing"
    result_uri = "https://example.org/record"
    document = sbol3.Document()
    # wasInformedBy targets are owned activities, so both have to be in the
    # file for pySBOL3 to read the links. The source document then keeps only
    # the record; the prior activity is supplied by the reference document.
    document.read_string(
        f"<{result_uri}> a <http://www.w3.org/ns/prov#Activity>, <http://sbols.org/v3#TopLevel> ; "
        f"<http://www.w3.org/ns/prov#wasInformedBy> <{prior}>, <{missing}> . "
        f"<{prior}> a <http://www.w3.org/ns/prov#Activity>, <http://sbols.org/v3#TopLevel> . "
        f"<{missing}> a <http://www.w3.org/ns/prov#Activity>, <http://sbols.org/v3#TopLevel> .",
        sbol3.TURTLE,
    )
    recorded = document.find(result_uri)
    assert isinstance(recorded, sbol3.Activity)
    document.objects = [recorded]
    references = sbol3.Document()
    references.add(sbol3.Activity(prior))

    trace = trace_process(document, result_uri, references)
    record = trace.records[result_uri]
    assert isinstance(record, ActivityRecord)
    assert record.informed_by == (missing, prior)
    assert prior in trace.records
    assert trace.unresolved == (missing,)


def test_acceptors_declare_what_they_select_for():
    assert {
        moclo.CIDAR_MOCLO.resistances[item] for item in moclo.CIDAR_MOCLO.acceptors
    } == {"ampicillin", "kanamycin"}

    markers = [basic.BASIC.resistances.get(item) for item in basic.BASIC.acceptors]
    assert None not in markers
    assert Counter(markers) == {
        "ampicillin": 5,
        "kanamycin": 5,
        "chloramphenicol": 5,
        "streptomycin": 5,
        "tetracycline": 5,
        "gentamicin": 5,
    }
