#!/bin/bash
# Full layout pipeline: placement -> rules -> scripted routes -> DSN -> Freerouting -> finish -> MPN fields -> polish -> PRTPWR pull-ups -> DRC.
# Builds in tools/layout/work/ (gitignored) from tools/layout/base3.kicad_pcb and the project files in the repo root.
# It does NOT touch the real tisehub.kicad_pcb: after checking work/drc.rpt, copy work/tisehub.kicad_pcb to the repo root.
# Needs KiCad 10 and tools/bin/freerouting-cli.exe (Freerouting CLI v2.6.0, gitignored; from github.com/freerouting/freerouting).
set -eo pipefail
L=$(cd "$(dirname "$0")" && pwd)          # tools/layout
R=$(cd "$L/../.." && pwd)                 # repo root
PY="/c/Program Files/KiCad/10.0/bin/python.exe"; K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
FR="$R/tools/bin/freerouting-cli.exe"
W="$L/work"
mkdir -p "$W"
cp -r "$R/tisehub.kicad_pro" "$R/tisehub.kicad_sch" "$R/tisehub.kicad_sym" "$R/fp-lib-table" "$R/sym-lib-table" \
      "$R/tisehub.pretty" "$R/3d" "$R/tisehub.kicad_dru" "$W/"
cd "$W"
"$PY" -I "$L/place.py" "$L/base3.kicad_pcb" tisehub.kicad_pcb 2>&1 | { grep -E "OVERLAP|overlaps" || true; }
"$PY" -I "$L/set_rules.py" tisehub.kicad_pro
"$PY" -I "$L/route_fixed.py" tisehub.kicad_pcb 2>&1 | { grep -v -E "swig|image handler" || true; }
cp tisehub.kicad_pcb fixed.kicad_pcb
rm -f tisehub.dsn tisehub.ses
"$PY" -I "$L/prep.py" tisehub.kicad_pcb tisehub.dsn 2>&1 | { grep -v -E "swig|image handler" || true; }
timeout 1800 "$FR" -de tisehub.dsn -do tisehub.ses -mp 100 --router.autorouter.via_in_pad=false --router.autorouter.via_touching_pad=false --router.hole_clearance_um=260 --router.hole_to_hole_um=260 > fr.log 2>&1 || true
test -s tisehub.ses
grep -E "Auto-routing stage completed" fr.log | sed 's/.*final score/final score/' || true
cp tisehub.kicad_pcb prerouted.kicad_pcb
"$PY" -I "$L/finish.py" tisehub.kicad_pcb tisehub.ses tisehub.kicad_pcb 2>&1 | { grep -v -E "swig|image handler" || true; }
"$PY" -I "$L/tidy.py" tisehub.kicad_pcb 2>&1 | { grep -v -E "swig|image handler" || true; }
"$PY" -I "$L/polish.py" tisehub.kicad_pcb 2>&1 | { grep -v -E "swig|image handler" || true; }
"$PY" -I "$L/pullups.py" tisehub.kicad_pcb tisehub.kicad_sch 2>&1 | { grep -v -E "swig|image handler" || true; }
"$PY" -I "$L/cfgpd.py" tisehub.kicad_pcb tisehub.kicad_sch 2>&1 | { grep -v -E "swig|image handler" || true; }
"$PY" -I "$L/stackup.py" tisehub.kicad_pcb
"$K" pcb drc --schematic-parity --severity-all --units mm -o drc.rpt tisehub.kicad_pcb | tail -3
grep -E '^\[' drc.rpt | sed 's/(.*//' | sort | uniq -c | sort -rn || true
