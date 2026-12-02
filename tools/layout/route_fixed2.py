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
for t in list(b.GetTracks()):
    b.Remove(t)
    KEEP.append(t)


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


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


J1X, CY = 102.55, 117.135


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


R = {}   # net -> polyline, so that bumps can be spliced in before the tracks are created

# ---------------- downstream pairs: hub north face -> ESD array beside each connector (no vias)
R['/DN1_DM'] = [(128.9, 124.86), (128.9, 123.9), (128.0, 123.0), (128.0, 122.6), (127.5, 122.1), (114.8, 122.1),
                (114.0, 121.3), (114.0, 116.47), (114.3, 116.17), (115.14, 116.17)]
R['/DN1_DP'] = [(129.4, 124.86), (129.4, 123.7), (128.5, 122.8), (128.5, 122.3), (127.8, 121.6), (115.7, 121.6),
                (115.3, 121.2), (115.3, 118.07), (115.14, 118.07)]
R['/DN2_DM'] = [(129.9, 124.86), (129.9, 123.307), (129.4, 122.807), (129.4, 119.6), (128.6, 118.8),
                (128.6, 116.47), (128.9, 116.17), (129.74, 116.17)]
R['/DN2_DP'] = [(130.4, 124.86), (130.4, 123.1), (129.9, 122.6), (129.9, 118.07), (129.74, 118.07)]
R['/DN3_DM'] = [(131.4, 124.86), (131.4, 123.9), (132.65, 122.65), (132.65, 116.47), (132.95, 116.17),
                (134.86, 116.17)]
R['/DN3_DP'] = [(131.9, 124.86), (131.9, 124.107), (133.15, 122.857), (133.15, 118.37), (133.45, 118.07),
                (134.86, 118.07)]
R['/DN4_DM'] = [(132.4, 124.86), (132.4, 124.35), (132.85, 123.9), (147.5, 123.9), (147.9, 123.5),
                (147.9, 116.47), (148.2, 116.17), (149.46, 116.17)]
R['/DN4_DP'] = [(132.9, 124.86), (132.9, 124.7), (133.2, 124.4), (147.854, 124.4), (148.4, 123.854),
                (148.4, 118.37), (148.7, 118.07), (149.46, 118.07)]

# ---------------- upstream pair: hub pins 31/30 -> U3 (ESD)
R['/USB_DP'] = [(127.96, 128.3), (125.5, 128.3), (124.6, 129.2), (110.45, 129.2), (109.75, 128.5), (109.75, 126.64)]
R['/USB_DM'] = [(127.96, 128.8), (125.7, 128.8), (124.8, 129.7), (108.55, 129.7), (107.85, 129.0), (107.85, 126.64)]

# length matching: [net, index of the run's first point, side, depth, offset along the run]
spec = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bumps2.json')
BUMPS = json.load(open(spec)) if os.path.exists(spec) else []
for n, i, side, h, at in sorted(BUMPS, key=lambda s: (s[0], -s[1], -s[4])):
    p = R[n]
    p[i + 1:i + 1] = bump(p[i], p[i + 1], side, h, at)
for n, p in R.items():
    trk(n, p)

# ESD array -> connector pins (J2/J3 are left of their arrays, J4/J5 right)
for port, esd_x, pin_x in ((1, 112.86, 110.4), (2, 127.46, 125.0), (3, 137.14, 139.6), (4, 149.46 + 2.28, 154.2)):
    s = 1 if pin_x > esd_x else -1
    for sig, y0, y1 in (('M', 116.17, 116.02), ('P', 118.07, 118.22)):
        trk('/DN%d_D%sE' % (port, sig), [(esd_x, y0), (pin_x - s * 1.2, y0), (pin_x - s * 1.05, y1), (pin_x, y1)])
# U3 to J1: pair runs north between J1's pads and J2's pins
trk('/USB_DM', [(107.85, 124.36), (107.85, 123.75), (108.7, 122.9), (108.7, 118.465), J(116.0, 126.0)])
trk('/USB_DP', [(109.75, 124.36), (109.75, 123.85), (109.2, 123.3), (109.2, 117.855), (108.8, 117.455),
                J(115.42, 125.8)])
# J1 fan-out: DP pads B6/A6 joined behind the pin row; DM pad A7 hops to B7 on F.Cu (the only pair vias)
jt('/USB_DP', [(114.35, 127.67), (114.35, 127.2), (114.28, 127.13), (114.28, 125.8), (115.42, 125.8),
               (115.42, 127.13), (115.35, 127.2), (115.35, 127.67)])
