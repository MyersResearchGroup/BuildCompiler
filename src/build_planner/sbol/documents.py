"""Read SBOL 2 or SBOL 3 content and find the designs a document holds.

SBOLCanvas writes SBOL 2, so an SBOL 2 source is upgraded before the rest of
this package reads it.

A canvas document holds a functional module beside the DNA it describes:
the module places the same parts as the design and carries the interactions
between their products. ``design_roots`` selects the DNA, so a reader starts
from the construct rather than from the module that annotates it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import rdflib
import sbol3
from sbol_utilities.convert import upgrade
from sbol_utilities.rdf_io import load_graph

from .reader import ImportIssue
from .records import identity_of, reference_uri

__all__ = ["SBOL2_NAMESPACE", "SourceDocument", "design_roots", "read_sbol"]

SBOL2_NAMESPACE = "http://sbols.org/v2#"

_DNA = sbol3.SBO_DNA


@dataclass(frozen=True, slots=True)
class SourceDocument:
    """An SBOL 3 document and what reaching it cost.

    ``upgraded`` marks a document that arrived as SBOL 2. ``issues`` are the
    conversion's own warnings: detail that has no SBOL 3 home, such as a
    canvas location, and which the upgrade preserved as backport RDF.
    """

    document: sbol3.Document
    issues: tuple[ImportIssue, ...] = ()
    upgraded: bool = False


def read_sbol(source: Any, fmt: str | None = None) -> SourceDocument:
    """Read RDF text, an rdflib graph, or an SBOL document as SBOL 3.

    ``fmt`` names the RDF syntax when the source does not announce it.
    An SBOL 2 source is upgraded; an SBOL 3 source is loaded unchanged.
    """
    graph = load_graph(source, fmt)
    if not holds_sbol2(graph):
        return SourceDocument(_document(graph))
    result = upgrade(graph)
    issues = tuple(
        ImportIssue(
            identity=warning.subject or "",
            message=warning.message,
            reference=str(warning.kind),
        )
        for warning in result.report.warnings
    )
    return SourceDocument(_document(result.graph), issues, upgraded=True)


def holds_sbol2(graph: rdflib.Graph) -> bool:
    """Whether any triple names an SBOL 2 term."""
    return any(
        str(term).startswith(SBOL2_NAMESPACE)
        for triple in graph
        for term in (triple[1], triple[2])
    )


def design_roots(document: sbol3.Document) -> tuple[str, ...]:
    """Return the URIs of the DNA constructs this document describes.

    A construct is a DNA component that places other components. One inside
    another is part of that larger construct, so only the outermost are
    returned. A functional module places the same parts to carry interactions
    between their products; it is not DNA, and it is not a construct.
    """
    constructs = {
        identity_of(record): record
        for record in document.objects
        if isinstance(record, sbol3.Component)
        and _DNA in {str(item) for item in record.types}
        and any(
            isinstance(feature, sbol3.SubComponent) for feature in record.features
        )
    }
    placed = {
        reference_uri(feature.instance_of)
        for record in constructs.values()
        for feature in record.features
        if isinstance(feature, sbol3.SubComponent)
    }
    return tuple(sorted(uri for uri in constructs if uri not in placed))


def _document(graph: rdflib.Graph) -> sbol3.Document:
    document = sbol3.Document()
    document.read_string(graph.serialize(format="nt"), sbol3.NTRIPLES)
    return document
