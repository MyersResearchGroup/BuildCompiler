"""Trace the activity and lineage already recorded in SBOL exports."""

from collections import defaultdict
from collections.abc import Iterator
from operator import attrgetter
from typing import TypedDict

import sbol2

from .sbol import index_top_levels, sorted_uris


class Usage(TypedDict):
    identity: str
    entity: str | None
    roles: list[str]


class Association(TypedDict):
    identity: str
    agent: str | None
    plan: str | None
    roles: list[str]


class Participation(TypedDict):
    participant: str | None
    definition: str | None
    roles: list[str]


class Interaction(TypedDict):
    identity: str
    types: list[str]
    participations: list[Participation]


class _Lineage(TypedDict):
    kind: str
    display_id: str | None
    generated_by: list[str]
    derived_from: list[str]


class ProcessRecord(_Lineage, total=False):
    built: str | None
    types: list[str]
    outputs: list[str]
    usages: list[Usage]
    associations: list[Association]
    informed_by: list[str]
    modules: list[str]
    interactions: list[Interaction]


class ProcessTrace(TypedDict):
    target: str
    records: dict[str, ProcessRecord]
    unresolved: list[str]


def _interactions(module: sbol2.ModuleDefinition) -> list[Interaction]:
    """Read the interaction representation used in pre-Activity build plans."""
    participants = {
        item.identity: item.definition for item in module.functionalComponents
    }
    return [
        {
            "identity": interaction.identity,
            "types": sorted_uris(interaction.types),
            "participations": [
                {
                    "participant": item.participant,
                    "definition": participants.get(item.participant)
                    if item.participant is not None
                    else None,
                    "roles": sorted_uris(item.roles),
                }
                for item in sorted(
                    interaction.participations, key=attrgetter("identity")
                )
            ],
        }
        for interaction in sorted(module.interactions, key=attrgetter("identity"))
    ]


def _read_record(obj: sbol2.SBOLObject, outputs: list[str]) -> ProcessRecord:
    record: ProcessRecord = {
        "kind": type(obj).__name__,
        "display_id": None,
        "generated_by": [],
        "derived_from": [],
    }
    if not isinstance(obj, sbol2.Identified):
        return record
    record["display_id"] = obj.displayId
    record["generated_by"] = sorted_uris(obj.wasGeneratedBy)
    record["derived_from"] = sorted_uris(obj.wasDerivedFrom)
    if isinstance(obj, sbol2.Implementation):
        record["built"] = obj.built or None
    elif isinstance(obj, sbol2.Activity):
        record["types"] = sorted_uris(obj.types)
        record["outputs"] = outputs
        record["usages"] = [
            {
                "identity": usage.identity,
                "entity": usage.entity,
                "roles": sorted_uris(usage.roles),
            }
            for usage in sorted(obj.usages, key=attrgetter("identity"))
        ]
        record["associations"] = [
            {
                "identity": association.identity,
                "agent": association.agent or None,
                "plan": association.plan or None,
                "roles": sorted_uris(association.roles),
            }
            for association in sorted(obj.associations, key=attrgetter("identity"))
        ]
        record["informed_by"] = sorted_uris(obj.wasInformedBy)
    elif isinstance(obj, sbol2.ModuleDefinition):
        record["interactions"] = _interactions(obj)
        record["modules"] = sorted_uris(
            [module.definition for module in obj.modules if module.definition]
        )
    return record


def _upstream(record: ProcessRecord) -> Iterator[str | None]:
    yield from record["generated_by"]
    yield from record["derived_from"]
    yield from record.get("informed_by", [])
    yield from record.get("modules", [])
    yield record.get("built")
    for usage in record.get("usages", []):
        yield usage["entity"]
    for association in record.get("associations", []):
        yield association["agent"]
        yield association["plan"]
    for interaction in record.get("interactions", []):
        for participation in interaction["participations"]:
            yield participation["definition"]


def trace_process(
    document: sbol2.Document,
    identity: str,
    *reference_documents: sbol2.Document,
) -> ProcessTrace:
    """Follow recorded upstream activity, input, and derivation references."""
    objects = index_top_levels(document, *reference_documents)
    if identity not in objects:
        raise ValueError(f"SBOL record not found: {identity}")

    outputs: dict[str, list[str]] = defaultdict(list)
    implementations: dict[str, list[str]] = defaultdict(list)
    for uri, obj in sorted(objects.items()):
        if isinstance(obj, sbol2.Implementation) and obj.built:
            implementations[obj.built].append(uri)
        if isinstance(obj, sbol2.Identified):
            for activity in obj.wasGeneratedBy:
                outputs[activity].append(uri)

    records: dict[str, ProcessRecord] = {}
    unresolved: set[str] = set()
    # A definition selected as the root can use its implementation records to
    # find generating activities. A definition visited via an input's `built`
    # edge must not introduce the histories of unrelated implementations.
    pending = [identity, *implementations[identity]]
    while pending:
        uri = pending.pop()
        if not uri or uri in records or uri in unresolved:
            continue
        obj = objects.get(uri)
        if obj is None:
            unresolved.add(uri)
            continue

        record = _read_record(obj, outputs.get(uri, []))
        records[uri] = record
        pending.extend(reference for reference in _upstream(record) if reference)

    return {
        "target": identity,
        "records": dict(sorted(records.items())),
        "unresolved": sorted(unresolved),
    }
