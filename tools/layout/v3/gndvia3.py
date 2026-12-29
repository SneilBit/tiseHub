"""gndvia.py <board.kicad_pcb> - every SMD ground pad gets its own via straight down to the In1/In2 ground planes:
a short locked stub from the pad centre, out of the component and never across a pad-to-pad gap, ending in a 0.6/0.3 via.
Pads that already have a ground track or via (scripted J1 / U3 / hub pads) are skipped. Run after route_fixed2.py."""
import math
import os
import sys
import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gaps

PCB = sys.argv[1]
b = pcbnew.LoadBoard(PCB)
mm, T = pcbnew.FromMM, pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
GND = b.FindNet("GND").GetNetCode()
STUB, VD, VH = 0.25, 0.6, 0.3
CLR = 0.2           # keep this far from other nets' copper
EDGE = 0.5 + VD / 2 + 0.05
bb = b.GetBoardEdgesBoundingBox()
X0, Y0, X1, Y1 = T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())
gapbox = gaps.all_gaps(b)
shell = (100.0, 123.0, 106.1, 132.8)            # no tracks/vias on B.Cu under J1's shell

pads = [(f, p) for f in b.GetFootprints() for p in f.Pads()]
tracks = [t for t in b.GetTracks()]


def layer_of(f):
    return pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu


def seg_hits_rect(x0, y0, x1, y1, r, pad=0.0):
    """does the segment (with half-width pad) touch rect r?"""
    rx0, ry0, rx1, ry1 = r[0] - pad, r[1] - pad, r[2] + pad, r[3] + pad
    n = 24
    return any(rx0 < x0 + (x1 - x0) * i / n < rx1 and ry0 < y0 + (y1 - y0) * i / n < ry1 for i in range(n + 1))


def free(x0, y0, x1, y1, layer, own):
    """stub (x0,y0)-(x1,y1) on `layer` plus a via at its end: clear of everything else?"""
    st = pcbnew.PCB_TRACK(b)
    st.SetStart(V(x0, y0)); st.SetEnd(V(x1, y1)); st.SetWidth(mm(STUB)); st.SetLayer(layer)
    ssh = st.GetEffectiveShape(layer)
    vt = pcbnew.PCB_TRACK(b)
    vt.SetStart(V(x1, y1)); vt.SetEnd(V(x1, y1)); vt.SetWidth(mm(VD)); vt.SetLayer(layer)
    vsh = vt.GetEffectiveShape(layer)
    if not (X0 + EDGE < x1 < X1 - EDGE and Y0 + EDGE < y1 < Y1 - EDGE):
        return False
    if layer == pcbnew.B_Cu and seg_hits_rect(x0, y0, x1, y1, shell, VD / 2):
        return False
    for g in gapbox:
        if g[0] == layer and seg_hits_rect(x0, y0, x1, y1, g[1], STUB / 2 + 0.02):
            return False
    for f, p in pads:
        if p is own:
            continue
        gnd = p.GetNetCode() == GND
        c = 0.12 if gnd else CLR
        # the via goes through every layer: hole clearance for through pads, copper clearance on the stub layer
        if p.IsOnLayer(layer) and (ssh.Collide(p.GetEffectiveShape(layer), mm(c)) or vsh.Collide(p.GetEffectiveShape(layer), mm(c))):
            return False
        if p.HasHole():
            ps = p.GetEffectiveShape(layer if p.IsOnLayer(layer) else pcbnew.F_Cu)
            if vsh.Collide(ps, mm(0.3)):
                return False
    for t in tracks:
        if t.GetClass() == 'PCB_VIA' and math.hypot(T(t.GetPosition().x) - x1, T(t.GetPosition().y) - y1) < 0.75:
            return False                                    # hole-to-hole and copper room, any net
        if t.GetClass() != 'PCB_VIA' and t.GetNetCode() != GND:
            for L2 in (pcbnew.F_Cu, pcbnew.B_Cu):           # the via is on both layers
                if t.IsOnLayer(L2):
                    vt2 = pcbnew.PCB_TRACK(b)
                    vt2.SetStart(V(x1, y1)); vt2.SetEnd(V(x1, y1)); vt2.SetWidth(mm(VD)); vt2.SetLayer(L2)
                    if vt2.GetEffectiveShape(L2).Collide(t.GetEffectiveShape(L2), mm(CLR)):
                        return False
        if t.GetNetCode() == GND:
            continue
        if t.GetClass() == 'PCB_VIA':
            if math.hypot(T(t.GetPosition().x) - x1, T(t.GetPosition().y) - y1) < VD / 2 + 0.3 + CLR:
                return False
            if ssh.Collide(t.GetEffectiveShape(layer), mm(CLR)):
                return False
        elif t.IsOnLayer(layer) and (ssh.Collide(t.GetEffectiveShape(layer), mm(CLR)) or vsh.Collide(t.GetEffectiveShape(layer), mm(CLR))):
            return False
        elif not t.IsOnLayer(layer) and t.GetClass() != 'PCB_VIA':
            continue
    return True


