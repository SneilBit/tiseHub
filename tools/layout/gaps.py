"""gaps.py - the pad-to-pad gaps of one component where no track may run (used by prep2.py and gndvia.py)."""
import pcbnew

SKIP = ('J', 'U1', 'U3', 'U4', 'U5', 'U6', 'U7')   # J: connectors; U1: fine-pitch hub; U3-U7: ESD flow-through parts


def bbox(p, layer):
    r = p.GetBoundingBox()
    return pcbnew.ToMM(r.GetLeft()), pcbnew.ToMM(r.GetTop()), pcbnew.ToMM(r.GetRight()), pcbnew.ToMM(r.GetBottom())


def pad_gaps(f, layer, gmin=0.45, gmax=6.0):
    pads = [p for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.IsOnLayer(layer)]
    bb = [bbox(p, layer) for p in pads]
    out = []
    for i in range(len(pads)):
        for j in range(i + 1, len(pads)):
            a, c = bb[i], bb[j]
            for ax in (0, 1):                        # gap along x (ax=0) or y
                o = 1 - ax
                lo, hi = max(a[o], c[o]), min(a[o + 2], c[o + 2])
                if hi - lo < 0.1:
                    continue
                g0, g1 = (a[ax + 2], c[ax]) if a[ax + 2] <= c[ax] else (c[ax + 2], a[ax])
                if not (gmin <= g1 - g0 <= gmax):
                    continue
                r = (g0, lo, g1, hi) if ax == 0 else (lo, g0, hi, g1)
                if any(k not in (i, j) and bb[k][0] < r[2] and bb[k][2] > r[0] and bb[k][1] < r[3] and bb[k][3] > r[1]
                       for k in range(len(pads))):
                    continue                           # a third pad sits in the gap: not an adjacent pair
                out.append(r)
    return out


def all_gaps(b):
    """[(layer, (x0, y0, x1, y1))] in mm for every checked footprint"""
    out = []
    for f in b.GetFootprints():
        if f.GetReference().startswith(SKIP):
            continue
        layer = pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu
        out += [(layer, r) for r in pad_gaps(f, layer)]
    return out
