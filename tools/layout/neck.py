import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); T, mm = pcbnew.ToMM, pcbnew.FromMM
def V(x, y): return pcbnew.VECTOR2I(mm(x), mm(y))
def neck(layer, net, p, q):
    best = 0
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != net or not z.IsOnLayer(layer):
            continue
        for k in range(1, 60):
            s = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(layer))
            s.Deflate(mm(k * 0.05), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.005))
            hit = lambda pt: {i for i in range(s.OutlineCount()) if s.COutline(i).SquaredDistance(V(*pt)) < mm(1.2) ** 2 or s.COutline(i).PointInside(V(*pt))}
            if hit(p) & hit(q):
                best = k * 0.1
    return best
print('B.Cu VBUS pour, narrowest width L1 -> north vias: %.2f mm' % neck(pcbnew.B_Cu, 'VBUS', (104.0, 110.9), (108.67, 114.7)))
print('In1 VBUS strip, narrowest width south via -> north vias: %.2f mm' % neck(pcbnew.In1_Cu, 'VBUS', (107.72, 119.6), (108.0, 114.7)))
# USB samples without ground, ignoring the antipad at the pin or via where the net ends
gnd = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == 'GND' and z.IsOnLayer(pcbnew.In2_Cu)]
bad = []
for t in b.GetTracks():
    n = t.GetNetname()
    if t.GetClass() != 'PCB_TRACK' or not (n.startswith('/USB_D') or n.startswith('/DN')) or '_D' not in n or t.GetLayer() != pcbnew.B_Cu:
        continue
    ends = [p.GetPosition() for f in b.GetFootprints() for p in f.Pads() if p.HasHole() and p.GetNetname() == n]
    ends += [v.GetPosition() for v in b.GetTracks() if v.GetClass() == 'PCB_VIA' and v.GetNetname() == n]
    a, c = t.GetStart(), t.GetEnd()
    steps = max(1, int(T(t.GetLength()) / 0.05))
    for i in range(steps + 1):
        x, y = a.x + (c.x - a.x) * i // steps, a.y + (c.y - a.y) * i // steps
        if any(((x - e.x) ** 2 + (y - e.y) ** 2) ** 0.5 < mm(1.3) for e in ends):
            continue
        if not any(z.GetFilledPolysList(pcbnew.In2_Cu).Collide(pcbnew.VECTOR2I(x, y)) for z in gnd):
            bad.append((n, round(T(x), 1), round(T(y), 1)))
print('USB samples over a hole in the ground plane, away from the net\'s own pins/vias:', len(bad), sorted(set(bad))[:12])
print('F.Cu VBUS pour, narrowest: south via -> north vias %.2f mm, north vias -> L1 vias %.2f mm' % (neck(pcbnew.F_Cu, 'VBUS', (107.72, 119.6), (108.67, 114.7)), neck(pcbnew.F_Cu, 'VBUS', (108.67, 114.7), (105.85, 111.1))))
