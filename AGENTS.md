# Developer Guide for AI Agents

BuildCompiler reads SBOL 3 records. Keep the three entry points independently testable with local documents.

- `index_collections` indexes kit membership, definitions, and implementation links. A `KitPreset` selects SBOL collections, and a Python `PartKit` holds catalog and component objects.
- `reconstruct_design` reads design structure. `KitIndex.match_definitions` looks up the referenced identities in a supplied kit.
- `trace_process` follows recorded activity, input, and derivation links.

Accept explicit SBOL inputs and return deterministic dataclass records. Preserve unresolved URIs and use full identities for joins. Keep serialization, file I/O, and network I/O at the caller boundary.
