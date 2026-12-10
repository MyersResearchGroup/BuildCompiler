"""Stubs for pure-Python SBOL 2 to SBOL 3 conversion."""

from dataclasses import dataclass
from enum import Enum
from typing import NamedTuple

import rdflib

class WarningKind(str, Enum):
    IDENTITY_COLLISION = "IdentityCollision"
    LOCATION_PRESERVED_AS_BACKPORT = "LocationPreservedAsBackport"
    LOCATION_WITHOUT_SEQUENCE = "LocationWithoutSequence"
    NAMESPACE_FALLBACK = "NamespaceFallback"
    ORPHAN_COMPONENT_REFERENCE = "OrphanComponentReference"
    SEQUENCE_ANNOTATION_WITH_COMPONENT = "SequenceAnnotationWithComponent"
    SYNTHESIZED_VERSION = "SynthesizedVersion"
    UNKNOWN_SBOL2_TYPE = "UnknownSbol2Type"
    UNRESOLVABLE_CONSTRAINT_TO_MAPS_TO = "UnresolvableConstraintToMapsTo"
    UNRESOLVED_MAPS_TO = "UnresolvedMapsTo"
    UNSUPPORTED_REFINEMENT = "UnsupportedRefinement"
    UNSUPPORTED_SBOL3_TYPE = "UnsupportedSbol3Type"

@dataclass(frozen=True)
class ConversionWarning:
    kind: WarningKind
    subject: str | None
    message: str

@dataclass
class ConversionReport:
    direction: str
    warnings: list[ConversionWarning]
    input_triples: int
    output_triples: int

class ConversionResult(NamedTuple):
    graph: rdflib.Graph
    report: ConversionReport

@dataclass
class UpgradeOptions:
    default_namespace: str | None = ...
    preserve_backport: bool = ...
    namespaces: list[str] | None = ...

@dataclass
class DowngradeOptions: ...

def upgrade(
    source: object, options: UpgradeOptions | None = ..., fmt: str | None = ...
) -> ConversionResult: ...
def downgrade(
    source: object, options: DowngradeOptions | None = ..., fmt: str | None = ...
) -> ConversionResult: ...
