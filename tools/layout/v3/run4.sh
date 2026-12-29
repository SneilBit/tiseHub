#!/bin/bash
# Re-layout keeping the hand-finished copper of the ports and hub (moved east); only the west block is re-routed.
# macOS: KiCad.app python, Freerouting CLI 2.6.0 (macos-arm64) in tools/bin/fr/. Builds in tools/layout/work3/ only.
set -eo pipefail
L=$(cd "$(dirname "$0")" && pwd); R=$(cd "$L/../../.." && pwd); W="$R/tools/layout/work4${VARIANT:-}"
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
FR="$R/tools/bin/fr/freerouting-cli"
q() { grep -v -E "swig|image handler|assert|Debug|Fontconfig" || true; }
# pcbnew rewrites tisehub.kicad_pro on every save and resets the design rules: put the real one back after each step
P() { "$PY" -I "$@" 2>&1 | q; cp "$R/tisehub.kicad_pro" "$W/tisehub.kicad_pro"; }
mkdir -p "$W"
cd "$R"; cp tisehub.kicad_pro tisehub.kicad_sch tisehub.kicad_sym fp-lib-table sym-lib-table tisehub.kicad_dru "$W/"
cp -r tisehub.pretty 3d "$W/"
# the schematic as edited by the user (VBUS filter); the committed one is out of date
cp "$R/tools/layout/keep/tisehub.kicad_sch.user_edit_1727" "$W/tisehub.kicad_sch"
[ -f "$W/in.kicad_pcb" ] || cp tisehub.kicad_pcb "$W/in.kicad_pcb"   # the committed board: only its footprints and nets are used
cd "$W"
P "$L/place4.py" in.kicad_pcb tisehub.kicad_pcb
P "$L/route_west4.py" tisehub.kicad_pcb
GND_XMAX=121 P "$L/gndvia3.py" tisehub.kicad_pcb 2>&1 
cp tisehub.kicad_pcb fixed.kicad_pcb
rm -f tisehub.dsn tisehub.ses
P "$L/prep3.py" tisehub.kicad_pcb tisehub.dsn
"$FR" -de tisehub.dsn -do tisehub.ses -mp 100 --router.autorouter.via_in_pad=false --router.autorouter.via_touching_pad=false --router.hole_clearance_um=260 --router.hole_to_hole_um=260 > fr.log 2>&1 || true
test -s tisehub.ses
grep -E "Optimization stage completed" fr.log | sed 's/.*final router score/final router score/' | cut -c1-120 || true
cp tisehub.kicad_pcb prerouted.kicad_pcb
P "$L/finish3.py" tisehub.kicad_pcb tisehub.ses tisehub.kicad_pcb
P "$L/cleanup2.py" tisehub.kicad_pcb
"$K" pcb drc --severity-all --units mm --format json -o drc1.json tisehub.kicad_pcb >/dev/null
P "$L/astar3.py" tisehub.kicad_pcb drc1.json
P "$L/polish2.py" tisehub.kicad_pcb
P "$L/fixgaps.py" tisehub.kicad_pcb
"$K" pcb drc --schematic-parity --severity-all --units mm -o drc.rpt tisehub.kicad_pcb | tail -3
grep -E '^\[' drc.rpt | sed 's/(.*//' | sort | uniq -c | sort -rn || true
