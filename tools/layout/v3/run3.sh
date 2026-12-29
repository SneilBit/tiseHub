#!/bin/bash
# Re-layout with the DC jack beside the USB-C on the west short side (see CONTEXT.md, "Layout 3").
# macOS: KiCad.app python, Freerouting CLI 2.6.0 (macos-arm64) in tools/bin/fr/. Builds in tools/layout/work3/ only.
set -eo pipefail
L=$(cd "$(dirname "$0")" && pwd); R=$(cd "$L/../../.." && pwd); W="$R/tools/layout/work3${VARIANT:-}"
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
FR="$R/tools/bin/fr/freerouting-cli"
q() { grep -v -E "swig|image handler|assert" || true; }
mkdir -p "$W"
cd "$R"; cp tisehub.kicad_pro tisehub.kicad_sch tisehub.kicad_sym fp-lib-table sym-lib-table tisehub.kicad_dru "$W/"
cp -r tisehub.pretty 3d "$W/"
[ -f "$W/in.kicad_pcb" ] || cp tisehub.kicad_pcb "$W/in.kicad_pcb"   # the committed board: only its footprints and nets are used
cd "$W"
"$PY" -I "$L/place3.py" in.kicad_pcb tisehub.kicad_pcb 2>&1 | q
"$PY" -I "$L/route_fixed3.py" tisehub.kicad_pcb 2>&1 | q
"$PY" -I "$L/gndvia3.py" tisehub.kicad_pcb 2>&1 | q
cp tisehub.kicad_pcb fixed.kicad_pcb
rm -f tisehub.dsn tisehub.ses
"$PY" -I "$L/prep3.py" tisehub.kicad_pcb tisehub.dsn 2>&1 | q
"$FR" -de tisehub.dsn -do tisehub.ses -mp 100 --router.autorouter.via_in_pad=false --router.autorouter.via_touching_pad=false --router.hole_clearance_um=260 --router.hole_to_hole_um=260 > fr.log 2>&1 || true
test -s tisehub.ses
grep -E "Optimization stage completed" fr.log | sed 's/.*final router score/final router score/' | cut -c1-120 || true
cp tisehub.kicad_pcb prerouted.kicad_pcb
"$PY" -I "$L/finish3.py" tisehub.kicad_pcb tisehub.ses tisehub.kicad_pcb 2>&1 | q
"$PY" -I "$L/cleanup2.py" tisehub.kicad_pcb 2>&1 | q
"$K" pcb drc --severity-all --units mm --format json -o drc1.json tisehub.kicad_pcb >/dev/null
"$PY" -I "$L/astar3.py" tisehub.kicad_pcb drc1.json 2>&1 | q
"$PY" -I "$L/polish2.py" tisehub.kicad_pcb 2>&1 | q
"$PY" -I "$L/fixgaps.py" tisehub.kicad_pcb 2>&1 | q
"$K" pcb drc --schematic-parity --severity-all --units mm -o drc.rpt tisehub.kicad_pcb | tail -3
grep -E '^\[' drc.rpt | sed 's/(.*//' | sort | uniq -c | sort -rn || true
