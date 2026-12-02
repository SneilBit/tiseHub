#!/bin/bash
# Re-route of the committed board with In1 + In2 both GND (see CONTEXT.md, "Re-route 2").
# Starts from the committed placement (tisehub.kicad_pcb in the repo root), builds in tools/layout/work2/.
# It does NOT touch the real board: after checking work2/drc.rpt, copy work2/tisehub.kicad_pcb to the repo root.
set -eo pipefail
L=$(cd "$(dirname "$0")" && pwd); R=$(cd "$L/../.." && pwd)
PY="/c/Program Files/KiCad/10.0/bin/python.exe"; K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
FR="$R/tools/bin/freerouting-cli.exe"; W="$L/work2${VARIANT:-}"; F="grep -v -E swig|image.handler"
mkdir -p "$W"
cp -r "$R/tisehub.kicad_pro" "$R/tisehub.kicad_sch" "$R/tisehub.kicad_sym" "$R/fp-lib-table" "$R/sym-lib-table" \
      "$R/tisehub.pretty" "$R/3d" "$R/tisehub.kicad_dru" "$W/"
cp "$R/tisehub.kicad_pcb" "$W/tisehub.kicad_pcb"
cd "$W"
"$PY" -I "$L/moves2.py" tisehub.kicad_pcb 2>&1 | { grep -v -E "swig|image handler" || true; }
"$PY" -I "$L/route_fixed2.py" tisehub.kicad_pcb 2>&1 | { grep -v -E "swig|image handler" || true; }
"$PY" -I "$L/gndvia.py" tisehub.kicad_pcb 2>&1 | { grep -v -E "swig|image handler" || true; }
cp tisehub.kicad_pcb fixed.kicad_pcb
rm -f tisehub.dsn tisehub.ses
"$PY" -I "$L/prep2.py" tisehub.kicad_pcb tisehub.dsn 2>&1 | { grep -v -E "swig|image handler" || true; }
timeout 1800 "$FR" -de tisehub.dsn -do tisehub.ses -mp 100 --router.autorouter.via_in_pad=false --router.autorouter.via_touching_pad=false --router.hole_clearance_um=260 --router.hole_to_hole_um=260 > fr.log 2>&1 || true
test -s tisehub.ses
grep -E "Auto-routing stage completed" fr.log | sed 's/.*final score/final score/' || true
cp tisehub.kicad_pcb prerouted.kicad_pcb
"$PY" -I "$L/finish2.py" tisehub.kicad_pcb tisehub.ses tisehub.kicad_pcb 2>&1 | { grep -v -E "swig|image handler" || true; }
"$PY" -I "$L/polish2.py" tisehub.kicad_pcb 2>&1 | { grep -v -E "swig|image handler" || true; }
"$PY" -I "$L/fixgaps.py" tisehub.kicad_pcb 2>&1 | { grep -v -E "swig|image handler" || true; }
"$K" pcb drc --schematic-parity --severity-all --units mm -o drc.rpt tisehub.kicad_pcb | tail -3
grep -E '^\[' drc.rpt | sed 's/(.*//' | sort | uniq -c | sort -rn || true
