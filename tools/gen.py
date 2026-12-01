"""Generate the tisehub KiCad project (schematic, symbol lib, RM1092 footprint)."""
import math
import os
import shutil
import sys
import uuid as _uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])) if len(sys.argv) < 3 else sys.argv[2])
from sexp import parse, find, dump, Q, q  # noqa: E402

OUT = sys.argv[1]
KSYM = "C:/Program Files/KiCad/10.0/share/kicad/symbols/"
PROJECT = "tisehub"
STEP_SRC = "C:/Users/Sensio/Downloads/Charger_male_CM.step"

_ns = _uuid.UUID("6f15caf8-7318-447b-bccc-61e9bc605e90")
_cnt = [0]


def uid():
    _cnt[0] += 1
    return str(_uuid.uuid5(_ns, "tisehub-%d" % _cnt[0]))


ROOT = uid()

# ---------------------------------------------------------------- custom symbols
CUSTOM_LIB = r'''
(kicad_symbol_lib (version 20241209) (generator "tisehub_gen") (generator_version "1.0")
 (symbol "MIC2099-1YMT" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
  (property "Reference" "U" (at -7.62 7.62 0) (effects (font (size 1.27 1.27)) (justify left)))
  (property "Value" "MIC2099-1YMT" (at 0 -15.24 0) (effects (font (size 1.27 1.27))))
  (property "Footprint" "Package_DFN_QFN:MLF-6-1EP_1.6x1.6mm_P0.5mm_EP0.5x1.26mm" (at 0 -17.78 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Datasheet" "https://ww1.microchip.com/downloads/en/DeviceDoc/mic2099.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Description" "USB power distribution switch, adjustable current limit 0.1-1.1A, active-high enable, 6-pin 1.6x1.6mm TMLF" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (symbol "MIC2099-1YMT_0_1"
   (rectangle (start -7.62 5.08) (end 7.62 -10.16) (stroke (width 0.254) (type default)) (fill (type background))))
  (symbol "MIC2099-1YMT_1_1"
   (pin power_in line (at -10.16 2.54 0) (length 2.54) (name "VIN" (effects (font (size 1.27 1.27)))) (number "6" (effects (font (size 1.27 1.27)))))
   (pin input line (at -10.16 -2.54 0) (length 2.54) (name "EN" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27)))))
   (pin power_out line (at 10.16 2.54 180) (length 2.54) (name "VOUT" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
   (pin open_collector line (at 10.16 0 180) (length 2.54) (name "~{FAULT}" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
   (pin passive line (at 10.16 -2.54 180) (length 2.54) (name "ILIMIT" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
   (pin power_in line (at -2.54 -12.7 90) (length 2.54) (name "GND" (effects (font (size 1.27 1.27)))) (number "5" (effects (font (size 1.27 1.27)))))
   (pin passive line (at 2.54 -12.7 90) (length 2.54) (name "EP" (effects (font (size 1.27 1.27)))) (number "7" (effects (font (size 1.27 1.27))))))
  (embedded_fonts no))
 (symbol "RM-1092_4P" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
  (property "Reference" "J" (at 0 7.62 0) (effects (font (size 1.27 1.27))))
  (property "Value" "RM-1092-A04-11" (at 0 -7.62 0) (effects (font (size 1.27 1.27))))
  (property "Footprint" "tisehub:RM1092_4P_MAG_VERT" (at 0 -10.16 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Datasheet" "https://www.xtpogopin.com/magnetic-connector/4-pin-magnetic-connector/magnetic-pin-connector.html" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Description" "4-pin magnetic pogo connector, male, right-angle THT, 2.2mm pitch" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (symbol "RM-1092_4P_0_1"
   (rectangle (start -2.54 6.35) (end 5.08 -6.35) (stroke (width 0.254) (type default)) (fill (type background))))
  (symbol "RM-1092_4P_1_1"
   (pin passive line (at -5.08 3.81 0) (length 2.54) (name "VBUS" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
   (pin passive line (at -5.08 1.27 0) (length 2.54) (name "D-" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
   (pin passive line (at -5.08 -1.27 0) (length 2.54) (name "D+" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
   (pin passive line (at -5.08 -3.81 0) (length 2.54) (name "GND" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27))))))
  (embedded_fonts no))
)
'''
custom = {s[1]: s for s in find(parse(CUSTOM_LIB)[0], 'symbol')}

