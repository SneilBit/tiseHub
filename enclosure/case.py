"""Parametric slim snap-fit case for tisehub: Mac mini style - corners rounded in plan view, straight sides,
flat top and bottom with crisp edges.
The top face is level with the first step of the magnetic connectors; their upper part stands proud.  Run from anywhere:  python enclosure/case.py
Needs cadquery and KiCad 10.  Exports STEP/STL into enclosure/out/.
Model frame: X/Y centred on the board, Z = 0 at the board's bottom face, +Z = connector side."""
import json, os, subprocess, tempfile
import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'out')
KICAD = r'C:\Program Files\KiCad\10.0\bin'
PCB = os.path.join(ROOT, 'tisehub.kicad_pcb')

# ---------------- parameters (mm) ----------------
BW, BH, BT = 59.89, 34.27, 1.6        # board
CX, CY = 129.945, -117.135            # board centre in KiCad STEP coordinates
GAP = 0.20                            # board edge to cavity wall
WALL = 2.20                           # thick enough to carry the large corner radius over a square-cornered board
R_OUT, R_IN = 5.0, 0.6                # vertical corner radii
Z_FLOOR = -3.60                       # inner floor (USB-C reaches -3.4)
Z_BOT = Z_FLOOR - 1.40                # outer bottom (leaves 0.5 under the USB plug counterbore)
Z_SEAM = 0.0                          # parting line = board bottom face
Z_CEIL = BT + 0.05                    # lid underside over the board
J_STEP = 1.2                          # height of the connector's first base above the board
Z_TOP = BT + J_STEP                   # outer top, level with that base
LIP_T, LIP_GAP, LIP_BOT = 0.90, 0.10, -1.70
BEAD, GROOVE, BEAD_Z = 0.25, 0.20, -1.05   # snap: 0.15 mm interference while closing
J_X = [110.4, 125.0, 139.6, 154.2]    # J2..J5 centres (STEP coords)
J_Y = -117.12
J_W, J_L, J_R = 4.6, 23.3, 1.15       # lid opening: 4.3 x 23.0 r1.0 first base + 0.15
# soft collar: rises from the top surface to meet the connector's upper part (22.0 x 3.6, corner r1.0)
C_L, C_W, C_R = 22.25, 3.85, 1.10     # collar inner outline (upper part + about 0.1)
C_H, C_SPREAD = 0.70, 1.40            # height at the connector, distance over which it blends into the top
USB_Y, USB_Z = -117.135, -1.78        # receptacle centre (middle of the west short side)
USB_W, USB_H = 9.25, 3.55             # wall slot
CB_W, CB_H, CB_D = 11.0, 5.4, 1.1     # plug-overmould counterbore
SILVER = (0.76, 0.77, 0.79)            # case colour in the CAD export (matte aluminium look)

IW, IH = BW + 2 * GAP, BH + 2 * GAP
OW, OH = IW + 2 * WALL, IH + 2 * WALL


def loc(x, y):
    return x - CX, y - CY


def rbox(w, h, z0, z1, r, x=0.0, y=0.0):
    s = cq.Workplane('XY').rect(w, h).extrude(z1 - z0)
    if r:
        s = s.edges('|Z').fillet(r)
    return s.translate((x, y, z0))


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def stadium_x(w, h, x0, x1, y, z):
    """Slot with rounded ends, running along X, w wide in Y and h tall in Z."""
    return cq.Workplane('YZ', origin=(x0, y, z)).slot2D(w, h).extrude(x1 - x0)


# ---------------- board data from KiCad ----------------
def board_data(tmp):
    step = os.path.join(tmp, 'board.step')
    subprocess.run([os.path.join(KICAD, 'kicad-cli.exe'), 'pcb', 'export', 'step', '--subst-models', '-f',
                    '-o', step, PCB], check=True, capture_output=True)
    code = r'''
import pcbnew, json, sys
b = pcbnew.LoadBoard(sys.argv[1]); T = pcbnew.ToMM; out = []
for f in b.GetFootprints():
    side = 'B' if f.IsFlipped() else 'F'
    bb = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd).BBox()
    out.append([side, T(bb.GetLeft()), T(bb.GetRight()), -T(bb.GetBottom()), -T(bb.GetTop())])
    for p in f.Pads():
        if p.HasHole():
            q = p.GetBoundingBox()
            out.append(['FB', T(q.GetLeft()), T(q.GetRight()), -T(q.GetBottom()), -T(q.GetTop())])
print(json.dumps(out))
'''
    r = subprocess.run([os.path.join(KICAD, 'python.exe'), '-I', '-c', code, PCB],
                       check=True, capture_output=True, text=True)
    obstacles = json.loads(r.stdout.strip().splitlines()[-1])
    solids = cq.importers.importStep(step).solids().vals()
    return [s.translate(cq.Vector(-CX, -CY, 0)) for s in solids], obstacles


