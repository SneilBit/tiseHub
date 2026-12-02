"""moves2.py <board.kicad_pcb> - small component moves that open room at the hub's south pins."""
import sys
import pcbnew
MOVES = {'C10': (0, 0.3), 'R4': (-0.3, 0)}
b = pcbnew.LoadBoard(sys.argv[1])
for ref, (dx, dy) in MOVES.items():
    f = b.FindFootprintByReference(ref)
    f.Move(pcbnew.VECTOR2I(pcbnew.FromMM(dx), pcbnew.FromMM(dy)))
    print('moved', ref, dx, dy)
pcbnew.SaveBoard(sys.argv[1], b)