# ---------------------------------------------------------------- library loading
_libcache = {}


def libsym(lib_id):
    lib, name = lib_id.split(':')
    if lib == 'tisehub':
        s = custom[name]
    else:
        if lib not in _libcache:
            t = parse(open(KSYM + lib + '.kicad_sym', encoding='utf-8').read())[0]
            _libcache[lib] = {s[1]: s for s in find(t, 'symbol')}
        syms = _libcache[lib]
        s = syms[name]
        ext = find(s, 'extends')
        if ext:  # flatten derived symbol
            base = syms[ext[0][1]]
            props = find(s, 'property')
            new = [x for x in base if not (isinstance(x, list) and x[0] == 'property')]
            new[1] = Q(name)
            out = []
            for x in new:
                if isinstance(x, list) and x[0] == 'symbol':
                    x = [x[0], Q(x[1].replace(base[1], name, 1))] + x[2:]
                out.append(x)
            # properties go right after the flags, before units
            idx = next(i for i, x in enumerate(out) if isinstance(x, list) and x[0] == 'symbol')
            s = out[:idx] + props + out[idx:]
    return s


def embed(lib_id):
    s = libsym(lib_id)
    return ['symbol', Q(lib_id)] + s[2:]


def pins_of(lib_id):
    s = libsym(lib_id)
    res = []
    for u in find(s, 'symbol'):
        for p in find(u, 'pin'):
            at = find(p, 'at')[0]
            res.append(dict(num=find(p, 'number')[0][1], name=find(p, 'name')[0][1], type=p[1],
                            x=float(at[1]), y=float(at[2]), a=float(at[3])))
    return res


# ---------------------------------------------------------------- schematic items
items = []
used_libs = []
pwr_n = [0]
POWER_NETS = {'GND': 'power:GND', '+3V3': 'power:+3V3', '+5V': 'power:+5V', 'VBUS': 'power:VBUS'}


def use(lib_id):
    if lib_id not in used_libs:
        used_libs.append(lib_id)


def r(v):
    return round(v, 4)


def xform(px, py, sx, sy, rot):
    u, v = px, -py
    t = math.radians(rot)
    return r(sx + u * math.cos(t) + v * math.sin(t)), r(sy - u * math.sin(t) + v * math.cos(t))


def dir_screen(a_lib, rot):
    # outward direction = pin angle + 180 in lib frame (y up)
    a = math.radians(a_lib + 180)
    u, v = math.cos(a), -math.sin(a)
    t = math.radians(rot)
    return round(u * math.cos(t) + v * math.sin(t)), round(-u * math.sin(t) + v * math.cos(t))


def prop(name, val, x, y, hide=False, ang=0, justify=None):
    eff = ['effects', ['font', ['size', '1.27', '1.27']]]
    if justify:
        eff.append(['justify', justify])
    if hide:
        eff.append(['hide', 'yes'])
    return ['property', Q(name), Q(val), ['at', r(x), r(y), ang], eff]


def symbol_inst(lib_id, ref, value, x, y, rot=0, footprint=None, extra=None, ref_at=None, val_at=None, hide_val=False):
    use(lib_id)
    s = libsym(lib_id)
    lp = {p[1]: p[2] for p in find(s, 'property')}
    fp = footprint if footprint is not None else lp.get('Footprint', '')
    is_pwr = ref.startswith('#')
    ra = ref_at or (x + 3.81, y - 1.27)
    va = val_at or (x + 3.81, y + 1.27)
    node = ['symbol', ['lib_id', Q(lib_id)], ['at', r(x), r(y), rot], ['unit', 1],
            ['exclude_from_sim', 'no'], ['in_bom', 'no' if is_pwr else 'yes'], ['on_board', 'no' if is_pwr else 'yes'],
            ['dnp', 'no'], ['uuid', Q(uid())],
            prop('Reference', ref, *ra, hide=is_pwr, justify=None if is_pwr else 'left'),
            prop('Value', value, *va, hide=hide_val, justify=None if is_pwr else 'left'),
            prop('Footprint', fp, x, y, hide=True),
            prop('Datasheet', lp.get('Datasheet', '~'), x, y, hide=True),
            prop('Description', lp.get('Description', ''), x, y, hide=True)]
    for k, v in (extra or {}).items():
        node.append(prop(k, v, x, y, hide=True))
    for p in pins_of(lib_id):
        node.append(['pin', Q(p['num']), ['uuid', Q(uid())]])
    node.append(['instances', ['project', Q(PROJECT), ['path', Q('/' + ROOT), ['reference', Q(ref)], ['unit', 1]]]])
    items.append(node)