def has_ground(p, layer):
    sh = p.GetEffectiveShape(layer)
    for t in tracks:
        if t.GetNetCode() == GND and (t.GetClass() == 'PCB_VIA' or t.IsOnLayer(layer)):
            if sh.Collide(t.GetEffectiveShape(layer if t.GetClass() != 'PCB_VIA' else layer), 0):
                return True
    return False


placed = skipped = 0
failed = []
for f, p in pads:
    if p.GetNetCode() != GND or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
        continue
    layer = layer_of(f) if p.IsOnLayer(layer_of(f)) else (pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu)
    ref = f.GetReference()
    if ref.startswith('J') or ref == 'U1' or T(p.GetPosition().x) > float(os.environ.get('GND_XMAX', '1e9')) or has_ground(p, layer):
        skipped += 1
        continue
    c = p.GetPosition()
    cx, cy = T(c.x), T(c.y)
    fb = f.GetBoundingBox(False)
    fx, fy = T(fb.GetCenter().x), T(fb.GetCenter().y)
    # candidate directions, outward first
    out = math.atan2(cy - fy, cx - fx)
    cand = []
    for k in range(8):
        a = k * math.pi / 4
        d = abs(math.remainder(a - out, 2 * math.pi))
        cand.append((d, a))
    cand.sort()
    pb = p.GetBoundingBox()
    hw, hh = T(pb.GetWidth()) / 2, T(pb.GetHeight()) / 2
    ok = False
    for L in (0.3, 0.5, 0.8, 1.1, 1.5, 2.0, 2.6):
        for d, a in cand:
            ext = min(hw / max(abs(math.cos(a)), 1e-6), hh / max(abs(math.sin(a)), 1e-6))   # pad edge along a
            r = ext + VD / 2 + L * 0.0 + 0.2 + L
            x1, y1 = cx + math.cos(a) * r, cy + math.sin(a) * r
            if free(cx, cy, x1, y1, layer, p):
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(c); t.SetEnd(V(x1, y1)); t.SetWidth(mm(STUB)); t.SetLayer(layer); t.SetNet(b.FindNet("GND"))
                b.Add(t); tracks.append(t)
                v = pcbnew.PCB_VIA(b)
                v.SetPosition(V(x1, y1)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                v.SetWidth(mm(VD)); v.SetDrill(mm(VH)); v.SetNet(b.FindNet("GND"))
                b.Add(v); tracks.append(v)
                ok = True
                break
        if ok:
            break
    if ok:
        placed += 1
    else:
        failed.append((ref, p.GetNumber()))
pcbnew.SaveBoard(PCB, b)
print('GND pads: via placed %d, already grounded %d, no room (left to the router) %s' % (placed, skipped, failed))
