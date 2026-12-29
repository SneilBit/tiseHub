"""place4.py (place3.py that keeps the committed, hand-finished copper east of the west block)
place3.py <in.kicad_pcb> <out.kicad_pcb>
Re-place the whole board with the DC jack (J6) next to the USB-C receptacle (J1) on the west short side.
J6 north-west, J1 south-west; the four ports and everything that follows them are shifted east by DX
so that port 1's bottom-side cell clears the jack body. Strips all routing and zones; new board outline."""
import sys
import pcbnew

IN, OUT = sys.argv[1:3]
b = pcbnew.LoadBoard(IN)
mm, T = pcbnew.FromMM, pcbnew.ToMM
KEEP = []
for z in list(b.Zones()):
    b.Remove(z)
    KEEP.append(z)
DX = 10.6
# no track or via between the pins of the magnetic connectors J2-J5: gap rectangles (old frame, mm), x +-1.3
PORTGAPS = []
for _r in ('J2', 'J3', 'J4', 'J5'):
    _f = b.FindFootprintByReference(_r)
    _p = sorted([(T(q.GetPosition().x), T(q.GetPosition().y), T(q.GetSize().x) / 2) for q in _f.Pads()], key=lambda v: v[1])
    for _a, _c in zip(_p, _p[1:]):
        PORTGAPS.append((_a[0] - 1.3, _a[1] + _a[2], _a[0] + 1.3, _c[1] - _c[2]))


def in_gap(t):
    if t.GetClass() == 'PCB_TRACK':
        a, c, hw = t.GetStart(), t.GetEnd(), T(t.GetWidth()) / 2
        pts = [(T(a.x) + (T(c.x) - T(a.x)) * k / 40, T(a.y) + (T(c.y) - T(a.y)) * k / 40) for k in range(41)]
    else:
        hw = 0.3
        pts = [(T(t.GetPosition().x), T(t.GetPosition().y))]
    return any(x0 < x < x1 and y0 - hw < y < y1 + hw for x, y in pts for x0, y0, x1, y1 in PORTGAPS)


# copper of these nets is re-routed from scratch (everything on the west block), the rest is kept and moved east
RIP_NETS = {'5V_Filt', '/DC_IN', 'VBUS', '/CC1', '/CC2', '/USB_DP', '/USB_DM'}
# a net with copper between the pins of a magnetic connector is re-routed completely (leftover stubs are junk)
RIP_NETS |= {t.GetNetname() for t in b.GetTracks() if in_gap(t)} - {'+3V3', 'GND', ''}
print('rip nets', sorted(RIP_NETS))
nkept = nrip = 0
for t in list(b.GetTracks()):
    xs = [T(t.GetStart().x), T(t.GetEnd().x)]
    ys = [T(t.GetStart().y), T(t.GetEnd().y)]
    net = t.GetNetname()
    rip = in_gap(t) or net in RIP_NETS or min(xs) < 105.5 or max(xs) > 159.3 or \
        any(x < 110 and y > 112 for x, y in zip(xs, ys)) or (net == '+3V3' and min(xs) < 111)
    if rip:
        b.Remove(t)
        KEEP.append(t)
        nrip += 1
    else:
        t.SetStart(pcbnew.VECTOR2I(t.GetStart().x + mm(DX), t.GetStart().y))
        if t.GetClass() == 'PCB_TRACK':
            t.SetEnd(pcbnew.VECTOR2I(t.GetEnd().x + mm(DX), t.GetEnd().y))
        t.SetLocked(True)
        nkept += 1
print('kept copper items', nkept, 'ripped', nrip)

OLD_W, H = 59.89, 34.27
W = OLD_W + DX
WEST = {'C33', 'L6', 'C34', 'J1', 'J6', 'U3', 'R1', 'R2', 'C1', 'C2', 'C3', 'C4', 'U2', 'L1', 'C31', 'C32', 'FID1', 'FID2', 'FID3'}


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def padxy(f, num):
    p = next(p for p in f.Pads() if p.GetNumber() == num).GetPosition()
    return T(p.x), T(p.y)


