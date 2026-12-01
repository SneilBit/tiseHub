"""verify.py <board> - checks DRC does not make: reference plane under the USB pairs, via rings, power widths."""
import sys
from collections import defaultdict
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
T = pcbnew.ToMM
usb = lambda n: n.startswith('/USB_D') or (n.startswith('/DN') and '_D' in n)
gnd = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == 'GND' and z.IsOnLayer(pcbnew.In2_Cu)]
miss = defaultdict(int)
tot = 0
ring = 9.0
narrow = defaultdict(float)
layers = defaultdict(set)
nvia = defaultdict(int)
for t in b.GetTracks():
    n = t.GetNetname()
    if t.GetClass() == 'PCB_VIA':
        ring = min(ring, T(t.GetWidth(pcbnew.F_Cu) - t.GetDrillValue()) / 2)
        if usb(n):
            nvia[n] += 1
        continue
    if usb(n):
        layers[n].add(b.GetLayerName(t.GetLayer()))
        a, c = t.GetStart(), t.GetEnd()
        steps = max(1, int(T(t.GetLength()) / 0.05))
        for i in range(steps + 1):
            p = pcbnew.VECTOR2I(a.x + (c.x - a.x) * i // steps, a.y + (c.y - a.y) * i // steps)
            tot += 1
            if not any(z.GetFilledPolysList(pcbnew.In2_Cu).Collide(p) for z in gnd):
                miss[(n, round(T(p.x), 1), round(T(p.y), 1))] += 1
    if n in ('VBUS', '+5V', '+3V3') or n.startswith('/5VP'):
        w = round(T(t.GetWidth()), 3)
        if w < 0.3:
            narrow[(n, w)] += T(t.GetLength())
print('min via annular ring %.3f mm' % ring)
print('USB track samples %d, without In2 ground below: %d %s' % (tot, len(miss), sorted(miss)[:20]))
print('USB layers', {n: sorted(v) for n, v in layers.items() if len(v) > 1}, 'USB vias', dict(nvia))
print('power segments under 0.3 mm (net, width): total length')
for k, v in sorted(narrow.items()):
    print('  ', k, round(v, 2))
