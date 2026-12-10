"""Stubs for reading an SBOL document of any syntax into a graph."""

import rdflib

def load_graph(source: object, fmt: str | None = ...) -> rdflib.Graph: ...
