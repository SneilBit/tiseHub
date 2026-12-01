"""tidy.py <board.kicad_pcb> - after routing: widen necked power tracks to 0.25 mm wherever the clearance to
other nets allows it, then refill the zones."""
import sys
import pcbnew

p = sys.argv[1]
b = pcbnew.LoadBoard(p)
mm, T = pcbnew.FromMM, pcbnew.ToMM
power = lambda n: n in ('VBUS', '+5V', '+3V3') or n.startswith('/5VP')
items = list(b.GetTracks()) + [q for f in b.GetFootprints() for q in f.Pads()]
done = kept = 0
for t in b.GetTracks():
    if t.GetClass() != 'PCB_TRACK' or not power(t.GetNetname()) or t.GetWidth() >= mm(0.2):
        continue
    layer, old = t.GetLayer(), t.GetWidth()
    t.SetWidth(mm(0.25))
    sh = t.GetEffectiveShape(layer)
    near = t.GetBoundingBox()
    near.Inflate(mm(0.5))
    hit = False
    for o in items:
        if o.GetNetname() == t.GetNetname() or not o.IsOnLayer(layer) or not near.Intersects(o.GetBoundingBox()):
            continue
        if sh.Collide(o.GetEffectiveShape(layer), mm(0.21)):
            hit = True
            break
    if hit:
        t.SetWidth(old)
        kept += 1
    else:
        done += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(p, b)
print('power segments widened %d, left narrow %d' % (done, kept))