# ---------------- board supports at component-free spots on the perimeter ----------------
def supports(obstacles, side, reach=1.2, width=1.8, margin=0.25):
    """Rectangles (x0,x1,y0,y1) overlapping the board edge by `reach`, clear of everything on `side`."""
    obs = []
    for s, x0, x1, y0, y1 in obstacles:
        if side in s:
            a, c = loc(x0, y0), loc(x1, y1)
            obs.append((a[0] - margin, c[0] + margin, a[1] - margin, c[1] + margin))
    hw, hh = BW / 2, BH / 2

    def clear(r):
        return not any(r[0] < o[1] and r[1] > o[0] and r[2] < o[3] and r[3] > o[2] for o in obs)

    found = []
    for edge, targets in (('N', (-24, 0, 24)), ('S', (-24, 0, 24)), ('W', (-9, 9)), ('E', (-9, 9))):
        length = hw if edge in 'NS' else hh
        for t in targets:
            cands = []
            for i in range(int(-length * 4), int(length * 4) + 1):
                c = i / 4
                if abs(c) > length - width / 2 - 1.0:
                    continue
                a, b = c - width / 2, c + width / 2
                r = {'N': (a, b, hh - reach, IH / 2), 'S': (a, b, -IH / 2, -hh + reach),
                     'W': (-IW / 2, -hw + reach, a, b), 'E': (hw - reach, IW / 2, a, b)}[edge]
                if clear(r):
                    cands.append((abs(c - t), c, r))
            if cands:
                best = min(cands)
                if best[0] < 9 and all(f[0] != edge or abs(f[1] - best[1]) > 4 for f in found):
                    found.append((edge, best[1], best[2]))
    return [(e, r) for e, _, r in found]


# snap beads: (side, position along that side, length)
SNAPS = [('N', -17, 7), ('N', 17, 7), ('S', -17, 7), ('S', 17, 7), ('W', -11, 5), ('W', 11, 5), ('E', 0, 9)]
# lid lip: straight runs only (corners stay solid); the west run is interrupted by the USB slot
_uy = USB_Y - CY
LIP_RUNS = [('N', -IW / 2 + 4, IW / 2 - 4), ('S', -IW / 2 + 4, IW / 2 - 4),
            ('W', -IH / 2 + 4, _uy - 7), ('W', _uy + 7, IH / 2 - 4), ('E', -IH / 2 + 4, IH / 2 - 4)]


def strip(side, a, b, d0, d1, z0, z1):
    """Box along one side, from d0 to d1 measured outward from the cavity wall."""
    if side == 'N':
        return box(a, b, IH / 2 + d0, IH / 2 + d1, z0, z1)
    if side == 'S':
        return box(a, b, -IH / 2 - d1, -IH / 2 - d0, z0, z1)
    if side == 'E':
        return box(IW / 2 + d0, IW / 2 + d1, a, b, z0, z1)
    return box(-IW / 2 - d1, -IW / 2 - d0, a, b, z0, z1)


def bead(side, c, length, face, depth, z, half_h):
    """Triangular-section ridge standing `depth` proud of a plane `face` mm outside the cavity wall."""
    pts = [(face - 0.02, z - half_h), (face + depth, z - 0.08), (face + depth, z + 0.08), (face - 0.02, z + half_h)]
    sgn = 1 if side in 'NE' else -1
    base = (IH if side in 'NS' else IW) / 2
    uv = [(sgn * (base + d), zz) for d, zz in pts]
    plane = 'YZ' if side in 'NS' else 'XZ'
    s = cq.Workplane(plane).polyline(uv).close().extrude(length / 2, both=True)
    return s.translate((c, 0, 0) if side in 'NS' else (0, c, 0))


