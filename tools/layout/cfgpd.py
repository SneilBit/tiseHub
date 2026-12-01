"""cfgpd.py <board.kicad_pcb> <schematic.kicad_sch> - add R10, the optional (DNP) CFG_SEL1 pull-down.

R10 goes on the bottom side close to R7. Pad 1 taps the CFG_SEL1 copper at the free spot nearest R7, pad 2 drops to the GND plane through a via.
Existing routing is not touched. Run after pullups.py; it does nothing to a board that already has the part."""
import math
import re
import sys

import pcbnew

PATH, SCH = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(PATH)
mm, T = pcbnew.FromMM, pcbnew.ToMM
P = lambda v: (T(v.x), T(v.y))
V = lambda p: pcbnew.VECTOR2I(mm(p[0]), mm(p[1]))
if b.FindFootprintByReference('R10'):
    print('R10 already on the board, nothing to do')
    sys.exit(0)

sch = open(SCH, encoding='utf-8').read()
at = re.search(r'\(property\s+"Reference"\s+"R10"', sch).start()
uuid = re.search(r'\(uuid\s+"([^"]+)"\)', sch[sch.rfind('(lib_id', 0, at):at]).group(1)

r7 = b.FindFootprintByReference('R7')
start = next(P(p.GetPosition()) for p in r7.Pads() if p.GetNetname() == '/CFG_SEL1')
sig_net, gnd = b.FindNet('/CFG_SEL1'), b.FindNet('GND')
model = b.FindFootprintByReference('R9')                 # 100k 0603, same part
pads_all = [p for f in b.GetFootprints() for p in f.Pads()]


def box(item):
    r = item.GetBoundingBox()
    return (T(r.GetLeft()), T(r.GetTop()), T(r.GetRight()), T(r.GetBottom()))


def courtyard(f):
    c = f.GetCourtyard(pcbnew.B_CrtYd).BBox()
    return (T(c.GetLeft()), T(c.GetTop()), T(c.GetRight()), T(c.GetBottom()))


overlap = lambda a, c: a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]
taken = [courtyard(f) for f in b.GetFootprints() if f.IsFlipped()]


def clear(shape, layer, net):
    for o in list(b.GetTracks()) + pads_all:
        if isinstance(o, pcbnew.PAD) and o.HasHole() and o.GetNetname() != net:
            if shape.Collide(o.GetEffectiveHoleShape(), mm(0.26)):
                return False
        n = o.GetNetname()
        if n == net or not o.IsOnLayer(layer):
            continue
        need = 0.3 if n.startswith('/USB_D') or '_D' in n else 0.2
        if shape.Collide(o.GetEffectiveShape(layer), mm(need)):
            return False
    return True


def track(a, c, w, net):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(V(a))
    t.SetEnd(V(c))
    t.SetWidth(mm(w))
    t.SetLayer(pcbnew.B_Cu)
    t.SetNet(net)
    return t


def via_at(p):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(p))
    v.SetWidth(mm(0.6))
    v.SetDrill(mm(0.3))
    v.SetNet(gnd)
    if any(t.GetClass() == 'PCB_VIA' and math.dist(P(t.GetPosition()), p) < 0.75 for t in b.GetTracks()):
        return None
    if any(r[0] - 0.4 < p[0] < r[2] + 0.4 and r[1] - 0.4 < p[1] < r[3] + 0.4 for r in map(box, pads_all)):
        return None
    if not all(clear(v.GetEffectiveShape(l), l, 'GND') for l in (pcbnew.F_Cu, pcbnew.B_Cu)):
        return None
    return v


def legs(a, c):
    """ways from a to c made of straight and 45 degree pieces"""
    dx, dy = c[0] - a[0], c[1] - a[1]
    m = min(abs(dx), abs(dy))
    d = (math.copysign(m, dx), math.copysign(m, dy))
    for mid in ((a[0] + d[0], a[1] + d[1]), (c[0] - d[0], c[1] - d[1])):
        yield [(u, v) for u, v in ((a, mid), (mid, c)) if math.dist(u, v) > 1e-3]


def square(first, t):
    """a branch off a track on the same layer leaves it at 90 degrees"""
    if t is None:
        return True
    a, c = P(t.GetStart()), P(t.GetEnd())
    u, v = first
    return abs((v[0] - u[0]) * (c[0] - a[0]) + (v[1] - u[1]) * (c[1] - a[1])) < 1e-3


def seg_dist(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    n2 = dx * dx + dy * dy
    k = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n2)) if n2 > 1e-12 else 0
    return math.hypot(p[0] - a[0] - k * dx, p[1] - a[1] - k * dy)


own_tracks = [t for t in b.GetTracks() if t.GetNetname() == '/CFG_SEL1']
host = [t for t in own_tracks if t.GetClass() == 'PCB_TRACK' and t.GetLayer() == pcbnew.B_Cu]

