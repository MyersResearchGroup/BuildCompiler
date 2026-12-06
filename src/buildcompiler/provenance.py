"""Trace the activity and lineage already recorded in SBOL exports."""

from collections import defaultdict

import sbol2

from ._sbol import top_levels, uris


def _activity_record(activity: sbol2.Activity, outputs: list[str]) -> dict:
    return {
        "types": uris(activity.types),
        "outputs": outputs,
        "usages": [
            {
                "identity": usage.identity,
                "entity": usage.entity,
                "roles": uris(usage.roles),
            }
            for usage in sorted(activity.usages, key=lambda item: item.identity)
        ],
        "associations": [
            {
                "identity": association.identity,
                "agent": association.agent or None,
                "plan": association.plan or None,
                "roles": uris(association.roles),
            }
            for association in sorted(
                activity.associations, key=lambda item: item.identity
            )
        ],
        "informed_by": uris(activity.wasInformedBy),
    }


def _interactions(module: sbol2.ModuleDefinition) -> list[dict]:
    """Read the interaction representation used in pre-Activity build plans."""
    participants = {
        item.identity: item.definition for item in module.functionalComponents
    }
    return [
        {
            "identity": interaction.identity,
            "types": uris(interaction.types),
            "participations": [
                {
                    "participant": item.participant,
                    "definition": participants.get(item.participant),
                    "roles": uris(item.roles),
                }
                for item in sorted(
                    interaction.participations, key=lambda item: item.identity
                )
            ],
        }
        for interaction in sorted(module.interactions, key=lambda item: item.identity)
    ]


def trace_process(
    document: sbol2.Document,
    identity: str,
    *reference_documents: sbol2.Document,
) -> dict:
    """Follow recorded upstream activity, input, and derivation references."""
    objects = top_levels(document, *reference_documents)
    if identity not in objects:
        raise ValueError(f"SBOL record not found: {identity}")

    outputs: dict[str, list[str]] = defaultdict(list)
    implementations: dict[str, list[str]] = defaultdict(list)
    for uri, obj in sorted(objects.items()):
        if isinstance(obj, sbol2.Implementation) and obj.built:
            implementations[obj.built].append(uri)
        for activity in obj.wasGeneratedBy:
            outputs[activity].append(uri)

    records: dict[str, dict] = {}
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

        record = {
            "kind": type(obj).__name__,
            "display_id": obj.displayId,
            "generated_by": uris(obj.wasGeneratedBy),
            "derived_from": uris(obj.wasDerivedFrom),
        }
        records[uri] = record
        pending.extend(record["generated_by"])
        pending.extend(record["derived_from"])
        if isinstance(obj, sbol2.Implementation):
            record["built"] = obj.built or None
            if obj.built:
                pending.append(obj.built)
        elif isinstance(obj, sbol2.Activity):
            record.update(_activity_record(obj, outputs[uri]))
            pending.extend(record["informed_by"])
            pending.extend(usage["entity"] for usage in record["usages"])
            for association in record["associations"]:
                pending.extend((association["agent"], association["plan"]))
        elif isinstance(obj, sbol2.ModuleDefinition):
            record["interactions"] = _interactions(obj)
            for interaction in record["interactions"]:
                pending.extend(
                    item["definition"] for item in interaction["participations"]
                )
            pending.extend(module.definition for module in obj.modules)

    return {
        "target": identity,
        "records": dict(sorted(records.items())),
        "unresolved": sorted(unresolved),
    }
