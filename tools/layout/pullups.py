"""pullups.py <board.kicad_pcb> <schematic.kicad_sch> - add R19-R22, the 10k PRTPWR pull-ups, and route them.

Each resistor goes on the bottom side beside its own PRTPWRn trace: pad 2 taps the trace (through a new via if the
trace is on F.Cu), pad 1 drops to the +3V3 plane on In1. The existing routing is not moved. The spot with the shortest
stubs that keeps all clearances is used. Run after polish.py; it does nothing to a board that already has the parts."""
import math
import re
import sys

import pcbnew

PATH, SCH = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(PATH)
mm, T = pcbnew.FromMM, pcbnew.ToMM
P = lambda v: (T(v.x), T(v.y))
V = lambda p: pcbnew.VECTOR2I(mm(p[0]), mm(p[1]))

VIA_D, VIA_H = 0.6, 0.3
SIG_W, PWR_W = 0.2, 0.3
PLANE = (111.0, 113.5, 158.5, 133.0)        # where In1 is +3V3 (the +5V area lies above and to the left)
EDGE = b.GetBoardEdgesBoundingBox()
X0, Y0, X1, Y1 = T(EDGE.GetLeft()), T(EDGE.GetTop()), T(EDGE.GetRight()), T(EDGE.GetBottom())
USB = lambda n: n.startswith('/USB_D') or (n.startswith('/DN') and '_D' in n)
POWER = lambda n: n in ('VBUS', '+5V') or n.startswith('/5VP')

if b.FindFootprintByReference('R19'):
    print('R19 already on the board, nothing to do')
    sys.exit(0)

sch = open(SCH, encoding='utf-8').read()


def symbol_uuid(ref):
    """uuid of the placed symbol whose Reference is `ref`"""
    at = re.search(r'\(property\s+"Reference"\s+"%s"' % ref, sch).start()
    start = sch.rfind('(lib_id', 0, at)
    return re.search(r'\(uuid\s+"([^"]+)"\)', sch[start:at]).group(1)


# ------------------------------------------------------------------ geometry
def seg_dist(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    n2 = dx * dx + dy * dy
    s = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n2)) if n2 > 1e-12 else 0
    return math.hypot(p[0] - a[0] - s * dx, p[1] - a[1] - s * dy)


def rect_of(item):
    bb = item.GetBoundingBox()
    return (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))


def collides(shape, layer, net, extra=0.0):
    """does a new shape on `layer` break a clearance to another net or a hole?"""
    box = shape.BBox()
    box.Inflate(mm(0.8))
    for o in list(b.GetTracks()) + [p for f in b.GetFootprints() for p in f.Pads()]:
        if not box.Intersects(o.GetBoundingBox()):
            continue
        n = o.GetNetname()
        if isinstance(o, pcbnew.PAD) and o.HasHole() and n != net:
            if shape.Collide(o.GetEffectiveHoleShape(), mm(0.26)):
                return True
        if n == net or not o.IsOnLayer(layer):
            continue
        need = 0.2 if POWER(n) else 0.15
        if USB(n):
            need = 0.3                                  # keep away from the pairs
        if shape.Collide(o.GetEffectiveShape(layer), mm(need + extra + 0.002)):
            return True
    return False


def track(a, c, w, layer, net):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(V(a))
    t.SetEnd(V(c))
    t.SetWidth(mm(w))
    t.SetLayer(layer)
    t.SetNet(net)
    return t


def via(p, net):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(p))
    v.SetWidth(mm(VIA_D))
    v.SetDrill(mm(VIA_H))
    v.SetNet(net)
    return v


def inside(p, r):
    return X0 + r <= p[0] <= X1 - r and Y0 + r <= p[1] <= Y1 - r


def via_ok(p, net, pads_xy):
    """a new through via of `net` at p: clear on every layer, not touching any pad, not too close to another via"""
    if not inside(p, 0.5 + VIA_D / 2):
        return False
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA' and math.dist(P(t.GetPosition()), p) < VIA_D + 0.15:
            return False
    for q in pads_xy:                                   # the new resistor's own pads: no via in or against a pad
        if q[0] - 0.4 < p[0] < q[2] + 0.4 and q[1] - 0.4 < p[1] < q[3] + 0.4:
            return False
    for f in b.GetFootprints():
        for pad in f.Pads():
            r = rect_of(pad)
            if r[0] - 0.4 < p[0] < r[2] + 0.4 and r[1] - 0.4 < p[1] < r[3] + 0.4:
                return False
    v = via(p, net)
    name = net.GetNetname()
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        if collides(v.GetEffectiveShape(layer), layer, name):
            return False
    return True


