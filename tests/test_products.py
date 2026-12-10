"""The plasmids a plan builds."""

from pathlib import Path

import sbol3

from build_planner import (
    BuildPlanner,
    Circuit,
    Holding,
    Inventory,
    Part,
    Plan,
    Plasmid,
    Role,
    Sequence,
    TranscriptionUnit,
)
from build_planner.catalog import PartKit
from build_planner.design import Definition, Order
from build_planner.kits import moclo
from build_planner.planner import Assembly
from build_planner.products import (
    backbone_of,
    built_plasmid,
    inserts_of,
    plasmid_markers,
)
from build_planner.sbol import Reader, design_roots, read_sbol

KIT = moclo.CIDAR_MOCLO
PARTS = moclo.parts
FILES = Path(__file__).parent / "test_files"

_VECTOR = ("https://identifiers.org/SO:0000755",)
_DNA = ("https://identifiers.org/SBO:0000251",)
_IUPAC = "https://identifiers.org/edam:format_1207"


def cidar_bench() -> Inventory:
    return Inventory(
        Holding(PARTS.R0040_pTet, 4),
        Holding(PARTS.C0012m_lacI, 4),
        Holding(PARTS.B0034, 8),
        Holding(PARTS.B0015, 4),
        Holding(PARTS.dva_backbone_core, 4),
    )


def canvas_design(name: str, construct: str):
    source = read_sbol((FILES / name).read_text())
    reader = Reader(source.document)
    for uri in design_roots(source.document):
        design = reader.read_design(uri)
        if (design.name or "").strip() == construct:
            return design
    raise AssertionError(construct)


def toggle_plan():
    design = canvas_design("sbolcanvas_toggle.xml", "pTet_TU")
    return BuildPlanner(KIT).plan(design, inventory=cidar_bench())


def only_product(plan: Plan) -> Plasmid | None:
    """The plasmid of a plan's single objective."""
    (objective,) = plan.objectives
    return plan.products[objective]


def test_a_plan_builds_one_plasmid_per_assembly() -> None:
    plan = toggle_plan()
    assert len(plan.plasmids) == len(plan.assemblies) == 1


def test_a_built_plasmid_is_circular_and_engineered() -> None:
    (plasmid,) = toggle_plan().plasmids
    assert isinstance(plasmid, Plasmid)
    assert plasmid.roles == ("https://identifiers.org/SO:0000637",)
    assert "https://identifiers.org/SO:0000988" in plasmid.types


def test_a_built_plasmid_carries_the_design_in_order() -> None:
    """Each part follows the fusion site it joins on, the backbone last."""
    (plasmid,) = toggle_plan().plasmids
    assert [part.name for part in inserts_of(plasmid)] == [
        "Fusion_Site_A",
        "R0040_pTet",
        "Fusion_Site_B",
        "B0034",
        "Fusion_Site_C",
        "C0012m_lacI",
        "Fusion_Site_D",
        "B0015",
        "Fusion_Site_E",
    ]


def test_a_built_plasmid_draws_on_fewer_materials_than_it_holds() -> None:
    """Fusion sites come with the parts, so no bench is charged for one."""
    (assembly,) = toggle_plan().assemblies
    assert [part.name for part in assembly.parts] == [
        "R0040_pTet",
        "B0034",
        "C0012m_lacI",
        "B0015",
    ]
    assert len(assembly.contents) == 10


def test_a_built_plasmid_joins_its_parts_on_their_overhangs() -> None:
    """The bases of a unit and the backbone it closes into, with no junction
    invented between them: the sites supply every one.

    The backbone carries the two BsaI sites, which is what lets the product be
    cut again for the assembly above it, so the insert carries none.
    """
    (plasmid,) = toggle_plan().plasmids
    (sequence,) = plasmid.sequences
    elements = sequence.elements
    assert elements is not None

    backbone = PARTS.dva_backbone_core.sequences[0].elements
    assert backbone is not None
    # The span closes at E, whose overhang opens the backbone.
    assert len(elements) == 1348 + len(backbone) + 4 == 3452
    assert elements.startswith("GGAG")
    assert elements.endswith(backbone)

    insert = elements[: -len(backbone) - 4]
    assert insert.count("GGTCTC") == insert.count("GAGACC") == 0
    assert elements.count("GGTCTC") == elements.count("GAGACC") == 1


