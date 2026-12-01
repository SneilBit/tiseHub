"""finish.py <board.kicad_pcb> <in.ses> <out.kicad_pcb>
Import the autorouted session, build all copper zones, add power/GND stitching vias, silkscreen, refill."""
import math
import sys
import pcbnew

PCB, SES, OUT = sys.argv[1:4]
b = pcbnew.LoadBoard(PCB)
mm, T = pcbnew.FromMM, pcbnew.ToMM
print('ses', pcbnew.ImportSpecctraSES(b, SES))
E = 0.3
# the router necks a few segments below the 0.15 mm board minimum at fine-pitch pads: restore the minimum
n = 0
for t in b.GetTracks():
    if t.GetClass() == 'PCB_TRACK' and t.GetWidth() < mm(0.15):
        t.SetWidth(mm(0.15))
        n += 1
print('necked segments widened', n)
X0, Y0, X1, Y1 = 100 + E, 100 + E, 159.89 - E, 134.27 - E
KEEP = []  # removed items must stay referenced, or SWIG frees them under the board
for z in list(b.Zones()):
    if not z.GetIsRuleArea():
        b.Remove(z)
        KEEP.append(z)
Z = {}


def zone(key, n, layer, pts, prio, conn=pcbnew.ZONE_CONNECTION_THERMAL):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(b.FindNet(n))
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(mm(x), mm(y))
    z.SetMinThickness(mm(0.2))
    z.SetLocalClearance(mm(0.25))
    z.SetThermalReliefGap(mm(0.25))
    z.SetThermalReliefSpokeWidth(mm(0.35))
    z.SetPadConnection(conn)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetAssignedPriority(prio)
    b.Add(z)
    Z[key] = z


BOARD = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
SOLID = pcbnew.ZONE_CONNECTION_FULL
# inner layers: In2 unbroken GND (reference for the bottom-side USB pairs), In1 split +3V3 / +5V / VBUS
zone('in2', 'GND', pcbnew.In2_Cu, BOARD, 0, pcbnew.ZONE_CONNECTION_THT_THERMAL)
zone('in1_33', '+3V3', pcbnew.In1_Cu, BOARD, 0, SOLID)
zone('in1_5', '+5V', pcbnew.In1_Cu, [(X0, Y0), (X1, Y0), (X1, 112.4), (106.4, 112.4), (106.4, 121.6), (110.0, 121.6),
                                     (110.0, Y1), (X0, Y1)], 2, SOLID)
zone('in1_vb', 'VBUS', pcbnew.In1_Cu, [(106.8, 112.8), (109.3, 112.8), (109.3, 120.8), (106.8, 120.8)], 3, SOLID)
# outer layers: GND pours; B.Cu also gets the VBUS entry pour (kept out from under J1's shell) and a +5V
# pour feeding the LDO
zone('fgnd', 'GND', pcbnew.F_Cu, BOARD, 0, pcbnew.ZONE_CONNECTION_THT_THERMAL)
zone('bgnd', 'GND', pcbnew.B_Cu, BOARD, 0, pcbnew.ZONE_CONNECTION_THT_THERMAL)
zone('bvb', 'VBUS', pcbnew.B_Cu, [(101.4, 110.3), (106.5, 110.3), (109.15, 112.95), (109.15, 115.15),
                                  (107.2, 115.15), (106.3, 112.2), (101.4, 112.2)], 2, SOLID)
# F.Cu copy of the VBUS path: the In1 strip alone is too narrow (antipads) for the current of J1's south pins
zone('fvb', 'VBUS', pcbnew.F_Cu, [(103.0, 109.8), (107.0, 109.8), (109.45, 112.4), (109.45, 120.2), (107.3, 120.2),
                                  (107.3, 114.2), (105.8, 112.0), (103.0, 112.0)], 2, SOLID)
