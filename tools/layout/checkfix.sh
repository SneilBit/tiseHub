#!/bin/bash
# place + scripted routes + DRC, to check the hand routing before autorouting
cd "$(dirname "$0")"
PY="/c/Program Files/KiCad/10.0/bin/python.exe"; K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
R=../..
mkdir -p work
cp -r $R/tisehub.kicad_sch $R/tisehub.kicad_sym $R/fp-lib-table $R/sym-lib-table $R/tisehub.pretty $R/3d $R/tisehub.kicad_dru work/
cp $R/tisehub.kicad_pro work/
"$PY" -I place.py base3.kicad_pcb work/tisehub.kicad_pcb 2>&1 | grep -E "OVERLAP|overlaps|PADCLASH|Error|Trace"
"$PY" -I set_rules.py work/tisehub.kicad_pro
"$PY" -I route_fixed.py work/tisehub.kicad_pcb 2>&1 | grep -v -E "swig|image handler"
"$K" pcb drc --severity-all --units mm -o work/fixed.rpt work/tisehub.kicad_pcb >/dev/null
awk '/^\[/{p=($0 !~ /silk|lib_footprint|unconnected_items|isolated/)} /^\*\*/{p=0} p' work/fixed.rpt
