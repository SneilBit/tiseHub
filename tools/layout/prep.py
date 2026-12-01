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


# In1 = split power plane (+3V3 default, +5V along the top and left, VBUS beside J1); In2 = unbroken ground
# directly under the bottom-side USB pairs. Router versions are shrunk 0.4 mm at the splits; finish.py
# re-creates them full size.
zone('GND', pcbnew.In2_Cu, rect(X0, Y0, X1, Y1))
zone('+5V', pcbnew.In1_Cu, [(X0, Y0), (X1, Y0), (X1, 112.0), (106.0, 112.0), (106.0, 122.0), (109.6, 122.0),
                            (109.6, Y1), (X0, Y1)], 2)
zone('VBUS', pcbnew.In1_Cu, rect(106.8, 112.8, 109.3, 120.8), 3)
zone('+3V3', pcbnew.In1_Cu, [(110.4, 113.2), (X1, 113.2), (X1, Y1), (110.4, Y1)], 1)

# 0.45 mm no-track/no-via strip along the board edge (router has no copper-to-edge rule of its own)
K = 0.50
cu = pcbnew.LSET.AllCuMask(4) if hasattr(pcbnew.LSET, 'AllCuMask') else None


def keepout(layers, pts):
    ra = pcbnew.ZONE(b)
    ra.SetIsRuleArea(True)
    if layers == 'B':
        ra.SetLayer(pcbnew.B_Cu)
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


for x0, y0, x1, y1 in [(100, 100, 159.89, 100 + K), (100, 134.27 - K, 159.89, 134.27),
                       (100, 100, 100 + K, 134.27), (159.89 - K, 100, 159.89, 134.27)]:
    keepout('all', rect(x0, y0, x1, y1))
# no tracks/vias under the USB-C receptacle body (its metal shell sits on the board); GND pour may fill there
keepout('B', rect(100.0, 112.25, 106.1, 122.05))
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
