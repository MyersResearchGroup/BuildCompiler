"""Match the CIDAR MoClo kit against a SynBioHub collection's sequences.

The kit names a part as a design calls it, such as ``B0034``. A collection
names the fragment a storage plasmid yields, such as ``B0034m_BC_66022``:
the same part, carrying the 5' fusion-site overhang of the span it occupies.
This reports how those two namings line up, so the mapping is read and
checked rather than assumed.

    uv run python -m build_planner.kits.moclo.import_cidar <collection.xml>
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Protocol, cast

import sbol2  # pyright: ignore[reportMissingTypeStubs]

from build_planner.catalog import display_key
from build_planner.design import DesignComponent
from build_planner.kits import moclo
from build_planner.vocab import accessions, role_accession

__all__ = []

#: A collection entry: a part name, the span it occupies, and SynBioHub's
#: own numeric suffix.
ENTRY = re.compile(r"^(?P<part>.+?)_(?P<span>[A-H][A-H])(?:_(?P<number>\d+))?$")

#: Role words a collection puts in a name beside the part, such as the
#: ``GFP`` of ``E0040m_GFP_CD``. The kit spells these as part of the name.
_PRODUCT = re.compile(
    r"_(?:GFP|RFP|YFP|lacI|laclI|tetR|luxR|araC|eBFP2)$", re.IGNORECASE
)


class _Sbol2Sequence(Protocol):
    identity: str
    elements: str


class _Sbol2Component(Protocol):
    displayId: str
    sequences: Iterable[str]


class _Sbol2Document(Protocol):
    sequences: Iterable[_Sbol2Sequence]
    componentDefinitions: Iterable[_Sbol2Component]

    def read(self, filename: str) -> None: ...


def collection_parts(path: Path) -> dict[str, list[tuple[str, str]]]:
    """Each part the collection carries, by name, as (span, elements)."""
    document = cast(_Sbol2Document, sbol2.Document())
    document.read(str(path))
    sequences = {record.identity: record.elements for record in document.sequences}
    found: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for component in document.componentDefinitions:
        match = ENTRY.match(component.displayId)
        if match is None:
            continue
        elements = next(
            (
                sequences[str(uri)]
                for uri in component.sequences
                if sequences.get(str(uri))
            ),
            "",
        )
        if elements:
            found[match["part"]].append((match["span"], elements.upper()))
    return dict(found)


def kit_leaves() -> dict[str, DesignComponent]:
    """The kit's own DNA leaves, by the key a design name reduces to."""
    leaves: dict[str, DesignComponent] = {}
    for member in moclo.CIDAR_MOCLO.components:
        if member.features or not member.name:
            continue
        if not accessions(member.roles):
            continue
        leaves[display_key(member.name)] = member
    return leaves


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    collected = collection_parts(Path(sys.argv[1]))
    leaves = kit_leaves()
    matched: list[tuple[str, str, int, str]] = []
    unmatched: list[str] = []
    for name, variants in sorted(collected.items()):
        key = display_key(_PRODUCT.sub("", name))
        member = leaves.get(key) or leaves.get(display_key(name))
        if member is None:
            unmatched.append(name)
            continue
        spans = ", ".join(sorted(span for span, _ in variants))
        matched.append((name, str(member.name), len(variants), spans))

    print(f"{len(matched)} of {len(collected)} collection parts match a kit member\n")
    print(f"  {'collection':26} {'kit member':18} {'n':>2}  spans")
    for name, member, count, spans in matched:
        print(f"  {name:26} {member:18} {count:>2}  {spans}")

    if unmatched:
        print(f"\n{len(unmatched)} collection parts match no kit member:")
        for name in unmatched:
            print(f"  {name}")

    claimed = {member for _, member, _, _ in matched}
    missing = sorted(
        str(member.name)
        for member in leaves.values()
        if str(member.name) not in claimed
        and role_accession(member.roles[0]) != "SO:0001953"
    )
    if missing:
        print(f"\n{len(missing)} kit members the collection does not supply:")
        for name in missing:
            print(f"  {name}")


if __name__ == "__main__":
    main()