def wire(x1, y1, x2, y2):
    items.append(['wire', ['pts', ['xy', r(x1), r(y1)], ['xy', r(x2), r(y2)]],
                  ['stroke', ['width', 0], ['type', 'default']], ['uuid', Q(uid())]])


def label(net, x, y, d):
    ang = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[d]
    just = 'left bottom' if ang in (0, 90) else 'right bottom'
    items.append(['label', Q(net), ['at', r(x), r(y), ang],
                  ['effects', ['font', ['size', '1.27', '1.27']], ['justify'] + just.split()], ['uuid', Q(uid())]])


def power(net, x, y, d):
    lib_id = POWER_NETS[net]
    # GND graphic points down at rot 0; supply symbols point up at rot 0
    if net == 'GND':
        rot = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}[d]
    else:
        rot = {(0, -1): 0, (-1, 0): 90, (0, 1): 180, (1, 0): 270}[d]
    pwr_n[0] += 1
    off = {0: (0, 0), 90: (0, 0), 180: (0, 0), 270: (0, 0)}[rot]
    vx, vy = x + 5.08 * d[0], y + 5.08 * d[1] + ((1.27 if net == 'GND' else -1.27) if d[0] else 0)
    symbol_inst(lib_id, '#PWR%03d' % pwr_n[0], net, x + off[0], y + off[1], rot, footprint='',
                val_at=(vx, vy))


def noconnect(x, y):
    items.append(['no_connect', ['at', r(x), r(y)], ['uuid', Q(uid())]])


def text(t, x, y, size=1.27):
    items.append(['text', Q(t), ['exclude_from_sim', 'no'], ['at', r(x), r(y), 0],
                  ['effects', ['font', ['size', size, size]], ['justify', 'left', 'bottom']], ['uuid', Q(uid())]])


def part(lib_id, ref, value, x, y, conns, rot=0, footprint=None, extra=None, stub=2.54, ref_at=None, val_at=None):
    """Place a symbol and attach every listed pin to a net via a stub + label/power symbol.
    conns: {pin_number: net or 'NC'}"""
    symbol_inst(lib_id, ref, value, x, y, rot, footprint, extra, ref_at, val_at)
    done = set()
    pins = pins_of(lib_id)
    for p in pins:
        if p['num'] not in conns:
            continue
        net = conns[p['num']]
        px, py = xform(p['x'], p['y'], x, y, rot)
        if (px, py) in done:
            continue
        done.add((px, py))
        if net == 'NC':
            noconnect(px, py)
            continue
        if net == 'RAIL':
            continue
        d = dir_screen(p['a'], rot)
        ex, ey = r(px + stub * d[0]), r(py + stub * d[1])
        wire(px, py, ex, ey)
        if net in POWER_NETS:
            power(net, ex, ey, d)
        else:
            label(net, ex, ey, d)
    missing = {p['num'] for p in pins if p['type'] != 'no_connect'} - set(conns)
    # stacked hidden pins share a location with a listed pin; anything else is a mistake
    locs = {xform(p['x'], p['y'], x, y, rot) for p in pins if p['num'] in conns}
    real_missing = [m for m in missing if xform(*(lambda p: (p['x'], p['y']))(next(pp for pp in pins if pp['num'] == m)), x, y, rot) not in locs]
    if real_missing:
        raise SystemExit('%s: unconnected pins %s' % (ref, real_missing))


def pin_xy(lib_id, num, x, y, rot=0):
    p = next(p for p in pins_of(lib_id) if p['num'] == num)
    return xform(p['x'], p['y'], x, y, rot)


def junction(x, y):
    items.append(['junction', ['at', r(x), r(y)], ['diameter', 0], ['color', 0, 0, 0, 0], ['uuid', Q(uid())]])


def flag(net, x, y):
    """PWR_FLAG on a net: flag symbol with a short wire down to a label/power symbol."""
    pwr_n[0] += 1
    symbol_inst('power:PWR_FLAG', '#FLG%03d' % pwr_n[0], 'PWR_FLAG', x, y, 0, footprint='', val_at=(x, y - 3.81))
    wire(x, y, x, y + 2.54)
    if net in POWER_NETS:
        power(net, x, y + 2.54, (0, 1))
    else:
        label(net, x, y + 2.54, (0, 1))


