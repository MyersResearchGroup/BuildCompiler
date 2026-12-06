"""The pySBOL2 1.4.1 interface used by BuildCompiler."""

from collections.abc import Iterator, Mapping
from os import PathLike
from typing import Generic, TypeVar

SBOL_RESTRICTION_PRECEDES: str

# pySBOL2 unwraps Property descriptors into plain values when attributes are read.
class SBOLObject:
    identity: str

class Identified(SBOLObject):
    displayId: str | None
    name: str | None
    wasDerivedFrom: list[str]
    wasGeneratedBy: list[str]

class TopLevel(Identified): ...

_T = TypeVar("_T", bound=Identified)

class OwnedObject(Generic[_T]):
    def __iter__(self) -> Iterator[_T]: ...
    def __len__(self) -> int: ...
    def __getitem__(self, key: str | int) -> _T: ...
    def create(self, uri: str, builder: type[_T] | None = None) -> _T: ...

class Collection(TopLevel):
    members: list[str]
    def __init__(
        self, uri: str = ..., version: str = ..., *, type_uri: str = ...
    ) -> None: ...

class Implementation(TopLevel):
    built: str | None
    def __init__(
        self, uri: str = ..., version: str = ..., *, type_uri: str = ...
    ) -> None: ...

class Component(Identified):
    definition: str | None

class FunctionalComponent(Identified):
    definition: str | None

class Module(Identified):
    definition: str | None

class _SequenceConstraint(Identified):
    subject: str | None
    object: str | None
    restriction: str | None

class ComponentDefinition(TopLevel):
    types: list[str]
    roles: list[str]
    components: OwnedObject[Component]
    sequenceConstraints: OwnedObject[_SequenceConstraint]
    def __init__(
        self,
        uri: str = ...,
        component_type: str = ...,
        version: str = ...,
        type_uri: str = ...,
    ) -> None: ...

class VariableComponent(Identified):
    variable: str | None
    repeat: str | None
    variants: list[str]
    variantCollections: list[str]
    variantDerivations: list[str]

class CombinatorialDerivation(TopLevel):
    masterTemplate: str | None
    variableComponents: OwnedObject[VariableComponent]

class Participation(Identified):
    participant: str | None
    roles: list[str]

class Interaction(Identified):
    types: list[str]
    participations: OwnedObject[Participation]

class ModuleDefinition(TopLevel):
    roles: list[str]
    functionalComponents: OwnedObject[FunctionalComponent]
    interactions: OwnedObject[Interaction]
    modules: OwnedObject[Module]
    def __init__(
        self, uri: str = ..., version: str = ..., type_uri: str = ...
    ) -> None: ...

class Usage(Identified):
    entity: str | None
    roles: list[str]

class Association(Identified):
    agent: str | None
    plan: str | None
    roles: list[str]

class Activity(TopLevel):
    types: str | None
    wasInformedBy: list[str]
    usages: OwnedObject[Usage]
    associations: OwnedObject[Association]
    def __init__(
        self,
        uri: str = ...,
        action_type: str = ...,
        version: str = ...,
        type_uri: str = ...,
    ) -> None: ...

class Document(Identified):
    SBOLObjects: Mapping[str, SBOLObject]
    componentDefinitions: OwnedObject[ComponentDefinition]
    moduleDefinitions: OwnedObject[ModuleDefinition]
    collections: OwnedObject[Collection]
    implementations: OwnedObject[Implementation]
    combinatorialderivations: OwnedObject[CombinatorialDerivation]
    activities: OwnedObject[Activity]
    def __init__(self, filename: str | PathLike[str] | None = ...) -> None: ...
    def add(self, sbol_obj: SBOLObject) -> None: ...
    def read(self, filename: str | PathLike[str]) -> None: ...
    def writeString(self) -> str: ...
