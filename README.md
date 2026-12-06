# BuildCompiler

BuildCompiler represents designs, kits, and inventory as Python objects in `buildcompiler.design`. Use `buildcompiler.sbol.Reader` and `buildcompiler.sbol.Writer` to load and export SBOL 3. Bundled kit definitions live in `buildcompiler.kits`.

## Author a design with Python objects

```python
from buildcompiler.design import Circuit, Occurrence, Part, TranscriptionUnit
from buildcompiler import sbol

part = Part(name="Shared part")
unit = TranscriptionUnit(
    name="Unit",
    parts=(Occurrence(component=part), Occurrence(component=part)),
)
objective = Circuit(name="Objective", transcription_units=(Occurrence(component=unit),))

writer = sbol.Writer(namespace="https://example.org/designs")
exported = writer.write_design(objective)
reader = sbol.Reader(exported.document)
restored = reader.read_design(exported.objective_uri)
assert isinstance(restored, Circuit)
restored_unit = restored.transcription_units[0].component
assert restored_unit is not None
assert restored_unit.parts[0].component is restored_unit.parts[1].component
```

An SBOL reader can also read a kit with `read_kit(preset)` and inventory records with `read_inventory(collection_uri)`. Documents supplied to the same reader share objects for equal SBOL identities. The reader exposes source identities through `bindings` and missing references through `issues`. Pass those bindings to `sbol.Writer(namespace=..., bindings=reader.bindings)` to reuse imported identities.

The exporter writes component hierarchies and their recorded order. For imported features, the source binding also carries SBOL location metadata into a subsequent export. The SBOL inspection APIs below expose combinatorial declarations and recorded provenance.

## Inspect SBOL records

| Entry point | Result |
| --- | --- |
| `sbol.inventory.index_collections(document, *references, kits=...)` | Collection membership, components, plasmids, and implementation records. |
| `sbol.design.reconstruct_design(document, identity=None, *references)` | Component occurrences, explicit order, and combinatorial declarations. |
| `sbol.provenance.trace_process(document, identity, *references)` | Recorded activities, inputs, outputs, agents, plans, and derivation links. |

## Kit catalogs

Each bundled kit exposes immutable Python definitions with names from its catalog. A `PartKit` carries the named catalogs and their members. Plasmid occurrences point directly to the same Python objects exposed by the kit module.

