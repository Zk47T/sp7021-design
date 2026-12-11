# SP7021 compact A4 engineering candidate

The corrected native project is **90 x 50 mm, four layers, two-sided assembly**.
It implements the owner's HDMI / microSD / three USB-C / BPI-F2S header arrangement.
The design target is **SP7021-IF, 512 MB RAM, LQFP176 with exposed ground pad 177**.
The owner identifies the part as IF; the full package marking and revision have not
been inspected. There is no external DDR bus to route.

**Implemented schematic and placement; routing approval HOLD.** No tracks or vias
have been added. This is not a fabrication release, successful boot demonstration,
or quotation package. The [engineering review](review/compact-review.md) separates
checks that pass from the specific unresolved work.

## Open and review

Open `sp7021.kicad_pro`, then the schematic or PCB. Reload files if KiCad still
shows the previous 100 x 90 mm baseline. Symbols, footprints and preview models
are project-local. Model envelopes are identified in `review/model-manifest.json`.

- [Schematic PDF, 10 A2-size sheets](review/sp7021-schematic.pdf)
- [Top](review/placement-top.png), [bottom](review/placement-bottom.png), [perspective](review/placement-isometric.png)
- [Native top pad/courtyard drawing](review/placement-top-pads.pdf), [bottom drawing](review/placement-bottom-pads.pdf)
- [Assembly / header / rail map](review/assembly-map.pdf), [placement coordinates](review/placement.csv), [fitted BOM](review/fitted-bom.csv), [full reference inventory](review/bom.csv)
- [ERC](review/erc.rpt), [schematic assertions](review/verification.json), [compact pin/package/distance checks](review/compact-verification.json)
- [Native placement DRC and parity](review/placement-drc.json), [artifact hashes](review/artifact-sha256.json)

## What is fitted

| Connection | Function |
|---|---|
| J1, left edge above SD | Dedicated regulated 5 V power; no USB data |
| J3, left edge below SD | Independently powered CH347F A7 SWD + UART0 bridge |
| J4, bottom edge | SoC USB0 dual role, TUSB320 CC detection and switched host VBUS |
| J2, left short edge | Removable microSD, default boot medium |
| J8, right short edge | HDMI Type A, with level translation and protection |
| J9, upper long edge | Outer 2x20 header, unchanged BPI-F2S V3 J45 pin assignment |
| J10, aligned below J9 | Custom 2x20: 14 extra GPIOs, all 22 former measurement signals, four grounds |
| J7 | Fitted 1x6 / 2.54 mm A7 SWD header; remove R44/R45 before attaching an external probe |
| SW1 / SW2 | Edge-accessible RESET / USB BOOT buttons |
| J5 | Bare ARM926/8051 target JTAG pads for an external probe; no onboard switching |

SD is the fitted default. Hold BOOT while pressing/releasing RESET to select
USB mass-storage boot/ISP; release BOOT after strap sampling. This is not a proven
PC-side USB device flashing protocol. No eMMC selector or DEBUG ARM button remains.

U17 is now **CH347F QFN28**, visible on the front beside J3. UART0 connects to the
SoC boot console; TCK/TMS act as A7 SWCLK/SWDIO. U5 is a bidirectional bus switch,
so SWD turnaround does not need a direction signal. U6 provides open-drain system
reset from CH347 GPIO3. The supervised RESET_N gates U5: UART/SWD connect after
reset releases. Onboard connect-under-reset is unavailable; J7 permits an external
probe after removing R44/R45. Bridge and target supplies remain separate; the isolation
and reset paths have power-off specifications, but rail-ramp behavior still needs
qualification. No successful hardware debug attach is claimed.

J5 is **the SP7021 ARM926/8051 TAP**, not CH347 JTAG output. External-probe TDI and
TRST share boot straps MX2/MX6: keep the probe high-impedance through every reset
and while target power is off; enable only after strap sampling. No automatic
strap isolation is fitted. VTref on J5/J7 is sense only. Remove R44/R45 when using
an external A7 SWD probe on J7 to prevent two drivers sharing SWCLK/SWDIO.

The [BPI map](review/compact-redesign/bpi-f2s-header.csv) preserves all 40 physical
positions and 28 GPIO package pins. I2C0 has fitted 4.7k pull-ups. Header UART pins
8/10 are distinct from the dedicated boot UART on SoC pins 98/99. Examples still
need matching device-tree pinmux and drivers; wiring reuse is not proof that all
archived examples run unchanged. GPIO is 3.3 V, not Raspberry Pi HAT compatibility.

## Two aligned headers

