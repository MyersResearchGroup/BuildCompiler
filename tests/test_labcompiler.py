from pathlib import Path

from lab import Protocol
from lab.deck import Deck
from lab.equipment import LabwareModel, LiquidHandler
from lab.experiments.cloning import assembly_deck
from lab.labware import PLATE_96, ContainerSpec
from pytest import MonkeyPatch

from buildcompiler.catalog import PartKit
from buildcompiler.compile import PlannedProtocol
from buildcompiler.design import Part
from buildcompiler.planner import Plan


def test_build_plan_pairs_each_protocol_with_its_deck():
    incoming = Deck(containers=(ContainerSpec(id="incoming", labware=PLATE_96),))
    checked = Deck(containers=(ContainerSpec(id="checked", labware=PLATE_96),))
    record = Protocol("Record incoming inventory")
    review = Protocol("Check inventory records")
    plan = Plan(
        objective=Part(),
        catalog=PartKit(name="Catalog", components=()),
        protocols=(
            PlannedProtocol(protocol=record, deck=incoming, level=1),
            PlannedProtocol(protocol=review, deck=checked, level=2),
        ),
    )

    first, second = plan.protocols
    assert first.protocol is record and first.deck is incoming
    assert second.protocol is review and second.deck is checked


def test_build_plan_compiles_each_protocol_with_its_deck(
    monkeypatch: MonkeyPatch,
) -> None:
    incoming = Deck(containers=(ContainerSpec(id="incoming", labware=PLATE_96),))
    record = Protocol("Record incoming inventory")
    plan = Plan(
        objective=Part(),
        catalog=None,
        protocols=(PlannedProtocol(protocol=record, deck=incoming),),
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

    monkeypatch.setattr("buildcompiler.compile.compile_protocol", compile_protocol)
    monkeypatch.setenv("LAB_HOME", "/tmp/buildcompiler-lab")

    assert plan.compile(LiquidHandler.OT2) == (record,)
    assert calls == [
        (
            record,
            incoming,
            LiquidHandler.OT2,
            Path("/tmp/buildcompiler-lab/Record incoming inventory/OT-2"),
        )
    ]


def test_build_plan_lowers_a_thermal_deck_for_star_without_changing_ot2(
    monkeypatch: MonkeyPatch,
) -> None:
    logical = assembly_deck()
    record = Protocol("Level 1 assembly of GFP")
    plan = Plan(
        objective=Part(name="GFP"),
        catalog=PartKit(name="BASIC", components=()),
        protocols=(PlannedProtocol(protocol=record, deck=logical),),
    )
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

    monkeypatch.setattr("buildcompiler.compile.compile_protocol", compile_protocol)
    monkeypatch.setenv("LAB_HOME", "/tmp/buildcompiler-lab")

    assert plan.compile(LiquidHandler.OT2) == (record,)
    assert plan.compile(LiquidHandler.STAR) == (record,)
    ot2_deck, ot2_handler, ot2_directory = calls[0]
    star_deck, star_handler, star_directory = calls[1]
    assert ot2_handler is LiquidHandler.OT2 and ot2_deck is logical
    assert ot2_directory == Path(
        "/tmp/buildcompiler-lab/BASIC/Level 1 assembly of GFP/OT-2"
    )
    assert star_handler is LiquidHandler.STAR
    assert star_directory == Path(
        "/tmp/buildcompiler-lab/BASIC/Level 1 assembly of GFP/Hamilton STAR (PyLabRobot)"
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
    plan = Plan(
        objective=Part(name="GFP"),
        catalog=PartKit(name="BASIC", components=()),
        protocols=(PlannedProtocol(protocol=record, deck=assembly_deck()),),
    )
    calls: list[tuple[Protocol, Path]] = []

    def compile_protocol(protocol: Protocol, *, to: Path) -> Protocol:
        calls.append((protocol, to))
        return protocol

    monkeypatch.setattr("buildcompiler.compile.compile_protocol", compile_protocol)
    monkeypatch.setenv("LAB_HOME", "/tmp/buildcompiler-lab")

    assert plan.compile(None) == (record,)
    assert calls == [
        (
            record,
            Path("/tmp/buildcompiler-lab/BASIC/Level 1 assembly of GFP/Manual"),
        )
    ]