def put(ref, x, y, rot, bottom=True):
    f = b.FindFootprintByReference(ref)
    assert f, ref
    if bottom != f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(rot)
    f.SetPosition(V(x, y))
    return f


def put2(ref, x, y, hv, pad, side):
    for rot in ((0, 180) if hv == 'h' else (90, 270)):
        f = put(ref, x, y, rot)
        px, py = padxy(f, pad)
        if {'N': py < y, 'S': py > y, 'E': px > x, 'W': px < x}[side]:
            return f
    raise SystemExit('put2 failed ' + ref)


# ---- everything that is not in the west block just moves east
for f in b.GetFootprints():
    if f.GetReference() in WEST:
        continue
    p = f.GetPosition()
    f.SetPosition(V(T(p.x) + DX, T(p.y)))

# ---- board outline
for d in list(b.GetDrawings()):
    if d.GetLayer() == pcbnew.Edge_Cuts:
        b.Remove(d)
        KEEP.append(d)
pts = [(100, 100), (100 + W, 100), (100 + W, 100 + H), (100, 100 + H)]
for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(V(x1, y1))
    s.SetEnd(V(x2, y2))
    s.SetWidth(mm(0.05))
    b.Add(s)

# ---- DC jack, north-west. Opening (body end) overhangs the west edge by 0.19 mm like the old east placement.
YJ = 107.3
for rot in (90, 270, 0, 180):
    j6 = put('J6', 114.05, YJ, rot)
    p1, p2 = padxy(j6, '1'), padxy(j6, '2')
    if p2[0] < p1[0] - 1 and abs(p2[1] - p1[1]) < 0.5:      # pad 2 west of pad 1, same row: opening to the west
        break
else:
    raise SystemExit('J6 orientation not found')
# ---- USB-C, south-west
YU = 127.9
for rot in (90, 270):
    j1 = put('J1', 102.55, YU, rot)
    if padxy(j1, 'A6')[0] > 102.55:        # pad row faces into the board
        break
# ---- upstream ESD beside J1: its two input pins (1, 3) face J1
for rot in (90, 270, 0, 180):
    u3 = put('U3', 111.6, YU - 0.05, rot)
    if padxy(u3, '1')[0] < 111.1 and padxy(u3, '6')[0] > 112.1 and abs(padxy(u3, '1')[1] - padxy(u3, '6')[1]) < 0.5:
        break
put2('R1', 102.4, 121.2, 'h', '1', 'E')
put2('R2', 105.6, 121.2, 'h', '1', 'E')
put2('C3', 109.0, 132.2, 'v', '1', 'N')
# ---- DC-in pi filter in a column below the jack pad 1 (DC_IN flows south), then the LDO west of it
put2('C31', 114.0, 114.9, 'v', '1', 'N')
put2('L1', 114.0, 118.2, 'v', '1', 'N')
put2('C32', 114.0, 121.5, 'v', '1', 'N')
for rot in (0, 180):
    u2 = put('U2', 110.4, 120.6, rot)
    if padxy(u2, '1')[0] > 110.4:        # 5V_Filt pins (1, 3) face the filter column
        break
put2('C1', 110.4, 117.2, 'h', '1', 'E')
put2('C4', 107.0, 117.2, 'h', '1', 'E')
put2('C2', 110.0, 123.8, 'h', '1', 'W')

# ---- VBUS filter added in the schematic: J1 VBUS -> C33 -> L6 -> C34 -> 5V_HostFilt -> R3 pin 1
LIB = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/'
SHEET = '/8d36e6bb-2304-5eb4-b894-001fda1e1403/'
HF = pcbnew.NETINFO_ITEM(b, '5V_HostFilt')
b.Add(HF)
NETS = {'VBUS': b.FindNet('VBUS'), 'GND': b.FindNet('GND'), 'HF': HF}


