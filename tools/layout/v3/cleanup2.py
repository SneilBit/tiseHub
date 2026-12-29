"""cleanup2.py <board.kicad_pcb> - before the last gap-fill: drop ground vias that sit in a no-track area, non-ground
tracks inside one (astar2.py re-routes them) and dangling track stubs."""
import sys
import pcbnew

p = sys.argv[1]
b = pcbnew.LoadBoard(p)
mm, T = pcbnew.FromMM, pcbnew.ToMM
KEEP = []
areas = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowTracks()]


def rm(t):
    b.Remove(t)
    KEEP.append(t)


# optional: rip up everything unlocked (not ground) inside a window, so that boxed-in pins can be re-routed
import os
rr = os.environ.get('RIP_RECT')
if rr:
    rx0, ry0, rx1, ry1 = [float(v) for v in rr.split(',')]
    m = 0
    for t in list(b.GetTracks()):
        if t.IsLocked() or t.GetNetname() == 'GND':
            continue
        pts = [t.GetPosition()] if t.GetClass() == 'PCB_VIA' else [t.GetStart(), t.GetEnd()]
        if all(rx0 <= T(q.x) <= rx1 and ry0 <= T(q.y) <= ry1 for q in pts):
            rm(t)
            m += 1
    print('ripped up in window', m)
n = 0
for t in list(b.GetTracks()):
    if t.GetClass() == 'PCB_VIA':
        if t.GetNetname() == 'GND' and any(z.Outline().Collide(t.GetPosition(), mm(0.3)) for z in areas):
            pos = t.GetPosition()
            for s in list(b.GetTracks()):
                if s.GetClass() == 'PCB_TRACK' and s.GetNetname() == 'GND' and (s.GetStart() == pos or s.GetEnd() == pos):
                    rm(s)
            rm(t)
            n += 1
    else:
        seg = pcbnew.SEG(t.GetStart(), t.GetEnd())
        if any(z.IsOnLayer(t.GetLayer()) and z.Outline().Collide(seg, t.GetWidth() // 2) for z in areas):
            rm(t)
            n += 1
print('keep-out items removed', n)

pads = [q for f in b.GetFootprints() for q in f.Pads()]
for it in range(6):
    ts = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
    vs = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
    gone = 0
    for t in ts:
        for e in (t.GetStart(), t.GetEnd()):
            lay = t.GetLayer()
            ok = any(q.GetNetname() == t.GetNetname() and q.IsOnLayer(lay) and q.HitTest(e) for q in pads) or \
                any(v.GetNetname() == t.GetNetname() and (v.GetPosition() - e).EuclideanNorm() <= mm(0.31) for v in vs) or \
                any(o is not t and o.GetNetname() == t.GetNetname() and o.GetLayer() == lay and
                    (o.GetStart() == e or o.GetEnd() == e or pcbnew.SEG(o.GetStart(), o.GetEnd()).Distance(e) <= mm(0.02))
                    for o in ts)
            if not ok:
                rm(t)
                gone += 1
                break
    print('dangling removed', gone)
    if not gone:
        break
pcbnew.SaveBoard(p, b)