R0603 = 'Resistor_SMD:R_0603_1608Metric'
C0603 = 'Capacitor_SMD:C_0603_1608Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'
FB0603 = 'Inductor_SMD:L_0603_1608Metric'


def R(ref, val, x, y, a, b, tol='1%'):
    part('Device:R', ref, val, x, y, {'1': a, '2': b}, footprint=R0603, extra={'Tolerance': tol})


def C(ref, val, x, y, a, b='GND', fp=C0603, spec=''):
    part('Device:C', ref, val, x, y, {'1': a, '2': b}, footprint=fp, extra={'Spec': spec} if spec else None)


# =================================================================== SHEET
text('UPSTREAM USB-C + 5V INPUT', 25.4, 22.86, 2.54)
part('Connector:USB_C_Receptacle_USB2.0_16P', 'J1', 'HRO TYPE-C-31-M-12', 45.72, 68.58,
     {'A1': 'GND', 'A12': 'GND', 'B1': 'GND', 'B12': 'GND', 'A4': 'VBUS', 'A9': 'VBUS', 'B4': 'VBUS', 'B9': 'VBUS',
      'A5': 'CC1', 'B5': 'CC2', 'A6': 'USB_DP', 'B6': 'USB_DP', 'A7': 'USB_DM', 'B7': 'USB_DM',
      'A8': 'NC', 'B8': 'NC', 'SH': 'GND'},
     footprint='Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', extra={'MPN': 'TYPE-C-31-M-12'},
     ref_at=(40.64, 40.64), val_at=(40.64, 43.18))
R('R1', '5.1k', 91.44, 50.8, 'CC1', 'GND')
R('R2', '5.1k', 101.6, 50.8, 'CC2', 'GND')
part('Power_Protection:USBLC6-2SC6', 'U3', 'USBLC6-2SC6', 101.6, 86.36,
     # D- on channel 1 (pins 1/6), D+ on channel 2 (3/4): identical flow-through channels, swapped so the
     # pair runs J1 -> U3 -> hub without a crossing (J1 sits on the bottom edge)
     {'1': 'USB_DM', '6': 'USB_DM', '3': 'USB_DP', '4': 'USB_DP', '5': '+5V', '2': 'GND'},
     ref_at=(105.41, 78.74), val_at=(105.41, 96.52))
C('C3', '1uF', 127.0, 50.8, 'VBUS', spec='16V X5R')
part('Device:FerriteBead_Small', 'L1', '26R 6A', 142.24, 50.8, {'1': 'VBUS', '2': '+5V'},
     footprint=FB0603, extra={'MPN': 'BLM18KG260TN1D', 'Spec': '26R@100MHz, 6A, 7mOhm (carries all 4 ports)'})
C('C1', '4.7uF', 157.48, 50.8, '+5V', fp=C0805, spec='16V X5R')
C('C4', '100nF', 170.18, 50.8, '+5V', spec='16V X7R')
flag('VBUS', 154.94, 90.17)
flag('+5V', 167.64, 90.17)
flag('GND', 180.34, 90.17)
text('Total upstream VBUS capacitance ~9.8uF\n(C3 + C1 + C4 + C19/C21/C23/C25) - stays under\nthe 10uF USB inrush limit.', 119.38, 72.39)

text('3.3V REGULATOR', 200.66, 22.86, 2.54)
part('Regulator_Linear:AP2112K-3.3', 'U2', 'AP2112K-3.3', 223.52, 50.8,
     {'1': '+5V', '3': 'RAIL', '2': 'GND', '5': '+3V3'}, extra={'MPN': 'AP2112K-3.3TRG1'},
     ref_at=(219.71, 43.18), val_at=(227.33, 57.15))
_ex, _ey = pin_xy('Regulator_Linear:AP2112K-3.3', '3', 223.52, 50.8)
_vx, _vy = pin_xy('Regulator_Linear:AP2112K-3.3', '1', 223.52, 50.8)
wire(_ex, _ey, _ex - 2.54, _ey)
wire(_ex - 2.54, _ey, _vx - 2.54, _vy)
junction(_vx - 2.54, _vy)
C('C2', '10uF', 246.38, 53.34, '+3V3', fp=C0805, spec='10V X5R')
text('AP2112K: 250mV dropout, 600mA, EN tied to VIN.\nU12 MCP100 holds RESET_N low until 3V3 > 3.0V + ~350ms, so the\nhub 400us supply-rise limit is relaxed to 100ms (DS00001692E p.40 Note 6-2).', 200.66, 77.47)

