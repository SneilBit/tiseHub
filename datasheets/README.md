# tisehub - datasheets and design docs

## Downloaded
| File | Part | Used for |
|---|---|---|
| USB251xB_datasheet_latest_DS00001692E.pdf | U1 USB2514B | Hub controller - latest revision |
| USB2514B_USB251xB_datasheet_DS00001692A.pdf | U1 USB2514B | Older revision (the one reviewed; crystal spec p.53, CFG_SEL table p.24) |
| MIC2099_MIC2097_datasheet.pdf | U8-U11 MIC2099-1YMT | Port power switches, ILIMIT table |
| MIC2095_datasheet_reference.pdf | (reference only) | Sister part, not used on the board |
| USBLC6-2_ST_datasheet.pdf | U3-U7 USBLC6-2SC6 | USB ESD protection |
| AP2112_Diodes_datasheet.pdf | U2 AP2112K-3.3 | 3.3V LDO |
| ABM8_Abracon_crystal_datasheet.pdf | Y1 ABM8-24.000MHZ-R60-D-1-W-T | 24MHz crystal |
| BLM18KG121TN1_Murata_ferrite_datasheet.pdf | L1-L5 BLM18KG121TN1D | Ferrite beads (check current rating) |

| USB2514B_schematic_checklist_RevA.pdf | U1 USB2514B | Microchip schematic checklist (straps, VBUS_DET, filters, inrush) |
| MCP100_Microchip_datasheet.pdf | U12 MCP100-300 | 3.3 V reset supervisor |

## Download manually (sites block automated downloads)
- AN26.2 - Implementation (schematic + layout) Guidelines for Microchip USB hubs:
  https://www.microchip.com/en-us/application-notes/an262
- AN26.21 - USB Design Checklist:
  https://www.microchip.com/en-us/application-notes/an2621
- EVB-USB2514BC reference design (schematic, user guide):
  https://www.microchip.com/en-us/development-tool/EVB-USB2514BC
- Xinteng RM-1092 magnetic connector (J2-J5) - ask vendor for drawing + land pattern:
  https://www.xtpogopin.com/magnetic-connector/4-pin-magnetic-connector/magnetic-pin-connector.html
- Not downloadable (2026-12-28): Samsung CL21A475KAQNNNE (C1), Murata GCM21BR71E105KA56L (C19-C25), GCJ188R71E105KA01D (C3).

## Added 2026-12-28
| File | Part |
|---|---|
| USB4105_GCT_drawing.pdf, USB4105_GCT_spec.pdf | J1 GCT USB4105-GF-A (drawing is marked confidential, so not committed: get it from gct.co/files/drawings/usb4105.pdf) |
| PJ-102AH_SameSky_datasheet.pdf | J6 DC barrel jack |
| T520V157M010ATE025_KEMET_part.pdf, T520_KEMET_series.pdf | C27-C30 |
| CL21A106KAYNNN_Samsung.pdf (sheet is for the -G packing suffix) | C2 |
| CL10A225KA8NNNC_Samsung.pdf | 2.2 uF 0603 |
| CL10C270JB8NNNC_Samsung.pdf | C16, C17 |
| GCM188R71H104KA57_Murata.pdf | 100 nF |
| RC0603_Yageo_datasheet.pdf | resistors |
