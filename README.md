# BuildCompiler

BuildCompiler reads SBOL 2 part kits, reconstructs abstract designs, and traces recorded build provenance. Its three functions accept pySBOL2 documents and return dataclasses with records indexed by SBOL URI. The caller controls loading, authentication, and where to write results.

| Function | Result |
| --- | --- |
| `index_collections(document, *references)` | Collection membership, component and module definitions, and implementations grouped by the definition they realize. Exported kit definitions are useful even when the kit has no implementation records. |
| `reconstruct_design(document, identity=None, *references)` | The component occurrences in a design, their recorded order, and combinatorial declarations. |
| `trace_process(document, identity, *references)` | Recorded activities, usages, outputs, agents, plans, and derivation links. It also reads interactions in older SBOL `ModuleDefinition` build plans. |

`Design` preserves the identities of the chosen SBOL object, its root definition or template, and its component occurrences. To compare the same design against different kits, pass `design.referenced_definitions` to `kit.match_definitions()`. Each match holds the catalog definition if present and its direct containing definitions. Each definition carries its recorded `Implementation` objects, which link back to the definition through `built`.

`ProcessTrace` distinguishes activities, implementations, and legacy modules. An activity can describe intended work. Its interpretation depends on the evidence in the source records. For JSON output, pass a result through `dataclasses.asdict` before calling `json.dumps`.

## Try it with the archived fixtures

Install with `uv sync --locked --extra dev`. From the repository root, run this example in Python:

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
design = reconstruct_design(load("moclo_parts_circuit.xml"))
for uri, match in kit.match_definitions(design.referenced_definitions).items():
    print(uri, [container.identity for container in match.containing_definitions])

record = load("transformation_activity_new.xml")
activity = next(obj for obj in record.activities if obj.displayId == "assemble_composite_1")
process = trace_process(record, activity.identity)
print(process.records[activity.identity])
```

Use `collection_identities=` to select particular collection roots. Additional documents resolve referenced URIs in the order supplied. If the same URI appears in several documents, the first record takes precedence. Inspect `unresolved` for top-level references missing from the supplied exports. A missing kit match is distinct from an unresolved reference in the design itself.

Pass a full design URI when the document contains several top-level composites. Pass a combinatorial derivation URI to inspect its template and variable declarations. An ordered component list reflects SBOL `precedes` constraints only when they determine one order. Otherwise the result preserves the constraints and labels the ordering status. Repeated uses of the same part retain distinct occurrence URIs.

In a process trace, a module record lists its referenced module definition URIs under `modules`. The trace follows those links and reports any missing definitions under `unresolved`.

Run the offline checks with `python -m pytest -q`, `ruff check src tests`, and `ruff format --check src tests`.

On Python 3.11 and newer, uv installs the pinned pySBOL2 commit with inline type annotations. Python 3.10 uses the PyPI release for runtime compatibility. To check types from the repository root with a Python 3.11 or newer environment, run `uvx pyright --pythonpath .venv/bin/python`.

## Git history

- `3f5d1f2` merged Ryan Greer’s ordered abstract and combinatorial design translator in November 2025.
- `988af76` introduced SBOL assembly activity records. `6bd8243` documents how to read the later provenance model.
- `8ab606a` added implementation tracking to collection indexing. `b4fb2ca` added indexing from local SBOL documents.
- `21271fb` introduced the May 2026 architecture scaffolding. The preceding implementation and the later workflows remain in Git. `d3af191` is the last snapshot before this reduction, including the compiler facade, robot protocols, and notebooks.
