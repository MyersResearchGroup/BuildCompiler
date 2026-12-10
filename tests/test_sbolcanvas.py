"""Read SBOLCanvas documents, which arrive as SBOL 2."""

from pathlib import Path

import pytest

from build_planner.design import DesignComponent, Order, Part
from build_planner.sbol.reader import Reader, design_roots
from build_planner.sbol.source import SourceDocument, holds_sbol2, read_sbol

FILES = Path(__file__).parent / "test_files"
TOGGLE = FILES / "sbolcanvas_toggle.xml"
TWO_PROMOTERS = FILES / "sbolcanvas_two_promoters.xml"


def load(path: Path) -> SourceDocument:
    return read_sbol(path.read_text())


def constructs(path: Path) -> dict[str, DesignComponent]:
    """The designs in one document, by the name the canvas gave them."""
    document = load(path).document
    reader = Reader(document)
    designs = (reader.read_design(uri) for uri in design_roots(document))
    return {(design.name or "").strip(): design for design in designs}


def parts_of(design: DesignComponent) -> list[Part]:
    placed = [feature.part for feature in design.features]
    assert all(isinstance(part, Part) for part in placed)
    return [part for part in placed if isinstance(part, Part)]


def test_canvas_documents_are_sbol2() -> None:
    source = load(TOGGLE)
    assert source.upgraded
    assert holds_sbol2(source.document.graph()) is False


def test_sbol3_documents_pass_through() -> None:
    source = load(FILES / "moclo_parts_circuit.ttl")
    assert not source.upgraded
    assert source.issues == ()


def test_conversion_issues_name_their_subject() -> None:
    source = load(TOGGLE)
    kinds = {issue.reference for issue in source.issues}
    assert "SequenceAnnotationWithComponent" in kinds
    assert all(issue.identity for issue in source.issues)


def test_toggle_holds_two_constructs() -> None:
    """A canvas backbone is one construct. The toggle switch draws two."""
    assert sorted(constructs(TOGGLE)) == ["pLac_TU", "pTet_TU"]


def test_one_backbone_is_one_construct() -> None:
    assert len(design_roots(load(TWO_PROMOTERS).document)) == 1


def test_functional_module_is_not_a_construct() -> None:
    """The canvas module places the same parts to carry their interactions."""
    document = load(TOGGLE).document
    assert not any(uri.endswith("module1") for uri in design_roots(document))


def test_construct_parts_keep_their_canvas_order() -> None:
    unit = constructs(TOGGLE)["pTet_TU"]
    assert unit.order is Order.SPECIFIED
    assert [part.name for part in parts_of(unit)] == [
        "pTet",
        "RBS",
        "LacI_CDS",
        "Ter",
    ]


def test_construct_parts_carry_roles_and_no_sequence() -> None:
    """A canvas part is a role and a name: the shape planning resolves."""
    (design,) = constructs(TWO_PROMOTERS).values()
    parts = parts_of(design)
    assert [part.role for part in parts] == [
        "https://identifiers.org/SO:0000167",
        "https://identifiers.org/SO:0000167",
        "https://identifiers.org/SO:0000316",
        "https://identifiers.org/SO:0000141",
    ]
    assert all(not part.sequences or not part.sequences[0].elements for part in parts)


def test_text_and_path_sources_agree() -> None:
    assert design_roots(read_sbol(str(TOGGLE)).document) == design_roots(
        load(TOGGLE).document
    )


def test_unreadable_source_is_refused() -> None:
    with pytest.raises(TypeError):
        read_sbol(42)  # pyright: ignore[reportArgumentType]