# places the branch may start: existing vias of the net, and points along its bottom-side tracks
taps = [(P(t.GetPosition()), None) for t in own_tracks if t.GetClass() == 'PCB_VIA']
for t in host:
    a_, c_ = P(t.GetStart()), P(t.GetEnd())
    length = math.dist(a_, c_)
    k = 2
    while k * 0.25 < length - 0.45:
        f_ = k * 0.25 / length
        taps.append(((a_[0] + f_ * (c_[0] - a_[0]), a_[1] + f_ * (c_[1] - a_[1])), t))
        k += 1

# every bottom-side spot (0.1 mm grid) within 12 mm of R7 where the part fits, nearest to the net's copper first
SHAPE = {}
for rot in (0, 90, 180, 270):
    probe = model.Duplicate(False).Cast()
    probe.SetPosition(V((0, 0)))
    probe.SetOrientationDegrees(rot)
    SHAPE[rot] = ({p.GetNumber(): (box(p), P(p.GetPosition())) for p in probe.Pads()}, courtyard(probe))
EDGE = b.GetBoardEdgesBoundingBox()
X0, Y0, X1, Y1 = T(EDGE.GetLeft()), T(EDGE.GetTop()), T(EDGE.GetRight()), T(EDGE.GetBottom())
move = lambda r, x, y: (r[0] + x, r[1] + y, r[2] + x, r[3] + y)
cand = []
for ix in range(-120, 121):
    for iy in range(-120, 121):
        x, y = round(start[0] + ix * 0.1, 3), round(start[1] + iy * 0.1, 3)
        for rot, (pads_, cy) in SHAPE.items():
            court = move(cy, x, y)
            if court[0] < X0 + 0.5 or court[1] < Y0 + 0.5 or court[2] > X1 - 0.5 or court[3] > Y1 - 0.5:
                continue
            if any(overlap(court, o) for o in taken):
                continue
            c1 = (pads_['1'][1][0] + x, pads_['1'][1][1] + y)
            near = sorted((math.dist(tap, c1), k) for k, (tap, _) in enumerate(taps))[:6]
            if near[0][0] > 5.0:
                continue
            cand.append((near[0][0] + 0.3 * math.dist(c1, start), x, y, rot, near))
cand.sort()

for _, x, y, rot, near in cand:
    pads_, cy = SHAPE[rot]
    ok = True
    for num, name in (('1', '/CFG_SEL1'), ('2', 'GND')):
        r_ = move(pads_[num][0], x, y)
        shape = pcbnew.SHAPE_RECT(V((r_[0], r_[1])), mm(r_[2] - r_[0]), mm(r_[3] - r_[1]))
        ok &= clear(shape, pcbnew.B_Cu, name)
    if not ok:
        continue
    p1 = (pads_['1'][1][0] + x, pads_['1'][1][1] + y)
    p2 = (pads_['2'][1][0] + x, pads_['2'][1][1] + y)
    for _, k in near:
        tap, t = taps[k]
        way = None
        for w in legs(tap, p1):
            stubs = [track(u, v, 0.2, sig_net) for u, v in w]
            if w and square(w[0], t) and not any(seg_dist(p2, u, v) < 0.9 for u, v in w)                     and all(clear(z.GetEffectiveShape(pcbnew.B_Cu), pcbnew.B_Cu, '/CFG_SEL1') for z in stubs):
                way = w
                break
        if way:
            break
    else:
        continue
    f = model.Duplicate(False).Cast()
    f.SetPosition(V((x, y)))
    f.SetOrientationDegrees(rot)
    pads = {p.GetNumber(): p for p in f.Pads()}
    for ext, bend in [(e, g) for e in (1.1, 1.4, 1.8, 2.4) for g in (0, 90, -90, 45, -45)]:
        base = math.atan2(p2[1] - p1[1], p2[0] - p1[0]) + math.radians(bend)
        q = (p2[0] + ext * math.cos(base), p2[1] + ext * math.sin(base))
        via = via_at(q)
        feed = track(p2, q, 0.3, gnd)
        if via and clear(feed.GetEffectiveShape(pcbnew.B_Cu), pcbnew.B_Cu, 'GND') and seg_dist(p1, p2, q) > 0.9:
            break
    else:
        continue
    b.Add(f)
    f.SetReference('R10')
    f.SetValue('100k DNP')
    f.SetPath(pcbnew.KIID_PATH('/' + uuid))
    f.SetDNP(True)
    pads['1'].SetNet(sig_net)
    pads['2'].SetNet(gnd)
    if t is not None:                        # split the tapped track so the branch meets track ends
        end = P(t.GetEnd())
        t.SetEnd(V(tap))
        rest = track(tap, end, T(t.GetWidth()), sig_net)
        b.Add(rest)
    for x in stubs:
        b.Add(x)
    b.Add(feed)
    b.Add(via)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(PATH, b)
    print('R10 at (%.2f, %.2f) rot %d, tap (%.2f, %.2f), stub %.2f mm, GND via (%.2f, %.2f)'
          % (*P(f.GetPosition()), rot, *tap, math.dist(tap, p1), *q))
    sys.exit(0)
sys.exit('no room for R10')
