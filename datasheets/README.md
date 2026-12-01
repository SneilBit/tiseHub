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
- HRO TYPE-C-31-M-12 USB-C receptacle (J1):
  https://lcsc.com/product-detail/C165948.html  /  https://jlcpcb.com/partdetail/C165948
- Xinteng RM-1092 magnetic connector (J2-J5) - ask vendor for drawing + land pattern:
  https://www.xtpogopin.com/magnetic-connector/4-pin-magnetic-connector/magnetic-pin-connector.html
