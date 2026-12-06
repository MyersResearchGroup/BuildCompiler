"""Read pySBOL2 records across documents by exact identity."""

import sbol2


def index_top_levels(*documents: sbol2.Document) -> dict[str, sbol2.SBOLObject]:
    """Index exact URIs, preferring the first document for duplicate records."""
    objects: dict[str, sbol2.SBOLObject] = {}
    for document in documents:
        for obj in document.SBOLObjects.values():
            objects.setdefault(obj.identity, obj)
    return objects


def sorted_uris(values: str | list[str] | None) -> tuple[str, ...]:
    """Normalize scalar and list-valued pySBOL2 references."""
    if isinstance(values, str):
        return (values,) if values else ()
    return tuple(sorted(set(values or [])))
