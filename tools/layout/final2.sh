#!/bin/bash
# final2.sh <workdir> - clean up a run2.sh result and finish the connections it left open
set -eo pipefail
L=$(cd "$(dirname "$0")" && pwd); PY="/c/Program Files/KiCad/10.0/bin/python.exe"; K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
cd "$1"
"$PY" -I "$L/cleanup2.py" tisehub.kicad_pcb 2>&1 | { grep -v -E "swig|image handler" || true; }
"$K" pcb drc --severity-all --units mm --format json -o drc1.json tisehub.kicad_pcb >/dev/null
"$PY" -I "$L/astar2.py" tisehub.kicad_pcb drc1.json 2>&1 | { grep -v -E "swig|image handler|assert" || true; }
"$K" pcb drc --schematic-parity --severity-all --units mm -o drc.rpt tisehub.kicad_pcb | tail -2
grep -E '^\[' drc.rpt | sed 's/(.*//' | sort | uniq -c || true
