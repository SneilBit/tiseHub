# tisehub — working context (for resuming a Claude Code session)

Last updated: 2026-12-01. Read this first when picking the project up again.

## What this is
4-port USB 2.0 hub board (KiCad 10.0.3). An upstream USB-C receptacle (J1) feeds a USB2514B hub (U1). U3 (USBLC6-2SC6) is the ESD protection on the upstream pair.
The four downstream ports are 4-pin magnetic pogo connectors, RM1092 (J2–J5, MPN RM-1092-A04-11).
The board is 59.89 × 34.27 mm, with its origin at (100,100).

## Current state (commit 759e091 on `main`)
- Schematic: ERC is clean (0 errors, 0 warnings).
- PCB: 4 layers, fully routed.
  - DRC: 0 errors, 0 unconnected, 0 schematic-parity issues.
  - 2 accepted warnings remain (`silk_edge_clearance` from the J1 overhang at the bottom edge).
- Fabrication outputs are in `fab/` (gerbers, drill, pos). The schematic PDF is `tisehub.pdf`.

### Stackup / planes
- **F.Cu and B.Cu:** signals plus GND pours.
  - B.Cu also has a +5V pour down the left column: `(X0,111.6)-(106.0,111.6)-(106.0,123.4)-(105.6,123.4)-(105.6,Y1)-(X0,Y1)`.
- **In1:** split power plane.
  - +3V3 is the default.
  - +5V covers the top strip plus the left column (x ≤ 106.4, y ≤ 121.6).
  - VBUS region is `(104.2,126.3)-(120.5,126.3)-(120.5,132.4)-(122.4,132.4)-(122.4,Y1)-(104.2,Y1)`.
- **In2:** solid GND.
- X0/Y0/X1/Y1 are the board edge inset by 0.3 mm.

### Key placement decisions (latest session)
- **J2–J5:** now the **vertical** footprint `tisehub:RM1092_4P_MAG_VERT`, on the top side, facing up.
  - The 3D model `3d/RM1092_4P_MAG_VERT_CUT.step` is the right-angle STEP with the bent legs cut off, rotated to stand vertical.
  - It was made with `tools/layout/cutstand.py` (OpenCascade via `cadquery-ocp`).
  - The old right-angle footprint `RM1092_4P_MAG_RA` is still in the library.
- **J1 (USB-C):** at (115.1, 131.72), rot 180, **bottom side**, on the bottom edge in the J2–J3 gap. It overhangs the edge by 1.15 mm.
  - The pads face north at y 127.67.
  - A B.Cu keepout covers the shell area (110.2,128.05)-(120.0,134.27).
- **Upstream USB path:** J1 → B.Cu west → U3 at (107.4,125.55, rot 180) → vias at x 105.3 → F.Cu lane east (DM y 125.0, DP y 125.5) → channel vias DP (122.0,128.3) and DM (122.8,128.95) → hub pins 31/30.
  - The U3 channel mapping was swapped in the schematic: pins 1/6 = USB_DM, 3/4 = USB_DP.
  - Upstream pair skew is about 1.6 mm.
- **VBUS from J1:** vias at (112.65/117.55, 126.55), 0.7/0.35, into the In1 VBUS plane.
  - L1 (VBUS → +5V) drops into the plane through 3 vias at y 131.9.
- **Crystal Y1:** at (118.3,123.4, rot 270), routed without vias. Its load caps are C16 and C17.

## Layout pipeline (`tools/layout/`)
`run_all.sh` rebuilds the board from scratch in `tools/layout/work/` (gitignored). It never touches the real `tisehub.kicad_pcb`. The steps are:

1. `place.py base2.kicad_pcb → tisehub.kicad_pcb`: all footprint positions.
2. `set_rules.py`: design rules and net classes.
3. `route_fixed.py`: hand-scripted critical routes (USB pairs, crystal, power).
4. `prep.py`: shrunk planes, edge keepouts and DSN export (`via_at_smd off`).
5. Freerouting CLI v2.6.0 (`tools/bin/freerouting-cli.exe`, gitignored, 52 MB).
   - If it is missing, download the CLI from github.com/freerouting/freerouting releases.
6. `finish.py`: imports the SES, builds the final zones, adds stitching vias (+5V ×8, GND ~130) and fills.
7. `mpnfix.py`: MPN, Datasheet and Description fields on J2–J5.
8. DRC with `--schematic-parity`.

Other helpers:
- `swapj.py`: swapped J2–J5 to the VERT footprint on an existing routed board.
- `vbusvia.py`: moved the VBUS vias from y 126.5 to 126.55.
- `viapad.py`, `gen.py` and `build_pcb.py`: the original schematic/board generators.
- `sexp.py`: an S-expression helper.

**Reproducibility note:** the committed board came from an earlier run with the J1 VBUS vias at y 126.5, followed by `vbusvia.py`. A fresh `run_all.sh` (VBUS vias at 126.55 in `route_fixed.py`) makes Freerouting route differently and leaves 1 unconnected item: R3 pad 1 VBUS. Fix that by hand or by tweaking the route before using a fresh run. **The committed `tisehub.kicad_pcb` is the reference.**

Use KiCad's bundled Python: `"/c/Program Files/KiCad/10.0/bin/python.exe" -I script.py ...`.
- SWIG gotcha: keep removed board items referenced in a Python list, or they get freed.
- New footprint fields need `PCB_FIELD(f, f.GetNextFieldOrdinal(), name)` + `f.Add(fld)`.

Regenerate the outputs with:
```
K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
"$K" pcb drc --schematic-parity --severity-all --units mm -o drc.rpt tisehub.kicad_pcb
"$K" sch erc -o erc.rpt tisehub.kicad_sch
"$K" sch export pdf -o tisehub.pdf tisehub.kicad_sch
"$K" pcb export gerbers / drill / pos ... -o fab/
```

## Git / push
- Remote: `https://SneilBit@github.com/SneilBit/tiseHub.git`, branch `main`.
- The repo-local git identity is already set (`git config user.name/user.email` in this repo).
  - Do not change the global git identity.
- **Pending:** the push. Earlier pushes failed with a 403 because Git Credential Manager had a different GitHub account cached.
  - Run `git push -u origin main` interactively and sign in as **SneilBit**.

## Open items / ideas
- Push to GitHub (see above).
- Optional: make a fresh `run_all.sh` reproduce the committed routing exactly (R3 VBUS link).
- Notes for ordering: the 5.8 mm-tall caps sit on the bottom side. J1 overhangs the edge by 1.15 mm.
