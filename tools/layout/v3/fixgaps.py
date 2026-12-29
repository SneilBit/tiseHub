"""fixgaps.py <board.kicad_pcb> - tracks that touch a no-track rule area (pad-gap keep-outs) are thinned (0.25 -> 0.2 ->
0.15) until clear. A ground stub that still cannot clear is removed with its via (the pad stays tied to the ground pour on
its own layer). Anything else left is reported. Refills zones."""
import sys
import pcbnew

p = sys.argv[1]
b = pcbnew.LoadBoard(p)
mm, T = pcbnew.FromMM, pcbnew.ToMM
areas = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowTracks()]
KEEP = []


def bad(t):
    layer = t.GetLayer()
    seg = pcbnew.SEG(t.GetStart(), t.GetEnd())
    return any(z.IsOnLayer(layer) and z.Outline().Collide(seg, t.GetWidth() // 2) for z in areas)


thin = gone = 0
left = []
for t in list(b.GetTracks()):
    if t.GetClass() != 'PCB_TRACK' or not bad(t):
        continue
    old = t.GetWidth()
    for w in (0.25, 0.2, 0.15):
        if mm(w) < old:
            t.SetWidth(mm(w))
            if not bad(t):
                break
    if not bad(t):
        thin += 1
    elif t.GetNetname() == 'GND':
        b.Remove(t); KEEP.append(t); gone += 1
    else:
        left.append((t.GetNetname(), round(T(t.GetStart().x), 2), round(T(t.GetStart().y), 2)))
# ground vias left without any ground track on their stub side and not touching a pad: drop
for v in [x for x in b.GetTracks() if x.GetClass() == 'PCB_VIA' and x.GetNetname() == 'GND']:
    pos = v.GetPosition()
    touch = any(t.GetClass() == 'PCB_TRACK' and t.GetNetname() == 'GND' and (t.GetStart() == pos or t.GetEnd() == pos)
                for t in b.GetTracks())
    if not touch and any(z.Outline().Collide(pos, mm(0.3)) for z in areas if z.IsOnLayer(pcbnew.F_Cu) or z.IsOnLayer(pcbnew.B_Cu)):
        b.Remove(v); KEEP.append(v); gone += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(p, b)
print('keep-out: thinned %d, ground stubs/vias removed %d, still violating %s' % (thin, gone, left))
