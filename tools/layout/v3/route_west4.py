"""route_fixed2.py <board.kicad_pcb>  (In1 and In2 both GND; power is left to the router)

see route_fixed.py: <board.kicad_pcb>  - scripted, locked routes: the five USB 2.0 pairs (W0.3/S0.2, pitch 0.5,
all on B.Cu over the solid In2 ground plane), crystal, hub analog pins, J1 fan-out and the VBUS power entry."""
import json
import os
import sys
import pcbnew

PCB = sys.argv[1]
b = pcbnew.LoadBoard(PCB)
mm = pcbnew.FromMM
B, F = pcbnew.B_Cu, pcbnew.F_Cu
KEEP = []


DX = 10.6
SH = DX    # x shift applied to every coordinate below; set to 0 for the west block (J1, U3, upstream pair)


def V(x, y):
    return pcbnew.VECTOR2I(mm(x + SH), mm(y))


def net(n):
    ni = b.FindNet(n)
    assert ni and ni.GetNetCode() > 0, n
    return ni


def trk(n, pts, w=0.3, layer=B):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
            continue
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(x1, y1))
        t.SetEnd(V(x2, y2))
        t.SetWidth(mm(w))
        t.SetLayer(layer)
        t.SetNet(net(n))
        t.SetLocked(True)
        b.Add(t)


def via(n, x, y, d=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(F, B)
    v.SetWidth(mm(d))
    v.SetDrill(mm(drill))
    v.SetNet(net(n))
    v.SetLocked(True)
    b.Add(v)


J1X, CY = 102.55, 127.9


def J(x, y):
    """J1 fan-out coordinates, written as if the receptacle faced north (x across the pin row, smaller y is
    further into the board), mapped onto the west-edge receptacle."""
    return (J1X + (131.72 - y), CY + (x - 115.1))


def jt(n, pts, w=0.2, layer=B):
    trk(n, [J(*p) for p in pts], w, layer)


def bump(p0, p1, side, h, at, flat=0.5, c=0.2):
    """Length-matching bump on the axis-parallel run p0->p1, starting `at` mm along it; side=+1/-1 in the
    other axis. Returns the points to splice between p0 and p1."""
    (x0, y0), (x1, y1) = p0, p1
    horiz = abs(y1 - y0) < 1e-6
    assert horiz or abs(x1 - x0) < 1e-6, (p0, p1)
    s = 1 if (x1 - x0 if horiz else y1 - y0) > 0 else -1
    uv = [(0, 0), (c, c), (c, h - c), (2 * c, h), (2 * c + flat, h), (3 * c + flat, h - c), (3 * c + flat, c),
          (4 * c + flat, 0)]
    if horiz:
        return [(x0 + s * (at + u), y0 + side * v) for u, v in uv]
    return [(x0 + side * v, y0 + s * (at + u)) for u, v in uv]


# ================= west block (no shift): J1 fan-out, U3, upstream pair, CC / VBUS / GND vias =================
SH = 0.0
# upstream pair, hub pins 31/30 -> U3 east pins (4 = DP, 6 = DM); U3 sits beside J1 at (111.6, 127.85)
HUBX = 127.96 + DX
UP = {}
UP['/USB_DP'] = [(HUBX, 128.3), (136.1, 128.3), (135.2, 129.2), (118.0, 129.2), (115.7, 126.9), (112.74, 126.9)]
UP['/USB_DM'] = [(HUBX, 128.8), (136.307, 128.8), (135.407, 129.7), (116.5, 129.7), (115.6, 128.8), (112.74, 128.8)]
import json as _j
UBUMPS = _j.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ubumps3.json')))
for n, i, side, h, at in sorted(UBUMPS, key=lambda s: (s[0], -s[1], -s[4])):
    p = UP[n]
    p[i + 1:i + 1] = bump(p[i], p[i + 1], side, h, at)
for n, p in UP.items():
    trk(n, p)
# U3 (ESD, flow-through): pins 1/6 carry DM, 3/4 carry DP, joined by a short track under the body; GND pin via
trk('/USB_DM', [(110.46, 128.8), (112.74, 128.8)])
trk('/USB_DP', [(110.46, 126.9), (112.74, 126.9)])
# U3 -> J1
trk('/USB_DP', [(110.46, 126.9), (108.97, 126.9), (108.97, 127.72), J(115.42, 125.8)])
trk('/USB_DM', [(110.46, 128.8), J(116.0, 126.0)])
# J1 fan-out: DP pads B6/A6 joined behind the pin row; DM pad A7 hops to B7 on F.Cu (the only pair vias)
jt('/USB_DP', [(114.35, 127.67), (114.35, 127.2), (114.28, 127.13), (114.28, 125.8), (115.42, 125.8),
               (115.42, 127.13), (115.35, 127.2), (115.35, 127.67)])
jt('/USB_DM', [(114.85, 127.67), (114.85, 126.6)])
via('/USB_DM', *J(114.85, 126.6))
jt('/USB_DM', [(114.85, 126.6), (115.4, 126.6), (116.0, 126.0)], 0.25, F)
via('/USB_DM', *J(116.0, 126.0))
jt('/USB_DM', [(115.85, 127.67), (115.85, 126.15), (116.0, 126.0)])
# J1 power, ground and CC pins: pad stub + via, the router joins the vias on F.Cu
for x in (112.65, 117.55):
    jt('VBUS', [(x, 127.67), (x, 126.55)], 0.5)
    via('VBUS', *J(x, 126.55), 0.6, 0.3)
for x, vx in ((111.85, 111.7), (118.35, 118.6)):
    jt('GND', [(x, 127.67), (x, 127.0), (vx, 126.55)], 0.4)
    via('GND', *J(vx, 126.55))
jt('/CC2', [(113.35, 127.67), (113.35, 126.9), (113.6, 126.45)])
via('/CC2', *J(113.6, 126.45))
jt('/CC1', [(116.35, 127.67), (116.35, 126.6), (116.75, 126.2), (116.75, 125.5)])
via('/CC1', *J(116.75, 125.5))

# the two VBUS vias (north and south end of J1) are joined on F.Cu, west of the D/CC vias, over the J1 body
trk('VBUS', [(107.72, 125.45), (107.2, 125.45), (106.7, 125.95), (106.7, 129.85), (107.2, 130.35), (107.72, 130.35)], 0.4, F)

# the hub-side exits of the upstream pair are the only copper this adds outside the west block
pcbnew.SaveBoard(PCB, b)
