#!/usr/bin/env python3
"""Minimum trace width for a current, IPC-2221 (formula as given in DFM Handbook p49)."""
import argparse


def width_mil(amps, oz, rise, k):
    area = (amps / (k * rise ** 0.44)) ** (1 / 0.725)  # mil^2
    return area / (oz * 1.378)


p = argparse.ArgumentParser(description=__doc__)
p.add_argument("amps", type=float)
p.add_argument("--oz", type=float, default=1.0, help="finished copper weight (default 1)")
p.add_argument("--rise", type=float, default=10.0, help="temperature rise, deg C (default 10)")
a = p.parse_args()
if min(a.amps, a.oz, a.rise) <= 0:
    p.error("values must be positive")
print(f"{a.amps} A, {a.oz} oz, {a.rise} C rise")
for name, k in (("external", 0.048), ("internal", 0.024)):
    w = width_mil(a.amps, a.oz, a.rise, k)
    print(f"  {name}: {w:.1f} mil ({w * 0.0254:.3f} mm)")
