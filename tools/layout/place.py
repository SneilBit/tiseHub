"""place.py <in.kicad_pcb> <out.kicad_pcb>  - stage 1: strip routing and zones, place every footprint.
J1 (USB-C) sits at the centre of the left short side; parts are on B.Cu except J2-J5."""
import sys
import pcbnew

IN, OUT = sys.argv[1:3]
b = pcbnew.LoadBoard(IN)
b.SetCopperLayerCount(4)
mm, T = pcbnew.FromMM, pcbnew.ToMM
KEEP = []
for t in list(b.GetTracks()) + list(b.Zones()):
    b.Remove(t)
    KEEP.append(t)
for f in list(b.GetFootprints()):
    if f.GetReference().startswith('FID'):
        b.Remove(f)
        KEEP.append(f)

EDGE = (100.0, 100.0, 159.89, 134.27)
CY = (EDGE[1] + EDGE[3]) / 2          # centre of the short sides
J1X = EDGE[0] + 2.55                  # same overhang (1.15 mm) as before
JX = {2: 110.4, 3: 125.0, 4: 139.6, 5: 154.2}
HUB = (130.9, 127.8)


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def put(ref, x, y, rot, bottom=True):
    f = b.FindFootprintByReference(ref)
    assert f, ref
    if bottom != f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(rot)
    f.SetPosition(V(x, y))
    return f


def padxy(f, num):
    p = next(p for p in f.Pads() if p.GetNumber() == num).GetPosition()
    return T(p.x), T(p.y)


def put2(ref, x, y, hv, pad, side):
    """2-pad part: hv 'h'/'v', named pad toward side N/S/E/W."""
    for rot in ((0, 180) if hv == 'h' else (90, 270)):
        f = put(ref, x, y, rot)
        px, py = padxy(f, pad)
        if {'N': py < y, 'S': py > y, 'E': px > x, 'W': px < x}[side]:
            return f
    raise SystemExit('put2 failed %s' % ref)


# ---- connectors first (mechanical)
for rot in (90, 270):
    j1 = put('J1', J1X, CY, rot)
    if padxy(j1, 'A6')[0] > J1X:      # pad row must face into the board
        break
for n, x in JX.items():
    put('J%d' % n, x, 117.12, -90, bottom=False)

# ---- upstream: ESD next to J1, VBUS ferrite north of J1, CC resistors south
put('U3', 108.8, 125.5, 90)
if padxy(b.FindFootprintByReference('U3'), '3')[1] > 125.5:   # inputs (pins 1/3) face north, toward J1
    put('U3', 108.8, 125.5, 270)
put2('L1', 104.0, 110.0, 'v', '1', 'S')
put2('C3', 102.2, 110.0, 'v', '1', 'S')
put2('R2', 102.4, 123.5, 'h', '1', 'E')
put2('R1', 105.4, 123.5, 'h', '1', 'E')
# ---- LDO, bottom-left corner
put2('C1', 102.4, 125.9, 'h', '1', 'E')
put('U2', 102.9, 129.6, 0)
put2('C4', 106.0, 130.0, 'v', '1', 'N')
put2('C2', 102.6, 132.7, 'h', '1', 'E')

# ---- hub, crystal, decoupling
put('U1', HUB[0], HUB[1], 270)
put2('C7', 131.75, 120.5, 'v', '1', 'S')
put2('C6', 126.4, 123.9, 'v', '1', 'S')
put2('R5', 124.8, 123.9, 'v', '1', 'S')
put2('C15', 123.2, 123.9, 'v', '1', 'S')
put('Y1', 118.7, 124.9, 270)
put2('C16', 121.4, 124.5, 'v', '1', 'N')
put2('C17', 116.0, 125.9, 'v', '1', 'S')
put2('C11', 126.0, 131.3, 'v', '1', 'N')
put2('C8', 136.1, 125.9, 'h', '1', 'W')
put2('C13', 137.2, 127.8, 'h', '1', 'W')
put2('C9', 137.2, 129.6, 'h', '1', 'W')
put2('C10', 131.8, 132.8, 'h', '1', 'W')
put2('R3', 123.8, 132.4, 'v', '2', 'N')
put2('R4', 128.3, 133.0, 'h', '1', 'W')
put('U12', 139.9, 132.0, 0)
put2('C18', 143.7, 132.6, 'h', '1', 'W')
for i, ref in enumerate(['R6', 'R7', 'R8', 'R9', 'R11', 'R13', 'R15', 'R17']):
    put2(ref, 142.9 + 3.2 * (i % 4), 126.2 + 2.4 * (i // 4), 'h', '1', 'W')

# ---- port cells (power switch, filters) north of each connector; ESD beside it
for n in range(1, 5):
    xc = JX[n + 1]
    put('U%d' % (7 + n), xc - 3.0, 105.0, 90)
    put2('C%d' % (17 + 2 * n), xc - 2.8, 102.0, 'h', '1', 'E')
    put2('R%d' % (10 + 2 * n), xc - 3.0, 108.2, 'v', '1', 'N')
    put2('C%d' % (18 + 2 * n), xc - 1.1, 106.9, 'v', '1', 'S')
    put2('L%d' % (1 + n), xc - 1.1, 110.3, 'v', '2', 'S')
    if n <= 2:
        put('U%d' % (3 + n), xc + 3.6, 117.12, 180)
    else:
        put('U%d' % (3 + n), xc - 3.6, 117.12, 0)
# 150 uF port capacitors (bottom side, east of each port cell; port 4 is pulled in from the board edge)
for ref, x, y in (('C27', 114.2, 106.4), ('C28', 128.8, 106.4), ('C29', 143.4, 106.4), ('C30', 156.7, 107.4)):
    put2(ref, x, y, 'v', '1', 'S')

# ---- assembly fiducials on the component side
LIB = r'C:\Program Files\KiCad\10.0\share\kicad\footprints\Fiducial.pretty'
for i, (x, y) in enumerate([(101.6, 101.6), (158.3, 101.6), (158.3, 132.7)], 1):
    f = pcbnew.FootprintLoad(LIB, 'Fiducial_0.75mm_Mask1.5mm')
    f.SetFPID(pcbnew.LIB_ID('Fiducial', 'Fiducial_0.75mm_Mask1.5mm'))
    f.SetReference('FID%d' % i)
    f.SetValue('Fiducial')
    b.Add(f)
    f.SetPosition(V(x, y))
    f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetAttributes(f.GetAttributes() | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    f.Reference().SetVisible(False)

# ---- report
for ref in ('J1', 'U3', 'U1', 'Y1', 'L1', 'U2'):
    f = b.FindFootprintByReference(ref)
    print(ref, f.GetOrientationDegrees(), ' '.join('%s@(%.2f,%.2f)' % (p.GetNumber(), T(p.GetPosition().x), T(p.GetPosition().y)) for p in f.Pads() if p.GetNumber()))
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
# through-hole pins against SMD pads of the other side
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
print('overlaps', bad)
pcbnew.SaveBoard(OUT, b)