zone('b5', '+5V', pcbnew.B_Cu, [(X0, 124.6), (106.9, 124.6), (106.9, 131.4), (X0, 131.4)], 2, SOLID)
b.FindFootprintByReference('J1').SetLocalZoneConnection(SOLID)
b.FindFootprintByReference('L1').SetLocalZoneConnection(SOLID)
# connector GND pins can be boxed in by routing (one thermal spoke only); give them a solid connection
for ref in ('J2', 'J3', 'J4', 'J5'):
    next(p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == '4').SetLocalZoneConnection(SOLID)
filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())


def deflated(z, layer, r):
    s = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(layer))
    s.Deflate(mm(r), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.01))
    return s


def holes():
    hs = []
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            hs.append((T(t.GetPosition().x), T(t.GetPosition().y), max(T(t.GetDrillValue()) / 2, 0.15)))
    for f in b.Footprints():
        for p in f.Pads():
            if p.HasHole():
                hs.append((T(p.GetPosition().x), T(p.GetPosition().y), T(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2))
    return hs


def stitch(netname, need, spacing, region, maxn, step=0.4):
    """add 0.6/0.3 vias of netname on a grid inside region where every polygon in `need` (deflated fills) contains them"""
    hs = holes()
    placed = []
    noVia = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    smd = [p.GetEffectiveShape(pcbnew.B_Cu if p.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu)
           for f in b.Footprints() for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]

    def onpad(p):
        return any(sh.Collide(pcbnew.SEG(p, p), mm(0.3 + 0.15)) for sh in smd)
    x0, y0, x1, y1 = region
    y = y0
    while y <= y1:
        x = x0
        while x <= x1:
            p = pcbnew.VECTOR2I(mm(x), mm(y))
            if all(s.Contains(p) for s in need) and not any(z.Outline().Collide(p, mm(0.35)) for z in noVia) and not onpad(p) and \
                    all(math.hypot(x - hx, y - hy) >= hr + 0.15 + 0.25 + 0.05 for hx, hy, hr in hs) and \
                    all(math.hypot(x - px, y - py) >= spacing for px, py in placed):
                v = pcbnew.PCB_VIA(b)
                v.SetPosition(p)
                v.SetViaType(pcbnew.VIATYPE_THROUGH)
                v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                v.SetWidth(mm(0.6))
                v.SetDrill(mm(0.3))
                v.SetNet(b.FindNet(netname))
                b.Add(v)
                placed.append((x, y))
                hs.append((x, y, 0.15))
                if len(placed) >= maxn:
                    return placed
            x += step
        y += step
    return placed


R = 0.3 + 0.25 + 0.05  # via pad radius + zone clearance + margin
fF = deflated(Z['fgnd'], pcbnew.F_Cu, R)
p5 = stitch('+5V', [deflated(Z['b5'], pcbnew.B_Cu, 0.35), deflated(Z['in1_5'], pcbnew.In1_Cu, 0.35), fF],
            0.9, (100.6, 124.8, 106.6, 131.2), 8, 0.3)
filler.Fill(b.Zones())
pg = stitch('GND', [deflated(Z['bgnd'], pcbnew.B_Cu, R), fF], 2.5, (100.8, 100.8, 159.1, 133.5), 400, 0.5)
filler.Fill(b.Zones())
print('stitch vias: +5V %d  GND %d' % (len(p5), len(pg)))


# silkscreen: port numbers and names on the connector side
def silk(txt, x, y, size, rot=0):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(txt)
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(0.15))
    t.SetTextAngle(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))
    t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    b.Add(t)


for d in [d for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetLayer() == pcbnew.F_SilkS]:
    b.Remove(d)
    KEEP.append(d)
for n, x in enumerate((110.4, 125.0, 139.6, 154.2), 1):
    silk(str(n), x, 131.2, 1.5)
silk('tisehub rev2', 132.3, 133.0, 1.0)
silk('USB-C', 103.4, 117.135, 1.0, 90)

# silkscreen: bottom passives keep their reference on B.Fab only (assembly drawing); ICs/connectors keep silk refs
for f in b.Footprints():
    if f.IsFlipped() and f.GetReference() not in ('J1', 'U1'):
        f.Reference().SetVisible(False)

tr = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
vi = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
print('tracks', len(tr), 'vias', len(vi))
pcbnew.SaveBoard(OUT, b)
