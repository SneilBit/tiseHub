#!/bin/bash
# tryorders.sh <srcdir> - try several routing orders for the boxed-in hub pins, print the result of each
L=$(cd "$(dirname "$0")" && pwd)
for o in "/CFG_SEL1,/CFG_SEL0,/PRTPWR4,/OCS3,/OCS4" "/PRTPWR4,/OCS3,/CFG_SEL1,/CFG_SEL0,/OCS4" "/OCS3,/PRTPWR4,/CFG_SEL0,/CFG_SEL1,/OCS4" "/CFG_SEL0,/CFG_SEL1,/OCS3,/PRTPWR4,/OCS4" "/OCS4,/OCS3,/PRTPWR4,/CFG_SEL1,/CFG_SEL0"; do
  rm -rf "$L/work2t"; cp -r "$1" "$L/work2t"
  r=$(ASTAR_PRIO="$o" RIP_RECT=129.65,130.85,133.2,133.95 "$L/final2.sh" "$L/work2t" 2>&1 | grep -E "astar:|unconnected_items|items_not" | tr '\n' ' ')
  echo "$o => $r"
done
