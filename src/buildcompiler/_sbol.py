"""Read SBOL identities across documents without merging them."""

import sbol2


def top_levels(*documents: sbol2.Document) -> dict[str, sbol2.TopLevel]:
    """Index exact URIs, preferring the first document for duplicate records."""
    objects = {}
    for document in documents:
        for obj in document.SBOLObjects.values():
            objects.setdefault(obj.identity, obj)
    return objects


def uris(values: str | list[str] | None) -> list[str]:
    """Normalize scalar and list-valued pySBOL2 references."""
    if isinstance(values, str):
        return [values] if values else []
    return sorted(set(values or []))
