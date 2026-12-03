# KiCad workflow (Windows, KiCad 10)
Not from the books. If the project has a CONTEXT.md or similar, read it first; it overrides this.

## Before editing
- Check whether KiCad has the project open (`Get-Process kicad,pcbnew,eeschema`, `~*.lck`). Saving from KiCad can overwrite edits made on disk.
- Work on a branch or a copy.

## Commands (Git Bash)
```
K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
"$K" sch erc -o erc.rpt X.kicad_sch
"$K" pcb drc --schematic-parity --severity-all --units mm -o drc.rpt X.kicad_pcb
"$K" sch export pdf -o X.pdf X.kicad_sch
"$K" pcb export gerbers -o fab/ X.kicad_pcb
"$K" pcb export drill -o fab/ X.kicad_pcb
"$K" pcb export pos -o fab/X.pos X.kicad_pcb
"$K" pcb export ipcd356 -o fab/X.d356 X.kicad_pcb
```
Scripting: `"/c/Program Files/KiCad/10.0/bin/python.exe"` (has `pcbnew`).

## Rules
- Minimum clearance and net classes go in Board Setup.
- `<project>.kicad_dru` holds custom rules. `assets/standard-fab.kicad_dru` is a template: **merge** it, never overwrite existing project exceptions. A custom clearance rule can override (and loosen) net class clearance, so the template has none.
- After changing rules, re-run DRC and confirm the rules loaded (a deliberately strict test value should raise violations).
