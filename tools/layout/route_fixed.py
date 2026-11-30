"""route_fixed.py <board.kicad_pcb>  - scripted, locked routes: USB 90-ohm pairs (W0.3/S0.2, pitch 0.5),
crystal, hub analog pins and the decoupling stubs that sit between the pairs. Saved in place."""
import sys
import pcbnew

PCB = sys.argv[1]
b = pcbnew.LoadBoard(PCB)
mm = pcbnew.FromMM
B, F = pcbnew.B_Cu, pcbnew.F_Cu
# remove earlier routing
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
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(x1, y1))
        t.SetEnd(V(x2, y2))
        t.SetWidth(mm(w))
        t.SetLayer(layer)
        t.SetNet(net(n))
        t.SetLocked(True)
        b.Add(t)


def via(n, x, y, d=0.45, drill=0.3):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(F, B)
    v.SetWidth(mm(d))
    v.SetDrill(mm(drill))
    v.SetNet(net(n))
    v.SetLocked(True)
    b.Add(v)


C_, A_ = 0.2, 0.5


def hb(xs, y, h, d, sx=1):
    """bump on a horizontal run starting at xs (travel direction sx), offset d=+-1 in y, depth h"""
    c, a = C_, A_
    pts = [(0, 0), (c, c), (c, h - c), (2 * c, h), (2 * c + a, h), (3 * c + a, h - c), (3 * c + a, c), (4 * c + a, 0)]
    return [(xs + sx * u, y + d * v) for u, v in pts]


def vb(ys, x, h, d, sy=-1):
    """bump on a vertical run starting at ys (travel direction sy), offset d=+-1 in x, depth h"""
    return [(x + d * v, ys + sy * u) for u, v in [(p[0] - 0, p[1]) for p in
            [(0, 0), (C_, C_), (C_, h - C_), (2 * C_, h), (2 * C_ + A_, h), (3 * C_ + A_, h - C_), (3 * C_ + A_, C_), (4 * C_ + A_, 0)]]]


# ---------------- DN1 (hub pins 1/2) -> F.Cu lane -> U4 (pin1 = DM, pin3 = DP)
trk('/DN1_DM', [(126.5, 124.86), (126.5, 124.45), (125.95, 123.9), (125.45, 123.9)])
trk('/DN1_DP', [(127.0, 124.86), (127.0, 124.0), (126.25, 123.25)])
via('/DN1_DM', 125.45, 123.9)
via('/DN1_DP', 126.25, 123.25)
trk('/DN1_DM', [(125.45, 123.9), (113.6, 123.9), (113.6, 116.17)], layer=F)
trk('/DN1_DP', [(126.25, 123.25), (125.0, 123.25), (124.85, 123.4)] + hb(118.3, 123.4, 0.89, -1, -1) + [(114.3, 123.4), (114.3, 118.07)], layer=F)
via('/DN1_DM', 113.6, 116.17)
via('/DN1_DP', 114.3, 118.07)
trk('/DN1_DM', [(113.6, 116.17), (112.34, 116.17)])
trk('/DN1_DP', [(114.3, 118.07), (112.34, 118.07)])

# ---------------- DN2 (pins 3/4) -> U5 (pin1 = DM upper, pin3 = DP lower), straight north
trk('/DN2_DM', [(127.5, 124.86), (127.5, 123.307), (127.0, 122.807), (127.0, 119.6), (126.2, 118.8),
                (126.2, 116.47), (126.5, 116.17), (127.34, 116.17)])
trk('/DN2_DP', [(128.0, 124.86), (128.0, 123.1), (127.5, 122.6), (127.5, 118.07), (127.34, 118.07)])

# ---------------- DN3 (pins 6/7) -> U6 west pins (pin3 = DM upper, pin1 = DP lower)
trk('/DN3_DM', [(129.0, 124.86), (129.0, 123.0), (129.35, 122.65), (129.35, 116.47), (129.65, 116.17), (132.86, 116.17)])
trk('/DN3_DP', [(129.5, 124.86), (129.5, 123.207), (129.85, 122.857)] + vb(121.8, 129.85, 0.8345, 1) + vb(120.1, 129.85, 0.8345, 1) + [(129.85, 118.37), (130.15, 118.07), (132.86, 118.07)])

