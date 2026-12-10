# SP7021 compact A1 engineering candidate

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

- [Schematic PDF, 10 A2 sheets](review/sp7021-schematic.pdf)
- [Top](review/placement-top.png), [bottom](review/placement-bottom.png), [perspective](review/placement-isometric.png)
- [Native top pad/courtyard drawing](review/placement-top-pads.pdf), [bottom drawing](review/placement-bottom-pads.pdf)
- [Assembly / header / test-point map](review/assembly-map.pdf), [placement coordinates](review/placement.csv), [BOM](review/bom.csv)
- [ERC](review/erc.rpt), [schematic assertions](review/verification.json), [compact pin/package/distance checks](review/compact-verification.json)
- [Native placement DRC and parity](review/placement-drc.json), [artifact hashes](review/artifact-sha256.json)

## What is fitted

| Connection | Function |
|---|---|
| J1, left USB-C | Dedicated regulated 5 V power; no USB data |
| J3, middle USB-C | Independently powered CH347T JTAG + UART1 bridge |
| J4, right USB-C | SoC USB0 dual role, TUSB320 CC detection and switched host VBUS |
| J2, left short edge | Removable microSD, default boot medium |
| J8, right short edge | HDMI Type A, with level translation and protection |
| J9, upper long edge | Single 2x20 header, actual BPI-F2S V3 J45 pin assignment |
| J7 | External A7 SWD, target voltage reference, reset and ground |
| SW1 / SW2 | Target reset / explicitly arm JTAG after reset |
| J5 / J6 | Boot service shunts; leave both open for SD; J6 alone selects USB host boot |

Do not fit both boot shunts: the resulting eMMC mode is not implemented. USB host
boot from recovery media is distinct from a proven PC device-flashing procedure.
USB role firmware and recovery tools still require validation on this board.

The **CH347T is not CH347F**: mode 3 provides JTAG and UART1, not the CH347F SWD
feature. Onboard JTAG targets the ARM926/8051 TAP. The Cortex-A7 uses separate J7
SWD. No tested OpenOCD target configuration or successful debug attach is claimed.
U18/U19 isolate independently powered target/bridge domains. Reset clears U20,
keeping the JTAG outputs off the shared boot straps until SW2 is pressed after
reset release. Do not hold ARM through reset.

The [BPI map](review/compact-redesign/bpi-f2s-header.csv) preserves all 40 physical
positions and 28 GPIO package pins. I2C0 has fitted 4.7k pull-ups. Header UART pins
8/10 are distinct from the dedicated boot UART on SoC pins 98/99. Examples still
need matching device-tree pinmux and drivers; wiring reuse is not proof that all
archived examples run unchanged. GPIO is 3.3 V, not Raspberry Pi HAT compatibility.

## Hand assembly

Actual footprint audit: **141 x 0603, 27 x 0805 and 5 x 1206**, plus four larger
power inductors and one electrolytic. There are **no 0402 passives**. The 248 board
footprints comprise 244 schematic parts and four mounting holes: 108 front and
140 back. The counted front total includes the four holes and test points.

0603 means imperial 1.6 x 0.8 mm. Larger capacitors preserve practical capacitance
and voltage margin; they are not smaller 0402 substitutions. Copper spacing is
0.2 mm except the documented 0.17 mm fixed U1 pad-to-pad geometry. Default vias
are 0.60/0.30 mm. No via-in-pad, including the SoC EP. References are on the
component side, at least 0.8 mm high, and have zero native silk DRC findings.

This is not an iron-only board. U1 has 0.4 mm pitch and an underside EP; U12 is a
1.6 mm X2QFN CC controller. Both require a suitable paste/hot-air or reflow process.
They are explicit assembly exceptions. U20 was enlarged to a 0.65 mm-pitch DCT
package. Bottom components are kept out from beneath the SoC exposed-pad area;
through-hole connector joints retain access on the opposite side. Full pin and
rail names are in the assembly map; final board silk still needs those service
legends reviewed alongside routing. No machine-placement fiducial approval is claimed.

## Power and boot basis

The Sunplus V3/BPI-F2S reference topology supplies the peripheral rail externally,
uses the internal core and DDR converters, and leaves the internal peripheral
converter disabled. DDR PHY core pins 159/161 use the external peripheral supply;
pin 163 uses 3.3 V. OTP ground is tied through 0 ohms. All required supply domains
remain powered even where a peripheral is unused. Rail and reset test points are
accessible on the front.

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
bulk in sink mode; 1k bleeds receptacle VBUS. Role transitions, unpowered attach,
reverse transients and residual capacitance still need qualification.

Y1 is 27 MHz, Y2 32.768 kHz and Y3 8 MHz for CH347T. Their load values are explicit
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
8. Verify JTAG is disabled during every target reset. Then arm after sampling and
   test the documented ARM926/8051 TAP configuration at a slow clock. Test A7 SWD
   separately with an appropriate probe; record tool/config versions and ID results.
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
`assembly_map.py` regenerates the current assembly document.

Legacy A0 placement scripts are disabled to prevent accidental replacement of A1.
Old reports in `review/history-a0/` are historical evidence only. No other board
project, vendor repository or home-directory Git boundary was modified.
