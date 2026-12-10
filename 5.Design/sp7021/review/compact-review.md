# Compact A1 engineering review — routing approval HOLD

This review describes the active 90 x 50 mm two-sided board, not historical A0.
The owner's IF / 512 MB identification is the design target. Full package marking
and revision remain unobserved. The corrected native schematic and placement are
implemented and inspectable, but are not declared electrically or route ready.

## Checks actually completed

- Ten A2 schematic pages exported and visually inspected, including the final
  local PMOS source/gate wiring. Native ERC: 0 errors, 0 warnings. Existing ignored
  categories are single-use global labels, four-way junctions, SPICE models and
  footprint filters. No new suppression was added to make the redesign pass.
- Native component-pin/net/value/footprint/MPN equivalence passes. All 177 SoC
  package pads are covered. Footprint pad coverage passes for 244 schematic parts.
- 37 independent legacy critical-SoC assertions plus 281 compact-interface/header
  assertions pass. The latter include USB-C duplicates, CC/ID/current-limit pins,
  PMOS source/drain/gate polarity, HDMI protector and connector order, CH347T mode3,
  JTAG isolation and all BPI header positions/package GPIOs.
- Native PCB DRC: 0 placement/silkscreen violations and 0 schematic-parity issues.
  The DRC report stops at 499 unconnected items; the native connectivity API reports
  **647 unrouted connections**. There are 0 tracks, 0 vias and no copper pours.
  A no-via-in-pad check is therefore vacuous, not a routed acceptance result.
- Actual R/C/L package census: 141 x 0603, 27 x 0805, 5 x 1206, four power inductors
  and one electrolytic. No 0402. All component references are visible on their own
  side at 0.8 mm height / 0.13 mm stroke; no failed label placements remain.
- Both populated sides and the native pad/courtyard drawings were reviewed. The
  pin/test-point mapping is supplied separately in assembly-map.pdf. Final service
  pin/rail legends on the board remain a routing-stage task; refs alone are not
  claimed as complete field-service silk.

## Placement evidence

U1 rotation puts GPIO north, SD west, HDMI east and USB/clocks south. The physical
2x20 header assignment is fixed to BPI-F2S, not reassigned for routing convenience.
Three USB-C receptacles share the south edge. HDMI and microSD open outward from
the short edges. Opposite-side pads around through-hole joints retain access.
U1's underside EP region is clear of bottom components. Default vias are 0.60/0.30;
no via may enter the EP or another pad, including same-net copper.

Measured straight pad-to-pad distances, not routed lengths:

| Connection | mm |
|---|---:|
| U2.3 to C7.1 | 1.787 |
| U2.4 to C7.2 | 1.787 |
| U3.3 to C12.1 | 1.787 |
| U3.4 to C12.2 | 1.787 |
| U1.60 to L5.1 | 2.775 |
| U1.168 to L6.1 | 2.775 |
| U1.59 to C14.1 | 2.025 |
| U1.167 to C16.1 | 2.822 |
| U16.1 to C96.1 | 1.975 |
| U16.5 to C97.1 | 2.373 |

31 pin-owned SoC bypass capacitors are assigned explicitly; the longest current
straight distance is 4.015 mm. These positions still require short individual
power/ground branches and off-pad vias after routing. The dense DDR supply bank
must not be judged by a generic nearest-capacitor heuristic. The external buck
VIN/GND bypasses were moved to the actual adjacent pins; switch/feedback routing
must preserve that geometry. Y2 is on the back to keep the top USB corridor clear.

Board-specific assembly/clearance exceptions:

- U1's fixed 0.4 mm pitch / 0.23 mm pads leave 0.17 mm pad-to-pad gaps. The custom
  rule permits only U1 pad-to-pad pairs at 0.17 mm; general clearance remains 0.2 mm.
  This does not authorize a broad fine-pitch routing exception.
- U1 exposed-pad soldering and U12 1.6 mm X2QFN require hot-air/reflow. U20 uses
  the larger 0.65 mm-pitch DCT package. No small-passive exception is used.
