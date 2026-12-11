# Compact A3 engineering review — routing HOLD

A3 replaces the 22 round rail lands with a second aligned 2x20 header: 22 measurement
signals, 14 extra GPIOs and four grounds. The BPI J9 pinout is unchanged. It retains
CH347F A7 SWD + UART0, separate ARM926/8051 JTAG pads and edge RESET/BOOT buttons. It supersedes A1's CH347T,
ARM latch and boot-selector headers. The board stays 90 x 50 mm, four layers,
HDMI east / microSD west / BPI + custom 2x20 north / three USB-C south, assembled on both sides.
The owner's IF / 512 MB identification remains a target, not an inspected silicon revision.

## Completed checks

- Native ERC: zero errors/warnings. Same ignored categories as A1; no new suppression.
- Every native component pin, net, NC, value, footprint and MPN compared to the
  generator record. All 177 SoC pads and CH347F pins 1–28 plus EP29 covered.
- 37 independently transcribed critical SoC assertions plus 377 interface/header
  assertions. CH347F mapping is checked separately from the former CH347T mapping.
- Placement DRC: zero violations; schematic parity: zero issues. All component
  reference labels placed; all header and functional legends placed.
- 633 native unrouted connections, zero tracks/vias/pours. DRC's unconnected list
  caps at 499; that is not the true remaining count. No routed acceptance is claimed.
- Ten A2-size PDF pages retained. Changed power/supply/reset/header/unused pages and both
  board sides inspected after export; local boot, crystal, reset and bypass loops
  are drawn as real wires. Unchanged pages retain their prior inspected geometry.
- Native pad/courtyard PDFs and four-page assembly/service/rail map refreshed.

## Actual assembly count

205 fitted components, down from 216 at A1 commit `595bc12`. Separately: two bare ground lands, two bare service-pad groups and four board-only mounting holes.
There are 209 schematic references / 213 PCB footprints; bare pads are explicitly
excluded from native assembly BOM/position output and marked in the CSV.
`component-audit.json` provides a disjoint reference-by-reference category census.

| Function | Fitted parts |
|---|---:|
| SoC, converters, power filtering and decoupling | 102 |
| Clocks, reset, boot and DDR references | 27 |
| microSD boot interface | 13 |
| HDMI output | 5 |
| BPI GPIO header and I2C pulls | 3 |
| Additional GPIO / rail-sense header | 1 |
| Dedicated power USB-C and CC pulls | 3 |
| USB OTG roles, VBUS switching and protection | 22 |
| CH347F SWD/UART, power and isolation | 29 |

The retained 16 filtered SoC domains have 16 bulk capacitors and 31 per-pin 100 nF
bypasses. The vendor V3/BPI power sheet also uses the two internal-converter input
filters and converter input/output networks. Dropping these to resemble a sparse
illustration would need new electrical evidence; they are not decorative parts.
USB DRP additionally needs switched host bulk: TI TUSB320 Table 8-2 specifies at
least 120 uF for DFP and 1–10 uF for UFP. C90 is corrected from 0.1 uF to 2.2 uF nominal;
its effective 5 V capacitance still needs a selected, qualified MPN.

R/C/L census: 134 x 0603, 27 x 0805, 5 x 1206, four larger inductors and one electrolytic.
No 0402. The rest are semiconductor packages, connectors, crystals and switches.
Both sides carry 0603 parts. Only U1 EP-LQFP, U12 X2QFN and requested U17 CH347F
QFN are explicit paste/hot-air assembly exceptions.

## Debug behavior and limits

CH347F VCC pin 21 and VIO pin 6 use independently USB-powered local 3.3 V. UART0 TX19/RX22
serves SoC RX99/TX98; RXD0 is the FT input in WCH's table. DTR0/RTS0 power-on straps
are NC. USB pins 27/28 have no added series resistors. TCK23/TMS26 feed A7 SWCLK102/
SWDIO103 through removable 33 R links and the bidirectional U5 switch. C98/C101
belong to VCC/VIO respectively. The standard QFN footprint's EP29 maps to WCH
exposed GND0; package page 12 verifies 4 x 4 mm, 0.4 mm pitch, 2.7 mm nominal EP.

