"""finish.py <board.kicad_pcb> <in.ses> <out.kicad_pcb>
Import the autorouted session, build all copper zones, add power/GND stitching vias, refill, report."""
import math
import sys
import pcbnew

PCB, SES, OUT = sys.argv[1:4]
b = pcbnew.LoadBoard(PCB)
mm, T = pcbnew.FromMM, pcbnew.ToMM
print('ses', pcbnew.ImportSpecctraSES(b, SES))
E = 0.3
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
# inner layers: In2 solid GND, In1 split +3V3 / +5V / VBUS
zone('in2', 'GND', pcbnew.In2_Cu, BOARD, 0, pcbnew.ZONE_CONNECTION_THT_THERMAL)
zone('in1_33', '+3V3', pcbnew.In1_Cu, BOARD, 0, SOLID)
zone('in1_5', '+5V', pcbnew.In1_Cu, [(X0, Y0), (X1, Y0), (X1, 112.4), (106.4, 112.4), (106.4, 121.6), (X0, 121.6)], 2, SOLID)
zone('in1_vb', 'VBUS', pcbnew.In1_Cu, [(104.2, 126.3), (120.5, 126.3), (120.5, 132.4), (122.4, 132.4), (122.4, Y1), (104.2, Y1)], 3, SOLID)
# outer layers: GND pours, plus a +5V pour on B.Cu down the left column (L1 -> U3 ref, LDO, In1 +5V)
zone('fgnd', 'GND', pcbnew.F_Cu, BOARD, 0, pcbnew.ZONE_CONNECTION_THT_THERMAL)
zone('bgnd', 'GND', pcbnew.B_Cu, BOARD, 0, pcbnew.ZONE_CONNECTION_THT_THERMAL)
zone('b5', '+5V', pcbnew.B_Cu, [(X0, 111.6), (106.0, 111.6), (106.0, 123.4), (105.6, 123.4), (105.6, Y1), (X0, Y1)], 2, SOLID)
b.FindFootprintByReference('J1').SetLocalZoneConnection(SOLID)
b.FindFootprintByReference('L1').SetLocalZoneConnection(SOLID)
# J2/J3 GND pins can be boxed in by routing (one thermal spoke only); give them a solid connection
for ref in ('J2', 'J3'):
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
            if all(s.Contains(p) for s in need) and not any(z.Outline().Contains(p) for z in noVia) and not onpad(p) and \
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
pv = []  # VBUS reaches In1 through the scripted J1 / L1 vias
p5 = stitch('+5V', [deflated(Z['b5'], pcbnew.B_Cu, 0.35), deflated(Z['in1_5'], pcbnew.In1_Cu, 0.35), fF],
            0.9, (100.6, 111.8, 106.2, 120.4), 8, 0.3)
filler.Fill(b.Zones())
pg = stitch('GND', [deflated(Z['bgnd'], pcbnew.B_Cu, R), fF], 2.5, (100.8, 100.8, 159.1, 133.5), 400, 0.5)
filler.Fill(b.Zones())
print('stitch vias: VBUS %d  +5V %d  GND %d' % (len(pv), len(p5), len(pg)))

# silkscreen: bottom passives keep their reference on B.Fab only (assembly drawing); ICs/connectors keep silk refs
for f in b.Footprints():
    if f.IsFlipped() and f.GetReference() not in ('J1', 'U1'):
        f.Reference().SetVisible(False)

tr = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
vi = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
print('tracks', len(tr), 'vias', len(vi))
pcbnew.SaveBoard(OUT, b)