# ---------------- DN4 (pins 8/9) -> lane east -> U7 west pins (pin3 = DM upper, pin1 = DP lower)
trk('/DN4_DM', [(130.0, 124.86), (130.0, 123.896), (130.446, 123.45), (145.9, 123.45), (146.3, 123.05),
                (146.3, 116.47), (146.6, 116.17), (147.86, 116.17)])
trk('/DN4_DP', [(130.5, 124.86), (130.5, 124.25), (130.8, 123.95)] + hb(136.0, 123.95, 0.8345, 1) + hb(137.8, 123.95, 0.8345, 1) + [(146.254, 123.95), (146.8, 123.404),
                (146.8, 118.37), (147.1, 118.07), (147.86, 118.07)])

# ---------------- upstream, J1 on the bottom edge (pads face north, y 127.67):
# J1 -> (B, west) -> U3 (old J1 area) -> vias -> F.Cu lane east (south of the DN1 lane) -> vias in the
# channel left of hub pins 30/31 (below the crystal lines) -> hub.  U3 channels: pins 1/6 = DM (top), 3/4 = DP.
# J1 fan-out: DP pads B6/A6 joined behind the pin row; DM A7 -> via -> 1 mm F.Cu jumper -> via -> B7
trk('/USB_DP', [(114.35, 127.67), (114.35, 125.8)], w=0.2)
trk('/USB_DP', [(115.35, 127.67), (115.35, 125.8), (114.35, 125.8)], w=0.2)
trk('/USB_DM', [(114.85, 127.67), (114.85, 126.45)], w=0.2)
via('/USB_DM', 114.85, 126.45)
trk('/USB_DM', [(114.85, 126.45), (115.85, 126.45)], w=0.25, layer=F)
via('/USB_DM', 115.85, 126.45)
trk('/USB_DM', [(115.85, 127.67), (115.85, 126.45)], w=0.2)
# pair west to U3 east column (DM top 124.6, GND 125.55, DP bottom 126.5)
trk('/USB_DM', [(115.85, 126.45), (115.85, 125.3), (111.0, 125.3), (110.3, 124.6), (108.54, 124.6)])
trk('/USB_DP', [(114.35, 125.8), (111.0, 125.8), (110.3, 126.5), (108.54, 126.5)])
trk('GND', [(108.54, 125.55), (109.8, 125.55), (110.0, 125.75)], w=0.3)
via('GND', 110.0, 125.75, 0.5, 0.3)
# U3 west column -> vias; +5V reference pin -> stub into the B.Cu +5V pour
trk('/USB_DM', [(106.26, 124.6), (105.3, 124.6)])
trk('/USB_DP', [(106.26, 126.5), (105.3, 126.5)])
trk('+5V', [(106.26, 125.55), (105.25, 125.55)], w=0.3)
via('/USB_DM', 105.3, 124.6)
via('/USB_DP', 105.3, 126.5)
# F.Cu lane (DM north 124.6, DP south 125.1) east, then down to the channel vias
trk('/USB_DM', [(105.3, 124.6), (120.2, 124.6), (122.8, 127.2), (122.8, 128.95)], layer=F)
trk('/USB_DP', [(105.3, 126.5), (106.7, 125.1), (119.993, 125.1), (122.0, 127.107), (122.0, 128.3)], layer=F)
via('/USB_DP', 122.0, 128.3)
via('/USB_DM', 122.8, 128.95)
trk('/USB_DP', [(122.0, 128.3), (125.56, 128.3)])
trk('/USB_DM', [(122.8, 128.95), (122.95, 128.8), (125.56, 128.8)])
# J1 power/CC pins: vias just north of the pin row (the pair runs above them)
trk('VBUS', [(112.65, 127.67), (112.65, 126.55)], w=0.6)
trk('VBUS', [(117.55, 127.67), (117.55, 126.55)], w=0.6)
via('VBUS', 112.65, 126.55, 0.7, 0.35)
via('VBUS', 117.55, 126.55, 0.7, 0.35)
trk('GND', [(111.85, 127.67), (111.85, 127.0), (111.7, 126.55)], w=0.4)
trk('GND', [(118.35, 127.67), (118.35, 127.0), (118.6, 126.55)], w=0.4)
via('GND', 111.7, 126.55, 0.6, 0.3)
via('GND', 118.6, 126.55, 0.6, 0.3)
trk('/CC2', [(113.35, 127.67), (113.35, 126.9), (113.6, 126.45)], w=0.2)
via('/CC2', 113.6, 126.45)
trk('/CC1', [(116.35, 127.67), (116.35, 126.4), (116.6, 126.0)], w=0.2)
via('/CC1', 116.6, 126.0)
# L1 (VBUS -> +5V, all four ports' current): VBUS side to the In1 VBUS plane through three vias
trk('VBUS', [(105.4, 130.99), (105.4, 131.9)], w=0.8)
trk('VBUS', [(104.6, 131.9), (106.2, 131.9)], w=0.8)
for vx in (104.6, 105.4, 106.2):
    via('VBUS', vx, 131.9, 0.6, 0.3)
