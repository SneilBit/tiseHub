"""build_pcb.py <netlist.net> <dxf> <project_dir> <out.kicad_pcb>
Board outline + connector pin positions from the DXF, all footprints with nets from the netlist.
Run with KiCad's bundled python (needs pcbnew)."""
import math
import os
import re
import sys

import pcbnew

NET, DXF, PROJ, OUT = sys.argv[1:5]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import parse, find  # noqa: E402

FPROOT = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
OX, OY = 100.0, 100.0          # KiCad position of the board's top-left corner
FACE_ROT = 270                 # connector rotation: faces (pogo tips) point +X / right


# ---------------------------------------------------------------- DXF
def dxf_entities(path):
    lines = [l.strip() for l in open(path, encoding='latin-1').read().splitlines()]
    pairs = list(zip(lines[0::2], lines[1::2]))
    ents, cur, in_ent = [], None, False
    for code, val in pairs:
        if code == '2' and val == 'ENTITIES':
            in_ent = True
            continue
        if not in_ent:
            continue
        if code == '0':
            if cur:
                ents.append(cur)
            if val == 'ENDSEC':
                break
            cur = {'type': val, 'pts': [], 'r': None}
        elif cur is not None:
            if code == '10':
                cur['pts'].append([float(val), None])
            elif code == '20':
                cur['pts'][-1][1] = float(val)
            elif code == '40':
                cur['r'] = float(val)
    return ents


ents = dxf_entities(DXF)
poly = next(e for e in ents if e['type'] == 'LWPOLYLINE')['pts']
holes = [(e['pts'][0][0], e['pts'][0][1], e['r']) for e in ents if e['type'] == 'CIRCLE']
X0 = min(p[0] for p in poly)
Y1 = max(p[1] for p in poly)


def k(x, y):  # DXF (mm, Y up) -> KiCad (mm, Y down)
    return OX + (x - X0), OY + (Y1 - y)


