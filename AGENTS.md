# Developer Guide for AI Agents

BuildCompiler reads SBOL 3 records. Keep the three entry points independently testable with local documents.

- `index_collections` indexes kit membership, definitions, and implementation links. A `KitPreset` selects SBOL collections. `PartKit` holds catalog objects. `CollectionIndex.match_definitions` looks up identities in that index.
- `Reader.read_design` reads design structure into the same part, unit, and circuit objects used for authoring.
- `trace_process` follows recorded activity, input, and derivation links.

Accept explicit SBOL inputs and return deterministic dataclass records. Preserve unresolved URIs and use full identities for joins. Keep serialization, file I/O, and network I/O at the caller boundary.
