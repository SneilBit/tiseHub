---
name: pcb-design
description: Design and review printed circuit boards - stack-up, controlled impedance, differential pair routing, trace width and spacing, vias, annular rings, solder mask, silkscreen, DFM, fabrication outputs, HDI/UHDI, and KiCad work. Use when laying out, reviewing, ordering or debugging a PCB, choosing design rules or layer count, or editing .kicad_pcb / .kicad_sch / .kicad_dru files.
---

# PCB design

Distilled from three Sierra Circuits books (Controlled Impedance 2022, DFM Handbook 2024, UHDI 2026).
The numbers are **one fab's capabilities**, not universal standards.

## Ground rules
1. **The chosen fab's published capability wins** over any number here. Ask which fab if it affects a decision.
2. **Component datasheets and interface specs win** over generic impedance and routing tables.
3. Design with margin; use minimum features only where routing forces it (they cost yield and money).
4. Do not carry an impedance width from an example stack-up to another board. Get it from the fab's stack-up or a field solver.
5. Read `references/book-conflicts.md` before quoting a limit: the books contain errors and contradictions.
6. Report what was checked (DRC, ERC, parity, calculation) and what was not.

## Read as needed
| Task | File |
|---|---|
| Stack-up, impedance, diff pairs, return paths, fab notes | `references/impedance-and-stackup.md` |
| Drill, via, annular ring, trace/space, mask, silk, tolerances, release files | `references/dfm-limits.md` |
| Fine-pitch BGA, microvias, mSAP, 2 mil and below | `references/hdi-uhdi.md` |
| Working in KiCad (CLI, DRC, scripting, custom rules) | `references/kicad-workflow.md` |
| Routing, tidying or length matching traces (the user's style) | `references/routing-style.md` |
| Known errors and contradictions in the books | `references/book-conflicts.md` |

## Design flow
1. **Requirements:** interfaces and speeds, current per rail, voltage (creepage), size and height, environment, IPC class (2 default; 3 for high-reliability such as medical or military), quantity, fab.
2. **Schematic:** name diff pairs with P/N, annotate impedance on nets, give every part MPN and Manufacturer, note layout constraints from datasheets. Run ERC.
3. **Stack-up before layout:** layer count, reference planes, copper weight, dielectric heights, material. Get trace/space for each impedance from the fab.
4. **Rules before routing:** enter fab limits and net classes (`assets/standard-fab.kicad_dru` is a starting point). Give impedance traces a unique width so the fab can identify them.
5. **Placement:** connectors and mechanical first, then ICs with decoupling and crystals, then the power path. Keep parts and vias out from between diff pairs.
6. **Route:** critical pairs, clocks and power first; then the rest; then pours and stitching vias. Follow `references/routing-style.md`: 45 degree turns, Y branches, no stubs.
7. **Verify:** DRC with schematic parity, then the checklist below (DRC alone is not DFM).
8. **Release:** outputs listed in `references/dfm-limits.md`; inspect them in a Gerber viewer.

## Current-carrying width
Run `python scripts/trace_width.py <amps> [--oz 1] [--rise 10]` (IPC-2221, external and internal).
Do **not** use the current table in the DFM Handbook (p49): it does not follow its own formula.

## Review checklist
- [ ] Every high-speed trace has a continuous reference plane: no splits or slots crossed, not along plane or board edges
- [ ] Layer changes on fast signals have adjacent stitching vias (stitching caps if the reference net changes)
- [ ] Diff pairs symmetric, constant gap, same layer, length matched near the mismatch, measured pad to pad
- [ ] No stubs, slivers or overlapping segments; no acute or square corners; branches are Y (`scripts/route_check.py`)
- [ ] Crosstalk spacing: 2W minimum, 3W preferred; 5W between pairs
- [ ] Trace/space valid for the copper weight on that layer
- [ ] Power widths calculated; via count adequate for the current
- [ ] Annular ring, drill-to-copper, drill-to-drill, drill-to-edge, copper-to-edge within fab limits
- [ ] Aspect ratio: through-hole at most 10:1, microvia at most 0.75:1
- [ ] Via-in-pad filled and capped; dog-bone vias separated from pads by mask
- [ ] Mask dam between pads; no slivers, acid traps, starved thermals or dangling stubs
- [ ] Silkscreen off pads and holes, readable, polarity and pin 1 marked, not hidden under parts
- [ ] Creepage and clearance reviewed for any high voltage
- [ ] Fab drawing: stack-up, impedance table, drill chart, material, finish, IPC class, intentional shorts and NPTHs
