from pathlib import Path

from lab import Protocol
from lab.deck import Deck
from lab.equipment import LabwareModel, LiquidHandler
from lab.experiments.cloning import assembly_deck, build_assembly
from lab.experiments.cloning.types import Assembly as LabAssembly
from lab.labware import PLATE_96, ContainerSpec
from pytest import MonkeyPatch, raises

from build_planner.catalog import PartKit
from build_planner.compile import PlannedProtocol, compile_protocols
from build_planner.design import Circuit, Part, Plasmid, TranscriptionUnit
from build_planner.inventory import Inventory
from build_planner.planner import BuildPlanner


def test_compiles_each_protocol_with_its_deck(
    monkeypatch: MonkeyPatch,
) -> None:
    incoming = Deck(containers=(ContainerSpec(id="incoming", labware=PLATE_96),))
    checked = Deck(containers=(ContainerSpec(id="checked", labware=PLATE_96),))
    record = Protocol("Record incoming inventory")
    review = Protocol("Check inventory records")
    entries = (
        PlannedProtocol(protocol=record, deck=incoming, level=1),
        PlannedProtocol(protocol=review, deck=checked, level=2),
    )
    calls: list[tuple[Protocol, Deck, LiquidHandler, Path]] = []

    def compile_protocol(
        protocol: Protocol,
        *,
        deck: Deck,
        liquid_handler: LiquidHandler,
        to: Path,
    ) -> Protocol:
        calls.append((protocol, deck, liquid_handler, to))
        return protocol

    monkeypatch.setattr("build_planner.compile.compile_protocol", compile_protocol)
    monkeypatch.setenv("LAB_HOME", "/tmp/build_planner-lab")

    assert compile_protocols(entries, LiquidHandler.OT2) == (record, review)
    assert calls == [
        (
            record,
            incoming,
            LiquidHandler.OT2,
            Path("/tmp/build_planner-lab/Record incoming inventory/OT-2"),
        ),
        (
            review,
            checked,
            LiquidHandler.OT2,
            Path("/tmp/build_planner-lab/Check inventory records/OT-2"),
        ),
    ]


def test_build_plan_lowers_a_thermal_deck_for_star_without_changing_ot2(
    monkeypatch: MonkeyPatch,
) -> None:
    logical = assembly_deck()
    record = Protocol("Level 1 assembly of GFP")
    catalog = PartKit(name="BASIC", components=())
    entries = (PlannedProtocol(protocol=record, deck=logical),)
    calls: list[tuple[Deck, LiquidHandler, Path]] = []

    def compile_protocol(
        protocol: Protocol,
        *,
        deck: Deck,
        liquid_handler: LiquidHandler,
        to: Path,
    ) -> Protocol:
        calls.append((deck, liquid_handler, to))
        return protocol

    monkeypatch.setattr("build_planner.compile.compile_protocol", compile_protocol)
    monkeypatch.setenv("LAB_HOME", "/tmp/build_planner-lab")

    assert compile_protocols(entries, LiquidHandler.OT2, catalog=catalog) == (record,)
    assert compile_protocols(entries, LiquidHandler.STAR, catalog=catalog) == (record,)
    ot2_deck, ot2_handler, ot2_directory = calls[0]
    star_deck, star_handler, star_directory = calls[1]
    assert ot2_handler is LiquidHandler.OT2 and ot2_deck is logical
    assert ot2_directory == Path(
        "/tmp/build_planner-lab/BASIC/Level 1 assembly of GFP/OT-2"
    )
    assert star_handler is LiquidHandler.STAR
    assert star_directory == Path(
        "/tmp/build_planner-lab/BASIC/Level 1 assembly of GFP/Hamilton STAR (PyLabRobot)"
    )
    layout = star_deck.layout_for(LiquidHandler.STAR)
    assert layout is not None
    assert layout.external_thermal_resources == ("reagents", "products")
    assert [(item.container, item.model) for item in layout.placements] == [
        ("reagents", LabwareModel.CORNING_96_360_UL),
        ("products", LabwareModel.AZENTA_96_PCR_200_UL),
    ]


def test_build_plan_compiles_a_manual_worksheet(monkeypatch: MonkeyPatch) -> None:
    record = Protocol("Level 1 assembly of GFP")
    catalog = PartKit(name="BASIC", components=())
    entries = (PlannedProtocol(protocol=record, deck=assembly_deck()),)
    calls: list[tuple[Protocol, Path]] = []

    def compile_protocol(protocol: Protocol, *, to: Path) -> Protocol:
        calls.append((protocol, to))
        return protocol

    monkeypatch.setattr("build_planner.compile.compile_protocol", compile_protocol)
    monkeypatch.setenv("LAB_HOME", "/tmp/build_planner-lab")

    assert compile_protocols(entries, None, catalog=catalog) == (record,)
    assert calls == [
        (
            record,
            Path("/tmp/build_planner-lab/BASIC/Level 1 assembly of GFP/Manual"),
        )
    ]


def test_plan_compilation_reuses_material_uris_and_writes_distinct_bundles(
    monkeypatch: MonkeyPatch, tmp_path: Path
) -> None:
    first = Part(name="First")
    second = Part(name="Second")
    backbone = Plasmid(name="Backbone")
    design = Circuit(
        "Parent", TranscriptionUnit("Unit", first), TranscriptionUnit("Unit", second)
    )
    catalog = PartKit(
        name="Example", components=(first, second, backbone), acceptors=(backbone,)
    )
    first_uri = "https://example.org/First"
    aliases = PartKit(
        name="Reference catalog", components=(first,), identities={first: first_uri}
    )
    plan = BuildPlanner(aliases, catalog).plan(
        design, inventory=Inventory.entire(catalog)
    )
    assert plan.catalog is catalog
    assemblies: list[LabAssembly] = []

    def record_assembly(entries: tuple[LabAssembly, ...], *, name: str) -> Protocol:
        assemblies.extend(entries)
        return build_assembly(entries, name=name)

    monkeypatch.setattr("build_planner.compile.build_assembly", record_assembly)
    monkeypatch.setenv("LAB_HOME", str(tmp_path))

    results = plan.compile(None)
    left, right, parent = assemblies
    assert left.parts[0].identity == first_uri
    assert left.product.identity != right.product.identity
    assert tuple(parent.parts) == (left.product, right.product)
    assert len({entry.directory for entry in results}) == 3
    assert len(list(tmp_path.rglob("protocol.html"))) == 3


def test_plan_compilation_reports_conflicting_compiler_labels(
    monkeypatch: MonkeyPatch, tmp_path: Path
) -> None:
    left = Part(identity="https://example.org/first/Part")
    right = Part(identity="https://example.org/second/Part")
    backbone = Plasmid(name="Backbone")
    design = TranscriptionUnit("Unit", left, right)
    catalog = PartKit(
        name="Example", components=(left, right, backbone), acceptors=(backbone,)
    )
    plan = BuildPlanner(catalog).plan(design, inventory=Inventory.entire(catalog))
    monkeypatch.setenv("LAB_HOME", str(tmp_path))

    with raises(ValueError, match="Two part IRIs extract to the same name"):
        plan.compile(None)
    assert not list(tmp_path.iterdir())
