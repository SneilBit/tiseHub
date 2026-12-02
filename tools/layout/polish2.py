"""polish2.py (polish.py that also keeps clear of the no-track rule areas) <board.kicad_pcb> - last routing pass: one width per kind of trace, and no square corners.

Widths: signals 0.2, +3V3 / GND 0.3, USB pairs 0.3, power 0.5 (0.8 and up at the VBUS entry, left alone).
Power branches that carry no load current (ESD reference taps, VBUS sense) are 0.2. Where a pad is too fine for the
full width, the short entry is a neck of one fixed width. Squeezed signal runs are re-routed with 45 degree turns
only. Square corners become 45 degree chamfers; true T junctions (a branch) are left as they are."""
import heapq
import math
import sys
from collections import defaultdict

import pcbnew

PATH = sys.argv[1]
b = pcbnew.LoadBoard(PATH)
mm, T = pcbnew.FromMM, pcbnew.ToMM
KEEP = []
PADS = [p for f in b.GetFootprints() for p in f.Pads()]
EDGE = b.GetBoardEdgesBoundingBox()
X0, Y0, X1, Y1 = T(EDGE.GetLeft()), T(EDGE.GetTop()), T(EDGE.GetRight()), T(EDGE.GetBottom())

USB = lambda n: n.startswith('/USB_D') or (n.startswith('/DN') and '_D' in n)
POWER = lambda n: n in ('VBUS', '+5V') or n.startswith('/5VP')
CLR = lambda n: 0.2 if POWER(n) else 0.15
P = lambda v: (round(T(v.x), 4), round(T(v.y), 4))
V = lambda p: pcbnew.VECTOR2I(mm(p[0]), mm(p[1]))


