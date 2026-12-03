# Errors and contradictions in the source books
Items marked (K) come from general engineering knowledge, not from the books: verify them against the relevant spec.

## Wrong
- **DFM p49 current table.** Shows external and internal widths nearly equal, although its own formula uses k = 0.048 vs 0.024 (internal needs about 2.6 times the width). Use `scripts/trace_width.py`.

## Doubtful impedance targets, CI p28 (K)
| Interface | Book diff | Usual spec |
|---|---|---|
| Ethernet | 95 | 100 (the book's own routing tutorial uses 100) |
| SATA | 90 | 100 |
| HDMI/DVI | 90 | 100 |
| PCIe | 90 | 85 or 100 depending on generation and platform |
| MIPI D-PHY | 90 | 100 |

I2C and SD are listed at 50 ohm SE; I2C does not need controlled impedance.

## Contradictions
| Topic | Values | Use |
|---|---|---|
| Microvia aspect | 0.75:1 (CI, DFM) vs 0.8:1 (UHDI p32) | 0.75:1 |
| Laser capture pad | 100-125 um (UHDI p19, p55) vs 200 um (p50, matches 4 mil via + 2 mil ring) | 200 um unless the fab confirms smaller |
| Minimum laser hole | 3 mil vs 4 mil (DFM p16, p41) | 4 mil |
| Drill-to-copper | 8 mil (DFM p81), 5-8 mil by lamination table (p21), 6 mil (UHDI p60) | 8 mil |
| Inner 0.5 oz space | 2.25 mil (DFM p79) vs 3 mil (CI p23) | 3 mil |
| Mask relief | 1-1.25 mil per side (DFM p62) vs "0.003 to 0.008 in" (p67) | the fab's value |
| Mask web | 4-5 mil (DFM p66) vs 2 mil absolute minimum (p68) | 4 mil or more |
