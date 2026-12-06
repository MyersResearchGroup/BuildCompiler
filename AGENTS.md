# Developer Guide for AI Agents

BuildCompiler reads SBOL 2 records. Keep the three entry points independently testable with local documents.

- `index_collections` indexes kit membership, definitions, and implementation links.
- `reconstruct_design` reads design structure. `KitIndex.match_definitions` looks up the referenced identities in a supplied kit.
- `trace_process` follows recorded activity, input, and derivation links.

Accept explicit SBOL inputs and return deterministic dataclass records. Preserve unresolved URIs and use full identities for joins. Keep serialization, file I/O, and network I/O at the caller boundary.
