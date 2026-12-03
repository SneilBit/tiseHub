# Stack-up and controlled impedance
Source: CI = Controlled Impedance Design Guide (PDF page numbers).

## When it matters
Signals above about 100 MHz or with fast edges: USB, Ethernet, HDMI, PCIe, SATA, MIPI, DDR, LVDS, RF (CI p15).
Structures: microstrip, embedded or coated microstrip, stripline, coplanar, broadside-coupled (hard to build).

Impedance falls with a wider or thicker trace and higher Er; it rises with dielectric height and (diff) gap.
Zdiff < 2 x Zse. When choosing geometry, hit the differential target first (CI p16).

## Targets (as printed, CI p28; confirm against the datasheet)
| Interface | Diff | SE |
|---|---|---|
| USB 2.0 / 3.0 | 90 | 50 |
| LVDS | 100 | 55 |
| MIPI DSI/CSI (D-PHY) | 90 (see conflicts) | 50 |
| PCIe, SATA, HDMI, Ethernet | see `book-conflicts.md` | |

Tolerance: +/-10% standard, +/-5% on request. Two ways to order: controlled dielectric (fab holds thicknesses) or controlled impedance (fab holds ohms, tests TDR coupons, may adjust width and gap). The book prefers the second.

## Stack-up inputs (CI p21)
Layer count, impedance layers, their reference layers, material, copper weight per layer, Dk and dielectric height.
For a first self-estimate: 3 mil outer and 4 mil inner dielectric height.
Fabs model with press-out thickness (depends on copper area), not datasheet thickness.

Rules (CI p25):
- No more than 3 prepreg types; each prepreg under 10 mil.
- Avoid low-resin glass (7628, 2116; 2113 borderline) next to copper.
- Diff gap at most 2W. Trace width at most 2 x dielectric height where possible.
- A blind via on a layer limits dielectric height (aspect 0.75:1, p23).

High-speed laminates: Isola FR408HR, I-Speed, I-Tera MT40; Megtron 6; Rogers RO4350/RO3003. Standard: Isola 370HR, Ventec VT47.

### Isola 370HR prepreg, 5-10 GHz (CI p21)
| Glass | Resin | Thickness (mil) | Dk |
|---|---|---|---|
| 106 | 76% | 2.3 | 3.54 |
| 1080 | 66 / 68 / 71% | 3.0 / 3.2 / 3.6 | 3.72 / 3.68 / 3.63 |
| 1086 | 63% | 3.1 | 3.78 |
| 2113 | 59% | 4.0 | 3.86 |
| 2116 | 56% | 4.8 | 3.92 |

### Example: Sierra 4-layer, 61 mil finished (CI p24)
Mask 0.5 / L1 signal (0.25 oz foil + plating, 1.45) / 3.6 mil prepreg Dk 3.63 / L2 plane 0.5 oz / 49 mil core Dk 3.72 / L3 plane 0.5 oz / 3.6 mil prepreg / L4 signal / mask.

### Example widths: Sierra 6-layer, outer layer, 3.5 mil to reference (CI p18)
50 ohm SE 5.6 mil; 90 ohm diff 4.8 trace / 5.2 gap; 100 ohm diff 4.0 / 6.0. **Example only.**

## Routing (CI p31-38)
- Pairs parallel, symmetric, constant gap; minimise flare at pads and ends.
- Spacing to other traces 3W (minimum 2W); not applied inside a pair. Pair to pair 5W. Keep-out 30 mil to other signals, 50 mil for clocks.
- No parts or vias between the two traces. Series coupling caps side by side, symmetric.
- Minimise vias; place them symmetrically.
- Do not route along plane or board edges.
- Length match with serpentines on the shorter trace, at the point of mismatch or near the bend: bump segment under 3W, bump-to-other-trace distance under 2S. Two bends closer than 15 mm compensate each other. Match each layer segment separately (DRC totals will not catch this).

## Return path
- Continuous reference plane, ground preferred. Never cross a split; route around. Plane extends at least 3W each side.
- Layer change: stitching vias next to the signal vias.
- Reference net changes (ground to power): stitching cap 10-100 nF between the two nets at entry and exit, symmetric for pairs.
- Stagger vias so antipads do not merge into a plane void.

## Documenting (CI p30, p38-39)
- Make impedance widths unique (e.g. 5.1 instead of 5.0 mil) and give them their own D-codes.
- Fab note per impedance: layer, width, gap, ohms, tolerance, and state that the fab may adjust the artwork.

```
IMPEDANCE REQUIREMENT (+/-10%)
90 ohm differential, L1: <w> mil trace / <s> mil space, reference L2
50 ohm single-ended, L1: <w> mil trace, reference L2
```
