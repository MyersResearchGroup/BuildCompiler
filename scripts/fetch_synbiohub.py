"""Download a kit's catalog from SynBioHub.

SynBioHub serves a private collection only to the account that holds it, so
this runs under the operator's own credentials, read from the environment:

    SBH_USERNAME, SBH_PASSWORD

Both are read from the process environment or a ``.env`` beside the project
root, and neither is written to the output or the console.

    uv run python scripts/fetch_synbiohub.py search CIDAR
    uv run python scripts/fetch_synbiohub.py pull <collection-uri> parts.ttl

``search`` names the collections an account can reach, which is how a
collection's real URI is found. ``pull`` writes one collection and everything
it references as SBOL 2, the form SynBioHub stores, leaving conversion to
``read_sbol``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import sbol2

SYNBIOHUB = "https://synbiohub.org"

#: SBOL 2 types worth naming in a search: a parts collection, and the
#: component definitions a collection is usually found through.
COLLECTION = "http://sbols.org/v2#Collection"
COMPONENT = "http://sbols.org/v2#ComponentDefinition"


def credentials() -> tuple[str, str]:
    """The account to log in as, from the environment or a local ``.env``."""
    values = dict(os.environ)
    env_file = Path(__file__).resolve().parent.parent / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            name, sep, value = line.partition("=")
            if sep and not name.lstrip().startswith("#"):
                values.setdefault(name.strip(), value.strip().strip("\"'"))
    user = values.get("SBH_USERNAME")
    password = values.get("SBH_PASSWORD")
    if not user or not password:
        raise SystemExit("Set SBH_USERNAME and SBH_PASSWORD in the environment or .env")
    return user, password


def shop() -> sbol2.PartShop:
    user, password = credentials()
    part_shop = sbol2.PartShop(SYNBIOHUB)
    part_shop.login(user, password)
    return part_shop


def search(text: str) -> None:
    """Print the collections and components an account can reach for ``text``."""
    part_shop = shop()
    for label, object_type in (("collection", COLLECTION), ("component", COMPONENT)):
        found = part_shop.search_general(text, object_type, 0, 50)
        print(f"\n{len(found)} {label} results for {text!r}:")
        for record in found:
            name = getattr(record, "name", None) or getattr(record, "displayId", "")
            print(f"  {record.identity}\n      {name}")


def pull(uri: str, destination: Path) -> None:
    """Write one collection, and everything it references, as SBOL 2."""
    document = sbol2.Document()
    shop().pull(uri, document, True)
    document.write(str(destination))
    sequences = sum(1 for _ in document.sequences)
    print(
        f"Wrote {destination} "
        f"({len(document.componentDefinitions)} components, {sequences} sequences)"
    )
    if not sequences:
        print("This collection carries no sequences; another source is needed.")


def main() -> None:
    match sys.argv[1:]:
        case ["search", text]:
            search(text)
        case ["pull", uri, destination]:
            pull(uri, Path(destination))
        case _:
            raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
