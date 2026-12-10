# BuildPlanner

BuildPlanner plans the assembly of a genetic circuit from the parts a lab has on hand, and compiles that plan into protocols a robot can run.

Three things describe a build. A design says what to make. A kit says which standard parts exist and how they join. An inventory says what is on the bench. From those a plan says which assemblies to run and in what order, which plasmids they produce, and what runs out when the bench is too thin.

```python
from build_planner import BuildPlanner, Circuit, Inventory, Part, TranscriptionUnit
from build_planner.kits import moclo
from build_planner.products import backbone_of, inserts_of
from lab.equipment import LiquidHandler

terminator = Part.terminator("B0015")
circuit = Circuit(
    "Toggle",
    TranscriptionUnit(
        "GFP", Part.promoter("J23100"), Part.rbs("B0034"), Part.cds("GFP"), terminator
    ),
    TranscriptionUnit(
        "RFP", Part.promoter("J23106"), Part.rbs("B0032"), Part.cds("RFP"), terminator
    ),
)

bench = Inventory.entire(moclo.CIDAR_MOCLO)
plan = BuildPlanner(moclo.CIDAR_MOCLO).plan(circuit, inventory=bench)

plan.choices  # Part.cds("GFP") became moclo.parts.E0040m_gfp
[assembly.product.name for assembly in plan.at(1)]  # the units, built first
product = plan.products[circuit]
inserts_of(product)  # those units, in the circuit's order
backbone_of(product) is moclo.parts.dvk_backbone_core

for compiled in plan.compile(LiquidHandler.OT2):
    print(compiled.directory)
```

## Designs

A circuit is a series of transcription units, a unit is an ordered series of parts, and a part is a role and a name. Objects are shared by reference, so the terminator above is one part placed twice, and a plan draws on stock of it twice.

A design need not name the kit member that supplies a part. `Part.cds("GFP")` gives a role and a label, which is all a design drawn in SBOLCanvas carries, and planning matches it against the kit being tried: by the display names the kit records for its members, and by role when no name matches. One choice constrains the next, because two parts drawing on one holding cannot both take the last of it, so a design is realized as a whole rather than a member chosen per part. `plan.choices` records what each part became and the alternatives it was chosen over. A part carrying a URI the kit defines is asking for that member, and a member sharing its display name is not a substitute for it.

`plan(*objectives, inventory=...)` plans several constructs as one session: each holding is spent once across all of them, so a bench that can supply either of two constructs but not both is reported rather than planned twice, and a unit they share is built once. `strict=True` refuses a choice the design did not determine instead of making it. A design the bench already holds is taken whole, so what it is made of decides nothing and spends nothing.

## Kits and inventories

`BuildPlanner(*kits)` tries each kit in order and keeps the first whose parts and acceptors are on the bench. The shipped kits are `moclo.CIDAR_MOCLO`, `basic.BASIC`, `basic.BASIC_SEVA`, and `loop.OPENPLANT_LOOP`, each in `build_planner.kits`. A kit's definitions are attributes of its `parts` and `plasmids` modules, such as `moclo.parts.J23100`, and of the kit itself.

`Inventory.entire(kit)` stocks every member of a kit. An inventory otherwise lists what it holds, where a count is the uses left and an unlisted part is absent. `Holding(unit)` means that unit is already built, so its assembly is skipped. `CompetentCells` record which plasmid they were made from; assembly planning does not read them.

## Plans

`plan.at(level)` is the assemblies at one depth, level 1 first. `plan.plasmids` is what each assembly builds, and `plan.products[objective]` is that objective's plasmid, or `None` when the bench already holds it. A build that cannot be planned raises `PlanError`, whose issues name the part no member supplies or the holding the design exhausts.

A built plasmid is circular, carries the engineered plasmid role, and holds the design's parts in order with the backbone they close into. It declares no precedence, because a circular molecule has no first feature. It carries a sequence only when every input to it has one, and nothing invents a junction between two parts, so a kit whose assembly adds a fusion site must place that site in the design for it to appear. `backbone_of`, `inserts_of`, and `plasmid_markers` read a plasmid.

`plan.compile(robot)` writes one bundle per assembly under `~/.lab/<kit>/<protocol>/<target>/`, suffixing the directory when protocol names collide. `LiquidHandler.OT2` writes an Opentrons program, `LiquidHandler.STAR` places the same reagents on carriers and leaves the thermal steps to an external device, and `None` writes a manual worksheet. `build_planner.compile.compile_protocols` compiles prebuilt `PlannedProtocol` entries with their assigned decks.

## SBOL

`read_sbol` accepts SBOL 2 or SBOL 3, so a design drawn in SBOLCanvas, which exports SBOL 2, is read like any other document. `source.upgraded` marks a document that was converted, and `source.issues` reports what the conversion could not translate cleanly, such as a canvas location it preserved as backport RDF.

`design_roots` names the DNA constructs a document describes, passing over the functional module a canvas writes beside them; `Reader.read_design()` needs no URI when a document describes one construct. `Reader` fills the same objects the example builds, and `Reader.walk` follows a design across its input documents.

`Writer.write_designs` writes several plasmids into one document, recording a part they share once and under one identity. Pass `bindings=reader.bindings` to re-export imported locations. `sbol_utilities.convert.downgrade` turns the result into SBOL 2, which SBOLCanvas reads, so a build can be reopened where its design was drawn.

## Install

The distribution is named `build-planner` and supports Python 3.11 and 3.12.

```sh
uv sync --locked --extra dev --python 3.12
uv pip install "lab-compiler[opentrons]" "lab-compiler[star]"
```

The OT-2 program needs the Opentrons extra, and the Hamilton program needs the STAR extra.
