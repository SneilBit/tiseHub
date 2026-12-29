"""prep2.py <board.kicad_pcb> <out.dsn> - GND planes on In1 and In2, keep-outs (board edge, J1 shell, and the gaps
between the pads of one component), DSN export (board saved in place)."""
import os
import sys
import pcbnew

PCB, DSN = sys.argv[1:3]
b = pcbnew.LoadBoard(PCB)
mm = pcbnew.FromMM
b.SetCopperLayerCount(4)
b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
b.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
KEEP = []
for z in list(b.Zones()):
    b.Remove(z)
    KEEP.append(z)


def zone(net, layer, pts, prio=0):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(b.FindNet(net))
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(mm(x), mm(y))
    z.SetMinThickness(mm(0.2))
    z.SetLocalClearance(mm(0.25))
    z.SetThermalReliefGap(mm(0.25))
    z.SetThermalReliefSpokeWidth(mm(0.35))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetAssignedPriority(prio)
    z.SetIsFilled(False)
    b.Add(z)
    return z


E = 0.3  # inset from edge
X0, Y0, X1, Y1 = 100 + E, 100 + E, 170.49 - E, 134.27 - E


def rect(a, c, d, e):
    return [(a, c), (d, c), (d, e), (a, e)]


# In1 and In2 are both unbroken GND planes (power is routed as tracks on the outer layers)
zone('GND', pcbnew.In1_Cu, rect(X0, Y0, X1, Y1))
zone('GND', pcbnew.In2_Cu, rect(X0, Y0, X1, Y1))

# 0.45 mm no-track/no-via strip along the board edge (router has no copper-to-edge rule of its own)
import os
K = float(os.environ.get('EDGE_K', '0.50'))
cu = pcbnew.LSET.AllCuMask(4) if hasattr(pcbnew.LSET, 'AllCuMask') else None


def keepout(layers, pts):
    ra = pcbnew.ZONE(b)
    ra.SetIsRuleArea(True)
    if layers == 'B':
        ra.SetLayer(pcbnew.B_Cu)
    elif layers == 'F':
        ra.SetLayer(pcbnew.F_Cu)
    else:
        ra.SetLayerSet(cu)
    ra.SetDoNotAllowTracks(True)
    ra.SetDoNotAllowVias(True)
    ra.SetDoNotAllowPads(False)
    ra.SetDoNotAllowFootprints(False)
    ra.SetDoNotAllowZoneFills(False)
    o = ra.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(mm(x), mm(y))
    b.Add(ra)


for x0, y0, x1, y1 in [(100, 100, 170.49, 100 + K), (100, 134.27 - K, 170.49, 134.27),
                       (100, 100, 100 + K, 134.27), (170.49 - K, 100, 170.49, 134.27)]:
    keepout('all', rect(x0, y0, x1, y1))
# no tracks/vias under the USB-C receptacle body (its metal shell sits on the board); GND pour may fill there
keepout('B', rect(100.0, 123.0, 106.1, 132.8))
# no track between the pads of one component: keep-out (tracks and vias) over each pad-to-pad gap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gaps
ngap = 0
for layer, (x0, y0, x1, y1) in gaps.all_gaps(b):
    keepout('B' if layer == pcbnew.B_Cu else 'F', rect(x0, y0, x1, y1))
    ngap += 1
for _r in ('J2', 'J3', 'J4', 'J5'):     # no track or via between the pins of the magnetic connectors, any layer
    _f = b.FindFootprintByReference(_r)
    _p = sorted([(pcbnew.ToMM(q.GetPosition().x), pcbnew.ToMM(q.GetPosition().y), pcbnew.ToMM(q.GetSize().x) / 2) for q in _f.Pads()], key=lambda v: v[1])
    for _a, _c in zip(_p, _p[1:]):
        keepout('all', rect(_a[0] - 1.3, _a[1] + _a[2], _a[0] + 1.3, _c[1] - _c[2]))
        ngap += 1
for _r in ('FID1', 'FID2', 'FID3'):     # clear copper-free zone around each fiducial
    _q = b.FindFootprintByReference(_r).GetPosition()
    keepout('all', rect(pcbnew.ToMM(_q.x) - 1.4, pcbnew.ToMM(_q.y) - 1.4, pcbnew.ToMM(_q.x) + 1.4, pcbnew.ToMM(_q.y) + 1.4))
    ngap += 1
print('pad-gap keep-outs', ngap)
filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())
pcbnew.SaveBoard(PCB, b)
print('dsn', pcbnew.ExportSpecctraDSN(b, DSN))
# tell the router not to drop vias onto SMD pads (no via-in-pad: unfilled vias wick solder)
d = open(DSN, encoding='utf-8').read()
NL = chr(10)
assert d.count('  (structure' + NL) == 1
d = d.replace('  (structure' + NL, '  (structure' + NL + '    (control (via_at_smd off))' + NL, 1)
open(DSN, 'w', encoding='utf-8').write(d)
