"""The ontology terms this package reads and writes.

Systems Biology Ontology (SBO) terms type a component and Sequence Ontology
(SO) terms give it roles. Every term is held here in its identifiers.org form,
which is how SBOL 3 records it.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from enum import StrEnum

_IDENTIFIERS = "https://identifiers.org/"

SBO_DNA = f"{_IDENTIFIERS}SBO:0000251"
SBO_PROTEIN = f"{_IDENTIFIERS}SBO:0000252"
SBO_SIMPLE_CHEMICAL = f"{_IDENTIFIERS}SBO:0000247"
SBO_COMPLEX = f"{_IDENTIFIERS}SBO:0000253"
SBO_FUNCTIONAL_ENTITY = f"{_IDENTIFIERS}SBO:0000241"

SO_SEQUENCE_FEATURE = f"{_IDENTIFIERS}SO:0000110"
SO_RBS = f"{_IDENTIFIERS}SO:0000139"
SO_TERMINATOR = f"{_IDENTIFIERS}SO:0000141"
SO_PLASMID = f"{_IDENTIFIERS}SO:0000155"
SO_PROMOTER = f"{_IDENTIFIERS}SO:0000167"
SO_ORIGIN_OF_REPLICATION = f"{_IDENTIFIERS}SO:0000296"
SO_CDS = f"{_IDENTIFIERS}SO:0000316"
SO_ENGINEERED_PLASMID = f"{_IDENTIFIERS}SO:0000637"
SO_VECTOR = f"{_IDENTIFIERS}SO:0000755"
SO_ENGINEERED_REGION = f"{_IDENTIFIERS}SO:0000804"
SO_CIRCULAR = f"{_IDENTIFIERS}SO:0000988"
SO_RECOGNITION_SITE = f"{_IDENTIFIERS}SO:0001687"
SO_FUSION_SITE = f"{_IDENTIFIERS}SO:0001953"

#: The types of a DNA part, and of a circular DNA molecule.
DNA = (SBO_DNA,)
CIRCULAR_DNA = (SBO_DNA, SO_CIRCULAR)


class Role(StrEnum):
    PROMOTER = SO_PROMOTER
    RBS = SO_RBS
    CDS = SO_CDS
    TERMINATOR = SO_TERMINATOR
    FUSION_SITE = SO_FUSION_SITE


_SO_TERM = re.compile(
    r"https?://(?:identifiers\.org/(?:so/)?|purl\.obolibrary\.org/obo/)SO[:_](?P<id>.+)"
)


def role_accession(role: str) -> str:
    """Reduce any common spelling of a Sequence Ontology term to ``SO:nnnnnnn``.

    A role outside the Sequence Ontology is returned unchanged.
    """
    match = _SO_TERM.fullmatch(role)
    return f"SO:{match['id'].replace('SO_', 'SO:')}" if match else role


def role_uri(role: Role | str) -> str:
    """Return the identifiers.org form of a Sequence Ontology role."""
    accession = role_accession(str(role))
    if accession.startswith("SO:"):
        return f"{_IDENTIFIERS}{accession}"
    return accession


def accessions(roles: Iterable[str]) -> frozenset[str]:
    """The accessions of these roles, however each is spelled."""
    return frozenset(map(role_accession, roles))


PLASMID_ROLES = accessions((SO_PLASMID, SO_ENGINEERED_PLASMID))

#: Roles that make a component a basic part rather than a general definition.
PART_ROLES = accessions((*Role, SO_FUSION_SITE, SO_RECOGNITION_SITE))
