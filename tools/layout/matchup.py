"""matchup.py <board.kicad_pcb> - trim the upstream USB pair skew (all layers counted) with one length-matching bump on /USB_DP."""
import sys
import pcbnew

p = sys.argv[1]
b = pcbnew.LoadBoard(p)
mm, T = pcbnew.FromMM, pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))


def length(n):
    return sum(T(t.GetLength()) for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == n)


skew = length('/USB_DP') - length('/USB_DM')
print('upstream skew before %+.3f mm' % skew)
if skew < -0.02:
    c, flat, at, side = 0.2, 0.5, 5.0, -1
    NB = 2
    h = (-skew / NB + 4 * c * (2 - 2 ** 0.5)) / 2
    tr = next(t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == '/USB_DP' and
              abs(T(t.GetStart().y) - 129.2) < 0.01 and abs(T(t.GetEnd().y) - 129.2) < 0.01 and
              abs(T(t.GetStart().x) - 124.6) < 0.01 and T(t.GetEnd().x) < 112)
    x0, y0 = T(tr.GetStart().x), T(tr.GetStart().y)
    x1 = T(tr.GetEnd().x)
    w, lay, net, lock = tr.GetWidth(), tr.GetLayer(), tr.GetNet(), tr.IsLocked()
    uv = [(0, 0), (c, c), (c, h - c), (2 * c, h), (2 * c + flat, h), (3 * c + flat, h - c), (3 * c + flat, c), (4 * c + flat, 0)]
    pts = [(x0, y0)]
    for k in range(NB):
        off = at + k * (4 * c + flat + 1.6)
        pts += [(x0 - (off + u), y0 + side * v) for u, v in uv]
    pts += [(x1, y0)]
    b.Remove(tr)
    KEEP = [tr]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        if abs(ax - bx) < 1e-6 and abs(ay - by) < 1e-6:
            continue
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(ax, ay)); t.SetEnd(V(bx, by)); t.SetWidth(w); t.SetLayer(lay); t.SetNet(net); t.SetLocked(lock)
        b.Add(t)
    print('bump h=%.3f added' % h)
print('upstream skew after %+.3f mm' % (length('/USB_DP') - length('/USB_DM')))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(p, b)