def test_a_built_plasmid_closes_into_the_acceptor() -> None:
    (plasmid,) = toggle_plan().plasmids
    assert backbone_of(plasmid) is PARTS.dva_backbone_core


def test_a_circular_plasmid_declares_no_first_feature() -> None:
    """Precedence would claim a linear order a circle does not have."""
    (plasmid,) = toggle_plan().plasmids
    assert plasmid.order is Order.UNSPECIFIED
    assert plasmid.precedence == ()


def test_a_built_plasmid_takes_the_name_of_what_it_builds() -> None:
    plan = toggle_plan()
    (plasmid,) = plan.plasmids
    assert plasmid.name == plan.objectives[0].name


def test_the_product_is_the_plasmid_of_the_objective() -> None:
    plan = toggle_plan()
    product = only_product(plan)
    assert product is not None
    assert product.name == plan.objectives[0].name
    assert [part.name for part in inserts_of(product)] == [
        part.name for part in inserts_of(plan.plasmids[-1])
    ]


def test_a_held_objective_builds_nothing() -> None:
    """A plan with no assemblies has no product: the objective is on hand."""
    design = canvas_design("sbolcanvas_toggle.xml", "pTet_TU")
    bench = Inventory(*cidar_bench().holdings, Holding(design))
    plan = BuildPlanner(KIT).plan(design, inventory=bench)
    assert plan.assemblies == ()
    assert plan.plasmids == ()
    assert only_product(plan) is None


def test_each_level_builds_its_own_plasmid() -> None:
    promoter = Part(name="Promoter")
    unit = TranscriptionUnit("Unit", promoter)
    objective = Circuit("Design", unit, unit)
    vector = Plasmid(name="Vector", roles=_VECTOR)
    kit = PartKit(name="Catalog", components=(promoter, vector), acceptors=(vector,))
    plan = BuildPlanner(kit).plan(objective, inventory=Inventory.entire(kit))

    assert [assembly.level for assembly in plan.assemblies] == [1, 2]
    first, second = plan.plasmids
    assert [part.name for part in inserts_of(first)] == ["Promoter"]
    assert inserts_of(second) == (unit, unit)
    product = only_product(plan)
    assert product is not None
    assert product.name == "Design"


def test_a_marker_comes_from_the_backbone() -> None:
    (plasmid,) = toggle_plan().plasmids
    assert plasmid_markers([plasmid], KIT.resistances) == {plasmid: "ampicillin"}


def assembly_with(*sequences: str | None) -> Assembly:
    """One assembly whose parts and backbone carry these elements."""
    parts = tuple(
        Part(
            f"part{index}",
            Role.PROMOTER,
            sequences=(
                () if text is None else (Sequence(elements=text, encoding=_IUPAC),)
            ),
        )
        for index, text in enumerate(sequences[:-1])
    )
    tail = sequences[-1]
    backbone = Definition(
        name="Vector",
        types=_DNA,
        roles=_VECTOR,
        sequences=() if tail is None else (Sequence(elements=tail, encoding=_IUPAC),),
    )
    return Assembly(1, TranscriptionUnit("Built", *parts), parts, backbone)


def test_a_sequence_is_the_inputs_in_order() -> None:
    plasmid = built_plasmid(assembly_with("AAA", "CCC", "GGG"))
    (sequence,) = plasmid.sequences
    assert sequence.elements == "AAACCCGGG"
    assert sequence.encoding == _IUPAC


def test_no_sequence_when_an_input_has_none() -> None:
    """The shipped kits describe parts without elements, so this is the rule."""
    assert built_plasmid(assembly_with("AAA", None, "GGG")).sequences == ()
    assert built_plasmid(assembly_with("AAA", "CCC", None)).sequences == ()


def test_no_sequence_when_the_kit_supplies_none() -> None:
    """A kit without bases builds a plasmid that claims no sequence."""
    promoter = Part(name="Promoter")
    unit = TranscriptionUnit("Unit", promoter)
    vector = Plasmid(name="Vector", roles=_VECTOR)
    kit = PartKit(name="Catalog", components=(promoter, vector), acceptors=(vector,))
    plan = BuildPlanner(kit).plan(unit, inventory=Inventory.entire(kit))
    (plasmid,) = plan.plasmids
    assert plasmid.sequences == ()


