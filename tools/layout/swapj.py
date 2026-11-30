"""swapj.py <in.kicad_pcb> <out.kicad_pcb> [B] - J2..J5 -> vertical RM1092 (legs cut, pogo face up), same pad positions.
Top side by default (B = bottom). Keeps nets and per-pad zone connections, refills zones, reports courtyard clashes."""
import sys, pcbnew
IN, OUT = sys.argv[1:3]
BOTTOM = len(sys.argv) > 3 and sys.argv[3] == 'B'
b = pcbnew.LoadBoard(IN)
KEEP0 = []
# U3's +5V reference pin is fed by the B.Cu +5V pour directly; drop its single-layer via if present
for t in list(b.GetTracks()):
    if t.GetClass() == 'PCB_VIA' and t.GetNetname() == '+5V' and             abs(pcbnew.ToMM(t.GetPosition().x) - 105.25) < 0.01 and abs(pcbnew.ToMM(t.GetPosition().y) - 125.55) < 0.01:
        b.Remove(t); KEEP0.append(t)
        print('removed dangling +5V via')
KEEP = []
LIB = r'C:\Users\Sensio\Documents\KiCad\tisehub\tisehub.pretty'
for ref in ('J2', 'J3', 'J4', 'J5'):
    old = b.FindFootprintByReference(ref)
    pos, rot = old.GetPosition(), old.GetOrientationDegrees()
    nets = {p.GetNumber(): p.GetNet() for p in old.Pads()}
    zc = {p.GetNumber(): p.GetLocalZoneConnection() for p in old.Pads()}
    fzc = old.GetLocalZoneConnection()
    new = pcbnew.FootprintLoad(LIB, 'RM1092_4P_MAG_VERT')
    new.SetFPIDAsString('tisehub:RM1092_4P_MAG_VERT') if hasattr(new,'SetFPIDAsString') else new.SetFPID(pcbnew.LIB_ID('tisehub', 'RM1092_4P_MAG_VERT'))
    new.SetReference(ref); new.SetValue(old.GetValue())
    new.SetField('MPN', 'RM-1092-A04-11')  # base board lost it in an earlier swap
    for k, v in old.GetFieldsText().items():
        if k not in ('Reference', 'Value', 'Footprint') and v:
            new.SetField(k, v)
    new.SetPath(old.GetPath()); new.SetSheetname(old.GetSheetname()); new.SetSheetfile(old.GetSheetfile())
    b.Add(new)
    new.SetPosition(pos); new.SetOrientationDegrees(rot)
    if BOTTOM:
        new.Flip(pos, pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        new.SetOrientationDegrees(rot)
    new.SetLocalZoneConnection(fzc)
    for p in new.Pads():
        p.SetNet(nets[p.GetNumber()])
        p.SetLocalZoneConnection(zc[p.GetNumber()])
    oldpads = sorted((round(pcbnew.ToMM(p.GetPosition().x),3), round(pcbnew.ToMM(p.GetPosition().y),3), p.GetNumber()) for p in old.Pads())
    newpads = sorted((round(pcbnew.ToMM(p.GetPosition().x),3), round(pcbnew.ToMM(p.GetPosition().y),3), p.GetNumber()) for p in new.Pads())
    print(ref, 'pads match' if oldpads == newpads else ('MISMATCH', oldpads, newpads))
    b.Remove(old); KEEP.append(old)
fps = list(b.Footprints())
for j in ('J2', 'J3', 'J4', 'J5'):
    a = b.FindFootprintByReference(j); L = pcbnew.B_CrtYd if BOTTOM else pcbnew.F_CrtYd
    ca = a.GetCourtyard(L)
    bb = ca.BBox(); print(j, 'courtyard', [round(pcbnew.ToMM(v),2) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())])
    hits = []
    for c in fps:
        if c.GetReference() == j or c.IsFlipped() != BOTTOM: continue
        cc = c.GetCourtyard(L)
        if not cc.OutlineCount(): continue
        i = pcbnew.SHAPE_POLY_SET(ca); i.BooleanIntersection(cc)
        if i.Area() > 0: hits.append(c.GetReference())
    print('   clashes:', ' '.join(sorted(hits)))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(OUT, b)