def legs(a, c):
    """the ways from a to c using straight and 45 degree pieces"""
    dx, dy = c[0] - a[0], c[1] - a[1]
    m = min(abs(dx), abs(dy))
    d = (math.copysign(m, dx), math.copysign(m, dy))
    for mid in ((a[0] + d[0], a[1] + d[1]), (c[0] - d[0], c[1] - d[1])):
        pts = [a, mid, c]
        yield [(u, v) for u, v in zip(pts, pts[1:]) if math.dist(u, v) > 1e-3]


def path(a, c, w, net):
    name = net.GetNetname()
    for way in legs(a, c):
        new = [track(u, v, w, pcbnew.B_Cu, net) for u, v in way]
        if all(inside(v, 0.5 + w / 2) for _, v in way) and \
                not any(collides(t.GetEffectiveShape(pcbnew.B_Cu), pcbnew.B_Cu, name) for t in new):
            return way
    return None


# ------------------------------------------------------------------ parts
model = b.FindFootprintByReference('R17')
bottom = [f for f in b.GetFootprints() if f.IsFlipped()]


def courtyard(f):
    c = f.GetCourtyard(pcbnew.B_CrtYd).BBox()
    return (T(c.GetLeft()), T(c.GetTop()), T(c.GetRight()), T(c.GetBottom()))


taken = [courtyard(f) for f in bottom]


def make(ref, net):
    f = model.Duplicate(False).Cast()
    b.Add(f)
    f.SetReference(ref)
    f.SetPath(pcbnew.KIID_PATH('/' + symbol_uuid(ref)))
    for pad in f.Pads():
        pad.SetNet(b.FindNet('+3V3') if pad.GetNumber() == '1' else net)
    return f


def shape_of(angle):
    """pad rectangles, pad centres and courtyard of the part at `angle`, relative to its position"""
    probe = model.Duplicate(False).Cast()
    probe.SetPosition(V((0, 0)))
    probe.SetOrientationDegrees(angle)
    pads = {p.GetNumber(): (rect_of(p), P(p.GetPosition())) for p in probe.Pads()}
    return pads, courtyard(probe)


SHAPES = {a: shape_of(a) for a in (0, 90, 180, 270)}
move = lambda r, x, y: (r[0] + x, r[1] + y, r[2] + x, r[3] + y)
overlap = lambda a, c: a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]


def taps(net_name):
    """points on the existing PRTPWR copper where the new stub may start: (point, needs_via)"""
    out = []
    for t in b.GetTracks():
        if t.GetNetname() != net_name:
            continue
        if t.GetClass() == 'PCB_VIA':
            out.append((P(t.GetPosition()), False))
            continue
        a, c = P(t.GetStart()), P(t.GetEnd())
        length = math.dist(a, c)
        k = 1
        while k * 0.25 < length - 0.4:
            s = k * 0.25 / length
            if s * length > 0.4:
                out.append(((a[0] + s * (c[0] - a[0]), a[1] + s * (c[1] - a[1])), t.GetLayer() != pcbnew.B_Cu))
            k += 1
    return out


# +3V3 via positions around pad 1
RING = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
        for r in (1.1, 1.3, 1.6, 2.0, 2.6, 3.2) for a in range(0, 360, 45)]


