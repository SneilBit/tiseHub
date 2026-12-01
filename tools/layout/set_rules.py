"""set_rules.py <project.kicad_pro> - net classes, patterns and board minimums.
Every via is 0.6/0.3 mm (0.15 mm annular ring, above the 5 mil guideline)."""
import json
import sys

p = sys.argv[1]
d = json.load(open(p))
ns = d['net_settings']
base = dict(ns['classes'][0])
base.update(name='Default', track_width=0.2, clearance=0.15, via_diameter=0.6, via_drill=0.3, priority=2147483647)


def cls(name, tw, cl, vd, vdr, prio, **kw):
    c = dict(base)
    c.update(name=name, track_width=tw, clearance=cl, via_diameter=vd, via_drill=vdr, priority=prio, **kw)
    return c


ns['classes'] = [base,
                 cls('USB90', 0.3, 0.15, 0.6, 0.3, 1, diff_pair_width=0.3, diff_pair_gap=0.2),
                 cls('VBUS', 0.6, 0.2, 0.6, 0.3, 2),
                 cls('P5V', 0.5, 0.2, 0.6, 0.3, 3),
                 cls('PORT', 0.5, 0.2, 0.6, 0.3, 4),
                 cls('P3V3', 0.3, 0.15, 0.6, 0.3, 5),
                 cls('GND', 0.3, 0.15, 0.6, 0.3, 6)]
ns['netclass_patterns'] = [{'netclass': 'USB90', 'pattern': '/USB_D*'}, {'netclass': 'USB90', 'pattern': '/DN?_D*'},
                           {'netclass': 'VBUS', 'pattern': 'VBUS'}, {'netclass': 'P5V', 'pattern': '+5V'},
                           {'netclass': 'PORT', 'pattern': '/5VP*'}, {'netclass': 'P3V3', 'pattern': '+3V3'},
                           {'netclass': 'GND', 'pattern': 'GND'}]
ds = d['board']['design_settings']
ds['rules'].update(min_track_width=0.15, min_via_diameter=0.55, min_via_annular_width=0.127, min_clearance=0.12,
                   min_copper_edge_clearance=0.5, min_hole_clearance=0.25, min_hole_to_hole=0.25,
                   min_through_hole_diameter=0.3, min_text_height=0.8, min_text_thickness=0.1)
json.dump(d, open(p, 'w'), indent=2)
print('rules set')