def outer_shell():
    return rbox(OW, OH, Z_BOT, Z_TOP, R_OUT)   # only the vertical corners are rounded


def cavities():
    """Tray under the board and the shallow recess in the lid that takes the board."""
    return rbox(IW, IH, Z_FLOOR, Z_SEAM, R_IN), rbox(IW, IH, Z_SEAM, Z_CEIL, R_IN)


def collar(px, py):
    """S-curved skirt around one connector: flat where it leaves the top surface, rounded over at the connector."""
    def profile(plane, origin, sx):          # u runs outward from the inner outline
        us = [C_SPREAD * i / 8 for i in range(9)]
        top = [(sx * u, C_H * (1 - (u / C_SPREAD) ** 2 * (3 - 2 * u / C_SPREAD))) for u in us]
        w = cq.Workplane(plane, origin=origin).moveTo(0, 0).lineTo(*top[0])
        return w.spline(top[1:], tangents=[(sx, 0), (sx, 0)], includeCurrent=True).close()

    hx, hy = C_W / 2 - C_R, C_L / 2 - C_R    # corner arc centres
    parts = []
    for s in (1, -1):
        # long sides (run along Y), then the short ends (run along X)
        parts.append(profile('XZ', (s * C_W / 2, 0, 0), s).extrude(hy, both=True))
        parts.append(profile('YZ', (0, s * C_L / 2, 0), s).extrude(hx, both=True))
    for sx in (1, -1):
        for sy in (1, -1):
            quad = box(*sorted((0, sx * 9)), *sorted((0, sy * 9)), -1, 2)
            ring = profile('XZ', (C_R, 0, 0), 1).revolve(360, (-C_R, 0, 0), (-C_R, 1, 0))
            parts.append(ring.intersect(quad).translate((sx * hx, sy * hy, 0)))
    c = parts[0]
    for p in parts[1:]:
        c = c.union(p)
    return c.translate((px, py, Z_TOP))


def build(obstacles):
    shell = outer_shell()
    tray, recess = cavities()
    bottom = shell.intersect(box(-OW, OW, -OH, OH, Z_BOT - 1, Z_SEAM)).cut(tray)
    lid = shell.intersect(box(-OW, OW, -OH, OH, Z_SEAM, Z_TOP + 1)).cut(recess)

    # lip, the recess that receives it, and the snaps
    for side, a, b in LIP_RUNS:
        bottom = bottom.cut(strip(side, a - 0.2, b + 0.2, -0.01, LIP_T + LIP_GAP, LIP_BOT - 0.1, Z_SEAM + 0.01))
        lid = lid.union(strip(side, a, b, 0.0, LIP_T, LIP_BOT, Z_SEAM + 0.01))
    for side, c, ln in SNAPS:
        lid = lid.union(bead(side, c, ln, LIP_T, BEAD, BEAD_Z, 0.35))
        bottom = bottom.cut(bead(side, c, ln + 0.6, LIP_T + LIP_GAP, GROOVE, BEAD_Z, 0.45))

    # board supports: ledges below; the lid recess holds the board down
    for _, (x0, x1, y0, y1) in supports(obstacles, 'B'):
        bottom = bottom.union(box(x0, x1, y0, y1, Z_FLOOR - 0.01, 0.0).intersect(rbox(IW, IH, Z_FLOOR - 1, 1, R_IN)))

    # connector openings
    for x in J_X:
        px, py = loc(x, J_Y)
        lid = lid.cut(rbox(J_W, J_L, 0, Z_TOP + 1, J_R, px, py))
    for x in J_X:
        px, py = loc(x, J_Y)
        lid = lid.union(collar(px, py)).cut(rbox(J_W, J_L, 0, Z_TOP + 0.05, J_R, px, py))   # 0.05 over the ledge

    # USB-C: slot in the west wall, open up to the parting line so the board drops straight in
    uy = USB_Y - CY
    x_out, x_in = -OW / 2, -IW / 2
    hole = stadium_x(USB_W, USB_H, x_out - 1, x_in + 0.6, uy, USB_Z)
    notch = box(x_out - 1, x_in + 0.01, uy - USB_W / 2, uy + USB_W / 2, USB_Z, Z_SEAM + 0.01)
    bottom = bottom.cut(hole).cut(notch)
    cbore = stadium_x(CB_W, CB_H, x_out - 1, x_out + CB_D, uy, USB_Z)
    bottom = bottom.cut(cbore)
    lid = lid.cut(cbore)
    return bottom.clean(), lid.clean()