U5 SN74CB3Q3245 has Ioff and defaults disabled via R47 = 47 kOhm. Q4 BSS138P has a 1.5 V maximum threshold at 250 uA and is driven by
supervised RESET_N, not a raw rising rail; R48 = 1 MOhm discharges its gate. Thus the
onboard UART/SWD path enables only after reset release and disconnects during
reset. **Onboard SWD connect-under-reset is unavailable.** An external A7 probe
can use J7 with R44/R45 removed. U6 SN74LVC1G07 provides open-drain reset from
CH347 GPIO3/pin9, with pull-up R49. There is no reset push-pull contention.
Ioff at zero supply is not a guarantee for every partial-voltage ramp: bridge/target
ramp order, leakage, reset and SWD turnaround must still be qualified.

J5 is the ARM926/8051 TARGET TAP for an external probe; it is not a CH347 output
header. TDI/TRST are the shared MX2/MX6 straps. External probe outputs must remain
high-Z throughout every reset and power-off; enable only after boot sampling.
No onboard mux, ARM latch, automatic strap isolation or adaptive RTCK is fitted.
The service pad map identifies VTref as sense-only. Start with short leads and a
slow clock; J5 has one ground pad, so no long/high-speed ribbon claim is made.
A CH347 driver existing upstream is not proof of a working A7 target configuration.

## Placement and mechanical evidence

U17 is visible beside J3; its support and isolation parts are grouped underneath.
External buck cells remain together on the back. SoC bypasses stay owned by their
supply pins, and filtered bulk/bead pairs stay near the relevant pin banks. The old TP1..22 bank is removed. J10 provides all its measurement nets plus 14 free
port-5/port-6 GPIOs and four grounds. Both header bodies align at x = 20 mm; J9
pin 1 is at y = 4.4 mm and J10 at y = 10.5 mm. The 1.02 mm nominal body gap keeps
the two connectors distinct; the SoC lead-tip gap is 2.53 mm. Underside component
courtyards clear the header pad edges by at least 0.45 mm in the assembly-access
check. U2/U3 power cells were repositioned as groups; their HF input bypass
distances remain 1.787 mm. The PCB still has 134 x 0603 passives.

SW1 RESET and SW2 BOOT are at y = 48.2 mm. Their actuator fronts reach y = 50.3 mm,
0.3 mm beyond the 50 mm outline; solder lands retain 0.555 mm copper-to-edge clearance.
The stock footprints are unchanged. The actuator/courtyard overhang is intentional,
not permission for copper to violate the board edge. Do not put panel tabs or an
enclosure wall across either actuator. Board and plug envelope drawings still
require physical first-article fit checks.

Measured straight pad distances (not routed loop lengths):

| From | To | mm |
|---|---|---:|
| U2.3 | C7.1 | 1.787 |
| U2.4 | C7.2 | 1.787 |
| U3.3 | C12.1 | 1.787 |
| U3.4 | C12.2 | 1.787 |
| U1.60 | L5.1 | 2.775 |
| U1.168 | L6.1 | 2.775 |
| U1.59 | C14.1 | 2.025 |
| U1.167 | C16.1 | 2.822 |
| U16.1 | C96.1 | 2.373 |
| U16.5 | C97.1 | 2.444 |
| U17.21 | C98.1 | 2.52 |
| U17.6 | C101.1 | 3.06 |
| U17.1 | Y3.1 | 3.04 |
| U17.2 | Y3.3 | 3.7 |
| U5.20 | C84.1 | 2.287 |
| U6.5 | C86.1 | 2.4 |

The longest of 31 assigned SoC bypass distances is 4.189 mm. This remains a routing constraint, not proof of adequate decoupling.

General copper spacing 0.2 mm; U1 fixed-pad-only 0.17 mm exception unchanged. Default
vias 0.60/0.30 mm. No via-in-pad anywhere, including both EPs; separate bottom
assembly-access and all-layer no-via keepouts cover U1/U17. Off-pad return paths
and thermal spreading remain unrouted work. Functional labels are 0.8 mm or larger,
on the relevant side. J9 BPI and J10 GPIO/RAILS identities are on silk; the assembly map and
supplemental-header.csv give the complete pin map. Generic preview envelopes are declared in model-manifest.json.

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

## Automated secondary review

Fresh kicad-happy analysis has 176 findings: 157 unrouted-net findings, 10 generic
edge proximity, two fiducial, two keepout heuristics, two orientation notes, two
thermal-via findings and one test-coverage note. Native DRC still has zero violations.
The keepout heuristic wrongly treats each no-via area as prohibiting the owning
footprint; bottom assembly keepouts are separate. Fiducials must be revisited for
machine assembly. Orientation is chosen by electrical function. Thermal findings
remain real work under the no-via-in-pad requirement. High-speed signal nets should
not receive test stubs merely to increase a generic coverage percentage.

