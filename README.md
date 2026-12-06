# BuildCompiler

BuildCompiler reads SBOL 2 part kits, reconstructs abstract designs, and traces recorded build provenance. Its three functions accept local pySBOL2 documents and return JSON-serializable records keyed by SBOL URI. The caller controls loading, authentication, and where to write results.

| Function | Result |
| --- | --- |
| `index_collections(document, *references)` | Collection membership, component and module definitions, and implementations grouped by the definition they realize. Exported kit definitions are useful even when the kit has no implementation records. |
| `reconstruct_design(document, identity=None, *references, kit=None)` | The component occurrences in a design, their recorded order, combinatorial declarations, and exact-URI kit matches for referenced parts and direct variants. |
| `trace_process(document, identity, *references)` | Recorded activities, usages, outputs, agents, plans, and derivation links. It also reads interactions in older SBOL `ModuleDefinition` build plans. |

The result types `KitIndex`, `Design`, and `ProcessTrace` describe ordinary dictionaries that can be passed directly to `json.dumps`. The corresponding modules are `inventory.py`, `design.py`, and `provenance.py`. They share URI lookup and normalization in `sbol.py`.

A kit match identifies a definition, its recorded implementations, and any direct containing definitions in the kit. Containment is a structural relationship. The provenance reader reports the links saved in the export, which can describe planned work or realized work. Both interpretations depend on the source records.

## Try it with the archived fixtures

Install with `python -m pip install -e '.[dev]'`. From the repository root, run this example in Python:

```python
from pathlib import Path

import sbol2

from buildcompiler import index_collections, reconstruct_design, trace_process

fixtures = Path("tests/test_files")

def load(filename):
    document = sbol2.Document()
    document.read(fixtures / filename)
    return document

kit = index_collections(
    load("CIDARMoCloParts_collection.xml"),
    load("CIDARMoCloPlasmidsKit_collection.xml"),
    load("impl_test_collection.xml"),
)
design = reconstruct_design(load("moclo_parts_circuit.xml"), kit=kit)
for occurrence in design["definitions"][design["design"]]["components"]:
    part = occurrence["definition"]
    print(part, design["kit_matches"].get(part))

record = load("transformation_activity_new.xml")
activity = next(obj for obj in record.activities if obj.displayId == "assemble_composite_1")
process = trace_process(record, activity.identity)
print(process["records"][activity.identity])
```

Use `collection_identities=` to select particular collection roots. Additional documents resolve referenced URIs in the order supplied. If the same URI appears in several documents, the first record takes precedence. Inspect `unresolved` for top-level references missing from the supplied exports. A missing kit match is distinct from an unresolved reference in the design itself.

Pass a full design URI when the document contains several top-level composites. Pass a combinatorial derivation URI to inspect its template and variable declarations. An ordered component list reflects SBOL `precedes` constraints only when they determine one order. Otherwise the result preserves the constraints and labels the ordering status. Repeated uses of the same part retain distinct occurrence URIs.

In a process trace, a module record lists its referenced module definition URIs under `modules`. The trace follows those links and reports any missing definitions under `unresolved`.

Run the offline checks with `python -m pytest -q`, `ruff check src tests`, and `ruff format --check src tests`.

VS Code and Pyright use the strict configuration in `pyproject.toml`. Run the same type check from the repository root with `uvx pyright --pythonpath .venv/bin/python`. The stub in `typings/sbol2` describes the subset of pySBOL2 1.4.1 used here, including properties that pySBOL2 unwraps dynamically at runtime. Check it when upgrading pySBOL2.

## Git history

- `3f5d1f2` merged Ryan Greer’s ordered abstract and combinatorial design translator in November 2025.
- `988af76` introduced SBOL assembly activity records. `6bd8243` documents how to read the later provenance model.
- `8ab606a` added implementation tracking to collection indexing. `b4fb2ca` added indexing from local SBOL documents.
- `21271fb` introduced the May 2026 architecture scaffolding. The preceding implementation and the later workflows remain in Git. `d3af191` is the last snapshot before this reduction, including the compiler facade, robot protocols, and notebooks.
