# Developer Guide for AI Agents

BuildPlanner reads SBOL 2 and SBOL 3 records. Keep the six entry points independently testable with local documents.

- `read_sbol`, in `sbol/source.py`, reads either SBOL version, upgrading SBOL 2 through SBOL-utilities, and reports what the upgrade could not translate cleanly. That module is the whole of the version boundary; what a document means is read elsewhere. `design_roots` names the DNA constructs in a document, passing over the functional module a canvas tool writes beside them, and `toplevel_component` is the one-construct case of it, so `Reader.read_design()` with no URI follows the same rule.
- `index_collections` indexes kit membership, definitions, and implementation links. A `KitPreset` selects SBOL collections. `PartKit` holds catalog objects, each carrying its own SBOL URI, so one component has one identity wherever it is held. `CollectionIndex.match_definitions` looks up identities in that index.
- `Reader.read_design` reads design structure into the same part, unit, and circuit objects used for authoring.
- `BuildPlanner.plan` plans one session: several objectives, one kit at a time, one bench. `_survey` finds the assembly steps and the leaves they draw on, taking whole whatever the bench holds, so nothing inside a holding is checked, chosen, or charged. `_choose` then matches each open part by the names `PartKit.display_names` records and by role, and searches combinations so that two sites drawing on one holding do not both take the last of it. A part carrying a URI the kit defines names that member, and nothing substitutes for it. Acceptors and held materials are charged in the same ledger as the chosen members, so one shortage reads one way however the part is reached. `Plan.choices` records what each open part became.
- `built_plasmid` records what an assembly builds: a circular plasmid holding the design's parts in order and the backbone they close into. It carries a sequence only when every input has one, and it invents no junction between two parts. `Plan.plasmids` and `Plan.products` reach these records.
- `trace_process` follows recorded activity, input, and derivation links.

Accept explicit SBOL inputs and return deterministic dataclass records. Preserve unresolved URIs and use full identities for joins. Keep serialization, file I/O, and network I/O at the caller boundary.
