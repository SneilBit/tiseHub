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
- USB pairs on B.Cu over In2, 0.3 mm / 0.2 mm gap (about 90 ohm, calculated; confirm with the fab). Skew: DN pairs <= 0.03 mm, upstream 0.51 mm.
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
State: **not regenerated for the current board** (the user asked to wait during the re-layout).
- `enclosure/case.py` is the source. `enclosure/out/` is not tracked by git; any files there match the old board
  (USB on the bottom edge, caps on top): do not print them.
- `case.py` is already edited for the new layout but **has never been run**. Run `python enclosure/case.py`
  (needs cadquery and KiCad 10) and read the interference / clearance output.

What the script is set to (values from the code, not yet verified):
- Snap-fit base and lid, outer 63.5 x 37.9 x 9.0 mm. Z = 0 at the board bottom face, +Z = connector side.
- Floor at -3.60 (USB-C reaches -3.4), parting line 3.30, outer top 4.40, connector face 4.30.
- J2-J5 lid openings at x = 110.4 / 125.0 / 139.6 / 154.2, digits 1-4 engraved.
- USB-C slot and plug counterbore in the **west (short) wall**, closed by a tongue on the lid.
- Snaps: two each on the long walls (x +/-17) and the west wall (+/-11), one on the east wall.
- C27-C30 are now on the board bottom (2 mm tall), so the lid pockets for them were removed.
- Board supports are placed automatically at component-free spots.
- Thin sections (0.75 mm lip): intended for MJF/SLS or SLA, not coarse FDM.

Still unverified: interference with the new board, a printed fit, the mating magnetic plug against the lid
(connector pitch changed from 15 to 14.6 mm).

## Layout pipeline (`tools/layout/`)
`run_all.sh` rebuilds in `tools/layout/work/` (gitignored) from `base3.kicad_pcb`; it never touches the real board.
Steps: `place.py` -> `set_rules.py` -> `route_fixed.py` (+ `bumps.json`) -> `prep.py` -> Freerouting CLI v2.6.0
(`tools/bin/freerouting-cli.exe`, gitignored) -> `finish.py` -> `tidy.py` -> `stackup.py` -> DRC.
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
- `main` and `rev2` are pushed, both at `da6e5a9`. `case` is local only.
- No repo-local git identity is set; recent commits are authored as `SensioEmbedded`, older ones as `Snehal J`.
  Do not change the global git identity.
- Commit or push only when asked.

## Open items
- Fab not chosen yet: confirm impedance, finish and via-in-pad with them.
- Bus-powered hub: check port current limits (MIC2099 resistors) against what the host can supply.
- If KiCad says the project is already open after a crash, check no KiCad is running, then delete the `~*.lck` files.
