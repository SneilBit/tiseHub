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
- PRTPWR pull-ups (2026-12-01, user asked; this branch only): R19-R22, 10k 0603 (RC0603FR-0710KL) from PRTPWR1-4 to
  +3V3, bottom side, each beside its own trace (`tools/layout/pullups.py`; existing routing only split at the taps).
  This is the hub's battery-charging strap (DS00001692E Table 3-3 and Fig. 4-1): ports should power up with only an
  adapter, no host. Checked against the datasheets only, not on hardware. Limits: switches give about 0.7 A (the
  charging-port mode expects 1.5 A); after an overcurrent with no host a port stays off until reset or replug; how
  the bands detect and charge is unknown.
- Vias 0.6/0.3. Stack-up (JLC04161H-7628 values, ENIG chosen as a placeholder) is stored in the board.
- Checks: DRC 0 violations / 0 unconnected / 0 parity; ERC 4 lib_symbol_mismatch warnings (J2-J5). `fab/` regenerated from this board.
- `tisehub.kicad_dru` allows J1's 0.19 mm pad-to-peg gap (the pcb-design template rules flag the same 4 spots).
- Height by 3D export: about 8.5 mm. J1 sets the bottom height; J2-J5 pins must be trimmed to 1.6 mm or less.

### Known compromises
- Upstream pair: one leg jumps to F.Cu through 2 vias at J1 (no check of adjacent stitching vias).
- XTALOUT runs about 2.5 mm at 0.25 mm gap from USB_DP at the hub escape.
- 9 vias in the hub exposed pad: specify filled/capped, or accept tented.
- 5 x trace width spacing between pairs not systematically checked. No signal or hardware test.