def main():
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        solids, obstacles = board_data(tmp)
    bottom, lid = build(obstacles)

    # group board solids so they can be coloured and hidden separately in CAD
    board = max(solids, key=lambda s: s.Volume())
    groups = {'PCB': [board], 'Magnetic_connectors': [], 'Capacitors_150uF': [], 'Other_components': []}
    for s in solids:
        if s is board:
            continue
        b = s.BoundingBox()
        if b.zmax > 4.5:
            groups['Magnetic_connectors'].append(s)
        elif b.zmax < 0.1 and b.ylen > 6.5 and 3.5 < b.xlen < 5:   # 7343 caps, bottom side
            groups['Capacitors_150uF'].append(s)
        else:
            groups['Other_components'].append(s)
    colours = {'PCB': (0.05, 0.35, 0.18), 'Magnetic_connectors': (0.75, 0.75, 0.78),
               'Capacitors_150uF': (0.95, 0.72, 0.1), 'Other_components': (0.2, 0.2, 0.2)}

    def assembly(name, lift_lid=0.0, drop_bottom=0.0):
        a = cq.Assembly(name=name)
        a.add(bottom, name='Case_bottom', color=cq.Color(*SILVER), loc=cq.Location((0, 0, -drop_bottom)))
        pcb = cq.Assembly(name='Board')
        for k, v in groups.items():
            if v:
                pcb.add(cq.Workplane().add(cq.Compound.makeCompound(v)), name=k, color=cq.Color(*colours[k]))
        a.add(pcb)
        a.add(lid, name='Case_lid', color=cq.Color(*SILVER), loc=cq.Location((0, 0, lift_lid)))
        return a

    assembly('tisehub_assembled').export(os.path.join(OUT, 'tisehub_assembled.step'))
    assembly('tisehub_exploded', 16, 14).export(os.path.join(OUT, 'tisehub_exploded.step'))
    cq.exporters.export(bottom, os.path.join(OUT, 'case_bottom.step'))
    cq.exporters.export(lid, os.path.join(OUT, 'case_lid.step'))
    # STLs in print orientation, resting on the bed (lid upside down)
    flipped = lid.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, Z_TOP))
    cq.exporters.export(bottom.translate((0, 0, -Z_BOT)), os.path.join(OUT, 'case_bottom.stl'), tolerance=0.01, angularTolerance=0.1)
    cq.exporters.export(flipped, os.path.join(OUT, 'case_lid.stl'), tolerance=0.01, angularTolerance=0.1)

    # ---- checks ----
    comp = cq.Compound.makeCompound(solids)
    print('outer size %.2f x %.2f x %.2f' % (OW, OH, Z_TOP - Z_BOT))
    for n, p in (('bottom', bottom), ('lid', lid)):
        v = p.val()
        print(n, 'solids=%d valid=%s volume=%.0f' % (p.solids().size(), v.isValid(), v.Volume()))
        hit = 0.0
        for s in solids:
            i = v.intersect(s)
            if i.Volume() > 1e-3:
                bb = i.BoundingBox()
                print('   clash %.3f mm3 at x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f' % (i.Volume(), bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
                hit += i.Volume()
        print('   interference with board: %.3f mm3, min clearance %.3f' % (hit, v.distance(comp)))
    print('lid/bottom interference: %.3f mm3' % bottom.val().intersect(lid.val()).Volume())
    outer = outer_shell().val().Shells()[0]
    for n, c in zip(('tray', 'lid recess'), cavities()):
        print('thinnest wall around %s: %.2f' % (n, outer.distance(c.val())))
    print('connector stands %.2f above the top surface (contacts %.2f); collar covers %.2f of it' % (BT + 2.7 - Z_TOP, BT + 3.5 - Z_TOP, C_H))
    print('supports below:', len(supports(obstacles, 'B')))


if __name__ == '__main__':
    main()
