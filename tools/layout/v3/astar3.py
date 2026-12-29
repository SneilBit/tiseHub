"""astar2.py <board.kicad_pcb> <drc.json> - complete the connections that KiCad's DRC still reports as unconnected, with a
small grid router (0.05 mm, 2 layers, 45 degree moves, vias 0.6/0.3). Keeps 0.15 mm to other nets, stays out of the
no-track areas. Every connection it cannot make is reported."""
import heapq
import json
import sys

import sys as _s; _s.path.insert(0, '/private/tmp/claude-501/s/072142503553/scratchpad/npy')
import numpy as np
import pcbnew

PCB, RPT = sys.argv[1:3]
b = pcbnew.LoadBoard(PCB)
mm, T = pcbnew.FromMM, pcbnew.ToMM
RES = 0.05
GX0, GY0 = 100.0, 100.0
NX, NY = int(71 / RES), int(34.3 / RES)
LAY = [pcbnew.F_Cu, pcbnew.B_Cu]
WIDTH = {'+3V3': 0.3, '+5V': 0.5, 'VBUS': 0.6}
CLR = 0.22


def cell(x, y):
    return int(round((x - GX0) / RES)), int(round((y - GY0) / RES))


def mark_seg(grid, ax, ay, bx, by, r):
    x0, x1 = min(ax, bx) - r, max(ax, bx) + r
    y0, y1 = min(ay, by) - r, max(ay, by) + r
    i0, j0 = cell(x0, y0)
    i1, j1 = cell(x1, y1)
    i0, j0, i1, j1 = max(i0, 0), max(j0, 0), min(i1 + 1, NX), min(j1 + 1, NY)
    if i0 >= i1 or j0 >= j1:
        return
    xs = GX0 + np.arange(i0, i1) * RES
    ys = GY0 + np.arange(j0, j1) * RES
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1) if L2 > 0 else np.zeros_like(X)
    d = np.hypot(X - (ax + t * dx), Y - (ay + t * dy))
    grid[i0:i1, j0:j1] |= d <= r


def mark_rect(grid, x0, y0, x1, y1, m):
    i0, j0 = cell(x0 - m, y0 - m)
    i1, j1 = cell(x1 + m, y1 + m)
    grid[max(i0, 0):min(i1 + 1, NX), max(j0, 0):min(j1 + 1, NY)] = True


def item_by_uuid(u):
    for t in b.GetTracks():
        if t.m_Uuid.AsString() == u:
            return t
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.m_Uuid.AsString() == u:
                return p
    return None


def empty():
    return {L: np.zeros((NX, NY), bool) for L in LAY}


def build_blocked(net, w):
    half = w / 2
    blk = empty()
    vblk = np.zeros((NX, NY), bool)          # extra room a via needs on top of the track room
    for t in b.GetTracks():
        same = t.GetNetname() == net
        if same:
            continue
        if t.GetClass() == 'PCB_VIA':
            x, y = T(t.GetPosition().x), T(t.GetPosition().y)
            for L in LAY:
                mark_seg(blk[L], x, y, x, y, 0.3 + CLR + half)
            mark_seg(vblk, x, y, x, y, 0.3 + CLR + 0.3)
        else:
            s, e = t.GetStart(), t.GetEnd()
            for L in LAY:
                if t.IsOnLayer(L):
                    mark_seg(blk[L], T(s.x), T(s.y), T(e.x), T(e.y), T(t.GetWidth()) / 2 + CLR + half)
                    mark_seg(vblk, T(s.x), T(s.y), T(e.x), T(e.y), T(t.GetWidth()) / 2 + CLR + 0.3)
    for f in b.GetFootprints():
        for p in f.Pads():
            bb = p.GetBoundingBox()
            x0, y0, x1, y1 = T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())
            if p.GetNetname() != net:
                for L in LAY:
                    if p.IsOnLayer(L):
                        mark_rect(blk[L], x0, y0, x1, y1, CLR + half)
                mark_rect(vblk, x0, y0, x1, y1, CLR + 0.3)
            if p.HasHole():
                hs = T(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2
                x, y = T(p.GetPosition().x), T(p.GetPosition().y)
                for L in LAY:
                    mark_seg(blk[L], x, y, x, y, hs + 0.25 + half)
                mark_seg(vblk, x, y, x, y, hs + 0.25 + 0.3)
    for z in b.Zones():
        if z.GetIsRuleArea() and z.GetDoNotAllowTracks():
            bb = z.GetBoundingBox()
            x0, y0, x1, y1 = T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())
            for L in LAY:
                if z.IsOnLayer(L):
                    mark_rect(blk[L], x0, y0, x1, y1, half)
            if z.GetDoNotAllowVias():
                mark_rect(vblk, x0, y0, x1, y1, 0.3)
    return blk, vblk


def item_cells(it, grow=0.0):
    g = empty()
    if it.GetClass() == 'PCB_VIA':
        x, y = T(it.GetPosition().x), T(it.GetPosition().y)
        for L in LAY:
            mark_seg(g[L], x, y, x, y, 0.3 + grow)
    elif it.GetClass() == 'PCB_TRACK':
        s, e = it.GetStart(), it.GetEnd()
        mark_seg(g[it.GetLayer()], T(s.x), T(s.y), T(e.x), T(e.y), T(it.GetWidth()) / 2 + grow)
    else:
        bb = it.GetBoundingBox()
        for L in LAY:
            if it.IsOnLayer(L):
                mark_rect(g[L], T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()), grow)
    return g