| Module | Python kit | Source |
| --- | --- | --- |
| `buildcompiler.kits.moclo` | `CIDAR_MOCLO` | Parts and plasmid membership from the archived CIDAR SBOL exports. |
| `buildcompiler.kits.basic` | `BASIC_SEVA` | [BASIC SEVA repository metadata](https://www.addgene.org/browse/article/28233266/). |
| `buildcompiler.kits.loop` | `OPENPLANT_LOOP` | The receiver records in the [original Loop publication](https://doi.org/10.1111/nph.15625). |

```python
from buildcompiler.design import Occurrence, TranscriptionUnit
from buildcompiler.kits import moclo

promoter = moclo.parts.J23100
plasmid = moclo.plasmids.pJ23100_AB
unit = TranscriptionUnit(name="Example TU", parts=(Occurrence(component=promoter),))

assert unit.parts[0].component is promoter
assert any(item.component is promoter for item in plasmid.contents)
```

Each kit also exposes its SBOL snapshot through `load_catalog()`, its collection selection through `SBOL_PRESET`, and the identities of its Python definitions through `SBOL_BINDINGS`. Pass those bindings to the SBOL writer to reuse catalog identities.

A part and a plasmid each have a definition URI. An occurrence inside the plasmid has its own URI and refers to the reusable part definition. `match_definitions()` finds direct occurrences. `recognition_sites` exposes features carrying the explicit Sequence Ontology recognition-site role. The source SBOL document holds their native locations, referenced by each record's `location_uris`. The bundled CIDAR snapshot has no such annotations. Supply an annotated export ahead of the bundled catalog to inspect them. The first document supplied wins for each duplicate URI.

```python
from buildcompiler.kits import moclo
from buildcompiler.sbol.design import reconstruct_design
from buildcompiler.sbol.inventory import index_collections
from sbol3 import Document

catalog = index_collections(moclo.load_catalog(), kits=(moclo.SBOL_PRESET,))
cidar = catalog.for_kit(moclo.SBOL_PRESET.identity)

design = reconstruct_design(Document.open("tests/test_files/moclo_parts_circuit.ttl"))
circuit = design.as_circuit(transcription_units=(design.identity,))
matches = cidar.match_definitions(design.referenced_definitions)

for occurrence in circuit.transcription_units:
    for part in occurrence.unit.parts:
        if part.definition is not None:
            match = matches[part.definition]
            print(part.identity, [plasmid.identity for plasmid in match.plasmids])
```

Pass multiple presets to `index_collections()` to compose kits. To include stock in a particular kit, use `dataclasses.replace` to append its stock collection URI to that kit's `collections`, then supply the inventory document. `for_kit()` includes the implementation records reachable from the chosen roots. A missing collection root is an error. Missing members of an available collection are reported under `unresolved`.

For a multi-unit circuit, pass the definition URIs of the root's direct TU occurrences to `as_circuit`. The projected circuit keeps distinct TU occurrences and records whether explicit `precedes` constraints determine their order. `Design.definitions` holds the full component graph. Use `dataclasses.asdict()` followed by `json.dumps()` to serialize inspection results.

For arbitrary nesting, `design.root` is an `Occurrence`. Use its `children`, `parent`, and `definition` to navigate the authored hierarchy, or call `walk()` on any occurrence to inspect its subtree. Each occurrence has a distinct feature path, and repeated occurrences can share a definition. `design.walk_occurrences()` yields flat records for serialization.

## Check an objective against inventory

`BuildPlanner` takes native Python objects. This example checks the same objective against both kit catalogs.

```python
from buildcompiler.design import (
    Circuit, Implementation, Inventory, Occurrence, TranscriptionUnit,
)
from buildcompiler.kits import basic, moclo
from buildcompiler.planner import BuildPlan, BuildPlanner, UnresolvedBuild

unit = TranscriptionUnit(parts=(Occurrence(component=moclo.parts.J23100),))
objective = Circuit(name="Objective", transcription_units=(Occurrence(component=unit),))

planner = BuildPlanner(Inventory(()))
for kit in (moclo.CIDAR_MOCLO, basic.BASIC_SEVA):
    result = planner.plan(objective, kit)
    assert isinstance(result, UnresolvedBuild)
    matches = [item.component.name for item in result.evidence if item.in_kit]
    print(kit.name, matches, result.issues[0].message)

inventory = Inventory((Implementation(component=objective),))
result = BuildPlanner(inventory).plan(objective, moclo.CIDAR_MOCLO)
assert isinstance(result, BuildPlan)
assert result.protocols == ()
```

An inventory record that points to the objective resolves to a plan with zero protocols. Otherwise the objective remains unresolved, with any catalog or inventory matches reported along the authored occurrence paths. An empty path addresses the objective itself. When importing SBOL, use the same reader for design, kit, and inventory so shared identities resolve to the same Python objects.

`BuildPlan.protocols` can hold multiple LabCompiler protocols, each with its own optional deck, level, and declared `Assembly` record. The record keeps product, backbone, parts, and restriction enzyme together for that entry. Constructing protocols from an unresolved objective is unimplemented.

## SBOL conversion and development

Python 3.11 or 3.12 is required. LabCompiler installs with the package. CI and local development use the pySBOL3 fixes in [patches/pySBOL3.patch](patches/pySBOL3.patch) until a release provides typed properties, cross-document activity references, and feature role integration.

```sh
uv sync --locked --extra dev --python 3.12
git clone https://github.com/SynBioDex/pySBOL3.git /tmp/buildcompiler-pysbol3
git -C /tmp/buildcompiler-pysbol3 checkout 08c83828c031405240493f8e563f80dfeb896ebb
git -C /tmp/buildcompiler-pysbol3 apply "$PWD/patches/pySBOL3.patch"
uv pip install --no-deps /tmp/buildcompiler-pysbol3
uv run --no-sync pytest -q
uv run --no-sync ruff check src tests
uvx pyright --pythonpath .venv/bin/python
```

Use [sbol-utilities PR #373](https://github.com/SynBioDex/sbol-utilities/pull/373) and the converter fixes in [patches/sbol-utilities.patch](patches/sbol-utilities.patch) to migrate archived exports. Apply the patch to revision `3cd1dbe5624e87aa626ada8b3d65d4b56a382686`. Run `sbol2-to-sbol3 input.xml -o output.nt` and validate the result with `sbol_utilities.validation.validate_sbol3`. Use `ValidationConfig(complete=False)` for split exports whose references resolve across files. The converter can change versioned object identities. Use the post-conversion URIs in collection presets and caller code.

## Git history

- `3f5d1f2` merged Ryan Greer’s ordered abstract and combinatorial design translator in November 2025.
- `988af76` introduced SBOL assembly activity records. `6bd8243` documents how to read the later provenance model.
- `8ab606a` added implementation tracking to collection indexing. `b4fb2ca` added indexing from local SBOL documents.
- `21271fb` introduced the May 2026 architecture scaffolding. The preceding implementation and the later workflows remain in Git. `d3af191` is the last snapshot before this reduction, including the compiler facade, robot protocols, and notebooks.
