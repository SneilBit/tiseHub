"""route_check.py <board.kicad_pcb> [--pair NETP NETN REF.PAD REF.PAD REF.PAD REF.PAD]...

Read-only. Run with KiCad's python (-I). Lists stubs/duplicates and corner style, which DRC does not fully cover,
and measures differential pair length pad to pad (Ppad1 Ppad2 Npad1 Npad2), not as a sum of the net.
"""
import sys, math, heapq, collections
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
T = pcbnew.ToMM
P = lambda v: (T(v.x), T(v.y))
tracks = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetStart() != t.GetEnd()]
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
pads = [(f.GetReference() + '.' + p.GetNumber(), p) for f in b.GetFootprints() for p in f.Pads()]
segs = [(t.GetNetname(), t.GetLayer(), P(t.GetStart()), P(t.GetEnd()), T(t.GetWidth())) for t in tracks]
key = lambda p: (round(p[0], 4), round(p[1], 4))


def project(p, a, c):
    L = math.dist(a, c)
    u = ((p[0] - a[0]) * (c[0] - a[0]) + (p[1] - a[1]) * (c[1] - a[1])) / L ** 2
    u = max(0, min(1, u))
    return u, math.dist(p, (a[0] + u * (c[0] - a[0]), a[1] + u * (c[1] - a[1])))


def anchored(net, layer, p):
    v = pcbnew.VECTOR2I(pcbnew.FromMM(p[0]), pcbnew.FromMM(p[1]))
    return any(q.GetNetname() == net and q.IsOnLayer(layer) and q.HitTest(v) for _, q in pads) or \
        any(q.GetNetname() == net and q.HitTest(v) for q in vias)


found = collections.defaultdict(list)
nodes = collections.defaultdict(list)
for i, (n, l, a, c, w) in enumerate(segs):
    nodes[(n, l, key(a))].append((c, w))
    nodes[(n, l, key(c))].append((a, w))
    for j, (n2, l2, a2, c2, _) in enumerate(segs):
        if i != j and n == n2 and l == l2 and project(a, a2, c2)[1] < 0.001 and project(c, a2, c2)[1] < 0.001 \
                and (math.dist(a, c) < math.dist(a2, c2) - 0.001 or i > j):
            found['duplicate or contained segment'].append((n, b.GetLayerName(l), key(a), key(c)))
            break
for (n, l, p), legs in nodes.items():
    if anchored(n, l, p):
        continue
    where = (n, b.GetLayerName(l), p)
    ang = [math.degrees(math.atan2(o[1] - p[1], o[0] - p[0])) for o, _ in legs]
    between = [abs((ang[i] - ang[j] + 180) % 360 - 180) for i in range(len(ang)) for j in range(i + 1, len(ang))]
    if len(legs) == 1:
        mid = any(s[0] == n and s[1] == l and 0.001 < project(p, s[2], s[3])[0] < 0.999 and project(p, s[2], s[3])[1] < 0.001
                  for s in segs)
        found['end on the middle of a segment (split it, then check the joint)' if mid else 'free end (stub)'].append(where)
    elif len(legs) == 2:
        if between[0] < 89:
            found['acute corner'].append(where + (round(between[0]),))
        elif between[0] < 91:
            found['90 degree corner'].append(where)
        if legs[0][1] != legs[1][1]:
            found['width step outside a pad'].append(where + (legs[0][1], legs[1][1]))
    elif any(abs(x - 90) < 2 for x in between) and any(abs(x - 180) < 2 for x in between):
        found['T branch (make it a Y)'].append(where)
    elif any(x < 89 for x in between):
        found['branch with an acute angle'].append(where)
for k, v in found.items():
    print(k, len(v))
    for x in v:
        print('   ', x)


def path(net, start, end):
    """Shortest copper length between two pads. Via barrels count as zero."""
    mine = [s for s in segs if s[0] == net]
    pts = {(s[1], p) for s in mine for p in (s[2], s[3])}
    G = collections.defaultdict(list)

    def add(u, v, d):
        G[u].append((v, d))
        G[v].append((u, d))
    for _, l, a, c, _w in mine:
        on = sorted((project(p, a, c)[0], p) for l2, p in pts if l2 == l and project(p, a, c)[1] < 0.002)
        for (_, p), (_, q) in zip(on, on[1:]):
            add((l, p), (l, q), math.dist(p, q))
    for i, v in enumerate(vias):
        if v.GetNetname() == net:
            for l, p in pts:
                if math.dist(p, P(v.GetPosition())) < 0.05:
                    add((l, p), ('via', i), math.dist(p, P(v.GetPosition())))
    for name, q in pads:
        if name in (start, end) and q.GetNetname() == net:
            for l, p in pts:
                if q.IsOnLayer(l) and q.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(p[0]), pcbnew.FromMM(p[1]))):
                    add((l, p), ('pad', name), math.dist(p, P(q.GetPosition())))
    best, heap, n = {}, [(0, 0, ('pad', start))], 0
    while heap:
        d, _, u = heapq.heappop(heap)
        if u == ('pad', end):
            return d
        if u in best:
            continue
        best[u] = d
        for v, w in G[u]:
            n += 1
            heapq.heappush(heap, (d + w, n, v))
    raise SystemExit('no track path on %s from %s to %s' % (net, start, end))


args = sys.argv[2:]
while args and args[0] == '--pair':
    p, n, a, c, d, e = args[1:7]
    x, y = path(p, a, c), path(n, d, e)
    print('%s %s-%s %.3f | %s %s-%s %.3f | skew %+.3f mm' % (p, a, c, x, n, d, e, y, x - y))
    args = args[7:]
