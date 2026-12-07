"""Named SBOL part catalogs."""

from dataclasses import dataclass
from importlib.resources.abc import Traversable

import sbol3


@dataclass(frozen=True)
class KitPreset:
    """The SBOL collection roots used to read a kit from documents."""

    identity: str
    collections: tuple[str, ...]
    standard_uri: str | None = None

    def __post_init__(self) -> None:
        if not self.identity:
            raise ValueError("A part kit requires an identity")
        if not self.collections or not all(self.collections):
            raise ValueError("A part kit requires at least one SBOL collection URI")
        object.__setattr__(self, "collections", tuple(sorted(set(self.collections))))


def load_catalog_resource(resource: Traversable) -> sbol3.Document:
    document = sbol3.Document()
    document.read_string(resource.read_text(encoding="utf-8"), sbol3.TURTLE)
    return document
