from lab import Protocol
from lab.deck import Deck
from lab.labware import PLATE_96, ContainerSpec

from buildcompiler.design import Part, PartKit
from buildcompiler.planner import BuildPlan, PlannedProtocol


def test_build_plan_pairs_each_protocol_with_its_deck():
    incoming = Deck(containers=(ContainerSpec(id="incoming", labware=PLATE_96),))
    checked = Deck(containers=(ContainerSpec(id="checked", labware=PLATE_96),))
    record = Protocol("Record incoming inventory")
    review = Protocol("Check inventory records")
    plan = BuildPlan(
        objective=Part(),
        kit=PartKit(name="Catalog", components=()),
        protocols=(
            PlannedProtocol(protocol=record, deck=incoming, level=1),
            PlannedProtocol(protocol=review, deck=checked, level=2),
        ),
    )

    first, second = plan.protocols
    assert first.protocol is record and first.deck is incoming
    assert second.protocol is review and second.deck is checked