jt('/USB_DM', [(114.85, 127.67), (114.85, 126.6)])
via('/USB_DM', *J(114.85, 126.6))
jt('/USB_DM', [(114.85, 126.6), (115.4, 126.6), (116.0, 126.0)], 0.25, F)
via('/USB_DM', *J(116.0, 126.0))
jt('/USB_DM', [(115.85, 127.67), (115.85, 126.15), (116.0, 126.0)])

# J1 power, ground and CC pins
via('VBUS', 108.67, 114.685, 0.7, 0.4)
for x in (112.65, 117.55):
    jt('VBUS', [(x, 127.67), (x, 126.55)], 0.5)
    via('VBUS', *J(x, 126.55), 0.7, 0.4)
for x, vx in ((111.85, 111.7), (118.35, 118.6)):
    jt('GND', [(x, 127.67), (x, 127.0), (vx, 126.55)], 0.4)
    via('GND', *J(vx, 126.55))
jt('/CC2', [(113.35, 127.67), (113.35, 126.9), (113.6, 126.45)])
via('/CC2', *J(113.6, 126.45))
jt('/CC1', [(116.35, 127.67), (116.35, 126.6), (116.75, 126.2)])
via('/CC1', *J(116.75, 126.2))
# PRTPWR1 (hub pin 12 -> port 1 switch): the longest slow net, which the autorouter tends to give up on
trk('/PRTPWR1', [(133.84, 126.8), (134.65, 126.8)], 0.2)
via('/PRTPWR1', 134.65, 126.8)
trk('/PRTPWR1', [(134.65, 126.8), (134.65, 123.0), (133.85, 122.2), (118.4, 122.2), (117.8, 121.6), (117.8, 112.6),
                 (117.2, 112.0), (109.2, 112.0), (108.6, 111.4), (108.6, 105.0), (106.9, 103.3), (105.9, 103.3)], 0.2, F)
via('/PRTPWR1', 105.9, 103.3)
trk('/PRTPWR1', [(105.9, 103.3), (106.7, 103.3), (106.9, 103.5), (106.9, 104.2)], 0.15)
# PRTPWR2 (hub pin 16 -> port 2 switch), same treatment
trk('/PRTPWR2', [(133.84, 128.8), (134.65, 128.8)], 0.2)
via('/PRTPWR2', 134.65, 128.8)
trk('/PRTPWR2', [(134.65, 128.8), (135.4, 128.05), (135.4, 112.6), (134.8, 112.0), (123.8, 112.0), (122.7, 110.9),
                 (122.7, 106.0), (121.9, 105.2), (120.0, 105.2), (119.4, 104.6), (119.4, 103.3)], 0.2, F)
via('/PRTPWR2', 119.4, 103.3)
trk('/PRTPWR2', [(119.4, 103.3), (121.3, 103.3), (121.5, 103.5), (121.5, 104.2)], 0.15)
# CC pins -> their 5.1k resistors, on F.Cu around J1's shell pads (nothing may run under the shell on B.Cu)
trk('/CC2', [J(113.6, 126.45), (103.9, 115.635), (103.22, 116.315), (103.22, 122.55)], 0.2, F)
via('/CC2', 103.22, 122.55)
trk('/CC2', [(103.22, 122.55), (103.22, 123.5)], 0.2)
trk('/CC1', [J(116.75, 126.2), (107.5, J(116.75, 126.2)[1]), (107.0, 119.285), (107.0, 122.15), (106.6, 122.55)], 0.2, F)
via('/CC1', 106.6, 122.55)
trk('/CC1', [(106.6, 122.55), (106.22, 122.93), (106.22, 123.5)], 0.2)
# VBUS: connector -> L1 / C3 (finish.py adds a B.Cu pour around this)
trk('VBUS', [J(112.65, 126.55), (108.67, 114.685), (108.67, 113.0), (106.47, 110.8), (104.0, 110.8),
             (102.2, 110.8)], 0.8)
# vias that tie the F.Cu VBUS pour (finish.py) to the B.Cu entry pour at L1
for x, y in ((105.1, 111.1), (105.85, 111.1), (106.6, 111.55)):
    via('VBUS', x, y)
# VBUS sense for the hub (divider R3/R4): thin F.Cu run from J1's south VBUS via
trk('VBUS', [(123.8, 133.22), (122.6, 133.22)], 0.2)
via('VBUS', 122.6, 133.22)
trk('VBUS', [(122.6, 133.22), (109.5, 133.22), (108.0, 131.72), (108.0, 121.6), (108.45, 121.15), (108.45, 119.99),
             (108.045, 119.585), J(117.55, 126.55)], 0.2, F)

# U3 (ESD, flow-through): pins 1/6 and 3/4 carry one signal each, joined by a short track under the body;
# GND reference pin via under the body (the +5V pin is routed by the router)
trk('/USB_DM', [(107.85, 126.6375), (107.85, 124.3625)])
trk('/USB_DP', [(109.75, 126.6375), (109.75, 124.3625)])
trk('GND', [(108.8, 124.36), (108.8, 125.46)], 0.3)
via('GND', 108.8, 125.46)