## Schematic review (2026-12-01, against datasheets and Microchip's checklist; no hardware test, nothing changed yet)
Checked OK: U1-U12 and J1 pin connections (exported netlist), RBIAS, crystal and load caps, CRFILT/PLLFILT, reset
supervisor (needed because it covers the hub's 3.3 V rise-time limit), switch polarity, ESD pinout, 9 vias under U1. ERC unchanged.
User figures (corrected): a band draws about 150 mA, charging included (earlier "500 mA" no longer applies).
Four bands plus hub is about 0.75 A: fine from a 5 V 1.5 A source, over a 500 mA PC port beyond two bands.

Open problems, most serious first:
1. Data may fail: the hub is strapped bus-powered (CFG_SEL=10), so each port may give only 100 mA. A host should refuse
   a device whose descriptor asks for more (USB 2.0 rule). NEEDED: the band's MaxPower value. If over 100 mA, the bands will not run as built.
   DECIDED (user): stay bus-powered. The MaxPower check is still outstanding.
2. Inrush (caused by the PRTPWR pull-ups): all four switches turn on together into 4 x 150 uF, estimated 2.4 A for about
   1 ms, up to 3.5 A. Proposed: stagger with 1 / 2.2 / 4.7 uF from PRTPWR2-4 to GND (untested).
3. Switch limit: no change needed (300 ohm gives 0.53 A minimum, well above 150 mA).
4. DONE: R7 (CFG_SEL1 pull-up) changed 100k -> 10k. R10 added (user): 100k from CFG_SEL1 to GND, DNP, bottom side at
   (140.8, 122.9). Bus-powered (default): R7 fitted, R10 empty. Self-powered: REMOVE R7 and fit R10 (both fitted still
   reads high). Placed by `tools/layout/cfgpd.py`; export placement files with `--exclude-dnp`.
5. Adapter-only charging: datasheet claims CDP only and describes no D+/D- charger signature. Test with a band.
6. J2-J5: no drawing in the project and band pinout unknown. NEEDED before ordering.

Minor: U1 footprint pads sit about 0.15-0.25 mm further out than Microchip's land pattern; no via under U8-U11 pads;
no ferrite on VDDA33 and USB shield tied straight to GND (both differ from the checklist); more vias wanted near L1.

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
(`tools/bin/freerouting-cli.exe`, gitignored) -> `finish.py` -> `tidy.py` -> `polish.py` -> `pullups.py` -> `cfgpd.py` -> `stackup.py` -> DRC.
(`polish.py` and `pullups.py` were run on the committed board; neither has been tried on a fresh pipeline build.)
The committed schematic has been re-saved by KiCad and edited since `gen.py` wrote it: do not regenerate over it.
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

## Re-route 2 (2026-12-02/03, branch `case`, applied to the real board; hand-finished)
User asked: In1 and In2 both GND; ground pads just via down; no traces between the pads of one component; one width per
trace; route the USB pairs as differential pairs and length match. Pipeline: `tools/layout/run2.sh` (starts from the committed
placement, builds in `tools/layout/work2*/`, gitignored), then `final2.sh <dir>` (cleanup + grid router `astar2.py`) and `matchup.py`.
New scripts: `route_fixed2.py`, `prep2.py` (GND planes, pad-gap keep-outs via `gaps.py`), `gndvia.py` (via + stub beside every
ground pad), `finish2.py`, `polish2.py` (polish.py aware of keep-outs), `fixgaps.py`, `cleanup2.py`, `astar2.py`, `matchup.py`,
`moves2.py` (small component moves applied first: C10 +0.3 mm south, R4 -0.3 mm west, to open the hub's south-pin escapes).
Locked escapes in `route_fixed2.py` for RESET_N, SDA_NR1, CFG_SEL0, PRTPWR4 (pins 26/22/24/20). Run variant g = `VARIANT=g bash run2.sh`
then `final2.sh work2g`: left only /OCS4 (pin 21 -> R17) open. A staggered-via rework for pins 20/21/22 does not fit at 0.2 mm
clearance (via-via 0.8 mm; +3V3 track and C10 pads box it in), so /OCS4 was routed by hand in KiCad, and C10 moved by hand to x=130.5.
Committed board = that hand-finished `work2g` board. DRC: 0 unconnected, 0 parity issues; 4 errors, all from R4 (now x=127.5):
0.056 mm clearance R4.1 to C11.2, C11/R4 courtyard overlap, two /VBUS_DET tracks inside a pad-gap keep-out zone (stale rule area,
router hint only; may be deleted). R4 has no x position that clears both C11 and C10 (moved east it overlaps C10's courtyard): move R4
elsewhere or shift C10/C11. Stale /PRTPWR2 stub removed. Pair skew: DN <= 0.03 mm, upstream 0.00 mm (all layers); hand edits may
have changed this, recheck. Exceptions: ESD parts U3-U7 are exempt from the no-track-between-pads rule (their pass-through nets need
it; DM/DP cannot reach pads 1/3 from outside without crossing); +5V and VBUS keep necks at pads (3 widths).
Power (+3V3/+5V/VBUS) is tracks on the outer layers, plus VBUS pours beside J1.
`fab/` and the enclosure were NOT regenerated for this board: redo both (and re-run `enclosure/case.py`, C10/R4 sit near the south
support) after the R4 errors are cleared. Backup of the board before this change: `tisehub.kicad_pcb.before-reroute2.bak` (ignored; also in git history).

## Hand clean-up and length match (2026-12-03, branch `case`)
User hand-edited the routing (stubs, sharp turns, 90 degree joins replaced by Y branches). Then, by script on the board:
removed dangling/duplicate/overlapping segments, removed the meander on USB_DM (U3-U1) and added two on USB_DP.
Upstream skew, pad to pad (DP - DM): J1-U3 +0.02 mm (A6/A7) and +2.13 mm (B6/B7); U3-U1 -1.08 mm; so end to end
-1.06 mm (A) and +1.06 mm (B). Only a change to the J1 B6/B7 branches can reduce both. DN pairs <= 0.03 mm.
The earlier "upstream 0.00 mm" summed all track per net, branches included, and was wrong as a path length.
DRC (all track errors): 0 unconnected, 0 parity; errors left: 4 around R4 (above) and CFG_SEL0 on F.Cu too close to
OCS3 (0.131 mm) and to an OCS2 via (0.127 mm), limit 0.15, from the hand edit. 4 library warnings (J2-J5, CLI only).
Left as is: 2 square corners (5VP1, 5VP3), 3 acute-angle branches (5VPF4, +3V3 x2), 8 width steps on +5V/5VP*.
`fab/` and the enclosure still not regenerated. Board before the script: `tisehub.kicad_pcb.before-lengthmatch.bak`.

## DRC errors cleared (2026-12-04, branch `case`)
R4 moved to (122.2, 133.0) rot 180, below R3, with new VBUS_DET track from R3.2 and its own ground via at (120.5, 132.125);
the stale pad-gap rule area and old R4 tracks are gone (the old ground via at 128.3, 131.9 stays as a plane via).
CFG_SEL0 (F.Cu) moved to y=129.59 and OCS3 to y=129.95. DRC with schematic parity, all track errors: 0 violations,
0 unconnected, 0 parity. Replaces the DRC state in the two sections above. `fab/` and the enclosure (supports
move with R4) still need regenerating. Board before this change: `tisehub.kicad_pcb.before-r4fix.bak`.

## Final hand tidy-up (2026-12-04, branch `case`; current board state)
User fixed the 5VP1 and 5VP3 slivers, made the 5VPF4 split a Y from one point, and rerouted +3V3 around (133, 125.65)
and near C8. DRC with schematic parity, all track errors: 0 violations, 0 unconnected, 0 parity. `route_check.py`: no
stubs or duplicates. USB pair lengths are as in the 2026-12-03 section. Still listed by the script, accepted for now:
8 necks (0.5 to 0.2 mm) at U8-U11 pins 1 and 6 (0.2 mm carries about 0.7 A at 10 C rise, 1 A needs 0.30 mm; widening to
0.25 mm not tried), a 45 degree tap on +3V3 at (142.075, 131.5), and 3 track ends on the middle of another track
(5VPF3, +3V3 x2; connected). Replaces the "Left as is" list above. `fab/` and the enclosure are still not regenerated.

## Trace tidy-up (2026-12-22, branch `case`)
On /PRTPWR3 (B.Cu) the small 45 degree jog moved from the top to the bottom of the run at x = 135.24, and the B.Cu GND
pour was refilled. Same end points, width and length. DRC with schematic parity, all track errors: 0 violations,
0 unconnected, 0 parity. Branch `extSup` (external supply work, DC barrel jack) starts from the commit with this note.

## External 5 V supply (2026-12-22, branch `extSup`; current board on this branch)
User's spec: DC barrel jack -> pi filter (2.2 uF, 120R 3A ferrite, 2.2 uF) -> `5V_Filt`, which feeds U2 and U8-U11.
Host VBUS is used for VBUS_DET only. This replaces the bus-powered design and its "stay bus-powered" decision above.
- J6 CUI PJ-102AH (5.5 x 2.1 mm, centre positive), bottom side, right short side, pin 1 at (158.6, 117.135).
- C31 / L1 / C32 above it (L1 reused: now BLM18KG121TN1D, was the 26R VBUS bead). `+5V` renamed `5V_Filt`.
- Self-powered strap: R7 DNP, R10 fitted.
- Board is now 72.6 x 34.27 mm (was 59.89). FID2/FID3 moved to the new corners.
- The 5 V bus tracks are unchanged (0.5 mm); an F.Cu `5V_Filt` pour along the top edge adds width (narrowest 0.99 mm).
- U3 pin 5 stays on the 5 V rail (now `5V_Filt`), not on VBUS.
- Checks: DRC with parity 0 / 0 / 0; ERC 0 errors, the 4 old library warnings. `route_check.py`: nothing new.
  No hardware test.
- Not done: no fuse, reverse-polarity or over-voltage protection (a 9 or 12 V adapter would destroy the board and
  could put that voltage on the ports); inrush stagger capacitors not added; `fab/` and the enclosure not regenerated
  (`enclosure/case.py` needs the new length, a jack opening and more depth: the jack is about 11 mm tall).

## Schematic wiring pass (2026-12-22, branch `extSup`, uncommitted when written)
Readability only: label-only local links redrawn as wires. Electrical design unchanged.
- Verified: `kicad-cli` netlist before/after has the same 59 nets, same names, same pin sets. ERC = the 4 existing `lib_symbol_mismatch` warnings on J2-J5, nothing new. Re-check this way after any schematic edit.
- Wired: per port (x4) the 5VP rail U8.VOUT -> C20 -> L2 -> C27 -> U4.5 -> Jn.1 (rail lifted to y=129.54 + 63.5 per port), ILIM -> R12, OCS -> R11 pull-up, U4 -> Jn data, U8.VIN <- C19; J1 D+/D- to U3 and CC1/CC2 to R1/R2; Y1 <-> C16/C17; U2.VOUT -> C2.
- Moved parts: C20, C27, R12, J2-J5 (+1.27 y), C2 (-1.27 y); R11 and L2 rotated into the signal path. Refs/values/footprints untouched, PCB unaffected.
- Ports 3 and 4 have one deliberate wire crossing: U6/U7 output D+/D- order is swapped vs the J4/J5 pin order (as in the netlist).
- Every net keeps a label, so net names are unchanged. A removed label cuts the name link to the remote end, so keep the label on the near-U1 side (XTALIN/XTALOUT, OCSn, ILIMn).
- Still on labels (too far, or a wire would cross other labels): U1 to ports (DNx, OCSx, PRTPWRx), U3 to U1 (USB_DM/DP), XTALIN/XTALOUT to U1, RBIAS, CRFILT, PLLFILT, CFG_SEL0/1, SDA_NR1, SUSP_NR0, VBUS_DET, RESET_N (U12 to U1). Power rails stay as power symbols.
- Edit method: block-level text editing of the .kicad_sch (round-trips byte-identical), then the netlist diff above. The scripts lived in the session scratchpad and were not kept; redo the same way if needed.
- KiCad must be closed (or File > Revert) before editing the file on disk, or a stale save overwrites it.

## Barrel jack moved to the top layer (2026-12-24, branch `extSup`, uncommitted when written)
- J6 now F.Cu (was B.Cu), same origin (114.05, 107.3), body still overhangs the left edge. Pads 1 (DC_IN) and 2 (GND) did not move; pad 3 (GND) moved from (111.05, 102.6) to (111.05, 112.0) because a top-side jack is the mirror image. Pads 2 and 3 are both GND, so nothing changed electrically.
- The B.Cu `5V_Filt` trunk at x = 111.7 ran through the new pad 3: rerouted around it (0.5 mm, via (112.9, 113.1) to (112.9, 110.5)). Removed two GND stitching vias at (112.8, 109.8) and (112.8, 112.3) that were in the new path.
- Done with pcbnew (KiCad's bundled Python, `Flip(..., FLIP_DIRECTION_TOP_BOTTOM)`), zones refilled. DRC is unchanged from before: 7 violations (3 annular, 3 via diameter on 5VPF3/5VPF4 vias, 1 dangling 5V_Filt track), 1 unconnected (OCS4), 0 parity. None are new.
- Height: the jack (about 11 mm) is now on the same side as J2-J5. `fab/` and the enclosure still not regenerated; `case.py` needs the jack opening and the new top height.

## Branch `unrouted`: schematic simplified, board unrouted (2026-12-28)
- Branched from `extSup` (2795be8 plus the DN1 bump move below). All routing removed: 846 track segments, 351 vias. Footprint placements and the 16 zones kept.
- DN1 D+ length-matching bump had been moved next to U4.3 (125.1-125.9, 119.0-120.3) before the routing was stripped; skew unchanged at 0.08 mm. That routed board is NOT committed anywhere; it exists only in the session scratchpad, so it is lost unless re-done.
- User then edited the schematic: removed U3 (USB switch/ESD), U4-U7 (per-port protection), L2-L5 and C20, C22, C24, C26, C27, C28, C29, C30 (per-port filter). Nets renamed: `USB_DP/DM` -> `USB_D_P/USB_D_N`, `DNx_DP/DM` -> `DNx_D_P/DNx_D_N`, `5VPFx` -> `5VPx`; the `DNx_DME/DPE` nets are gone (port connectors sit on the same net as the hub pins). U8-U11 still feed J2-J5 pin 1 via `5VPx`.
- PCB updated from the schematic with pcbnew Python (no GUI "Update PCB from Schematic"): 17 footprints removed (fiducials FID1-3 kept, they are board-only), 26 pad nets changed, zones refilled. Board nets equal the schematic netlist; DRC with parity: 0 parity issues, 98 unconnected (ratsnest, to be routed by the user), 1 violation (overlapping GND zones, pre-existing).
- Net class patterns in `tisehub.kicad_pro` (`/USB_D*`, `/DN?_D*`, `/5VP*`) still match the new names, so USB90 and the port power class apply without changes.
- `fab/` and the enclosure are stale. Other notes above that mention U3-U7, L2-L5 or the old net names describe the `extSup` design, not this branch.

## PCB design skill
A copy of the `pcb-design` Claude Code skill is in `.claude/skills/pcb-design/` (loaded automatically in this repo).
`references/routing-style.md` records the routing style learned from the user's edits;
`scripts/route_check.py` finds stubs, duplicates, sharp joins and width steps that DRC does not report.
The copy was taken on 2026-12-04; the user-level copy in `~/.claude/skills/` does not sync with it automatically.

## USB impedance and length match (2026-12-27, branch `extSup`, uncommitted when written)
- All USB copper is 0.3 mm, 0.2 mm gap where coupled, over a GND plane: about 90 ohm differential (hand estimate from the stored
  stack-up, not a field solver or fab figure). Uncoupled, so higher: J1-U3, connector fan-outs, DN1_DP / DN2_DP meanders.
- DN1_DM / DN2_DM keep the user's F.Cu hops so they do not run between U4 / U5 pads (user: no USB routing under a component).
  Vias raised 0.5 -> 0.6. Matched by changing D+: two DN1_DP meanders removed, DN2_DP meander enlarged.
- J1-U3 redrawn (clears the 7 clearance errors); one DM meander downstream of U3 removed, the other made shallower.
- Pad-to-pad skew, DP - DM, track only: DN1-4 <= 0.08 mm; upstream end to end -0.26 mm (A6/A7) and +0.26 mm (B6/B7).
  Not counted: via barrels (2 each on DN1_DM, DN2_DM and the A7 path: about 3 mm extra on DM per pair).
- DRC: 15 violations, 0 unconnected, none on USB nets: 4 via diameter + 4 annular (PRTPWR1, 5VPF3, 5VPF4), 2 dangling
  (5V_Filt, +3V3), 1 zone priority, 4 library. Also seen: /CC1 has two parallel routes near (108, 129.4).
- Backup of the board before this change: `tisehub.kicad_pcb.before-usbmatch.bak`.

## Power trace widths (2026-12-27, user asked)
- User's rule: all power traces 10 mil (0.254 mm), pad entries included; thinner only where a pad is smaller or it will not fit.
- Done on 5V_Filt, +3V3, VBUS, DC_IN, 5V_HostFilt, 5VP*, 5VPF*: 0.25 at the 0.25 mm pads of U1 and U8-U11 and one +3V3 run by the
  /PRTPWR2 via (clearance); 0.2 for one short /5VPF2 piece at (137.1, 114.6) (keep-out). VBUS run at x=106.7 moved to 106.67.
- Zone pours, vias, GND tracks and project net class widths unchanged (new tracks still default to the old widths).
- IPC-2221 estimate: 0.75 A needs 0.20 mm external 1 oz for 10 C rise. No hardware test.
- Board before the width change: `tisehub.kicad_pcb.before-10mil.bak`.

## Design review against datasheets (2026-12-28, branch `extSup`; nothing on the board changed)
Checked OK: hub straps (self-powered 00, ports removable, PRTPWR pull-ups), VBUS_DET divider, RBIAS, crystal caps, reset
supervisor, ESD pinout, CC resistors, switch limit (about 0.51-0.88 A) and inrush vs FAULT delay, port capacitance,
J1 footprint vs GCT drawing, J6 footprint vs Same Sky drawing. DRC 11 (same as before), 0 unconnected, 0 parity.
Open:
1. `5V_Filt` is 10 mil throughout (the old F.Cu pour is gone): about 80 / 114 / 140 / 164 mohm from L1 to U8-U11.
   All four ports at 500 mA: port 4 about 4.5 V from a 5.00 V adapter (USB wants 4.75 V); trunk carries 2 A
   (IPC-2221 about 60 C rise). At 150 mA per port: about 4.84 V, fine. Fix: wide trunk or pour.
2. Only about 12 uF on `5V_Filt`; hot-plug overshoot and switch-on dip not measured. Suggest a 150 uF polymer there.
3. `fab/` is stale: it places R7, which must be DNP (R7 and R10 both fitted = bus-powered strap).
4. `/DC_IN` was missed by the 10 mil change (net name has a slash); still 0.5 mm, which is better left.
5. ERC: 1 error, `5V_HostFilt` power symbol has no PWR_FLAG (cosmetic), plus 4 J2-J5 library warnings.
6. Not verifiable: RM-1092 drawing and band pinout; how a band charges with no host; no hardware test.
7. No reverse-polarity or over-voltage protection (known): 9/12 V adapter destroys the board.


## Via size (2026-12-29, branch `unrouted`)
- User's rule: all vias 8 mil drill / 20 mil pad (0.2032 / 0.508 mm). Net class defaults and minimums in `tisehub.kicad_pro` match.
  Replaces the 0.6/0.3 figures above.
- 10 vias added at 0.5/0.3 (8 on +3V3, 2 on /CRFILT) were set to 8/20; two were nudged about 0.005 mm for the 0.15 mm
  clearance. All 139 vias now match. DRC with parity after zone refill: 0 / 0 / 0. `fab/` still stale.

## Centre pads of U1 and U8-U11 (2026-12-29, branch `unrouted`)
- User's rule: no ground pour between the centre pad and the pins; ground copper there is only as big as the centre pad,
  tied down with vias. Done with B.Cu rule areas named "<ref> EP pour keepout" (pour only; tracks and vias allowed).
- Vias: U1 keeps its 4; two added in each of U8-U11 (via-in-pad: ask the fab for filled/capped).
- GND pins that had relied on the pour: U8.5 has its own via outside; U1.11 and U9.5 have a 0.2 mm track into the
  centre pad (no room outward). DRC with parity: 0 / 0 / 0.

## Ground pour under U2 (AP2112K-3.3)

B.Cu rule area "U2 pour keepout" (x 109.05-112.65, y 117.763-120.763, pour only). U2.2 (GND) connects by a 0.254 mm track to an 8/20 mil via under the body, between the pin rows. DRC 0/0/0.

## Pour keepouts under non-IC parts (2027-01-01, branch `unrouted`)
- User: no GND pour under components; leave GND pads unconnected, user will via and route them.
- 54 pour-only rule areas "<ref> pour keepout" on every C, R, L, J, Y (courtyard box, mounting side only; inner planes unchanged).
- DRC with parity: 0 violations, 38 unconnected (GND, for the user to route), 0 parity.
- Board before: `tisehub.kicad_pcb.before-partkeepout.bak`.

## Pour keepouts: gaps only (2027-01-01, branch `unrouted`) - replaces the courtyard keepouts above
- User's rule, corrected: GND pour is fine under a component, just not between its pads; GND pads may connect to the pour.
- The 54 courtyard areas were replaced by "<ref> gap keepout" areas (pour only, mounting side). IC rules (U1, U2, U8-U11) unchanged.
- DRC with parity: 0 violations, 3 unconnected (pour around R6.2, Y1.2, C31.2 is isolated; needs hand routing), 0 parity.
- Board before: `tisehub.kicad_pcb.before-gapkeepout.bak`.
- Later on 2027-01-01, saved board re-checked before commit: DRC with parity, all track errors: 0 violations, 0 unconnected, 0 parity (the 3 open connections above are closed).
