"""place.py <in.kicad_pcb> <out.kicad_pcb>  - stage 1: placement on B.Cu per the layout plan."""
import sys
import pcbnew

IN, OUT = sys.argv[1:3]
b = pcbnew.LoadBoard(IN)
b.SetCopperLayerCount(4)
mm = pcbnew.FromMM


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def fp_(ref):
    f = b.FindFootprintByReference(ref)
    assert f, ref
    return f


def put(ref, x, y, rot, bottom=True):
    f = fp_(ref)
    if bottom and not f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(rot)
    f.SetPosition(V(x, y))
    return f


def padxy(f, num):
    p = next(p for p in f.Pads() if p.GetNumber() == num).GetPosition()
    return pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)


def put2(ref, x, y, hv, pad, side):
    """2-pad part: hv 'h'/'v', named pad toward side N/S/E/W."""
    for rot in ((0, 180) if hv == 'h' else (90, 270)):
        f = put(ref, x, y, rot)
        px, py = padxy(f, pad)
        if {'N': py < y, 'S': py > y, 'E': px > x, 'W': px < x}[side]:
            return f
    raise SystemExit('put2 failed %s' % ref)


# ---- USB-C, hub, crystal, decoupling
put('J1', 115.1, 131.72, 180)   # bottom edge, between J2/J3 bodies (shell legs clear both), 1.15 mm overhang
put('U1', 128.5, 127.8, 270)
put2('C7', 128.425, 121.0, 'v', '1', 'S')
put2('C6', 124.6, 122.7, 'v', '1', 'S')
put2('R5', 123.0, 122.9, 'v', '1', 'S')
put2('C15', 121.4, 122.9, 'v', '1', 'S')
put('Y1', 118.3, 123.4, 270)
put2('C16', 120.1, 120.4, 'h', '1', 'E')
put2('C17', 115.6, 123.5, 'v', '1', 'S')
put2('C11', 123.6, 130.6, 'v', '1', 'N')
put2('C8', 133.7, 125.9, 'h', '1', 'W')
put2('C13', 134.8, 127.8, 'h', '1', 'W')
put2('C9', 134.8, 129.6, 'h', '1', 'W')
put2('C10', 129.4, 132.8, 'h', '1', 'W')
put2('R3', 121.4, 132.4, 'v', '2', 'N')
put2('R4', 123.9, 133.2, 'h', '1', 'W')
put('U12', 137.5, 132.4, 0)
put2('C18', 141.3, 132.6, 'h', '1', 'W')
for i, ref in enumerate(['R6', 'R7', 'R8', 'R9', 'R11', 'R13', 'R15', 'R17']):
    put2(ref, 140.5 + 3.2 * (i % 4), 126.0 + 2.4 * (i // 4), 'h', '1', 'W')
# ---- upstream
put('U3', 107.4, 125.55, 180)
put2('R2', 102.8, 131.4, 'h', '1', 'E')
put2('R1', 102.8, 129.6, 'h', '1', 'E')
put2('C1', 102.4, 112.9, 'h', '1', 'E')
put2('C4', 105.6, 115.0, 'v', '1', 'N')
put('U2', 102.5, 116.8, 0)
put2('C2', 102.5, 120.0, 'h', '1', 'E')
put2('L1', 105.4, 130.2, 'v', '1', 'S')
put2('C3', 105.4, 133.25, 'h', '1', 'W')
# ---- port cells
for n, xc in enumerate([107.6, 122.6, 137.6, 152.6], 1):
    put('U%d' % (7 + n), xc - 3.0, 105.0, 90)
    put2('C%d' % (17 + 2 * n), xc - 2.8, 102.0, 'h', '1', 'E')
    put2('R%d' % (10 + 2 * n), xc - 3.0, 108.2, 'v', '1', 'N')
    put2('C%d' % (18 + 2 * n), xc - 1.1, 106.9, 'v', '1', 'S')
    put2('L%d' % (1 + n), xc - 1.1, 110.3, 'v', '2', 'S')
    put('C%d' % (26 + n), xc + 3.4, 105.2, 90)
    esd = 'U%d' % (3 + n)
    if n <= 2:
        put(esd, xc + 3.6, 117.12, 180)
    else:
        put(esd, xc - 3.6, 117.12, 0)

# ---- report
for f in b.Footprints():
    if f.GetReference() in ('U1', 'J1', 'U3', 'Y1', 'C6', 'R5', 'C15', 'C16', 'C17', 'C11', 'L1', 'R3'):
        print(f.GetReference(), 'B' if f.IsFlipped() else 'F', f.GetOrientationDegrees(),
              ' '.join('%s@(%.2f,%.2f)' % (p.GetNumber(), *map(pcbnew.ToMM, (p.GetPosition().x, p.GetPosition().y)))
                       for p in sorted(f.Pads(), key=lambda p: p.GetNumber())))
# courtyard overlap check per side
fps = list(b.Footprints())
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
                    print('OVERLAP', a.GetReference(), c.GetReference(), round(inter.Area() / 1e12, 3), 'mm2')
# outside board
ebb = b.GetBoardEdgesBoundingBox()
for f in fps:
    cb = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd).BBox()
    if not ebb.Contains(cb):
        print('OUTSIDE', f.GetReference(), pcbnew.ToMM(cb.GetLeft()), pcbnew.ToMM(cb.GetTop()),
              pcbnew.ToMM(cb.GetRight()), pcbnew.ToMM(cb.GetBottom()))
print('overlaps', bad)
pcbnew.SaveBoard(OUT, b)
