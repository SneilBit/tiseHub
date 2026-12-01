# tisehub — working context, branch `case`

Last updated: 2026-12-01. Read this first when picking the project up again.
This branch is for the enclosure work. It started from `main` / `rev2` at `da6e5a9`.
Keep this file up to date with what happens on this branch.

## What this is
4-port USB 2.0 hub board (KiCad 10.0.3). An upstream USB-C receptacle (J1) feeds a USB2514B hub (U1). U3 (USBLC6-2SC6) is the ESD protection on the upstream pair.
The four downstream ports are 4-pin magnetic pogo connectors, RM1092 (J2–J5, MPN RM-1092-A04-11).
The board is 59.89 × 34.27 mm, with its origin at (100,100).

## Current board (re-layout of 2026-12-01)
- J1 (USB-C, GCT USB4105-GF-A): bottom side, centre of the left short side, (102.55, 117.135), rot 90, 1.15 mm overhang.
- J2-J5: top side (the only top-side parts), x = 110.4 / 125.0 / 139.6 / 154.2 (pitch 14.6, was 15), y 117.12.
- C27-C30 (150 uF T520V157M010ATE025): **bottom** side, x = 114.2 / 128.8 / 143.4 / 156.7, y 106.4 (C30: 107.4).
- Hub U1 (130.9, 127.8), crystal Y1 (118.7, 124.9), upstream ESD U3 (108.8, 125.5), L1 (104, 110), LDO bottom-left. 3 fiducials on the bottom.
- 4 layers: F.Cu signals + GND pour / In1 split +3V3, +5V, VBUS / In2 unbroken GND / B.Cu parts + signals + GND pour.
- USB pairs on B.Cu over In2, 0.3 mm / 0.2 mm gap (about 90 ohm, calculated; confirm with the fab). Skew: DN pairs <= 0.03 mm, upstream 0.27 mm (sum of B.Cu track, so approximate).
- Routing clean-up (2026-12-01, `tools/layout/polish.py`, done on this branch; `main`/`rev2` still have the old routing):
  signals 0.2, +3V3/GND 0.3 (J1 ground stubs 0.4), USB pairs 0.3, power 0.5 (VBUS entry 0.8, +5V 0.8/0.9). Exceptions:
  0.25 necks at the switch and +5V pins, 0.2 necks at J1 and some hub pins, 0.2 taps with no load current (ESD
  reference pins U4-U7.5, VBUS sense). No 0.15 left. Square corners are 45 degree chamfers or re-routes; T branches
  stay at 90, and the few corners left are buried in pads or vias. `fab/` regenerated.
- Vias 0.6/0.3. Stack-up (JLC04161H-7628 values, ENIG chosen as a placeholder) is stored in the board.
- Checks: DRC 0 violations / 0 unconnected / 0 parity; ERC 4 lib_symbol_mismatch warnings (J2-J5). `fab/` regenerated from this board.
- `tisehub.kicad_dru` allows J1's 0.19 mm pad-to-peg gap (the pcb-design template rules flag the same 4 spots).
- Height by 3D export: about 8.5 mm. J1 sets the bottom height; J2-J5 pins must be trimmed to 1.6 mm or less.

### Known compromises
- Upstream pair: one leg jumps to F.Cu through 2 vias at J1 (no check of adjacent stitching vias).
- XTALOUT runs about 2.5 mm at 0.25 mm gap from USB_DP at the hub escape.
- 9 vias in the hub exposed pad: specify filled/capped, or accept tented.
- 5 x trace width spacing between pairs not systematically checked. No signal or hardware test.

## Case (the work of this branch)
State: **generated for the current board** with the user's styling and committed; not printed.
- User's brief (2026-12-01): edges rounded like the MacBook Neo; very sleek; the case runs from the USB-C up to the
  magnetic connectors' first base, and the upper part of each connector protrudes.
- Run `python enclosure/case.py` (needs cadquery and KiCad 10). Output in `enclosure/out/` (not tracked by git).

Current design (values from `case.py`):
- Snap-fit base and lid, 64.7 x 39.1 x 7.8 mm. Z = 0 at the board bottom face, +Z = connector side.
- Mac mini style (user, replaces the MacBook Neo edge rounding): plan corner radius 5.0, straight sides, NO rounding
  or chamfer on the top and bottom edges. Wall 2.2.
