# BuildCompiler

BuildCompiler turns one Python circuit into robot protocols for the kit on hand.

```python
from buildcompiler.design import Circuit, Inventory, Part, TranscriptionUnit
from buildcompiler.kits import basic, moclo
from buildcompiler.planner import BuildPlanner
from lab.equipment import LiquidHandler

terminator = Part.terminator("B0015")
gfp = TranscriptionUnit(
    name="GFP",
    parts=(
        Part.promoter("J23100"),
        Part.rbs("B0034"),
        Part.cds("E0040m_gfp"),
        terminator,
    ),
)
rfp = TranscriptionUnit(
    name="RFP",
    parts=(
        Part.promoter("J23106"),
        Part.rbs("B0032"),
        Part.cds("E1010m_rfp"),
        terminator,
    ),
)
circuit = Circuit(name="Objective", transcription_units=(gfp, rfp))

robots = [LiquidHandler.OT2, LiquidHandler.STAR, None]
for kit in (basic.BASIC, moclo.CIDAR_MOCLO):
    plan = BuildPlanner(Inventory(kits=(kit,))).plan(circuit)
    for robot in robots:
        plan.compile(robot)
```

A circuit is a series of transcription units. A unit is an ordered series of parts, and each part is a role and a name. Both units share one terminator. A second terminator, or a part with another role, is another entry in that series. SBOL import fills the same series from the exported design.

`plan` realizes that circuit on one kit from the inventory. The part records stay abstract: `basic.BASIC` and `moclo.CIDAR_MOCLO` each supply their own `J23100`, and the SEVA plasmids or the CIDAR backbones are the acceptors. MoClo, BASIC, and Loop are on `buildcompiler.kits`. `basic.BASIC_SEVA` is the plasmid collection on its own. The first kit on hand that can supply the parts is the one that is built. A `Stock` amount, when one is recorded for a part, covers every placement of that part.

`plan.compile` writes one bundle per assembly for each entry in `robots`. `LiquidHandler.OT2` writes an Opentrons program. `LiquidHandler.STAR` places the same reagents and products on carriers and hands the thermal steps to an external device. `None` writes the manual worksheet. Each bundle is written under `~/.lab/<kit>/<protocol>/<target>/`. A robot bundle includes `protocol.py`. The manual bundle includes `protocol.html`. An inventory record for the circuit yields a plan with no protocols. SBOL 3 import and export are `buildcompiler.sbol.Reader` and `buildcompiler.sbol.Writer`.

Python 3.11 or 3.12. The OT-2 program needs the Opentrons extra. The Hamilton program needs the STAR extra.

```sh
uv sync --locked --extra dev --python 3.12
uv pip install "lab-compiler[opentrons]" "lab-compiler[star]"
```