- The USB-C footprint is a documented project variant of the KiCad HRO footprint:
  original pad/drill/courtyard geometry, with only overhanging front silk trimmed
  at local y=2.9 mm. Supplier STEP provenance is retained in its filename.
- U1, inductors, fuse, U12 and U20 have generic or dimensioned preview envelopes.
  Models support visual review but do not replace manufacturer land-pattern checks.

## Functional review

The SoC supply and SD-boot topology follows the local Sunplus V3 and BPI-F2S V3
primary schematics. These are actual vendor board references; the available BPI
DXFs do not expose complete copper, so their power/return routing was not claimed
as verified. The owner's CH347 work was consulted for assembly/routing technique
and WCH sources, without modifying that separate project or treating its unbuilt
revision as tested hardware.

J1 main power, J3 debug VBUS and J4 OTG VBUS are separate native nets. U7 TPS2552 is
active-low, driven by TUSB320 ID. Its ILIM resistor changed from 49.9k to 43.2k:
the former can limit below 500 mA, while the manufacturer's equations including
1% resistor tolerance give **544 / 605 / 673 mA minimum / nominal / maximum** for
43.2k. U13 and Q3 turn on the opposed-source PMOS bulk switch only in source mode.
The receptacle-side 1k bleed draws 5 mA at 5 V. Off-state paths and switching
transients still need qualification; TPS2552 reverse-voltage response is delayed,
not an ideal instantaneous blocking diode.

TPD12S016PWR supplies HDMI DDC translation, pulls, HPD conditioning, TMDS ESD and
current-limited HDMI 5 V. Its PW package pin order was checked independently; CEC_A
is unused. This part is currently NRND and needs procurement confirmation or a
reviewed replacement. The stock Amphenol footprint names the exact selected MPN;
its linked manufacturer drawing returned HTTP 403 in this pass, so its detailed
mechanical match is not claimed independently closed.

CH347T mode3 provides JTAG plus UART1; it does not provide CH347F's SWD capability.
U18 is specifically Nexperia 74LVC125APW,118 with specified Ioff, not a casual
substitution by a similar number lacking that specification. U19 isolates TDO in
the other power direction. Reset clears U20 so TDI/TRST cannot drive the boot
straps until DEBUG ARM is pressed afterward. This circuit still needs an actual
TAP configuration, pinmux review and power/reset sequencing test. A7 SWD is J7.

## Remaining approval gates

| Gate | Current evidence | Closure required |
|---|---|---|
| Silicon voltage basis | April 2019 preliminary PDF and newer vendor electrical table conflict. IF/512 MB identifies capacity, not revision. 1.249 V regulator reference/resistor maximum is 1.2624 V before ripple. | Establish applicable released limits or documented supersession before declaring this rail safe for the owned chip. Do not silently mix the tables. |
| Power entry and budget | Main USB-C has Rd, fuse and bulk; it does not detect the source's advertised current. U2 is rated 2 A but also supplies the internal core/DDR converters. | Resolve input current advertisement/inrush, combined rail loading, startup/brownout and critical capacitor effective capacitance/MPNs. |
| Power/thermal implementation | Critical cells are closer; no copper exists. The usual EP via array is forbidden by the owner's assembly rule. | Justify off-pad ground/heat spreading, converter loop and feedback geometry, and test thermal margin. Do not silently enable EP vias. |
| Stack and signals | Four layers are assigned, but no fabricator dielectric stack/impedance geometry is fixed. | Select an actual stack, calculate 90-ohm USB and 100-ohm HDMI geometry, plan continuous return planes and prove physical fanout corridors. |
| Remaining device qualification | Selected crystal loading is estimated; HDMI protector is NRND; exact HDMI drawing retrieval failed. | Close critical part/land-pattern sourcing, clock startup/drive basis and USB source/sink/off-state behavior. |

These are engineering work and evidence gaps, not a demand for the owner to
approve an unfinished board. No routing or quotation ZIP is represented as ready.
A first-article test cannot happen before fabrication; CAD approval must instead
use a defensible design basis and explicitly retain prototype verification items.