def segments():
    return [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']


def vias():
    return [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']


def remove(t):
    b.Remove(t)
    KEEP.append(t)


def add(a, c, width, layer, net, locked=False):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(V(a))
    t.SetEnd(V(c))
    t.SetWidth(mm(width))
    t.SetLayer(layer)
    t.SetNet(net)
    t.SetLocked(locked)
    b.Add(t)
    return t


NOTRACK = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowTracks()]


def in_keepout(t):
    layer = t.GetLayer()
    seg = pcbnew.SEG(t.GetStart(), t.GetEnd())
    return any(z.IsOnLayer(layer) and z.Outline().Collide(seg, t.GetWidth() // 2) for z in NOTRACK)


def hits(t):
    """True if the track breaks a clearance to another net, a hole or the board edge."""
    layer, net = t.GetLayer(), t.GetNetname()
    half = T(t.GetWidth()) / 2
    if in_keepout(t):
        return True
    for x, y in (P(t.GetStart()), P(t.GetEnd())):
        if min(x - X0, X1 - x, y - Y0, Y1 - y) - half < 0.5 - 0.002:
            return True
    sh = t.GetEffectiveShape(layer)
    box = t.GetBoundingBox()
    box.Inflate(mm(0.6))
    for o in list(b.GetTracks()) + PADS:
        if not box.Intersects(o.GetBoundingBox()) or o.GetNetname() == net:
            continue
        if isinstance(o, pcbnew.PAD) and o.HasHole() and sh.Collide(o.GetEffectiveHoleShape(), mm(0.252)):
            return True
        if o.IsOnLayer(layer) and sh.Collide(o.GetEffectiveShape(layer), mm(max(CLR(net), CLR(o.GetNetname())) - 0.001)):
            return True
    return False


def set_width(t, w):
    old = t.GetWidth()
    t.SetWidth(mm(w))
    if w > T(old) + 1e-4 and hits(t):
        t.SetWidth(old)
        return False
    return True


# ------------------------------------------------------------------ connectivity helpers
def node_map():
    ends = defaultdict(list)
    for t in segments():
        for p in (P(t.GetStart()), P(t.GetEnd())):
            ends[(t.GetNetname(), t.GetLayer(), p)].append(t)
    return ends


def other(t, p):
    return P(t.GetEnd()) if P(t.GetStart()) == p else P(t.GetStart())


def anchored(net, layer, p):
    """a via or pad of this net sits on the point"""
    v = V(p)
    if any(q.GetNetname() == net and math.dist(P(q.GetPosition()), p) < T(q.GetWidth(layer)) / 2 for q in vias()):
        return True
    return any(q.GetNetname() == net and q.IsOnLayer(layer) and q.HitTest(v) for q in PADS)


def mid_tee(net, layer, p):
    for t in segments():
        if t.GetNetname() != net or t.GetLayer() != layer:
            continue
        a, c = P(t.GetStart()), P(t.GetEnd())
        if p in (a, c):
            continue
        dx, dy = c[0] - a[0], c[1] - a[1]
        n2 = dx * dx + dy * dy
        s = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n2 if n2 > 1e-9 else -1
        if 0 < s < 1 and math.dist(p, (a[0] + s * dx, a[1] + s * dy)) < 0.002:
            return True
    return False


def chain(seed, ends):
    """the unbranched run through `seed`, up to a pad, via or junction: (segments, first point, last point)"""
    net, layer = seed.GetNetname(), seed.GetLayer()
    segs, tips = [seed], []
    for p in (P(seed.GetStart()), P(seed.GetEnd())):
        t = seed
        while True:
            n = ends[(net, layer, p)]
            if len(n) != 2 or anchored(net, layer, p) or mid_tee(net, layer, p):
                break
            t = n[0] if n[1].m_Uuid == t.m_Uuid else n[1]
            if any(t.m_Uuid == s.m_Uuid for s in segs):
                break
            segs.append(t)
            p = other(t, p)
        tips.append(p)
    return segs, tips[0], tips[1]


# ------------------------------------------------------------------ router: A* on a grid, 45 degree turns only
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
STEP = 0.05


def obstacles(net, layer, width):
    out = []   # (kind, data, keep-away distance from the trace centre)
    for t in b.GetTracks():
        n = t.GetNetname()
        if n == net:
            continue
        need = width / 2 + max(CLR(net), CLR(n)) + 0.001
        if t.GetClass() == 'PCB_VIA':
            out.append(('seg', (P(t.GetPosition()), P(t.GetPosition())), need + T(t.GetWidth(layer)) / 2))
        elif t.GetLayer() == layer:
            out.append(('seg', (P(t.GetStart()), P(t.GetEnd())), need + T(t.GetWidth()) / 2))
    for p in PADS:
        if p.HasHole() and p.GetNetname() != net:
            bb = p.GetEffectiveHoleShape().BBox()
            out.append(('rect', (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())),
                        width / 2 + 0.253))
        if p.GetNetname() != net and p.IsOnLayer(layer):
            bb = p.GetBoundingBox()
            out.append(('rect', (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())),
                        width / 2 + max(CLR(net), CLR(p.GetNetname())) + 0.001))
    return out


def dist(kind, d, p):
    x, y = p
    if kind == 'rect':
        return math.hypot(max(d[0] - x, 0, x - d[2]), max(d[1] - y, 0, y - d[3]))
    (ax, ay), (cx, cy) = d
    dx, dy = cx - ax, cy - ay
    n2 = dx * dx + dy * dy
    s = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / n2)) if n2 > 1e-12 else 0
    return math.hypot(x - ax - s * dx, y - ay - s * dy)