def V(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


board = pcbnew.BOARD()
for a, b in zip(poly, poly[1:] + poly[:1]):
    seg = pcbnew.PCB_SHAPE(board)
    seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
    seg.SetStart(V(*k(*a)))
    seg.SetEnd(V(*k(*b)))
    seg.SetLayer(pcbnew.Edge_Cuts)
    seg.SetWidth(pcbnew.FromMM(0.05))
    board.Add(seg)
# DXF pin marks on User.1 for reference
for x, y, r in holes:
    c = pcbnew.PCB_SHAPE(board)
    c.SetShape(pcbnew.SHAPE_T_CIRCLE)
    c.SetCenter(V(*k(x, y)))
    c.SetEnd(V(k(x, y)[0] + r, k(x, y)[1]))
    c.SetLayer(pcbnew.User_1)
    c.SetWidth(pcbnew.FromMM(0.05))
    board.Add(c)

W = max(p[0] for p in poly) - X0
H = Y1 - min(p[1] for p in poly)

# ---------------------------------------------------------------- netlist
t = parse(open(NET, encoding='utf-8').read())[0]
comps = []
for c in find(find(t, 'components')[0], 'comp'):
    fields = {}
    for f in find(find(c, 'fields')[0], 'field') if find(c, 'fields') else []:
        nm = find(f, 'name')[0][1]
        fields[nm] = f[2] if len(f) > 2 and not isinstance(f[2], list) else ''
    sp = find(c, 'sheetpath')[0]
    path = find(sp, 'tstamps')[0][1] + find(c, 'tstamps')[0][1]
    comps.append(dict(ref=find(c, 'ref')[0][1], value=find(c, 'value')[0][1], fp=find(c, 'footprint')[0][1],
                      fields=fields, path=path))
padnet = {}
for n in find(find(t, 'nets')[0], 'net'):
    name = find(n, 'name')[0][1]
    for nd in find(n, 'node'):
        padnet[(find(nd, 'ref')[0][1], find(nd, 'pin')[0][1])] = name

nets = {}
for name in sorted(set(padnet.values())):
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    nets[name] = ni

# ---------------------------------------------------------------- connector columns from the DXF
cols = {}
for x, y, r in holes:
    cols.setdefault(round(x, 2), []).append(y)
cols = sorted(cols.items())
assert len(cols) == 4 and all(len(v) == 4 for _, v in cols), cols
conn_pos = {}
for i, (x, ys) in enumerate(cols):
    ys = sorted(ys)
    pitch = [round(b - a, 3) for a, b in zip(ys, ys[1:])]
    assert pitch == [2.2, 2.2, 2.2], pitch
    conn_pos['J%d' % (i + 2)] = k(x, (ys[0] + ys[-1]) / 2)


def load(fpid):
    lib, name = fpid.split(':')
    path = os.path.join(PROJ, lib + '.pretty') if lib == 'tisehub' else os.path.join(FPROOT, lib + '.pretty')
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise SystemExit('missing footprint ' + fpid)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


# staging area to the right of the board, grouped by section
stage_x, stage_y, row_h = OX + W + 10, OY, 0
area_total = 0.0
for c in sorted(comps, key=lambda c: (c['ref'][0], int(re.sub(r'\D', '', c['ref']) or 0))):
    fp = load(c['fp'])
    fp.SetReference(c['ref'])
    fp.SetValue(c['value'])
    fp.SetPath(pcbnew.KIID_PATH(c['path']))
    for nm, val in c['fields'].items():
        if nm == 'Footprint':
            continue
        if nm == 'Description':
            fp.GetField(pcbnew.FIELD_T_DESCRIPTION).SetText(val)
            continue
        if nm == 'Datasheet':
            fp.GetField(pcbnew.FIELD_T_DATASHEET).SetText(val)
            continue
        fp.SetField(nm, val)
        fld = fp.GetField(nm)
        fld.SetVisible(False)
        fld.SetLayer(pcbnew.F_Fab)
    for pad in fp.Pads():
        n = padnet.get((c['ref'], pad.GetNumber()))
        if n:
            pad.SetNet(nets[n])
    board.Add(fp)
    bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox() if fp.GetCourtyard(pcbnew.F_CrtYd).OutlineCount() else fp.GetBoundingBox(False)
    w, h = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
    area_total += w * h
    if c['ref'] in conn_pos:
        fp.SetOrientationDegrees(FACE_ROT)
        fp.SetPosition(V(*conn_pos[c['ref']]))
        fp.SetLocked(True)
        continue
    if stage_x + w > OX + W + 10 + 120:
        stage_x, stage_y, row_h = OX + W + 10, stage_y + row_h + 2, 0
    fp.SetPosition(V(stage_x + w / 2, stage_y + h / 2))
    stage_x += w + 2
    row_h = max(row_h, h)

# verify connector pads land on the DXF marks
marks = [k(x, y) for x, y, r in holes]
worst = 0
for ref in conn_pos:
    fp = board.FindFootprintByReference(ref)
    for pad in fp.Pads():
        p = pad.GetPosition()
        px, py = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
        worst = max(worst, min(math.hypot(px - mx, py - my) for mx, my in marks))
print('board %.2f x %.2f mm = %.0f mm2 (one side)' % (W, H, W * H))
print('connector pad vs DXF mark worst error: %.4f mm' % worst)
print('sum of courtyard areas, all parts: %.0f mm2' % area_total)
for ref in sorted(conn_pos):
    fp = board.FindFootprintByReference(ref)
    p1 = next(p for p in fp.Pads() if p.GetNumber() == '1').GetPosition()
    print(ref, 'at', conn_pos[ref], 'pad1', (round(pcbnew.ToMM(p1.x), 2), round(pcbnew.ToMM(p1.y), 2)))
pcbnew.SaveBoard(OUT, board)
print('saved', OUT)
