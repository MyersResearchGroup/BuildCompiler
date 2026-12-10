# Developer Guide for AI Agents

BuildPlanner reads SBOL 2 and SBOL 3 records. Keep the six entry points independently testable with local documents.

- `read_sbol`, in `sbol/source.py`, reads either SBOL version, upgrading SBOL 2 through SBOL-utilities, and reports what the upgrade could not translate cleanly. That module is the whole of the version boundary; what a document means is read elsewhere. `design_roots` names the DNA constructs in a document, passing over the functional module a canvas tool writes beside them, and `toplevel_component` is the one-construct case of it, so `Reader.read_design()` with no URI follows the same rule.
- `index_collections` indexes kit membership, definitions, and implementation links. A `KitPreset` selects SBOL collections. `PartKit` holds catalog objects. `CollectionIndex.match_definitions` looks up identities in that index.
- `Reader.read_design` reads design structure into the same part, unit, and circuit objects used for authoring.
- `resolve` realizes an abstract design against one kit and one bench, matching a part by the names `PartKit.display_names` records and by role, and searching combinations so that two sites drawing on one holding do not both take the last of it. A part carrying a URI the kit defines names that member, and nothing substitutes for it. `resolve_all` does this for several designs at once, which is what spends a shared bench once. `BuildPlanner.plan` resolves against each catalog it tries, so there is one answer to which member supplies a part; it consults the choices rather than rebuilding the design, which keeps a holding of a composite joinable, and records them on `Plan.choices`.
- `built_plasmid` records what an assembly builds: a circular plasmid holding the design's parts in order and the backbone they close into. It carries a sequence only when every input has one, and it invents no junction between two parts. `Plan.plasmids` and `Plan.product` reach these records.
- `trace_process` follows recorded activity, input, and derivation links.

Accept explicit SBOL inputs and return deterministic dataclass records. Preserve unresolved URIs and use full identities for joins. Keep serialization, file I/O, and network I/O at the caller boundary.