def test_no_sequence_when_encodings_disagree() -> None:
    part = Part(
        "protein",
        Role.CDS,
        sequences=(Sequence(elements="MGS", encoding="https://example.org/protein"),),
    )
    backbone = Definition(
        name="Vector",
        types=_DNA,
        roles=_VECTOR,
        sequences=(Sequence(elements="AAA", encoding=_IUPAC),),
    )
    assembly = Assembly(1, TranscriptionUnit("Built", part), (part,), backbone)
    assert built_plasmid(assembly).sequences == ()


def test_a_named_plasmid_keeps_that_name() -> None:
    plasmid = built_plasmid(assembly_with("AAA", "GGG"), "pBuilt_AB")
    assert plasmid.name == "pBuilt_AB"


def test_a_unit_takes_the_sites_of_the_position_it_occupies() -> None:
    """A unit's place in its circuit decides the sites it is built on.

    The second unit opens where the first closes, so it is built on E and F
    rather than A and E, and the circuit closes where its last unit does. A
    unit the bench already holds still occupies its place in that order.
    """
    parts = moclo.parts
    units = (
        TranscriptionUnit("GFP", parts.J23100, parts.B0034, parts.E0040m_gfp),
        TranscriptionUnit("RFP", parts.J23106, parts.B0032, parts.E1010m_rfp),
    )
    bench = Inventory(
        *(
            Holding(part, 20)
            for part in (
                parts.J23100,
                parts.J23106,
                parts.B0034,
                parts.B0032,
                parts.E0040m_gfp,
                parts.E1010m_rfp,
                parts.dva_backbone_core,
                parts.dvk_backbone_core,
            )
        )
    )
    plan = BuildPlanner(KIT).plan(Circuit("Both", *units), inventory=bench)
    sites = [
        [
            item.name
            for item in assembly.contents
            if (item.name or "").startswith("Fusion")
        ]
        for assembly in plan.assemblies
    ]
    assert sites == [
        ["Fusion_Site_A", "Fusion_Site_B", "Fusion_Site_C", "Fusion_Site_E"],
        ["Fusion_Site_E", "Fusion_Site_B", "Fusion_Site_C", "Fusion_Site_F"],
        ["Fusion_Site_F"],
    ]


def circuit_bench(*extra: Holding) -> Inventory:
    parts = moclo.parts
    return Inventory(
        *(
            Holding(part, 40)
            for part in (
                parts.J23100,
                parts.J23106,
                parts.B0034,
                parts.B0032,
                parts.E0040m_gfp,
                parts.E1010m_rfp,
                parts.B0015,
                parts.dva_backbone_core,
                parts.dvk_backbone_core,
            )
        ),
        *extra,
    )


def reporter_units() -> tuple[TranscriptionUnit, TranscriptionUnit]:
    parts = moclo.parts
    return (
        TranscriptionUnit(
            "GFP", parts.J23100, parts.B0034, parts.E0040m_gfp, parts.B0015
        ),
        TranscriptionUnit(
            "RFP", parts.J23106, parts.B0032, parts.E1010m_rfp, parts.B0015
        ),
    )


def test_a_circuit_carries_the_bases_of_the_units_it_closes() -> None:
    """A unit gives up its closing site and backbone to the circuit.

    What it contributes is everything it holds but those two, because the
    site it closes at opens the next piece round the circle. The two units
    release 921 and 883 bases, which close on site F into a 2227 base vector.
    """
    gfp, rfp = reporter_units()
    plan = BuildPlanner(KIT).plan(Circuit("Both", gfp, rfp), inventory=circuit_bench())
    circuit = plan.assemblies[-1]
    assert [len(item) if item else None for item in circuit.bases] == [
        921,
        883,
        4,
        2227,
    ]
    (sequence,) = plan.plasmids[-1].sequences
    assert sequence.elements is not None
    assert len(sequence.elements) == 921 + 883 + 4 + 2227 == 4035