def route(net, layer, width, start, goal, margin=6.0):
    obs = obstacles(net, layer, width)
    cells = defaultdict(list)
    for kind, d, need in obs:
        xs = (d[0], d[2]) if kind == 'rect' else (d[0][0], d[1][0])
        ys = (d[1], d[3]) if kind == 'rect' else (d[0][1], d[1][1])
        for i in range(int(math.floor(min(xs) - need)), int(math.floor(max(xs) + need)) + 1):
            for j in range(int(math.floor(min(ys) - need)), int(math.floor(max(ys) + need)) + 1):
                cells[(i, j)].append((kind, d, need))
    lo = (min(start[0], goal[0]) - margin, min(start[1], goal[1]) - margin)
    hi = (max(start[0], goal[0]) + margin, max(start[1], goal[1]) + margin)
    lim = 0.5 + width / 2
    memo = {}

    def free(p):
        k = (round(p[0], 3), round(p[1], 3))
        if k not in memo:
            memo[k] = (lo[0] <= p[0] <= hi[0] and lo[1] <= p[1] <= hi[1]
                       and X0 + lim <= p[0] <= X1 - lim and Y0 + lim <= p[1] <= Y1 - lim
                       and all(dist(kind, d, p) >= need for kind, d, need in
                               cells.get((int(math.floor(p[0])), int(math.floor(p[1]))), ())))
        return memo[k]

    def clear(a, c):
        n = max(1, int(math.dist(a, c) / 0.025))
        return all(free((a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n)) for i in range(n + 1))

    def finish(p, d):
        """last stretch to the exact goal: straight + diagonal, in either order"""
        dx, dy = goal[0] - p[0], goal[1] - p[1]
        m = min(abs(dx), abs(dy))
        sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
        diag = (sx * m, sy * m)
        for mid in ((p[0] + diag[0], p[1] + diag[1]), (goal[0] - diag[0], goal[1] - diag[1])):
            legs, prev, ok = [p, mid, goal], d, True
            for a, c in zip(legs, legs[1:]):
                if math.dist(a, c) < 1e-4:
                    continue
                ang = math.degrees(math.atan2(c[1] - a[1], c[0] - a[0]))
                k = int(round(ang / 45)) % 8
                off = abs((ang - 45 * k + 180) % 360 - 180)
                if off > 0.5 or (prev is not None and min((k - prev) % 8, (prev - k) % 8) > 1) or not clear(a, c):
                    ok = False
                    break
                prev = k
            if ok:
                return [mid, goal]
        return None

    pos = lambda i, j: (start[0] + i * STEP, start[1] + j * STEP)
    first = (0, 0, None)
    best, came = {first: 0.0}, {}
    queue = [(math.dist(start, goal), 0.0, 0, first)]
    count = 0
    while queue and count < 600000:
        _, g, _, s = heapq.heappop(queue)
        if g > best[s]:
            continue
        i, j, d = s
        p = pos(i, j)
        if math.dist(p, goal) < 0.8:
            tail = finish(p, d)
            if tail:
                path = [p]
                while s in came:
                    s = came[s]
                    path.append(pos(s[0], s[1]))
                path = path[::-1] + tail
                pts = [path[0]]
                for q in path[1:]:
                    if math.dist(q, pts[-1]) < 1e-4:
                        continue
                    if len(pts) > 1:
                        a, m = pts[-2], pts[-1]
                        if abs((m[0] - a[0]) * (q[1] - a[1]) - (m[1] - a[1]) * (q[0] - a[0])) < 1e-6:
                            pts[-1] = q
                            continue
                    pts.append(q)
                return pts
        turns = range(8) if d is None else ((d - 1) % 8, d, (d + 1) % 8)
        for k in turns:
            dx, dy = DIRS[k]
            n = (i + dx, j + dy, k)
            q = pos(n[0], n[1])
            # a turn must be followed by a few straight steps, or two 45s would make a square corner
            if d is not None and k != d:
                far = pos(i + 6 * dx, j + 6 * dy)
                if not clear(p, far):
                    continue
                n = (i + 6 * dx, j + 6 * dy, k)
                q = far
                cost = g + 6 * STEP * math.hypot(dx, dy) + 0.15
            else:
                if not free(q):
                    continue
                cost = g + STEP * math.hypot(dx, dy)
            if cost < best.get(n, 1e18):
                best[n] = cost
                came[n] = s
                count += 1
                heapq.heappush(queue, (cost + math.dist(q, goal), cost, count, n))
    return None


# ------------------------------------------------------------------ 1. widths
def is_tap(t, ends):
    """a power branch to something that draws no load current"""
    n, layer = t.GetNetname(), t.GetLayerName()
    if n == 'VBUS':
        return layer == 'F.Cu'                    # sense run to the hub's divider
    if n.startswith('/5VPF'):                     # to the ESD array beside the connector
        return T(t.GetWidth()) < 0.38 or (n == '/5VPF4' and layer == 'F.Cu')
    return False


ends0 = node_map()
taps = {t.m_Uuid.AsString() for t in segments() if is_tap(t, ends0)}
blocked = []
for t in segments():
    n = t.GetNetname()
    if t.m_Uuid.AsString() in taps:
        set_width(t, 0.2) or blocked.append(t)
        continue
    want = 0.3 if USB(n) or n in ('+3V3', 'GND') else 0.5 if POWER(n) else 0.2
    if T(t.GetWidth()) < want - 1e-4 and not set_width(t, want):
        blocked.append(t)

# re-route the squeezed runs of ordinary signals and +3V3
failed, rerouted, done = [], 0, set()
for t in blocked:
    n = t.GetNetname()
    if USB(n) or POWER(n) or t.m_Uuid.AsString() in done or t.m_Uuid.AsString() in taps:
        continue
    segs, a, c = chain(t, node_map())
    done |= {s.m_Uuid.AsString() for s in segs}
    net, layer, locked = t.GetNet(), t.GetLayer(), t.IsLocked()
    for s in segs:
        remove(s)
    pts, used = None, None
    for w in ([0.3, 0.25, 0.2] if n == '+3V3' else [0.2]):
        pts = route(n, layer, w, a, c) or (route(n, layer, w, c, a))
        if pts:
            used = w
            break
    if pts:
        for u, v in zip(pts, pts[1:]):
            add(u, v, used, layer, net, locked)
        rerouted += 1
        print('re-routed %-10s %s (%.2f,%.2f)-(%.2f,%.2f) at %.2f' % ((n, b.GetLayerName(layer)[0]) + a + c + (used,)))
    else:
        for s in segs:
            b.Add(s)
        failed.append((n, b.GetLayerName(layer), a, c))

