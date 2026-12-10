"""Where a document came from, and which SBOL version wrote it.

SBOLCanvas writes SBOL 2, so an SBOL 2 source is upgraded here and the rest
of this package reads SBOL 3 only. This is the whole of that boundary: what a
document means, and which of its components are designs, is read elsewhere.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import rdflib
import sbol3
from sbol_utilities.convert import upgrade
from sbol_utilities.rdf_io import load_graph

from .reader import ImportIssue

__all__ = ["SBOL2_NAMESPACE", "SourceDocument", "read_sbol"]

SBOL2_NAMESPACE = "http://sbols.org/v2#"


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


def _document(graph: rdflib.Graph) -> sbol3.Document:
    document = sbol3.Document()
    document.read_string(graph.serialize(format="nt"), sbol3.NTRIPLES)
    return document