# --------------------------------------------------------- HUB
text('USB2514B HUB CONTROLLER (bus-powered, 4 ports)', 25.4, 116.84, 2.54)
HX, HY = 149.86, 182.88
part('Interface_USB:USB2514B_Bi', 'U1', 'USB2514B-AEZG', HX, HY,
     {'1': 'DN1_DM', '2': 'DN1_DP', '3': 'DN2_DM', '4': 'DN2_DP', '6': 'DN3_DM', '7': 'DN3_DP', '8': 'DN4_DM', '9': 'DN4_DP',
      '5': 'RAIL', '10': 'RAIL', '29': 'RAIL', '36': 'RAIL', '15': 'RAIL', '23': 'RAIL', '37': 'GND',
      '11': 'GND', '12': 'PRTPWR1', '13': 'OCS1', '16': 'PRTPWR2', '17': 'OCS2', '18': 'PRTPWR3', '19': 'OCS3',
      '20': 'PRTPWR4', '21': 'OCS4', '14': 'CRFILT', '34': 'PLLFILT', '22': 'SDA_NR1', '24': 'CFG_SEL0',
      '25': 'CFG_SEL1', '28': 'SUSP_NR0', '26': 'RESET_N', '27': 'VBUS_DET', '30': 'USB_DM', '31': 'USB_DP',
      '32': 'XTALOUT', '33': 'XTALIN', '35': 'RBIAS'},
     extra={'MPN': 'USB2514BI-AEZG'}, ref_at=(HX + 15.24, HY - 35.56), val_at=(HX + 15.24, HY - 33.02))

# join the six VDD33/VDDA33 pins with one rail and a single +3V3 symbol
top = HY - 38.1
xs = [HX + d for d in (-7.62, -5.08, -2.54, 0, 5.08, 7.62)]
for x in xs:
    wire(x, top, x, top - 5.08)
for a, b in zip(xs, xs[1:]):
    wire(a, top - 5.08, b, top - 5.08)
for x in xs[1:-1]:
    junction(x, top - 5.08)
wire(HX, top - 5.08, HX, top - 7.62)
power('+3V3', HX, top - 7.62, (0, -1))

# decoupling row
for i, (ref, x) in enumerate([('C6', 177.8), ('C7', 190.5), ('C8', 203.2), ('C9', 215.9), ('C10', 228.6), ('C11', 241.3)]):
    C(ref, '100nF', x, 134.62, '+3V3', spec='16V X7R')
text('One 100nF per VDD33/VDDA33 pin\n(pins 5,10,15,23,29,36) - place at each pin.', 190.5, 152.4)

# support passives, left column
C('C13', '100nF', 33.02, 139.7, 'CRFILT', spec='low-ESR X7R, max 0.1uF')
C('C15', '100nF', 45.72, 139.7, 'PLLFILT', spec='low-ESR X7R, max 0.1uF')
R('R5', '12.0k', 58.42, 139.7, 'RBIAS', 'GND')
part('Device:R', 'R3', '100k', 71.12, 135.89, {'1': 'VBUS', '2': 'RAIL'}, footprint=R0603, extra={'Tolerance': '1%'})
part('Device:R', 'R4', '100k', 71.12, 148.59, {'1': 'RAIL', '2': 'GND'}, footprint=R0603, extra={'Tolerance': '1%'})
wire(71.12, 139.7, 71.12, 142.24)
wire(71.12, 142.24, 71.12, 144.78)
wire(71.12, 142.24, 73.66, 142.24)
junction(71.12, 142.24)
label('VBUS_DET', 73.66, 142.24, (1, 0))
part('Power_Supervisor:MCP100-300D', 'U12', 'MCP100-300D', 104.14, 139.7,
     {'2': '+3V3', '3': 'GND', '1': 'RESET_N'}, footprint='Package_TO_SOT_SMD:SOT-23',
     extra={'MPN': 'MCP100T-300I/TT', 'Spec': '3.00V trip, push-pull active-low, ~350ms timeout'},
     ref_at=(107.95, 125.73), val_at=(107.95, 128.27))
