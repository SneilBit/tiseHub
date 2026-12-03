# DFM limits
Source: DFM = DFM Handbook (PDF page numbers). Sierra Circuits values. 1 mil = 0.0254 mm.

## Drilling (DFM p16-23, p81)
| Item | Value |
|---|---|
| Smallest mechanical drill | about 6 mil |
| Smallest laser drill | 4 mil |
| Aspect ratio, through | 10:1 (board thickness / drill) |
| Aspect ratio, microvia | 0.75:1 (depth / diameter) |
| Drill-to-copper | 8 mil safe default |
| Drill-to-drill | 6 mil (holes closer than 7 mil edge to edge get queried) |
| Drill to board edge | 6 mil |
| Drill size tolerance | +/-3 mil |
| Hole registration | 1 mil |

Mark NPTHs and via-in-pad in the drill chart. Distinct blind/buried spans add laminations and cost; extra drill sizes do not.

## Annular ring (DFM p39-47)
Ring = (pad - finished hole) / 2.
Pad diameter over drill (Class 2, 3, 3a): up to 0.5 oz +10 mil; 1 oz +12; 2 oz +14; 3 oz +16; 4 oz +18.

| Drill (mil) | Class 2 pad / antipad | Class 3 pad / antipad | Max board thickness (mil) |
|---|---|---|---|
| 6 | 16 / 26 | - | 39 |
| 8 | 18 / 28 | 23 / 33 | 62 |
| 10 | 20 / 30 | 25 / 35 | 100 |
| 12 | 22 / 32 | 27 / 37 | 120 |
| 13.5 | 24 / 34 | 28 / 38 | 135 |

Class 2 allows 90 degree breakout; Class 3 none (min ring 1 mil internal, 2 mil external). Barrel plating: 0.8 mil class 2, 1 mil class 3. Teardrops mandatory for class 3.

## Vias (DFM p27-38)
- Via-in-pad: non-conductive epoxy fill, capped and plated. Unfilled vias wick solder.
- QFN thermal pads: add vias (or window-pane the paste if there are none).
- BGA: dog-bone with mask between pad and via; otherwise fill and planarise.
- Prefer staggered over stacked microvias.
- Antipad about drill + 16 mil.
- Back-drill: tool = drill + 8 mil (+/-3); 10 mil clearance to traces and planes; stub 10 mil max.

## Trace and space by start copper (DFM p53, p77, p79; mil)
| Start copper | Outer W / S | Inner W / S |
|---|---|---|
| 9 um | 3 / 3 | 2.5 / 2.5 |
| 0.5 oz | 4 / 4 | 3 / 3 |
| 1 oz | 6 / 6 | 4 / 4.25 |
| 2 oz | 8 / 8 | 6 / 6.25 |
| 3 oz | 12 / 12 | 7 / 8 |
| 4 oz | 14 / 14 | 8 / 10 |

- Copper to board edge: 10 mil minimum (p78).
- IPC-A-600 allows up to 20% trace width variation.
- 1 oz = about 1.4 mil thick.

## High voltage (DFM p52-56)
Clearance is through air; creepage is along the surface. Take values from the applicable safety standard (the book gives none). Increase creepage with slots, notches or barriers; group high voltage apart from low.

## Solder mask (DFM p58-68, p83)
| Colour | Preferred min opening per side (mil) | Min web (mil) |
|---|---|---|
| Green | 1.25 | 4 |
| Red | 1 | 4 |
| Blue, black | 1 | 5 |
| Other | 2 | 5 |

- Coverage tolerance 2 mil. Registration 2 mil standard, 1 mil advanced.
- Absolute minimum dam 2 mil (check the fab).
- Too much relief exposes neighbouring copper; too little puts mask on pads.
- A via too close to an SMT pad removes the web and steals solder.

## Silkscreen (DFM p70-72)
Line at least 4 mil, text height at least 25 mil. Not over pads, vias, exposed copper, holes, edges or under parts. Mark polarity and pin 1.

## Fabrication tolerances (DFM p73-86)
- Thickness: +/-10% (31 mil and above), +/-3 mil below. Standard 31 / 62 / 93 / 125 mil.
- Layer registration 50 um. Impedance +/-10% (5% advanced).
- Bow and twist: 0.75% with SMD, 1.5% without.
- Plated and non-plated hole size +/-3 mil.

## Release package (DFM p12-14)
Gerber RS-274X (or ODB++ / IPC-2581): copper layers, mask, paste, silk, outline, assembly and fab drawings, drill drawing; NC drill; IPC-D-356 netlist (Gerber carries none); pick-and-place; PDFs of schematic, assembly and fab details; BOM for assembly.
Fab drawing: stack-up, drill chart (finished sizes, tolerance), impedance table, intentional shorts, NPTHs.

## DFM faults DRC may miss (DFM p10, p68, p87-88)
Copper or mask slivers, acid traps (acute angles), starved thermals, missing plane antipads, stubs, mask exposing pours, trace/space unsupported by copper weight, drawing that disagrees with data or stack-up.