The edge findings cover H2/H4, J1/J2/J3/J4/J8/J9 and SW1/SW2. Connector openings and
switch actuators deliberately reach the edges; native copper clearance passes.
Depaneling/handling still requires suitable tabs and mechanical protection.

EMC analysis has seven findings: missing planes/return evidence/stitching, a heuristic
two-unnamed-domain result, J5/J10 ground-return cautions and generic cavity estimates.
The secondary tools ran deterministically with their LLM review disabled.
Their hardcoded platform field is tool metadata, not evidence of a separate agent review.
The new J10 caution counts filtered rails as signals: the actual connector has 14
GPIOs, 22 slow rail/control measurement pins and four grounds. Use short individual
leads and appropriate return connections; no high-speed ribbon capability is
claimed. The 14 new PCB findings are the 14 added, still-unrouted GPIO nets.
The numeric score is not EMC acceptance. No claim of simulated/measured compliance.

## Primary sources

- Local `1.Hardware-BPI/1.Schematic/BPI-F2S-SCH_V3.0.pdf`, including J45 page 10.
- Local `4.Docs/page/074_sp7021-schematic/files/plus1 sp7021 176 demo board mp1484 V3_191119.pdf`.
- [Sunplus electrical characteristics](https://sunplus.atlassian.net/wiki/spaces/doc/pages/453116097/8.%2BElectrical%2BCharacteristics), updated March 2025; live page still exposes only part of the operating table to anonymous retrieval.
- [Sunplus reference circuit](https://sunplus.atlassian.net/wiki/spaces/doc/pages/444989441/7.%2BSP7021%2BReference%2BCircuit).
- [TI TUSB320](https://www.ti.com/lit/ds/symlink/tusb320.pdf), [TPS2552 family Rev G](https://www.ti.com/lit/ds/symlink/tps2552.pdf), [TPD12S016](https://www.ti.com/lit/ds/symlink/tpd12s016.pdf).
- [Nexperia PRTR5V0U2X](https://assets.nexperia.com/documents/data-sheet/PRTR5V0U2X.pdf): pins 1 GND, 2/3 I/O, 4 VCC; 1.5 pF maximum signal capacitance.
- [WCH CH347 datasheet](https://www.wch-ic.com/downloads/CH347DS1_PDF.html), local official v1.4 Chinese PDF in the owner's CH347 reference documents.
- [TI SN74CB3Q3245 Rev D](https://www.ti.com/lit/ds/symlink/sn74cb3q3245.pdf): bidirectional switch, active-low OE, Ioff and power-up OE requirements.
- [Nexperia BSS138P](https://assets.nexperia.com/documents/data-sheet/BSS138P.pdf): pin1 gate,2 source,3 drain and low gate threshold.
- [TI SN74LVC1G07](https://www.ti.com/lit/ds/symlink/sn74lvc1g07.pdf): open-drain reset and Ioff.
- [Current OpenOCD CH347 driver](https://github.com/openocd-org/openocd/blob/master/src/jtag/drivers/ch347.c): CH347F SWD, interface4, configurable reset GPIO. Rechecked 2026-12-11; this does not supply a tested SP7021 target configuration.

Current artifact hashes are in artifact-sha256.json. Historical A0/A1 reports are
kept separately and must not be cited as current acceptance. No fabrication or
quotation ZIP has been issued for this unrouted candidate.

## A3 electrical-change scope

`a3-header-change.json` compares native exported netlists against A2 commit
`2dfb16b`. Exactly TP1..22 are removed, J10 is added, and 14 previously NC SoC
GPIOs become P5_0..7/P6_0..5. Every other existing pin connection is unchanged.
All 22 former measurement nets occur on J10. No internal supply is removed or
reassigned as GPIO. Internal rails/VREF are for high-impedance measurement only.

Primary pinmux evidence: archived `4.Docs/page/005_5-pin-multiplex-function/page.md`,
`009_4-pin-description/page.md`, and the package-pin audit. GPIO indices 40..53
are distinct from hardware mux-register selection codes 33..46; header wiring
alone does not configure UART/SPI/I2C/PWM functions or supply missing firmware.