J9 retains the BPI-F2S pin assignment. J10 is a separate **custom** header, not a
second BPI connector: 14 GPIOs (P5_0..7 and P6_0..5), 22 measurement signals from
the former TP1..22 bank, and GND on pins 6/16/20/40. The new GPIOs were previously
NC and do not take pins from SD, HDMI, boot straps, UART or SWD/JTAG. They require
appropriate software pinmux; no new peripheral firmware has been tested.

Both are ordinary 2x20 / 2.54 mm through-hole headers, at x = 20 mm with pin-1
y = 4.40 / 10.50 mm. There is a 1.02 mm nominal plastic-body gap and 11.03 mm from
the inner header body to the SoC's top lead tips. They are not a standard single
4x20 connector. The [header review](review/header-placement-review.json) checks
underside solder access and records the movement of affected components.
Install underside parts and the SoC before the tall headers.

A4 lowers the SoC by 8.5 mm and reserves the strip below the headers for two
pin-map bands: **J9 upper, J10 lower**. Each physical column has its **odd-pin
name on the left and even-pin name on the right**. Pin 1/2 and 39/40 are marked
at both connector ends. `P1.4` means GPIO_P1_4; abbreviated supply names are
expanded in the assembly map. J7 has six labels directly below its pins.
Header map text is 0.8 mm with 0.15 mm strokes; it is clear of populated bodies
and pad openings. Confirm this density against the chosen fabricator's silk process.

Power and debug USB-C now flank microSD on the left; HDMI remains on the right
and OTG below. The board remains 90 x 50 mm. A 12.4 mm USB cable-housing envelope
has 1.1 mm clearance to an 11 mm-wide card on either side. This is a review
assumption; wider overmolds and real card extraction require first-article checking.
J7 remains an external A7 SWD connection, with the same pin assignments as A3.

## Hand assembly

The [component audit](review/component-audit.json) separates **206 fitted parts**
from **two bare ground lands, one bare service-pad group and four holes**.
This is 10 fewer soldered parts than A1 (216). Required supply decoupling was retained.
There are 209 schematic references and 213 PCB footprints in total.

| Function | Fitted parts |
|---|---:|
| SoC, converters, power filters and decoupling | 102 |
| Clocks, reset, boot and DDR references | 27 |
| microSD boot | 13 |
| CH347F SWD/UART, power and isolation | 30 |
| USB OTG role control, VBUS switching and protection | 22 |
| HDMI | 5 |
| BPI header and I2C pulls | 3 |
| Additional GPIO / rail-sense header | 1 |
| Dedicated power USB-C and CC pulls | 3 |

Actual R/C/L packages: **134 x 0603, 27 x 0805, 5 x 1206**, four larger power
inductors and one electrolytic. **No 0402**. Both sides carry 0603 components.

0603 means imperial 1.6 x 0.8 mm. Larger capacitors preserve practical capacitance
and voltage margin; they are not smaller 0402 substitutions. Copper spacing is
0.2 mm except the documented 0.17 mm fixed U1 pad-to-pad geometry. Default vias
are 0.60/0.30 mm. No via-in-pad, including the SoC EP. References are on the
component side, at least 0.8 mm high, and have zero native silk DRC findings.

This is not an iron-only board. U1 has 0.4 mm pitch and an underside EP; U12 is a
1.6 mm X2QFN CC controller; U17 is the requested CH347F QFN28. These require a
suitable paste/hot-air or reflow process and are explicit assembly exceptions. Bottom components are kept out from beneath both the SoC and CH347F exposed-pad areas;
through-hole connector joints retain access on the opposite side. Full pin and
rail names are in the assembly map; the 22-pad bank is replaced by J10. Full J10 pin names and coordinates are in
[supplemental-header.csv](review/supplemental-header.csv); all 80 J9/J10 pins and six J7 pins have front-side silkscreen labels. No machine-placement fiducial approval is claimed.

## Power and boot basis

The Sunplus V3/BPI-F2S reference topology supplies the peripheral rail externally,
uses the internal core and DDR converters, and leaves the internal peripheral
converter disabled. DDR PHY core pins 159/161 use the external peripheral supply;
pin 163 uses 3.3 V. OTP ground is tied through 0 ohms. All required supply domains
remain powered even where a peripheral is unused. Rail and reset measurements are
accessible on the front through J10. Internal supplies and DDR_VREF are sense only;
no external loads, shunts, or injected voltage. Edge ground lands TP23/TP24 remain.