def route(net, a_item, b_item):
    w = WIDTH.get(net, 0.2)
    blk, vblk = build_blocked(net, w)
    # the start and goal copper themselves are never blocked
    ga, gb = item_cells(a_item), item_cells(b_item)
    for L in LAY:
        blk[L] &= ~item_cells(a_item, 0.15)[L]
        blk[L] &= ~item_cells(b_item, 0.15)[L]
    for z in b.Zones():                      # the no-track areas stay blocked even next to the start / goal copper
        if z.GetIsRuleArea() and z.GetDoNotAllowTracks():
            bb = z.GetBoundingBox()
            for L in LAY:
                if z.IsOnLayer(L):
                    mark_rect(blk[L], T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()), w / 2)
    open_ = []
    dist = {}
    for li, L in enumerate(LAY):
        for i, j in zip(*np.nonzero(ga[L])):
            dist[(li, int(i), int(j))] = 0.0
            heapq.heappush(open_, (0.0, li, int(i), int(j)))
    goal = set()
    for li, L in enumerate(LAY):
        for i, j in zip(*np.nonzero(gb[L])):
            goal.add((li, int(i), int(j)))
    prev = {}
    moves = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414),
             (-1, -1, 1.414)]
    nodes = 0
    while open_:
        d, li, i, j = heapq.heappop(open_)
        if d > dist.get((li, i, j), 1e18):
            continue
        if (li, i, j) in goal:
            path = [(li, i, j)]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            return path[::-1], w
        nodes += 1
        if nodes > 2_500_000:
            break
        B = blk[LAY[li]]
        for di, dj, c in moves:
            ni, nj = i + di, j + dj
            if not (0 <= ni < NX and 0 <= nj < NY) or B[ni, nj]:
                continue
            if di and dj and (B[i + di, j] or B[i, j + dj]):
                continue
            nd = d + c + (0.03 if (di and dj) else 0)
            k = (li, ni, nj)
            if nd < dist.get(k, 1e18):
                dist[k] = nd
                prev[k] = (li, i, j)
                heapq.heappush(open_, (nd, li, ni, nj))
        if not vblk[i, j] and not blk[LAY[1 - li]][i, j]:
            nd = d + 14
            k = (1 - li, i, j)
            if nd < dist.get(k, 1e18):
                dist[k] = nd
                prev[k] = (li, i, j)
                heapq.heappush(open_, (nd, 1 - li, i, j))
    return None, w


def commit(net, path, w):
    pts = [(li, GX0 + i * RES, GY0 + j * RES) for li, i, j in path]
    ni = b.FindNet(net)
    runs, cur = [], [pts[0]]
    for p in pts[1:]:
        if p[0] != cur[-1][0]:
            runs.append(cur)
            cur = [p]
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I(mm(p[1]), mm(p[2])))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            v.SetWidth(mm(0.6))
            v.SetDrill(mm(0.3))
            v.SetNet(ni)
            b.Add(v)
        else:
            cur.append(p)
    runs.append(cur)
    for r in runs:
        out = [r[0]]
        for k in range(1, len(r) - 1):
            a, c, d = out[-1], r[k], r[k + 1]
            if abs((c[1] - a[1]) * (d[2] - c[2]) - (c[2] - a[2]) * (d[1] - c[1])) > 1e-6:
                out.append(c)
        out.append(r[-1])
        for p, q in zip(out, out[1:]):
            if p[1:] == q[1:]:
                continue
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(pcbnew.VECTOR2I(mm(p[1]), mm(p[2])))
            t.SetEnd(pcbnew.VECTOR2I(mm(q[1]), mm(q[2])))
            t.SetWidth(mm(w))
            t.SetLayer(LAY[p[0]])
            t.SetNet(ni)
            b.Add(t)


rpt = json.load(open(RPT))
done = failed = 0
import os
PRIO = os.environ.get('ASTAR_PRIO', '/CFG_SEL0,/PRTPWR4,/CFG_SEL1,/OCS4').split(',')
unc = sorted(rpt.get('unconnected_items', []),
             key=lambda v: PRIO.index(v['items'][0]['description'].split('[')[1].split(']')[0]) if any(
                 ('[' + p + ']') in v['items'][0]['description'] for p in PRIO) else 99)
for v in unc:
    its = [item_by_uuid(i['uuid']) for i in v['items']]
    if None in its or len(its) != 2:
        print('cannot find items', v['items'])
        failed += 1
        continue
    net = its[0].GetNetname()
    path, w = route(net, its[0], its[1])
    if path:
        commit(net, path, w)
        done += 1
        print('routed', net, 'with %d cells' % len(path))
    else:
        failed += 1
        print('NO PATH', net, [i['description'] for i in v['items']])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(PCB, b)
print('astar: routed %d, failed %d' % (done, failed))
