"""Read the SBOL catalog a kit ships beside its Python definitions."""

from __future__ import annotations

__all__ = ["catalog_loader"]

from collections.abc import Callable
from importlib.resources import files

import sbol3


def catalog_loader(package: str, filename: str) -> Callable[[], sbol3.Document]:
    """Return a function that reads ``filename`` from ``package`` as Turtle."""

    def load_catalog() -> sbol3.Document:
        document = sbol3.Document()
        text = files(package).joinpath(filename).read_text(encoding="utf-8")
        document.read_string(text, sbol3.TURTLE)
        return document

    load_catalog.__doc__ = f"Read the archived {filename} catalog."
    return load_catalog