C('C18', '100nF', 86.36, 139.7, '+3V3', spec='16V X7R (U12 bypass)')

part('Device:Crystal_GND24', 'Y1', '24MHz 18pF', 45.72, 182.88, {'1': 'XTALIN', '3': 'XTALOUT', '2': 'GND', '4': 'GND'},
     footprint='Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',
     extra={'MPN': 'ABM8-24.000MHZ-R60-D-1-W-T', 'Spec': '24MHz fundamental, CL=18pF'},
     ref_at=(43.18, 175.26), val_at=(49.53, 189.23))
C('C16', '27pF', 33.02, 205.74, 'XTALIN', spec='50V C0G')
C('C17', '27pF', 58.42, 205.74, 'XTALOUT', spec='50V C0G')

R('R6', '100k', 33.02, 233.68, 'CFG_SEL0', 'GND')
R('R7', '10k', 45.72, 233.68, '+3V3', 'CFG_SEL1')
R('R9', '100k', 58.42, 233.68, 'SDA_NR1', 'GND')
R('R8', '100k', 71.12, 233.68, 'SUSP_NR0', 'GND')
text('Straps (sampled at RESET_N release):\nCFG_SEL[1:0] = 10 -> default config, bus-powered\nNON_REM[1:0] = 00 -> all ports removable\nPRTPWR/OCS: active-high enables, active-low OC', 25.4, 264.16)

# --------------------------------------------------------- PORTS
text('DOWNSTREAM PORTS 1-4  (MIC2099 0.7A switch -> ferrite -> bulk -> ESD -> magnetic connector)', 279.4, 116.84, 2.54)
for n in range(1, 5):
    y0 = 137.16 + (n - 1) * 63.5
    x0 = 279.4
    cin, cout = 'C%d' % (17 + 2 * n), 'C%d' % (18 + 2 * n)        # C19/C20 .. C25/C26
    rpu, rlim = 'R%d' % (9 + 2 * n), 'R%d' % (10 + 2 * n)         # R11/R12 .. R17/R18
    text('PORT %d' % n, x0 - 15.24, y0 - 10.16, 1.778)
    C(cin, '1uF', x0 - 7.62, y0 + 2.54, '+5V', fp=C0805, spec='25V X7R (keeps ~1uF at 5V)')
    part('tisehub:MIC2099-1YMT', 'U%d' % (7 + n), 'MIC2099-1YMT', x0 + 25.4, y0,
         {'6': '+5V', '4': 'PRTPWR%d' % n, '1': '5VP%d' % n, '3': 'OCS%d' % n, '2': 'ILIM%d' % n, '5': 'GND', '7': 'RAIL'},
         extra={'MPN': 'MIC2099-1YMT-TR'}, ref_at=(x0 + 17.78, y0 - 7.62), val_at=(x0 + 31.75, y0 + 15.24))
    ex, ey = pin_xy('tisehub:MIC2099-1YMT', '7', x0 + 25.4, y0)
    gx, gy = pin_xy('tisehub:MIC2099-1YMT', '5', x0 + 25.4, y0)
    wire(ex, ey, ex, ey + 2.54)
    wire(ex, ey + 2.54, gx, gy + 2.54)
    junction(gx, gy + 2.54)
    R(rpu, '10k', x0 + 53.34, y0 - 2.54, '+3V3', 'OCS%d' % n)
    R(rlim, '300', x0 + 66.04, y0 + 2.54, 'ILIM%d' % n, 'GND')
    C(cout, '2.2uF', x0 + 78.74, y0 + 2.54, '5VP%d' % n, spec='16V X5R')
    part('Device:FerriteBead_Small', 'L%d' % (1 + n), '120R 3A', x0 + 93.98, y0 + 2.54,
         {'1': '5VP%d' % n, '2': '5VPF%d' % n}, footprint=FB0603,
         extra={'MPN': 'BLM18KG121TN1D', 'Spec': '120R@100MHz, 3A, 25mOhm'})
    part('Device:C_Polarized', 'C%d' % (26 + n), '150uF', x0 + 109.22, y0 + 2.54, {'1': '5VPF%d' % n, '2': 'GND'},
         footprint='Capacitor_SMD:CP_Elec_6.3x5.8', extra={'Spec': '10V polymer/low-ESR electrolytic'})
    part('Power_Protection:USBLC6-2SC6', 'U%d' % (3 + n), 'USBLC6-2SC6', x0 + 142.24, y0 + 2.54,
         # ports 1-2: D- on channel 1 (pins 1/6), D+ on channel 2 (3/4) - identical flow-through channels,
         # swapped so the bottom-side layout needs no crossing between ESD and connector
         ({'1': 'DN%d_DM' % n, '6': 'DN%d_DME' % n, '3': 'DN%d_DP' % n, '4': 'DN%d_DPE' % n, '5': '5VPF%d' % n, '2': 'GND'}
          if n <= 2 else
          {'1': 'DN%d_DP' % n, '6': 'DN%d_DPE' % n, '3': 'DN%d_DM' % n, '4': 'DN%d_DME' % n, '5': '5VPF%d' % n, '2': 'GND'}),
         ref_at=(x0 + 146.05, y0 - 5.08), val_at=(x0 + 146.05, y0 + 12.7))
    part('tisehub:RM-1092_4P', 'J%d' % (1 + n), 'RM-1092-A04-11', x0 + 185.42, y0 + 2.54,
         {'1': '5VPF%d' % n, '2': 'DN%d_DME' % n, '3': 'DN%d_DPE' % n, '4': 'GND'},
         extra={'MPN': 'RM-1092-A04-11'}, ref_at=(x0 + 182.88, y0 - 6.35), val_at=(x0 + 182.88, y0 + 11.43))