## Independent review disposition

`independent-review.json` is the fresh kicad-happy full analysis of this board:
147 unrouted-net findings are real and expected; they remain routing work.
Two fiducial findings apply to automated assembly, while this candidate targets
hand assembly. Panel/local fiducials must be reconsidered if PCBA is ordered.
The U1 keepout finding is a heuristic false positive: EP177_NO_VIAS prohibits vias,
not the U1 footprint; the separate bottom keepout prohibits bottom footprints.
Two mixed-passive-orientation notes reflect functional placement. No global
rotation normalization is justified. The thermal-via finding is real design work:
the owner forbids via-in-pad, so an alternative must be designed and qualified.
The generic test-point percentage includes high-speed/data nets that should not
receive stubs; accessible power/reset points are checked by the assembly map.

Generic board-edge findings, retained for review rather than suppressed:
- C87 is 0.82mm from board edge
- H2 is 0.55mm from board edge (edge-mount footprint — by-design at board edge)
- H4 is 0.55mm from board edge (edge-mount footprint — by-design at board edge)
- J1 is -0.65mm from board edge
- J2 is 0.18mm from board edge (edge-mount footprint — by-design at board edge)
- J3 is -0.65mm from board edge
- J4 is -0.65mm from board edge
- J7 is 0.03mm from board edge
- J8 is -1.0mm from board edge
- J9 is 0.88mm from board edge

Native edge/copper/courtyard rules pass. Connectors deliberately meet the edge;
near-edge passives remain a depaneling/handling review item. Use routed-outline
panel tabs away from components, not an unchecked score line through this border.

The EMC analyzer reports five findings. Missing planes/return data/stitching are
expected because the board is unrouted. Its two unnamed ground-domain result is
not proof of physical ground separation, and its cavity score is generic geometry,
not simulated or measured emissions. The numeric EMC score is not acceptance
or compliance evidence. Re-run both analyzers on the routed and poured board and
compare finding IDs, not just totals.

## Primary sources

- Local `1.Hardware-BPI/1.Schematic/BPI-F2S-SCH_V3.0.pdf`, including J45 page 10.
- Local `4.Docs/page/074_sp7021-schematic/files/plus1 sp7021 176 demo board mp1484 V3_191119.pdf`.
- [Sunplus electrical characteristics](https://sunplus.atlassian.net/wiki/spaces/doc/pages/453116097/8.%2BElectrical%2BCharacteristics), updated March 2025; live page still exposes only part of the operating table to anonymous retrieval.
- [Sunplus reference circuit](https://sunplus.atlassian.net/wiki/spaces/doc/pages/444989441/7.%2BSP7021%2BReference%2BCircuit).
- [TI TUSB320](https://www.ti.com/lit/ds/symlink/tusb320.pdf), [TPS2552 family Rev G](https://www.ti.com/lit/ds/symlink/tps2552.pdf), [TPD12S016](https://www.ti.com/lit/ds/symlink/tpd12s016.pdf).
- [Nexperia PRTR5V0U2X](https://assets.nexperia.com/documents/data-sheet/PRTR5V0U2X.pdf): pins 1 GND, 2/3 I/O, 4 VCC; 1.5 pF maximum signal capacitance.
- [WCH CH347 datasheet](https://www.wch-ic.com/downloads/CH347DS1_PDF.html), local official v1.4 Chinese PDF in the owner's CH347 reference documents.
- [Nexperia 74LVC125A](https://assets.nexperia.com/documents/data-sheet/74LVC125A.pdf), [TI SN74LVC1G74 / DCT](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf), [TLV755](https://www.ti.com/lit/ds/symlink/tlv755p.pdf), [DMP2035U](https://www.diodes.com/datasheet/download/DMP2035U.pdf).

Current images, PDF, netlist and reports are bound to the native source by
`artifact-sha256.json`. Old A0 findings remain under `history-a0/` with their
original board hash and must not be cited as current acceptance.
