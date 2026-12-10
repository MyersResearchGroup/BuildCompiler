# BuildPlanner

BuildPlanner turns one Python circuit into robot protocols for the parts on hand.

```python
from build_planner import (
    BuildPlanner,
    Circuit,
    CompetentCells,
    Holding,
    Inventory,
    Part,
    TranscriptionUnit,
)
from build_planner.kits import basic, moclo
from lab.equipment import LiquidHandler

terminator = Part.terminator("B0015")
gfp = TranscriptionUnit(
    "GFP",
    Part.promoter("J23100"),
    Part.rbs("B0034"),
    Part.cds("E0040m_gfp"),
    terminator,
)
rfp = TranscriptionUnit(
    "RFP",
    Part.promoter("J23106"),
    Part.rbs("B0032"),
    Part.cds("E1010m_rfp"),
    terminator,
)
circuit = Circuit("Objective", gfp, rfp)

plan = BuildPlanner(basic.BASIC, moclo.CIDAR_MOCLO).plan(
    circuit,
    Inventory.entire(moclo.CIDAR_MOCLO),
)
plan.at(1)[0].parts[0] is moclo.parts.J23100
plan.at(1)[0].backbone is moclo.parts.dva_backbone_core

for compiled in plan.compile(LiquidHandler.OT2):
    print(compiled.directory)
```

A circuit is a series of transcription units. A unit is an ordered series of parts, and each part is a role and a name. Both units share one terminator. SBOL import fills the same objects.

`plan` tries each catalog in order and keeps the first one whose parts and acceptors are holdings. `Inventory.entire` puts every member of a catalog on the bench. A partial bench lists the holdings it actually has. A count is the uses left. A part that is not listed is absent. `Holding(gfp)` means that unit is already built. Competent cells record which plasmid they were made from. Assembly planning does not read them.

```python
on_hand = Inventory(
    Holding(moclo.parts.J23100, 8),
    Holding(moclo.parts.B0034, 8),
    Holding(moclo.parts.E0040m_gfp, 4),
    Holding(moclo.parts.B0015, 2),
    Holding(moclo.parts.dva_backbone_core, 2),
    cells=(CompetentCells(moclo.plasmids.DVA_AB, strain="NEB Stable", amount=10),),
)
```

`plan.compile` writes one bundle per assembly. `LiquidHandler.OT2` writes an Opentrons program. `LiquidHandler.STAR` places the same reagents and products on carriers and hands the thermal steps to an external device. `None` writes the manual worksheet. Each bundle is written under `~/.lab/<kit>/<protocol>/<target>/`. A robot bundle includes `protocol.py`. The manual bundle includes `protocol.html`. A holding of the circuit yields a plan with no assemblies. SBOL import and export are `build_planner.sbol.Reader` and `build_planner.sbol.Writer`.

`read_sbol` accepts either SBOL version, so a design drawn in SBOLCanvas, which exports SBOL 2, is read the same way as an SBOL 3 document. `design_roots` names the DNA constructs the document describes; a canvas file draws one per backbone, and the functional module it writes alongside them is not a construct. A document describing one construct needs no URI: `reader.read_design()` finds it.

```python
from build_planner.sbol import Reader, design_roots, read_sbol

source = read_sbol(Path("toggle.xml").read_text())
reader = Reader(source.document)
designs = [reader.read_design(uri) for uri in design_roots(source.document)]
```

`source.upgraded` marks a document that arrived as SBOL 2, and `source.issues` reports what the upgrade could not translate cleanly, such as a canvas location it preserved as backport RDF.

A drawn design names a part and its role but not the member of a kit that supplies it. Planning one realizes it against the catalog being tried, so a drawn design is planned the same way an authored one is.

```python
plan = BuildPlanner(moclo.CIDAR_MOCLO).plan(designs[0], on_hand)
```

A part is matched by the names the kit records for its members, so a promoter drawn as `pTet` takes `R0040_pTet`, and by role when no name matches, so a glyph labelled only `RBS` takes a ribosome binding site the bench holds. One choice constrains the next, because two sites drawing on one holding cannot both take the last of it, so the whole design is realized at once rather than a member chosen per site. A part carrying a URI the kit defines is already asking for that member, and a member sharing its display name is not a substitute for it.

`plan.choices` records what each part became, with the alternatives it was chosen over. The design the plan was asked for is the one you wrote, so a holding of a composite still matches the object you hold.

`resolve` makes those choices without planning, which is what reading them before committing a bench wants.

```python
from build_planner import resolve

outcome = resolve(designs[0], moclo.CIDAR_MOCLO, on_hand)
```

A document holds a construct per backbone, and building them all draws on one bench. `resolve_all` realizes them together, spending each holding once, which planning them one at a time cannot do: a bench that can supply either construct alone but not both is reported rather than planned twice.

```python
build = resolve_all(designs, moclo.CIDAR_MOCLO, on_hand)
```

`outcome.choices` records what each part became; `outcome.undetermined` is the choices the design itself did not determine, which are the ones worth reading. `resolve(..., strict=True)` refuses such a choice instead of making it. `outcome.issues` reports a part no member supplies, and a bench too thin for the design names what runs out. `outcome.design` is the design with its choices substituted, for a caller who wants to write it back out as SBOL.

A plan builds plasmids, and `plan.plasmids` is one per assembly, lowest level first. `plan.product` is the one that is the objective, or `None` when the objective is already held and the plan has no assemblies.

```python
plasmid = plan.product
[part.name for part in inserts_of(plasmid)]
backbone_of(plasmid) is moclo.parts.dva_backbone_core
```

A built plasmid is circular and carries the engineered plasmid role. It holds the parts the design puts in, in the design's order, and the backbone they close into; it declares no precedence, because a circular molecule has no first feature. `plasmid_markers` reads the antibiotic it selects for from that backbone.

A plasmid carries a sequence only when every input to it has one. The shipped kits describe their parts by name and role without elements, so a plasmid built from them is a structure. Nothing invents a junction between two parts, so a kit whose assembly adds one, as a fusion site, must place that site in the design for it to appear in the sequence.

`Writer.write_designs` writes several plasmids into one document, recording a part they share once and under one identity. `sbol_utilities.convert.downgrade` turns that document into SBOL 2, which is what SBOLCanvas reads, so a result can be reopened where the design was drawn.

```python
writer = Writer(namespace="https://example.org/built", bindings=reader.bindings)
exported = writer.write_designs(*(plan.product for plan in plans))
exported.objective_uris
```

When protocol names collide within a compilation, the bundle directories get distinct suffixes. To compile prebuilt protocols with their assigned decks, pass `PlannedProtocol` entries to `build_planner.compile.compile_protocols(entries, robot)`. Use `Reader.walk(uri)` to follow a design across its input documents. To re-export imported locations, pass `bindings=reader.bindings` when constructing the writer.

The Python distribution is named `build-planner` and supports Python 3.11 and 3.12. The OT-2 program needs the Opentrons extra. The Hamilton program needs the STAR extra.

```sh
uv sync --locked --extra dev --python 3.12
uv pip install "lab-compiler[opentrons]" "lab-compiler[star]"
```