# R3 (VBUS_DET divider, top) pad 1 -> In1 VBUS plane. No room for a via in the plane notch next to R3, so a thin
# sense track runs north in the gap between the J1 shell keepout and the USB channel vias, then hops on F.Cu to a
# via inside the plane. Scripted so the autorouter can't leave it unrouted (same geometry as the committed board).
trk('VBUS', [(121.4, 133.225), (120.6153, 132.4403), (120.6153, 128.6774), (120.8875, 128.4052)], w=0.15)
via('VBUS', 120.8875, 128.4052, 0.6, 0.3)
trk('VBUS', [(120.8875, 128.4052), (120.8875, 128.3161), (119.4935, 126.9221)], w=0.15, layer=F)
via('VBUS', 119.4935, 126.9221, 0.6, 0.3)

# ---------------- crystal (no vias) and hub analog pins; west pins fan out north, crystal NW of the hub
trk('/XTALIN', [(125.56, 127.3), (121.1, 127.3), (120.6, 126.8), (120.6, 120.6)], w=0.2)         # -> C16 pad 1
trk('/XTALIN', [(120.6, 122.3), (119.15, 122.3)], w=0.2)                                         # -> Y1 pin 1
trk('/XTALOUT', [(125.56, 127.8), (120.6, 127.8), (120.1, 127.3), (120.1, 125.9), (119.7, 125.5),
                 (117.45, 125.5), (117.45, 124.5), (115.6, 124.5)], w=0.2)                       # Y1 pin 3, C17
trk('+3V3', [(125.56, 125.8), (125.0, 125.8), (124.6, 125.4), (124.6, 123.47)], w=0.25)          # pin36 -> C6
trk('/RBIAS', [(125.56, 126.3), (123.5, 126.3), (123.0, 125.8), (123.0, 123.72)], w=0.25)        # pin35 -> R5
trk('/PLLFILT', [(125.56, 126.8), (121.9, 126.8), (121.4, 126.3), (121.4, 123.67)], w=0.25)      # pin34 -> C15
trk('+3V3', [(128.5, 124.86), (128.5, 122.4), (128.425, 122.325), (128.425, 121.775)], w=0.25)  # pin5 -> C7
trk('GND', [(128.425, 120.225), (128.425, 119.15)], w=0.3)
via('GND', 128.425, 119.15, 0.5, 0.3)
trk('+3V3', [(125.56, 129.3), (124.13, 129.3), (123.6, 129.83)], w=0.25)                       # pin29 -> C11
trk('+3V3', [(131.44, 125.8), (132.3, 125.8), (132.4, 125.9), (132.925, 125.9)], w=0.25)       # pin10 -> C8

# hub exposed pad: 3x3 tented GND vias (the EP is the hub's main ground)
for dx in (-1.1, 0, 1.1):
    for dy in (-1.1, 0, 1.1):
        via('GND', 128.5 + dx, 127.8 + dy, 0.5, 0.3)

pcbnew.SaveBoard(PCB, b)

# pair length report
L = {}
for t in b.GetTracks():
    if t.GetClass() == 'PCB_TRACK':
        L[t.GetNetname()] = L.get(t.GetNetname(), 0) + pcbnew.ToMM(t.GetLength())
for p in ('/DN1_D', '/DN2_D', '/DN3_D', '/DN4_D', '/USB_D'):
    print(p, 'P %.2f M %.2f skew %.2f mm' % (L[p + 'P'], L[p + 'M'], abs(L[p + 'P'] - L[p + 'M'])))