text('ILIMIT 300R 1% -> 0.53-0.88A per port (0.7A typ).  FAULT/ pulled to 3V3 (hub I/O max 3.6V), not 5V.\n'
     'Bus-powered hub: the upstream supplies ~500mA total; heavy loads on several ports will overload it.\n'
     'VBUS_DET divider taken from upstream VBUS (before L1) per datasheet pin description.',
     279.4, 393.7)

# PRTPWR pull-ups: battery-charging straps. Added last so that earlier UUIDs do not change.
for n in range(1, 5):
    part('Device:R', 'R%d' % (18 + n), '10k', 83.82 + (n - 1) * 15.24, 233.68, {'1': '+3V3', '2': 'PRTPWR%d' % n},
         footprint=R0603, extra={'Tolerance': '1%', 'MPN': 'RC0603FR-0710KL', 'Manufacturer': 'Yageo'})
text('R19-R22: PRTPWR[4:1] pull-ups enable battery charging\n(DS00001692E Table 3-3, Fig. 4-1): ports power up with no host.', 83.82, 259.08)

# R10: optional CFG_SEL1 pull-down, not fitted. Added last so that earlier UUIDs do not change.
at = len(items)
part('Device:R', 'R10', '100k DNP', 15.24, 233.68, {'1': 'CFG_SEL1', '2': 'GND'},
     footprint=R0603, extra={'Tolerance': '1%', 'MPN': 'RC0603FR-07100KL', 'Manufacturer': 'Yageo'})
items[at][items[at].index(['dnp', 'no'])] = ['dnp', 'yes']
text('R10 DNP. Self-powered: remove R7, fit R10.', 12.7, 281.94)

# ---------------------------------------------------------------- write schematic
sch = ['kicad_sch', ['version', '20250114'], ['generator', Q('eeschema')], ['generator_version', Q('9.0')],
       ['uuid', Q(ROOT)], ['paper', Q('A2')],
       ['title_block', ['title', Q('4-Port USB 2.0 Hub - USB2514B, bus-powered')], ['date', Q('2026-11-30')],
        ['rev', Q('B')], ['comment', 1, Q('Converted from CircuitMaker tisehub Sheet1 with review fixes applied')]],
       ['lib_symbols'] + [embed(l) for l in used_libs]] + items + \
      [['sheet_instances', ['path', Q('/'), ['page', Q('1')]]], ['embedded_fonts', 'no']]

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, PROJECT + '.kicad_sch'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(dump(sch) + '\n')

