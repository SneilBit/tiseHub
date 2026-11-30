"""viapad.py <board> - list vias overlapping SMD pads (EP pads of U1 excluded: intentional thermal/GND vias)."""
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
T = pcbnew.ToMM
pads = [(f.GetReference(), p) for f in b.Footprints() for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
n = 0
for t in b.GetTracks():
    if t.GetClass() != 'PCB_VIA':
        continue
    pos = t.GetPosition()
    for ref, p in pads:
        if ref == 'U1' and p.GetNumber() in ('37', ''):
            continue
        sh = p.GetEffectiveShape(pcbnew.B_Cu if p.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu)
        if sh.Collide(pcbnew.SEG(pos, pos), t.GetWidth(pcbnew.F_Cu) // 2):
            n += 1
            print('via on pad', t.GetNetname(), ref, p.GetNumber(), round(T(pos.x), 2), round(T(pos.y), 2))
print('vias on SMD pads:', n)