failed += [(t.GetNetname(), b.GetLayerName(t.GetLayer()), P(t.GetStart()), P(t.GetEnd()))
           for t in blocked if t.m_Uuid.AsString() in taps]

# long runs that cannot be re-routed whole: re-route a short window around each narrow segment instead
def walk(seed, ends, reach):
    """segments of the unbranched run within `reach` joints of the seed, and the window's two end points"""
    net, layer = seed.GetNetname(), seed.GetLayer()
    segs, tips = [seed], []
    for p in (P(seed.GetStart()), P(seed.GetEnd())):
        t = seed
        for _ in range(reach):
            n = ends[(net, layer, p)]
            if len(n) != 2 or anchored(net, layer, p) or mid_tee(net, layer, p):
                break
            t = n[0] if n[1].m_Uuid == t.m_Uuid else n[1]
            segs.append(t)
            p = other(t, p)
        tips.append(p)
    return segs, tips[0], tips[1]


for net_name, layer_name in [(f[0], f[1]) for f in failed]:
    while True:
        thin = [t for t in segments() if t.GetNetname() == net_name and b.GetLayerName(t.GetLayer()) == layer_name
                and T(t.GetWidth()) < 0.2 - 1e-4 and not set_width(t, 0.2)]
        fixed = False
        for t in thin:
            for reach in (1, 2, 3, 5, 8):
                segs, a, c = walk(t, node_map(), reach)
                tap = t.m_Uuid.AsString() in taps
                net, layer, locked = t.GetNet(), t.GetLayer(), t.IsLocked()
                widths = [s.GetWidth() for s in segs]
                for s in segs:
                    remove(s)
                pts = route(net_name, layer, 0.2, a, c, 4.0) or route(net_name, layer, 0.2, c, a, 4.0)
                if pts:
                    for u, v in zip(pts, pts[1:]):
                        new = add(u, v, 0.2, layer, net, locked)
                        if tap:
                            taps.add(new.m_Uuid.AsString())
                    print('re-routed %-10s %s window (%.2f,%.2f)-(%.2f,%.2f)' % ((net_name, layer_name[0]) + a + c))
                    fixed = True
                    break
                for s in segs:
                    b.Add(s)
            if fixed:
                break
        if not fixed:
            break
failed = [(t.GetNetname(), b.GetLayerName(t.GetLayer()), P(t.GetStart()), P(t.GetEnd())) for t in segments()
          if (t.GetNetname(), b.GetLayerName(t.GetLayer())) in {(f[0], f[1]) for f in failed} and T(t.GetWidth()) < 0.2 - 1e-4]

# pad entries that cannot take the full width: one neck width per kind
for t in segments():
    n, w = t.GetNetname(), T(t.GetWidth())
    if t.m_Uuid.AsString() in taps:
        continue
    if POWER(n) and w < 0.5 - 1e-4:
        if not set_width(t, 0.25):
            failed.append(('neck', n, P(t.GetStart()), P(t.GetEnd())))
    elif USB(n) and w < 0.3 - 1e-4:
        set_width(t, 0.2)                          # J1's 0.5 mm pin pitch
    elif n in ('+3V3', 'GND') and w < 0.3 - 1e-4:
        set_width(t, 0.25) or set_width(t, 0.2)    # hub pins


# ------------------------------------------------------------------ 2. square corners
def unit(a, c):
    d = math.dist(a, c)
    return ((c[0] - a[0]) / d, (c[1] - a[1]) / d)


def hidden(net, layer, p, half):
    """the corner is buried inside a pad or via of the same net"""
    for q in vias():
        if q.GetNetname() == net and math.dist(P(q.GetPosition()), p) + half <= T(q.GetWidth(layer)) / 2 + 1e-3:
            return True
    for q in PADS:
        if q.GetNetname() == net and q.IsOnLayer(layer):
            bb = q.GetBoundingBox()
            if (T(bb.GetLeft()) + half - 1e-3 <= p[0] <= T(bb.GetRight()) - half + 1e-3
                    and T(bb.GetTop()) + half - 1e-3 <= p[1] <= T(bb.GetBottom()) - half + 1e-3):
                return True
    return False