# ---------------- crystal (no vias) and hub analog pins
trk('/XTALIN', [(127.96, 127.3), (122.7, 127.3), (122.3, 126.9), (122.3, 124.4), (121.62, 123.72), (121.4, 123.72),
                (119.55, 123.8)], 0.2)
trk('/XTALOUT', [(127.96, 127.8), (118.4, 127.8), (117.85, 127.25), (117.85, 126.0)], 0.2)
trk('/XTALOUT', [(117.85, 126.67), (116.0, 126.67)], 0.2)
trk('/PLLFILT', [(127.96, 126.8), (123.9, 126.8), (123.2, 126.1), (123.2, 124.67)], 0.25)
trk('/RBIAS', [(127.96, 126.3), (125.7, 126.3), (124.8, 125.4), (124.8, 124.72)], 0.25)
trk('+3V3', [(127.96, 125.8), (127.2, 125.8), (126.4, 125.0), (126.4, 124.67)], 0.25)
trk('+3V3', [(130.9, 124.86), (130.9, 122.6), (131.75, 121.75), (131.75, 121.28)], 0.25)
trk('GND', [(131.75, 119.72), (131.75, 118.65)], 0.3)
via('GND', 131.75, 118.65)
trk('+3V3', [(127.96, 129.3), (127.2, 129.3), (126.0, 130.5)], 0.25)
trk('+3V3', [(133.84, 125.8), (134.7, 125.8), (134.8, 125.9), (135.32, 125.9)], 0.25)

# hub exposed pad: 3x3 GND vias (the EP is the hub's main ground)
for dx in (-1.1, 0, 1.1):
    for dy in (-1.1, 0, 1.1):
        via('GND', 130.9 + dx, 127.8 + dy)

# RESET_N (hub pin 26 -> U12) and SDA/NON_REM1 (pin 22 -> R9): boxed in at the hub's south pins, so the
# autorouter leaves them open. Short escape on B.Cu, long run on F.Cu.
trk('/RESET_N', [(129.4,130.74),(129.4,131.5),(129.15,131.75),(129.15,131.95)], 0.2)
via('/RESET_N', 129.15, 131.95)
trk('/RESET_N', [(129.15,131.95),(130.1,132.9),(137.3,132.9),(137.6,132.95)], 0.2, F)
via('/RESET_N', 137.6, 132.95)
trk('/RESET_N', [(137.6,132.95),(138.96,132.95)], 0.2)
trk('/SDA_NR1', [(131.4,130.74),(131.4,131.45),(131.65,131.7),(131.65,131.9)], 0.2)
via('/SDA_NR1', 131.65, 131.9)
trk('/SDA_NR1', [(131.65,131.9),(131.65,131.55),(132.1,131.1),(148.0,131.1),(151.675,127.425)], 0.2, F)
via('/SDA_NR1', 151.675, 127.425)
trk('/CFG_SEL0', [(130.4,130.74),(130.4,131.5),(130.35,131.55),(130.35,131.9)], 0.2)
via('/CFG_SEL0', 130.35, 131.9)
trk('/CFG_SEL0', [(130.35,131.9),(130.95,132.5),(137.0,132.5)], 0.2, F)
trk('/PRTPWR4', [(132.4,130.74),(132.4,131.5),(132.45,131.55),(132.45,131.85)], 0.2)
via('/PRTPWR4', 132.45, 131.85)
trk('/PRTPWR4', [(132.45,131.85),(137.0,131.85)], 0.2, F)
trk('+3V3', [(130.9,130.74),(130.9,131.2),(130.95,131.25),(130.95,133.1),(131.025,133.1)], 0.25)
trk('/SDA_NR1', [(151.675, 127.425), (151.675, 126.2)], 0.2)

# hub pin 11 (GND): tie it inward to the exposed pad, so it cannot be left on an unconnected sliver of pour
trk('GND', [(133.84, 126.3), (132.95, 126.3), (132.55, 126.7), (132.0, 126.7)], 0.2)

pcbnew.SaveBoard(PCB, b)

L = {}
for t in b.GetTracks():
    if t.GetClass() == 'PCB_TRACK' and t.GetLayer() == B:
        L[t.GetNetname()] = L.get(t.GetNetname(), 0) + pcbnew.ToMM(t.GetLength())
for p in ('/DN1_D', '/DN2_D', '/DN3_D', '/DN4_D', '/USB_D'):
    print(p, 'P %.2f M %.2f  P-M %+.2f mm' % (L[p + 'P'], L[p + 'M'], L[p + 'P'] - L[p + 'M']))
