"""Trace the activity and lineage already recorded in SBOL exports."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

import sbol3
from sbol3.toplevel import TopLevel

from .records import identity_of, index_top_levels, reference_uri, sorted_uris


@dataclass(frozen=True, slots=True)
class Usage:
    identity: str
    entity: str | None
    roles: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Association:
    identity: str
    agent: str | None
    plan: str | None
    roles: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Participation:
    participant: str | None
    definition: str | None
    roles: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Interaction:
    identity: str
    types: tuple[str, ...]
    participations: tuple[Participation, ...]


@dataclass(frozen=True, slots=True)
class ProcessRecord:
    identity: str
    kind: str
    display_id: str | None
    generated_by: tuple[str, ...]
    derived_from: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ImplementationRecord(ProcessRecord):
    built: str | None


@dataclass(frozen=True, slots=True)
class ActivityRecord(ProcessRecord):
    types: tuple[str, ...]
    outputs: tuple[str, ...]
    usages: tuple[Usage, ...]
    associations: tuple[Association, ...]
    informed_by: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ComponentRecord(ProcessRecord):
    components: tuple[str, ...]
    interactions: tuple[Interaction, ...]


@dataclass(frozen=True, slots=True)
class ProcessTrace:
    target: str
    records: Mapping[str, ProcessRecord]
    unresolved: tuple[str, ...]


def _interactions(component: sbol3.Component) -> tuple[Interaction, ...]:
    participants = {
        identity_of(item): reference_uri(item.instance_of)
        for item in component.features
        if isinstance(item, sbol3.SubComponent)
    }
    return tuple(
        Interaction(
            identity=identity_of(interaction),
            types=sorted_uris(interaction.types),
            participations=tuple(
                Participation(
                    participant=reference_uri(item.participant),
                    definition=participants.get(str(item.participant))
                    if item.participant is not None
                    else None,
                    roles=sorted_uris(item.roles),
                )
                for item in sorted(interaction.participations, key=identity_of)
            ),
        )
        for interaction in sorted(component.interactions, key=identity_of)
    )


def _read_record(obj: TopLevel, outputs: list[str]) -> ProcessRecord:
    kind = type(obj).__name__
    lineage = (
        identity_of(obj),
        kind,
        obj.display_id,
        sorted_uris(obj.generated_by),
        sorted_uris(obj.derived_from),
    )
    if isinstance(obj, sbol3.Implementation):
        return ImplementationRecord(*lineage, built=reference_uri(obj.built))
    if isinstance(obj, sbol3.Activity):
        return ActivityRecord(
            *lineage,
            types=sorted_uris(obj.types),
            outputs=tuple(outputs),
            usages=tuple(
                Usage(
                    identity_of(usage),
                    reference_uri(usage.entity),
                    sorted_uris(usage.roles),
                )
                for usage in sorted(obj.usage, key=identity_of)
            ),
            associations=tuple(
                Association(
                    identity=identity_of(association),
                    agent=reference_uri(association.agent),
                    plan=reference_uri(association.plan),
                    roles=sorted_uris(association.roles),
                )
                for association in sorted(obj.association, key=identity_of)
            ),
            informed_by=sorted_uris(
                item.identity if isinstance(item, sbol3.Identified) else item
                for item in obj.informed_by
            ),
        )
    if isinstance(obj, sbol3.Component):
        return ComponentRecord(
            *lineage,
            components=sorted_uris(
                feature.instance_of
                for feature in obj.features
                if isinstance(feature, sbol3.SubComponent) and feature.instance_of
            ),
            interactions=_interactions(obj),
        )
    return ProcessRecord(*lineage)


def _upstream(record: ProcessRecord) -> Iterator[str | None]:
    yield from record.generated_by
    yield from record.derived_from
    if isinstance(record, ActivityRecord):
        yield from record.informed_by
        for usage in record.usages:
            yield usage.entity
        for association in record.associations:
            yield association.agent
            yield association.plan
    elif isinstance(record, ComponentRecord):
        yield from record.components
        for interaction in record.interactions:
            for participation in interaction.participations:
                yield participation.definition
    elif isinstance(record, ImplementationRecord):
        yield record.built


def trace_process(
    document: sbol3.Document,
    identity: str,
    *reference_documents: sbol3.Document,
) -> ProcessTrace:
    """Follow recorded upstream activity, input, and derivation references."""
    objects = index_top_levels(document, *reference_documents)
    if identity not in objects:
        raise ValueError(f"SBOL record not found: {identity}")

    outputs: dict[str, list[str]] = defaultdict(list)
    implementations: dict[str, list[str]] = defaultdict(list)
    for uri, obj in sorted(objects.items()):
        if isinstance(obj, sbol3.Implementation) and obj.built:
            implementations[str(obj.built)].append(uri)
        for activity in obj.generated_by:
            outputs[str(activity)].append(uri)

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

    return ProcessTrace(
        identity, dict(sorted(records.items())), tuple(sorted(unresolved))
    )