CAP = {'Description': 'Unpolarized capacitor', 'Spec': '16V X5R', 'MPN': 'CL10A225KA8NNNC', 'Manufacturer': 'Samsung Electro-Mechanics'}
FER = {'Description': 'Ferrite bead, small symbol', 'MPN': 'BLM18KG121TN1D', 'Spec': '120R@100MHz, 3A, 25mOhm (5V input pi filter)', 'Manufacturer': 'Murata'}


def newpart(ref, lib, name, val, uid, n1, n2, props):
    f = pcbnew.FootprintLoad(LIB + lib + '.pretty', name)
    f.SetReference(ref)
    f.SetValue(val)
    f.SetPath(pcbnew.KIID_PATH(SHEET + uid))
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    for k, v in props.items():
        f.SetField(k, v)
        f.GetField(k).SetVisible(False)
    b.Add(f)
    f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for p in f.Pads():
        p.SetNet(NETS[n1 if p.GetNumber() == '1' else n2])
    return f


newpart('C33', 'Capacitor_SMD', 'C_0603_1608Metric', '2.2uF', '2ab2121c-3716-42f2-9053-e0bba2e551de', 'VBUS', 'GND', CAP)
newpart('L6', 'Inductor_SMD', 'L_0603_1608Metric', '120R 3A', 'a9b0b47b-2732-441c-a0a6-34ba4abc204c', 'VBUS', 'HF', FER)
newpart('C34', 'Capacitor_SMD', 'C_0603_1608Metric', '2.2uF', 'f1f42e8e-fe6f-41e9-8ed2-6e5a480aadae', 'HF', 'GND', CAP)
for p in b.FindFootprintByReference('R3').Pads():
    if p.GetNumber() == '1':
        p.SetNet(HF)
put2('C33', 112.6, 132.2, 'h', '1', 'E')
put2('L6', 115.6, 132.2, 'h', '1', 'W')
put2('C34', 118.6, 132.2, 'h', '1', 'W')

# ---- fiducials (bottom side): three corners of the shifted board
for ref, x, y in (('FID1', 123.5, 132.7), ('FID2', 100 + W - 1.7, 101.6), ('FID3', 100 + W - 1.7, 132.7)):
    f = b.FindFootprintByReference(ref)
    f.SetPosition(V(x, y))

# ---- report
for ref in ('J6', 'J1', 'U3', 'U2'):
    f = b.FindFootprintByReference(ref)
    print(ref, f.GetOrientationDegrees(), ' '.join('%s@(%.2f,%.2f)' % (p.GetNumber(), *padxy(f, p.GetNumber())) for p in f.Pads() if p.GetNumber()))
fps = list(b.GetFootprints())
bad = 0
for i, a in enumerate(fps):
    for c in fps[i + 1:]:
        for lay in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            pa, pc = a.GetCourtyard(lay), c.GetCourtyard(lay)
            if pa.OutlineCount() and pc.OutlineCount():
                inter = pcbnew.SHAPE_POLY_SET(pa)
                inter.BooleanIntersection(pc)
                if inter.Area() > 0:
                    bad += 1
                    print('OVERLAP', a.GetReference(), c.GetReference(), round(inter.Area() / 1e12, 3))
for a in fps:
    for p in a.Pads():
        if not p.HasHole():
            continue
        pb = p.GetBoundingBox()
        pb.Inflate(mm(0.4))
        for c in fps:
            if c != a:
                for q in c.Pads():
                    if pb.Intersects(q.GetBoundingBox()):
                        print('PADCLASH', a.GetReference(), p.GetNumber(), c.GetReference(), q.GetNumber())
# every part inside the board
for f in fps:
    if f.GetReference() in ('J1', 'J6'):
        continue
    bb = f.GetBoundingBox(False)
    if bb.GetLeft() < mm(99.0) or bb.GetRight() > mm(100 + W + 0.5) or bb.GetTop() < mm(99.0) or bb.GetBottom() > mm(100 + H + 0.5):
        print('OUTSIDE', f.GetReference(), [round(T(v), 1) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())])
print('overlaps', bad, 'W', W)
pcbnew.SaveBoard(OUT, b)