def place(ref, n):
    net_name = '/PRTPWR%d' % n
    net, v33 = b.FindNet(net_name), b.FindNet('+3V3')
    tp = taps(net_name)
    cand = []
    for p, need_via in tp:
        for angle, (pads, cy) in SHAPES.items():
            for r in (1.2, 1.6, 2.0, 2.6, 3.2, 4.0, 5.0, 6.5):
                for a in range(0, 360, 45):
                    p2 = (p[0] + r * math.cos(math.radians(a)), p[1] + r * math.sin(math.radians(a)))
                    x, y = p2[0] - pads['2'][1][0], p2[1] - pads['2'][1][1]
                    # stub length counts; a new via on the trace costs a little
                    cand.append((r + (0.5 if need_via else 0), x, y, angle, p, need_via))
    cand.sort(key=lambda c: (round(c[0], 3), c[3] % 180, round(c[2], 3), round(c[1], 3)))
    for _, x, y, angle, tap, need_via in cand:
        pads, cy = SHAPES[angle]
        court = move(cy, x, y)
        if not (inside(court[:2], 0.5) and inside(court[2:], 0.5)):
            continue
        if any(overlap(court, o) for o in taken):
            continue
        own = [move(pads[k][0], x, y) for k in ('1', '2')]
        c1, c2 = [(pads[k][1][0] + x, pads[k][1][1] + y) for k in ('1', '2')]
        bad = False
        for k, rect in zip(('1', '2'), own):
            box = pcbnew.SHAPE_RECT(V((rect[0], rect[1])), mm(rect[2] - rect[0]), mm(rect[3] - rect[1]))
            if collides(box, pcbnew.B_Cu, '+3V3' if k == '1' else net_name):
                bad = True
        # pad 2 stays off its own trace, so that the stub is a real one
        if any(t.GetNetname() == net_name and t.GetClass() == 'PCB_TRACK' and t.GetLayer() == pcbnew.B_Cu
               and seg_dist(c2, P(t.GetStart()), P(t.GetEnd())) < 0.9 for t in b.GetTracks()):
            bad = True
        if bad:
            continue
        if need_via and not via_ok(tap, net, own):
            continue
        sig = path(c2, tap, SIG_W, net)
        if not sig:
            continue
        # the signal stub must not run over this resistor's other pad
        if any(seg_dist(c1, u, v) < 0.9 for u, v in sig):
            continue
        # a branch on the trace's own layer leaves it square (a 45 degree branch would make an acute corner)
        if not need_via:
            u = sig[-1][0]
            leg = (tap[0] - u[0], tap[1] - u[1])
            hosts = [(P(t.GetStart()), P(t.GetEnd())) for t in b.GetTracks()
                     if t.GetNetname() == net_name and t.GetClass() == 'PCB_TRACK' and t.GetLayer() == pcbnew.B_Cu
                     and seg_dist(tap, P(t.GetStart()), P(t.GetEnd())) < 0.002]
            if not hosts or any(abs(leg[0] * (c[0] - a[0]) + leg[1] * (c[1] - a[1])) > 1e-3 for a, c in hosts):
                continue
        for dx, dy in RING:
            q = (c1[0] + dx, c1[1] + dy)
            if math.dist(q, c2) < math.dist(c1, c2) + 0.3 or math.dist(q, tap) < VIA_D + 0.15:
                continue
            if any(seg_dist(q, u, v) < VIA_D / 2 + SIG_W / 2 + 0.15 for u, v in sig):
                continue
            if not (PLANE[0] <= q[0] <= PLANE[2] and PLANE[1] <= q[1] <= PLANE[3]) or not via_ok(q, v33, own):
                continue
            feed = path(c1, q, PWR_W, v33)
            if not feed or any(seg_dist(c2, u, v) < 0.9 for u, v in feed):
                continue
            f = make(ref, net)
            f.SetPosition(V((x, y)))
            f.SetOrientationDegrees(angle)
            for u, v in sig:
                b.Add(track(u, v, SIG_W, pcbnew.B_Cu, net))
            for u, v in feed:
                b.Add(track(u, v, PWR_W, pcbnew.B_Cu, v33))
            # split the tapped trace, so that the branch meets it at track ends
            for t in list(b.GetTracks()):
                if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == net_name \
                        and (t.GetLayer() != pcbnew.B_Cu) == need_via:
                    a, c = P(t.GetStart()), P(t.GetEnd())
                    if min(math.dist(tap, a), math.dist(tap, c)) > 0.01 and seg_dist(tap, a, c) < 0.002:
                        t.SetEnd(V(tap))
                        b.Add(track(tap, c, T(t.GetWidth()), t.GetLayer(), net))
                        break
            if need_via:
                b.Add(via(tap, net))
            b.Add(via(q, v33))
            taken.append(court)
            print('%s %-9s at (%.2f, %.2f) rot %d  tap (%.2f, %.2f)%s  3V3 via (%.2f, %.2f)'
                  % (ref, net_name, x, y, angle, tap[0], tap[1], ' + via' if need_via else '', q[0], q[1]))
            return
    sys.exit('no room for %s' % ref)


for n in range(1, 5):
    place('R%d' % (18 + n), n)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(PATH, b)
