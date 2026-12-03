# HDI and UHDI
Source: UHDI guide 2026 (PDF page numbers). UHDI = trace/space 2 mil (50 um) or less, microvias under 100 um.

## Is it needed? (p18-22)
Choose the simplest process that routes the board. Triggers: BGA pitch below about 0.4 mm, line/space below subtractive capability (about 50 um), very tight impedance or loss budget at high speed.

| Process | Start copper | Line/space | Cost |
|---|---|---|---|
| Subtractive | 12-35 um | about 50 um and up | lowest |
| mSAP | 1-5 um foil | about 15-40 um | medium |
| SAP | 0.1-0.5 um seed | about 5-15 um | highest |

Do not mix additive and subtractive on one layer; assign per layer (mSAP for dense signal, subtractive for planes and power).

## Sierra 2/2 mil limits (p48-55)
- Rigid only, no PTFE; 16 layers max; 2/2 on up to 4 layers; board 6 x 6 in max.
- Plated copper max 25 um on 2/2 layers.
- Trace to via pad 60 um; to pour 50 um; to mask 75 um.
- Laser via 101 um; plating max 20 um; annular ring 50 um (class 2); capture pad: see conflicts.
- Mechanical drill: 104 um (2-layer, up to 32 mil thick), else 150 um.
- Via fill not supported on outer layers carrying 2/2 features.
- Finish: immersion silver if fine features are unmasked; otherwise OSP, ENIG or electrolytic gold.
- About 1 week per lamination cycle.

## Design practice
- Fix build-up and lamination sequence with the fab before routing; minimise cycles; keep the stack balanced.
- Microvia aspect: this book says 0.8:1; use 0.75:1.
- Spread glass (1035, 1067, 1086; Tachyon 100G, Megtron 6, EM-528, EM-892K).
- Smoother copper lowers loss but adheres less: do not pick the smoothest automatically.
- Balance copper; avoid isolated fine traces and fine traces in tight plane openings; keep 2/2 away from panel edges; allow thieving.
- Fine traces for signal only: 50 um wide x 10 um thick is about 0.5-0.6 ohm per inch.

## Ask the fab (p52-53)
Production-proven line/space, microvia size and aspect, registration, minimum dielectric, finished copper, lamination capability, direct imaging, X-ray and vision drilling, material-movement scaling.
