"""prep.py <board.kicad_pcb> <out.dsn> - inner planes + DSN export (board saved in place)."""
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
X0, Y0, X1, Y1 = 100 + E, 100 + E, 159.89 - E, 134.27 - E


def rect(a, c, d, e):
    return [(a, c), (d, c), (d, e), (a, e)]


# plane regions handed to the router are shrunk 0.4 mm at the split lines so its plane vias land well
# inside; finish.py re-creates the full-size planes.
zone('GND', pcbnew.In2_Cu, rect(X0, Y0, X1, Y1))
zone('+5V', pcbnew.In1_Cu, [(X0, Y0), (X1, Y0), (X1, 112.0), (106.0, 112.0), (106.0, 121.2), (X0, 121.2)], 2)
zone('VBUS', pcbnew.In1_Cu, [(104.6, 126.5), (120.1, 126.5), (120.1, 132.8), (122.0, 132.8), (122.0, Y1), (104.6, Y1)], 3)
zone('+3V3', pcbnew.In1_Cu, [(107.2, 113.2), (X1, 113.2), (X1, Y1), (122.8, Y1), (122.8, 132.0), (120.9, 132.0), (120.9, 125.9), (107.2, 125.9)], 1)

# 0.45 mm no-track/no-via strip along the board edge (router has no copper-to-edge rule of its own)
K = 0.45
cu = pcbnew.LSET.AllCuMask(4) if hasattr(pcbnew.LSET, 'AllCuMask') else None
for x0, y0, x1, y1 in [(100, 100, 159.89, 100 + K), (100, 134.27 - K, 159.89, 134.27),
                       (100, 100, 100 + K, 134.27), (159.89 - K, 100, 159.89, 134.27)]:
    ra = pcbnew.ZONE(b)
    ra.SetIsRuleArea(True)
    ra.SetLayerSet(cu)
    ra.SetDoNotAllowTracks(True)
    ra.SetDoNotAllowVias(True)
    ra.SetDoNotAllowPads(False)
    ra.SetDoNotAllowFootprints(False)
    ra.SetDoNotAllowZoneFills(False)
    o = ra.Outline()
    o.NewOutline()
    for x, y in rect(x0, y0, x1, y1):
        o.Append(mm(x), mm(y))
    b.Add(ra)
# no tracks/vias under the USB-C receptacle body (its metal shell sits on the board); GND pour may fill there
ra = pcbnew.ZONE(b)
ra.SetIsRuleArea(True)
ra.SetLayer(pcbnew.B_Cu)
ra.SetDoNotAllowTracks(True)
ra.SetDoNotAllowVias(True)
ra.SetDoNotAllowPads(False)
ra.SetDoNotAllowFootprints(False)
ra.SetDoNotAllowZoneFills(False)
o = ra.Outline()
o.NewOutline()
for x, y in rect(110.2, 128.05, 120.0, 134.27):
    o.Append(mm(x), mm(y))
b.Add(ra)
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