- Floor -3.60, outer bottom -5.00, parting line 0.0 (board bottom face), outer top 2.80.
- RM1092 steps above the board (from the 3D model): base 23.0 x 4.3 r1.0, 0-1.2; upper part 22.0 x 3.6, 1.2-2.7;
  contact boss to 3.5. Lid openings 23.3 x 4.6 below the top surface, so the base sits flush; above it a soft S-curved collar (0.7 high, 1.4
  spread, inner 22.25 x 3.85) rises around each upper part (user: soften around the protrusion, not into the opening).
  The collar covers the base ledge: CHECK the mating plug does not need to seat on it.
  Upper part stands 1.5 mm above the flat top surface, 0.8 above the collar (contacts 2.3 / 1.6).
- USB-C: slot in the west short wall, open to the parting line; plug counterbore 11.0 x 5.4 x 1.1 with 0.5 below it
  (bottom thickened 0.4 for this). Receptacle face is 0.15 mm behind the counterbore floor.
- Lid recess holds the board down (0.05 play); 9 supports below. No port numbers on the lid (removed at the user's request). Snaps as before, moved down.
- Script checks: no interference with board or between halves; thinnest wall about 1 mm, at the corners
  (square board inside the rounded outline). A larger radius needs rounded PCB corners or a bigger case.
- Thin sections: for MJF/SLS or SLA, not coarse FDM.
- Finish wanted: matte metallic like a Mac (silver). `case.py` only sets the CAD export colour; the real finish depends
  on the process (not chosen yet). A metal case would need the snaps, thin walls and contact clearances redesigned.

Still unverified: a printed fit and snap force, whether the user's USB cable overmould fits the 11.0 x 5.4
counterbore, the mating magnetic plug (pitch changed from 15 to 14.6 mm), connector dimensions against a datasheet
(none in `datasheets/`).

## Layout pipeline (`tools/layout/`)
`run_all.sh` rebuilds in `tools/layout/work/` (gitignored) from `base3.kicad_pcb`; it never touches the real board.
Steps: `place.py` -> `set_rules.py` -> `route_fixed.py` (+ `bumps.json`) -> `prep.py` -> Freerouting CLI v2.6.0
(`tools/bin/freerouting-cli.exe`, gitignored) -> `finish.py` -> `tidy.py` -> `polish.py` -> `stackup.py` -> DRC.
(`polish.py` was run on the committed board; it has not been tried on a fresh pipeline build.)
- The router gives the same result for the same input but is very sensitive to small changes. If a rebuild leaves
  connections open, change something small (the board came out clean with edge keepout `K = 0.50` in `prep.py`)
  or try several variants in parallel.
- The committed board was built from these same scripts in a side directory; `run_all.sh` itself has not been rerun since.
- Do **not** copy `work/tisehub.kicad_pro` over the real one: pcbnew drops the ERC and schematic settings. Merge only
  `board.design_settings.rules` and `net_settings`.
- Checks: `verify.py` (via rings, ground under USB, power widths), `neck.py` (VBUS pour widths), `checkfix.sh` (placement + scripted routes DRC).
- Use KiCad's bundled Python: `"/c/Program Files/KiCad/10.0/bin/python.exe" -I script.py ...`. SWIG: keep removed items referenced in a list.

## Git / push
- Remote: `origin` = github.com/SneilBit/tisehub.git (GitHub reports it moved to `SneilBit/tiseHub`).
- `main` and `rev2` are pushed, both at `da6e5a9`. `case` is pushed to `origin/case` (routing clean-up and case work).
- No repo-local git identity is set; recent commits are authored as `SensioEmbedded`, older ones as `Snehal J`.
  Do not change the global git identity.
- Commit or push only when asked.

## Open items
- Fab not chosen yet: confirm impedance, finish and via-in-pad with them.
- Bus-powered hub: check port current limits (MIC2099 resistors) against what the host can supply.
- If KiCad says the project is already open after a crash, check no KiCad is running, then delete the `~*.lck` files.
