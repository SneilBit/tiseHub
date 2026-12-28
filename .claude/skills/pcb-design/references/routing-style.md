# Routing style and clean-up
Not from the books. Learned from the user's hand edits to the tisehub board (2026-12-03). Apply when routing or
tidying any of their boards. Datasheets, fab limits and DRC still win.

## What the user fixes by hand, so do it first time
1. **No stubbed or inconsistent traces.** No leftover ends, slivers (a few um long), overlapping or duplicated
   segments. One width per run: change width only at a pad or a deliberate neck, never mid-run without a reason.
   (Their pass removed the last 0.15 mm track and cut width steps from 20 to 8.)
2. **No sharp turns.** Turn in 45 degree steps. Never make an acute corner; replace a square corner with a chamfer.
3. **Y branches, not T or 90 degree joins.** Where a net splits or two pads merge, bring the legs together at 45
   degrees: a straight trunk plus 45 degree legs, or a symmetric fork (angles 135/135/90). Move the junction back
   along the trunk to make room. Applies to power, signals and the doubled D+/D- pads of a USB-C receptacle.
   Their pass took 9 T joints to 0. This replaces the older "T branches stay at 90" practice.

Y shape for a trunk running +y that splits to two pads on the -x side:
`pad A --- (45) \ junction / (45) --- pad B`, then one 45 degree segment from the junction into the trunk.

## After any hand or script edit
Hand edits tend to leave small defects, so always re-run both:
- `kicad-cli pcb drc --schematic-parity --all-track-errors --severity-all --refill-zones`
  (without `--all-track-errors` only one error per track is listed and counts look different between runs)
- `"/c/Program Files/KiCad/10.0/bin/python.exe" -I scripts/route_check.py X.kicad_pcb`
  Finds duplicates and overlaps hidden under other copper, which DRC does not report.

Cleaning a stub: delete it if the end carries nothing. If two collinear segments overlap, replace both with one.
Do not move the user's routing beyond the defect.

## Length matching a differential pair
- **Measure pad to pad along the signal path** (`route_check.py --pair`), per section (connector to ESD part, ESD
  part to IC). Never compare the sum of all track on each net: branches (USB-C A/B pads) are counted and a pair
  that reads 0.00 mm can be off by several mm.
- With a USB-C receptacle there are two paths (A6/A7 and B6/B7). A trunk meander shifts both equally; only a
  branch change alters their difference. If the branches cannot be tuned, split the error (+x / -x) and say so.
- First remove meanders sitting on the **longer** leg, then add to the shorter one.
- Bumps: on the same layer, pointing away from the partner, 45 degree sides, at least 2W between adjacent legs,
  clear of crystals and their traces.
- **Where the bump goes (user rule, 2026-12-28):**
  - Put the tuning at the **connector end** of the pair: on the first straight run after the pad fan-out,
    starting about 0.2 mm into it. "Near the connector" means where the traces leave the connector, not
    somewhere in the same area. Slide it away only if a pad or part would be violated, and say so.
  - If the pair has a via, put the bump on the **top layer (F.Cu) right next to the via**.
  - Add to the shorter trace only (D+ if D- is longer). Never meander the longer one.
  - Do this for **every** pair on the board (USB_D and each DNx_D), not only the one being discussed.
- Bump recipe (45 degree corners, flat length F=0.3, height H, along/perp offsets from the start):
  `(0,0) (.2,.2) (.2,H-.2) (.4,H) (.4+F,H) (.6+F,H-.2) (.6+F,.2) (.8+F,0)`.
  Added length = 2H - 0.469 mm (independent of F), so H = (skew + 0.469) / 2. The straight run must be at least
  0.8+F+margin long. Count a via as zero length.
- Re-measure pad to pad and re-run DRC afterwards. The pre-existing "items not allowed" stubs at the magnetic
  connector pads are not caused by bumps.
- A later GUI save by the user can overwrite scripted edits: tell them to close KiCad without saving and reopen.
- Scripted edits: use KiCad's bundled Python (pcbnew), collect targets before `Remove()`, refill zones with
  `ZONE_FILLER`, and back up the board first.

In Git Bash, net names starting with `/` get rewritten as paths: `export MSYS2_ARG_CONV_EXCL='/USB'` (the net prefix)
and pass the script and board paths in Windows form.