U2 AP63203WU-7 produces 3.3 V; U3 AP63201WU-7 with 34.8k/62k 0.1% feedback gives
1.249 V nominal. Reference/resistor corners alone give 1.2357–1.2624 V. This is not
a total ripple/transient bound. Published old and newer SP7021 voltage tables
conflict; IF capacity identification alone does not settle which limits apply.
The combined 3.3 V load budget, critical capacitor effective capacitance, startup,
power-entry current advertisement/inrush and thermal design remain open gates.

J1, J3 and J4 VBUS domains are separate. A 5.1k USB-C Rd pair does not guarantee
that a source advertises 3 A. J1 currently requires a qualified regulated 5 V / 3 A
supply; USB-C power-entry compliance has not been established. U7 TPS2552 uses
43.2k for a modeled approximately 0.54–0.68 A current-limit range, preserving
margin for a 500 mA USB2 host load. Opposed PMOS devices disconnect the 150 uF host
bulk in sink mode; 1k bleeds receptacle VBUS. C90 is now 2.2 uF nominal, correcting
the former 0.1 uF below TI's UFP minimum. Its selected MPN must deliver 1–10 uF
effective capacitance at 5 V; qualification is still open. Role transitions, unpowered attach,
reverse transients and residual capacitance still need qualification.

Y1 is 27 MHz, Y2 32.768 kHz and Y3 8 MHz for CH347F. Their load values are explicit
starting choices tied to the selected crystals, not measured startup/drive proof.
The reset supervisor watches AO_3V3; it does not monitor every rail.

## First-article plan

Do not order or power this candidate as a released design. After the electrical
and routing gates close, use a current-limited supply and record measured results:

1. Inspect polarity, pin 1, all QFP leads and the EP solder process. Check each
   rail-to-ground and adjacent-rail resistance; low core resistance alone is not a short.
2. Qualify the external regulators with suitable isolation/dummy loads before
   exposing the SoC to an unreviewed rail. Capture all supply, reset and strap
   waveforms through startup, reset, brownout and power-off against applicable limits.
3. Inspect clocks with suitable low-loading probes. Confirm stable SD strap state.
   Start UART at the vendor X-Boot configuration, 921600 baud, and record the build.
4. Boot a documented vendor BSP image from SD. Verify the 512 MB memory configuration
   and test only safe free RAM; record CPU/SD stress, temperature and rail minima.
5. Test J3 only, J1 only, both plug orders, bridge unplug and target power-off.
   Check UART enumeration, isolation and absence of unwanted rail back-power.
6. Test J4 in both cable orientations, sink and source roles, detach/discharge,
   current-limit/fault operation and recovery media. Verify host-bulk isolation;
   a successful USB enumeration alone is not a recovery test.
7. Confirm HDMI 5 V/HPD/DDC behavior and a supported display mode. Check actual
   differential routing/return planes and signal integrity before compliance claims.
8. Confirm CH347F UART0 and A7 SWD coexistence, bidirectional turnaround and
   GPIO3 open-drain reset at a slow SWD clock. Record OpenOCD build/config and
   actual debug IDs. Separately test external JTAG via J5 only after sampling,
   with probe outputs high-impedance during target reset/off. Verify that attaching
   the external probe does not change boot mode. Never use two A7 SWD drivers.
9. Run the mapped BPI I2C, SPI and PWM examples individually with the correct mux
   profile. Perform 20 cold starts, 20 resets and a one-hour RAM/CPU/SD load run.

Software support was rechecked from remote source on 2026-12-10 in the
[recovery audit](../recovery-2026-12-10/README.md). Upstream source support is partial;
no ready custom-board upstream boot chain, software build or hardware test has
been demonstrated. Start from the vendor boot chain and record exact revisions.

## Regeneration and history

Do not regenerate over manual work. Work in a separate checkout or review copy.
`generate.py`, `footprints.py` and `prepare_models.py` produce schematic/dependencies;
export the netlist/ERC/PDF before `verify.py`. `compact_place.py --output DIR`
creates a separate unrouted candidate and refuses the active project directory.
`compact_labels.py --board-dir DIR` labels that candidate;
`compact_verify.py --board-dir DIR` compares its actual PCB pins and geometry.
`header_review.py` compares A4 against committed A3, checks unchanged native pin nets and validates all 86 pin labels.
`component_audit.py` separates fitted parts from bare pads and writes the fitted BOM.
`assembly_map.py` regenerates the current assembly document.

Legacy A0 placement scripts are disabled to prevent accidental replacement of the compact board.
Old reports in `review/history-a0/` and `review/history-a1/` are historical evidence only. No other board
project, vendor repository or home-directory Git boundary was modified.
