#!/bin/bash
# full layout pipeline: placement -> rules -> scripted routes -> DSN -> Freerouting -> finish -> DRC
set -eo pipefail
S=/c/Users/Sensio/AppData/Local/Temp/claude/12d35f35787dc586/6f15caf8-7318-447b-bccc-61e9bc605e90/scratchpad
PY="/c/Program Files/KiCad/10.0/bin/python.exe"; K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
cd $S
"$PY" -I kicad/place.py lay/base2.kicad_pcb lay/proj/tisehub.kicad_pcb 2>&1 | { grep -E "OVERLAP|overlaps" || true; }
"$PY" -I kicad/set_rules.py lay/proj/tisehub.kicad_pro
cd lay/proj
"$PY" -I $S/kicad/route_fixed.py tisehub.kicad_pcb 2>&1 | { grep -v -E "swig|image handler" || true; }
cp tisehub.kicad_pcb fixed.kicad_pcb
rm -f tisehub.dsn tisehub.ses
"$PY" -I $S/kicad/prep.py tisehub.kicad_pcb tisehub.dsn 2>&1 | { grep -v -E "swig|image handler" || true; }
rm -f tisehub.ses
timeout 590 $S/tools_dl/fr/freerouting-cli.exe -de tisehub.dsn -do tisehub.ses -mp 100 --router.autorouter.via_in_pad=false --router.autorouter.via_touching_pad=false --router.hole_clearance_um=260 --router.hole_to_hole_um=260 > fr.log 2>&1 || true
test -s tisehub.ses
grep -E "Auto-routing stage completed" fr.log | sed 's/.*final score/final score/'
cp tisehub.kicad_pcb prerouted.kicad_pcb
"$PY" -I $S/kicad/finish.py tisehub.kicad_pcb tisehub.ses tisehub.kicad_pcb 2>&1 | { grep -v -E "swig|image handler" || true; }
"$K" pcb drc --schematic-parity --severity-all --units mm -o drc.rpt tisehub.kicad_pcb | tail -3
grep -E '^\[' drc.rpt | sed 's/(.*//' | sort | uniq -c | sort -rn || true
