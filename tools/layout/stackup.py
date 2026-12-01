"""stackup.py <board.kicad_pcb> - write the 4-layer 1.6 mm stack-up into the board file (JLC04161H-7628 values).
A 0.3 mm trace with 0.2 mm gap on an outer layer over the 0.21 mm prepreg is about 90 ohm differential
(calculated estimate; confirm with the fab's impedance calculator when ordering)."""
import sys

p = sys.argv[1]
s = open(p, encoding='utf-8').read()


def layer(name, kind, thickness=None, extra=''):
    t = '\n\t\t\t\t(thickness %s)' % thickness if thickness is not None else ''
    return '\t\t\t(layer "%s"\n\t\t\t\t(type "%s")%s%s\n\t\t\t)\n' % (name, kind, t, extra)


def diel(n, kind, thickness, er):
    return layer('dielectric %d' % n, kind, thickness,
                 '\n\t\t\t\t(material "FR4")\n\t\t\t\t(epsilon_r %s)\n\t\t\t\t(loss_tangent 0.02)' % er)


block = ('\t\t(stackup\n'
         + layer('F.SilkS', 'Top Silk Screen') + layer('F.Paste', 'Top Solder Paste')
         + layer('F.Mask', 'Top Solder Mask', 0.01)
         + layer('F.Cu', 'copper', 0.035) + diel(1, 'prepreg', 0.2104, 4.4)
         + layer('In1.Cu', 'copper', 0.0152) + diel(2, 'core', 1.065, 4.6)
         + layer('In2.Cu', 'copper', 0.0152) + diel(3, 'prepreg', 0.2104, 4.4)
         + layer('B.Cu', 'copper', 0.035) + layer('B.Mask', 'Bottom Solder Mask', 0.01)
         + layer('B.Paste', 'Bottom Solder Paste') + layer('B.SilkS', 'Bottom Silk Screen')
         + '\t\t\t(copper_finish "ENIG")\n\t\t\t(dielectric_constraints yes)\n\t\t)\n')
if '(stackup' not in s:
    assert s.count('\t(setup\n') == 1
    open(p, 'w', encoding='utf-8', newline='\n').write(s.replace('\t(setup\n', '\t(setup\n' + block, 1))
    print('stackup written')
else:
    print('stackup already present')
