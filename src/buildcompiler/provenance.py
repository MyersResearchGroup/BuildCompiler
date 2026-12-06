"""Trace the activity and lineage already recorded in SBOL exports."""

from collections import defaultdict
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from operator import attrgetter

import sbol2

from .sbol import index_top_levels, sorted_uris


@dataclass(frozen=True)
class Usage:
    identity: str
    entity: str | None
    roles: tuple[str, ...]


@dataclass(frozen=True)
class Association:
    identity: str
    agent: str | None
    plan: str | None
    roles: tuple[str, ...]


@dataclass(frozen=True)
class Participation:
    participant: str | None
    definition: str | None
    roles: tuple[str, ...]


@dataclass(frozen=True)
class Interaction:
    identity: str
    types: tuple[str, ...]
    participations: tuple[Participation, ...]


@dataclass(frozen=True)
class ProcessRecord:
    identity: str
    kind: str
    display_id: str | None
    generated_by: tuple[str, ...]
    derived_from: tuple[str, ...]


@dataclass(frozen=True)
class ImplementationRecord(ProcessRecord):
    built: str | None


@dataclass(frozen=True)
class ActivityRecord(ProcessRecord):
    types: tuple[str, ...]
    outputs: tuple[str, ...]
    usages: tuple[Usage, ...]
    associations: tuple[Association, ...]
    informed_by: tuple[str, ...]


@dataclass(frozen=True)
class ModuleRecord(ProcessRecord):
    modules: tuple[str, ...]
    interactions: tuple[Interaction, ...]


@dataclass(frozen=True)
class ProcessTrace:
    target: str
    records: Mapping[str, ProcessRecord]
    unresolved: tuple[str, ...]


def _interactions(module: sbol2.ModuleDefinition) -> tuple[Interaction, ...]:
    """Read the interaction representation used in pre-Activity build plans."""
    participants = {
        item.identity: item.definition for item in module.functionalComponents
    }
    return tuple(
        Interaction(
            identity=interaction.identity,
            types=sorted_uris(interaction.types),
            participations=tuple(
                Participation(
                    participant=item.participant,
                    definition=participants.get(item.participant)
                    if item.participant is not None
                    else None,
                    roles=sorted_uris(item.roles),
                )
                for item in sorted(
                    interaction.participations, key=attrgetter("identity")
                )
            ),
        )
        for interaction in sorted(module.interactions, key=attrgetter("identity"))
    )


def _read_record(obj: sbol2.SBOLObject, outputs: list[str]) -> ProcessRecord:
    kind = type(obj).__name__
    if not isinstance(obj, sbol2.Identified):
        return ProcessRecord(obj.identity, kind, None, (), ())
    lineage = (
        obj.identity,
        kind,
        obj.displayId,
        sorted_uris(obj.wasGeneratedBy),
        sorted_uris(obj.wasDerivedFrom),
    )
    if isinstance(obj, sbol2.Implementation):
        return ImplementationRecord(*lineage, built=obj.built or None)
    if isinstance(obj, sbol2.Activity):
        return ActivityRecord(
            *lineage,
            types=sorted_uris(obj.types),
            outputs=tuple(outputs),
            usages=tuple(
                Usage(usage.identity, usage.entity, sorted_uris(usage.roles))
                for usage in sorted(obj.usages, key=attrgetter("identity"))
            ),
            associations=tuple(
                Association(
                    identity=association.identity,
                    agent=association.agent or None,
                    plan=association.plan or None,
                    roles=sorted_uris(association.roles),
                )
                for association in sorted(obj.associations, key=attrgetter("identity"))
            ),
            informed_by=sorted_uris(obj.wasInformedBy),
        )
    if isinstance(obj, sbol2.ModuleDefinition):
        return ModuleRecord(
            *lineage,
            modules=sorted_uris(
                [module.definition for module in obj.modules if module.definition]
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
    elif isinstance(record, ModuleRecord):
        yield from record.modules
        for interaction in record.interactions:
            for participation in interaction.participations:
                yield participation.definition
    elif isinstance(record, ImplementationRecord):
        yield record.built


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

    return ProcessTrace(
        identity, dict(sorted(records.items())), tuple(sorted(unresolved))
    )