# symbol library
lib = parse(CUSTOM_LIB)[0]
with open(os.path.join(OUT, PROJECT + '.kicad_sym'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(dump(lib) + '\n')

# footprint: pads at +-1.1 / +-3.3 mm (= +-43.31 / +-129.92 mil); body toward -Y (mating face up on screen)
pretty = os.path.join(OUT, PROJECT + '.pretty')
os.makedirs(pretty, exist_ok=True)
os.makedirs(os.path.join(OUT, '3d'), exist_ok=True)
if os.path.exists(STEP_SRC):
    shutil.copyfile(STEP_SRC, os.path.join(OUT, '3d', 'RM1092_4P_MAG_RA.step'))


def ln(x1, y1, x2, y2, layer, w):
    return '\t(fp_line (start %g %g) (end %g %g) (stroke (width %g) (type solid)) (layer "%s") (uuid "%s"))\n' % (
        x1, y1, x2, y2, w, layer, uid())


def box(x1, y1, x2, y2, layer, w):
    return (ln(x1, y1, x2, y1, layer, w) + ln(x2, y1, x2, y2, layer, w) +
            ln(x2, y2, x1, y2, layer, w) + ln(x1, y2, x1, y1, layer, w))


fp = '(footprint "RM1092_4P_MAG_RA"\n\t(version 20241229)\n\t(generator "tisehub_gen")\n\t(layer "F.Cu")\n'
fp += '\t(descr "Xinteng RM-1092 4-pin magnetic pogo connector, male, right angle, THT, 2.2mm pitch. Mating face at Y=-4.7mm (board edge), pogo tips to Y=-5.5mm")\n'
fp += '\t(tags "magnetic pogo connector 4pin")\n'
fp += '\t(property "Reference" "REF**" (at 0 2.2 0) (layer "F.SilkS") (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))\n' % uid()
fp += '\t(property "Value" "RM1092_4P_MAG_RA" (at 0 -6.6 0) (layer "F.Fab") (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))\n' % uid()
fp += '\t(attr through_hole)\n'
fp += box(-4.445, -1.143, 4.445, 1.143, 'F.SilkS', 0.15)          # 175 x 45 mil box around pads
fp += box(-11.5, -4.7, 11.5, -2.0, 'F.SilkS', 0.15)               # body outline
fp += box(-11.5, -4.7, 11.5, -2.0, 'F.Fab', 0.1)
fp += ln(-11.5, -4.7, 11.5, -4.7, 'Edge.Cuts', 0.05) if False else ''
fp += ln(-12.5, -4.7, 12.5, -4.7, 'Dwgs.User', 0.1)                # board-edge reference line
fp += '\t(fp_text user "BOARD EDGE" (at 0 -5.2 0) (layer "Dwgs.User") (uuid "%s") (effects (font (size 0.6 0.6) (thickness 0.1))))\n' % uid()
fp += box(-11.75, -5.75, 11.75, 1.0, 'F.CrtYd', 0.05)            # courtyard incl. pogo tips
fp += '\t(fp_circle (center -4.95 0) (end -4.7 0) (stroke (width 0.25) (type solid)) (fill solid) (layer "F.SilkS") (uuid "%s"))\n' % uid()
for i, x in enumerate([-3.3, -1.1, 1.1, 3.3], 1):
    shape = 'rect' if i == 1 else 'circle'
    fp += '\t(pad "%d" thru_hole %s (at %g 0) (size 1.524 1.524) (drill 1.0) (layers "*.Cu" "*.Mask") (uuid "%s"))\n' % (
        i, shape, x, uid())
fp += '\t(model "${KIPRJMOD}/3d/RM1092_4P_MAG_RA.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n'
fp += ')\n'
with open(os.path.join(pretty, 'RM1092_4P_MAG_RA.kicad_mod'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(fp)

with open(os.path.join(OUT, 'sym-lib-table'), 'w', newline='\n') as f:
    f.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "tisehub") (type "KiCad") (uri "${KIPRJMOD}/tisehub.kicad_sym") (options "") (descr "Project symbols"))\n)\n')
with open(os.path.join(OUT, 'fp-lib-table'), 'w', newline='\n') as f:
    f.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "tisehub") (type "KiCad") (uri "${KIPRJMOD}/tisehub.pretty") (options "") (descr "Project footprints"))\n)\n')
pro = os.path.join(OUT, PROJECT + '.kicad_pro')
if not os.path.exists(pro):
    with open(pro, 'w', newline='\n') as f:
        f.write('{\n  "meta": {\n    "filename": "tisehub.kicad_pro",\n    "version": 3\n  },\n  "schematic": {\n    "legacy_lib_dir": "",\n    "legacy_lib_list": []\n  },\n  "sheets": [\n    [\n      "%s",\n      "Root"\n    ]\n  ]\n}\n' % ROOT)
print('ok', len(items), 'items', used_libs)