def test_a_unit_the_bench_holds_contributes_what_its_design_says() -> None:
    """Its bases are not on the component, but the kit describes its parts."""
    gfp, rfp = reporter_units()
    plan = BuildPlanner(KIT).plan(
        Circuit("Both", gfp, rfp), inventory=circuit_bench(Holding(gfp, 4))
    )
    assert [assembly.product.name for assembly in plan.assemblies] == [
        "RFP",
        "Both",
    ]
    circuit = plan.assemblies[-1]
    assert [len(item) if item else None for item in circuit.bases] == [
        921,
        883,
        4,
        2227,
    ]


def test_a_circuit_closes_on_the_site_its_last_position_ends_at() -> None:
    """Four units fill the standard's positions, the last closing on site H.

    No span begins at H, so the kit reads its overhang from the vector that
    closes on it. With that overhang the whole circle is known, and a circuit
    of every position the standard defines carries its bases.
    """
    parts = moclo.parts
    units = [
        TranscriptionUnit(
            f"U{index}", parts.J23100, parts.B0034, parts.E0040m_gfp, parts.B0015
        )
        for index in range(4)
    ]
    plan = BuildPlanner(KIT).plan(Circuit("Four", *units), inventory=circuit_bench())
    fourth, circuit = plan.assemblies[3], plan.assemblies[-1]
    assert [item.name for item in fourth.contents][-2] == "Fusion_Site_H"
    assert fourth.contents[-1] is fourth.backbone
    assert all(bases for bases in fourth.bases)
    assert all(bases for bases in circuit.bases)
    (sequence,) = plan.plasmids[-1].sequences
    assert sequence.elements is not None
    assert len(sequence.elements) == sum(len(bases or "") for bases in circuit.bases)


def test_the_kit_s_bases_rebuild_a_deposited_construct() -> None:
    """The plasmid this plans is the one the depositor recorded.

    pJ02B2Rm_AE is a level 1 construct Addgene deposits beside the parts it
    is built from, so planning it from those parts and comparing the result
    with the record checks every base the kit carries and the order the
    planner puts them in, against a molecule someone made.
    """
    parts = moclo.parts
    unit = TranscriptionUnit(
        "pJ02B2Rm", parts.J23102, parts.BCD2, parts.E1010m_rfp, parts.B0015
    )
    bench = Inventory(
        *(
            Holding(part, 8)
            for part in (
                parts.J23102,
                parts.BCD2,
                parts.E1010m_rfp,
                parts.B0015,
                parts.dva_backbone_core,
            )
        )
    )
    (plasmid,) = BuildPlanner(KIT).plan(unit, inventory=bench).plasmids
    (built,) = plasmid.sequences

    document = sbol3.Document()
    document.read(str(FILES / "pJ02B2Rm_AE.sbol3.ttl"))
    (deposited,) = [
        found for found in document.objects if isinstance(found, sbol3.Sequence)
    ]
    assert built.elements is not None and deposited.elements is not None
    assert built.elements.upper() == deposited.elements.upper()


def test_an_unknown_base_leaves_the_rest_of_the_plasmid_known() -> None:
    """A unit the bench holds is taken whole, and nothing looks inside it.

    Where the kit describes none of the parts a holding is drawn from, what
    it contributes cannot be known. A plasmid reporting the rest would be
    reporting a sequence missing the middle of itself, so it reports none,
    while what is known stays recorded: that is what lets a reader see
    where the gap falls.
    """
    opaque = TranscriptionUnit("Opaque", Part(name="Promoter"))
    _, rfp = reporter_units()
    plan = BuildPlanner(KIT).plan(
        Circuit("Both", opaque, rfp), inventory=circuit_bench(Holding(opaque, 4))
    )
    circuit = plan.assemblies[-1]
    assert [assembly.product.name for assembly in plan.assemblies] == ["RFP", "Both"]
    assert plan.plasmids[-1].sequences == ()
    unknown = [
        item.name
        for item, bases in zip(circuit.contents, circuit.bases, strict=True)
        if bases is None
    ]
    assert unknown == ["Opaque"]
    assert [len(bases) if bases else None for bases in circuit.bases] == [
        None,
        883,
        4,
        2227,
    ]