chamfered, kept = 0, []
for _ in range(3):
    ends = node_map()
    for (net, layer, p), l in list(ends.items()):
        l = ends[(net, layer, p)]
        if len(l) != 2:
            continue
        s1, s2 = l
        a, c = other(s1, p), other(s2, p)
        if math.dist(a, p) < 1e-3 or math.dist(c, p) < 1e-3:
            continue
        u, v = unit(p, a), unit(p, c)
        if u[0] * v[0] + u[1] * v[1] < -0.17:      # interior angle above 100 degrees: fine
            continue
        w = min(T(s1.GetWidth()), T(s2.GetWidth()))
        if hidden(net, layer, p, max(T(s1.GetWidth()), T(s2.GetWidth())) / 2) or mid_tee(net, layer, p):
            continue
        longest = min(math.dist(a, p), math.dist(c, p))
        netinfo, locked = s1.GetNet(), s1.IsLocked()
        for cut in (0.6, 0.4, 0.3, 0.2, 0.15, 0.1):
            if cut > longest * 0.8:
                continue
            q1 = (round(p[0] + u[0] * cut, 4), round(p[1] + u[1] * cut, 4))
            q2 = (round(p[0] + v[0] * cut, 4), round(p[1] + v[1] * cut, 4))
            diag = add(q1, q2, w, layer, netinfo, locked)
            if hits(diag):
                remove(diag)
                continue
            for s, q in ((s1, q1), (s2, q2)):
                if P(s.GetStart()) == p:
                    s.SetStart(V(q))
                else:
                    s.SetEnd(V(q))
            chamfered += 1
            ends = node_map()
            break
# wiggles that add up to a square corner (a very short piece, or a turn at a pad edge): re-route the whole run
def wiggles():
    ends = node_map()
    for t in segments():
        n = t.GetNetname()
        if USB(n) or POWER(n) or n == 'GND':
            continue
        a, c = P(t.GetStart()), P(t.GetEnd())
        k = (n, t.GetLayer())
        for p, q in ((a, c), (c, a)):
            near = [s for s in ends[k + (p,)] if s.m_Uuid != t.m_Uuid]
            if len(ends[k + (p,)]) != 2 or hidden(n, t.GetLayer(), p, T(t.GetWidth()) / 2):
                continue
            far = other(near[0], p)
            u, v = unit(p, far), unit(p, q)
            square = u[0] * v[0] + u[1] * v[1] > -0.17
            if not square and math.dist(a, c) < 0.15:
                nxt = [s for s in ends[k + (q,)] if s.m_Uuid != t.m_Uuid]
                if len(ends[k + (q,)]) == 2:
                    w = unit(q, other(nxt[0], q))
                    square = u[0] * w[0] + u[1] * w[1] > -0.17
            if square:
                yield t
                break


tried = set()
for _ in range(8):
    seed = next((t for t in wiggles() if t.m_Uuid.AsString() not in tried), None)
    if seed is None:
        break
    segs, a, c = chain(seed, node_map())
    tried |= {s.m_Uuid.AsString() for s in segs}
    name, net, layer, locked, w = seed.GetNetname(), seed.GetNet(), seed.GetLayer(), seed.IsLocked(), T(seed.GetWidth())
    for s in segs:
        remove(s)
    pts = route(name, layer, w, a, c, 4.0) or route(name, layer, w, c, a, 4.0)
    if pts:
        for u, v in zip(pts, pts[1:]):
            tried.add(add(u, v, w, layer, net, locked).m_Uuid.AsString())
        print('smoothed  %-10s %s (%.2f,%.2f)-(%.2f,%.2f)' % ((name, b.GetLayerName(layer)[0]) + a + c))
    else:
        for s in segs:
            b.Add(s)

kept = []
for (net, layer, p), l in node_map().items():
    if len(l) == 2:
        u, v = unit(p, other(l[0], p)), unit(p, other(l[1], p))
        if u[0] * v[0] + u[1] * v[1] > -0.17 and not hidden(net, layer, p, T(l[0].GetWidth()) / 2):
            kept.append((net, b.GetLayerName(layer), p))

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(PATH, b)
print('re-routed %d runs, chamfered %d corners' % (rerouted, chamfered))
print('could not widen / re-route:', failed)
print('square corners left (partly in a pad, or no room):', kept)
