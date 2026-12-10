# SP7021 minimal boot board — schematic A0

The five-sheet native schematic is implemented and passes the checks in `review/`.
It is an engineering review baseline, **not a fabrication release**. The original PCB
is still empty (79 bytes): there is no existing placement to approve. Do not order
boards from this directory yet. The earlier empty schematic was reconstructed only
after inspecting the backups and source evidence in `../recovery-2026-12-10/`.

Open `sp7021.kicad_pro`, then `sp7021.kicad_sch`. Read the printable
[schematic PDF](review/sp7021-schematic.pdf), [BOM](review/bom.csv),
[ERC report](review/erc.rpt) and [verification results](review/verification.json).
Local symbol and footprint tables make the schematic's dependencies explicit.
The generator is in `scripts/`; do not regenerate over subsequent manual edits
without reconciling them. Nothing was staged or committed through the home repository.

## Minimal scope and actual status

The owner's “512Mb version” is interpreted as the vendor's 512 MB **SP7021-IF**.
The chip marking and applicable silicon revision remain unconfirmed; 512 Mb and
512 MB are different capacities. U1 is LQFP176 with exposed ground pad 177.
There is no external DDR routing. The board includes regulated 5 V input,
3.3 V and external 1.249 V conversion, internal core/DDR converters,
all required filtered supplies, 27 MHz and 32.768 kHz crystals, reset supervision,
removable microSD boot, USB0 host recovery, UART0 and SWD.
No HDMI, Ethernet, display, eMMC, NOR, USB bridge or inherited board size is included.

192 physical parts include 28 test points, decoupling for all supply pins and
ESD on externally accessible SD/USB signals. “Minimal” here means a serviceable
boot board, not the smallest possible component count. Unused peripheral supplies
remain powered. Native netlist comparison covers every component pin and all
177 SoC package connections, with separate assertions for 37 critical SoC pins.
Footprint pad coverage passes; all local footprints loaded through KiCad's native
parser. KiCad emitted three enum-initialization assertions during that Python API
check, but returned every footprint. ERC reports zero errors and warnings using
the existing project settings; its four ignored checks are listed in the report.
These are static checks, not evidence of successful boot or electrical qualification.

## Review decisions

- V3 reference topology is followed: external peripheral supply; internal 1.2 V
  converter disabled, pin 171 NC and pin 172 decoupled without a false power flag.
  DDR PHY core pins 159/161 use 1.249 V, not the misleading 1.5 V web diagram.
  Pin 163 uses 3.3 V. OTP pin 173 is grounded through 0 ohms.
- AP63201WU-7 forced-PWM converter uses 34.8 k/62 k, 0.1% feedback resistors.
  The reference/resistor-only range is 1.2357–1.2624 V. This is not a total
  transient/ripple/temperature bound. Its 2 A rating exceeds the vendor's 1.7 A
  estimate, but the thermal margin still needs layout and measurement.
- AP63203WU-7 supplies 3.3 V, including both internal-converter inputs. Its 2 A
  rating is a constraint on their combined demand; it is not a proven rail budget.
  The 4.7 uH choice is above the datasheet's typical 3.9 uH; transient/startup
  verification remains required. Wurth inductors have ample published saturation
  ratings. Final ceramic selections must meet effective capacitance at DC bias.
- F1 is Littelfuse 1812L300MR, 3 A hold at the specified reference temperature,
  6 V rated. It is not a precision current limiter; derate it for board temperature.
  Use regulated 5 V within the converter and USB requirements, a current-limited
  supply, correct polarity and adequately rated wiring. No reverse-polarity circuit.
- U4 TLV803EA30DBZR supervises AO_3V3 at nominal 3.08 V, with at least 130 ms
  reset delay. It does not monitor every rail or prove power sequencing. Capture
  the complete startup/brownout waveforms; the internal SoC LVD remains relevant.
- Default MX6..2 straps are 00111 (SD). J6 alone selects 10111 (USB host boot/ISP).
  Both shunts select an unsupported eMMC mode. Change straps while unpowered.
  A fitted high-select shunt yields approximately 3.0 V at nominal AO supply.
- UART0 pins 98/99 connect through two SN74LVC1T45 buffers with independent
  adapter supply. J3: 1 GND, 2 adapter 3.3 V INPUT, 3 to adapter RX, 4 from
  adapter TX. Do not use RS-232 levels. The adapter supply must be 3.3 V.
  Check powered/unpowered backfeed in both directions on the first article.
- USB-A is a host connector for recovery media. It is not a PC device-flashing
  port. TPS2051BD supplies current-limited VBUS; OC_N is available on GPIO pin174,
  but software must configure that GPIO. Do not use a PC-to-PC USB-A cable.
  The 150 uF bulk is polarized EEEFT1C151AP, 16 V, 6.3 x 5.8 mm, pin1 positive.
- SWD uses pins 102/103. JTAG is not exposed because it overlaps straps/NOR.
  The SWD probe must sense VTREF and tri-state when target power is absent.
- The SD connector's A/B detect contacts close on insertion; KiCad calls them
  pads9/10. The ESD arrays add capacitance; verify SD timing and USB eye quality.

## Placement requirements and release holds

No placement or routing has been created or qualified. Next, choose the SoC rotation
from connector/pin groups, then place converter loops, per-pin bypass capacitors,
DDR references and crystals before connectors determine the outline. Reserve a
continuous GND reference, accessible top-side test points, short return paths and
USB 90-ohm routing using the chosen stackup. Use the shared PCB/schematic skills.

No vias in pads, including EP. Route EP ground to off-pad vias. The custom footprint
adds the missing 9.3 mm square EP with 16 paste windows, about 60% paste coverage;
this is a proposed assembly treatment, not a thermally qualified solution. Confirm
pin-1 orientation, package drawing, stencil and heat removal with the actual part
and assembly process. Stock connector footprints still need final dimensional
comparison with purchased MPN drawings, especially USB-A and solderable clearances.

General spacing is at least 0.2 mm. The QFP's 0.23 mm lands at 0.4 mm pitch leave
0.17 mm adjacent-pad spacing. This is a **proposed board-specific footprint
exception only**, not authorization to reduce routing clearance everywhere.
Record fabricator acceptance and mask capability before releasing it. No other
spacing/no-via-in-pad exceptions are approved. Wurth's between-pad restriction
is present as a footprint keepout. Review copper clearance at SD socket keepouts.

The release-blocking source issue is the conflict between old SP7021 PDF voltage
limits and newer vendor web guidance/reference circuits. The old core absolute
maximum conflicts with newer nominal guidance; old peripheral limits also do not
cover the full computed 1.249 V tolerance range. Obtain the electrical specification
applicable to the owned IF silicon before fixing acceptance limits or powering an
assembled board. A clean ERC cannot resolve that conflict. A package marking alone
is useful identification, but does not replace applicable electrical documentation.

## First-article sequence

1. Before assembly release: resolve the silicon specification, complete rail/current
   and temperature budgets, select ceramic MPNs by bias curves, verify all land
   patterns, complete placement/routing, run native DRC and schematic/PCB parity,
   review every layer and manufacturing output. No orderable PCB exists now.
2. Before power: microscope inspection of QFP/EP assembly, polarity and solder bridges;
   resistance-to-ground checks on each rail with the board unpowered. Record values
   and instrument conditions; do not impose arbitrary resistance cutoffs on SoC rails.
3. First controlled power: use a current-limited 5 V supply and qualified current
   limit appropriate to startup. Capture 5 V, 3.3 V, peripheral, core and DDR rails
   and RESET_N together. Stop for abnormal current, wrong voltage or rapid heating.
   Compare sequencing, ripple and limits with the resolved silicon specification.
   Probe rail test points with short grounds; avoid loading crystal pins directly.
4. Establish UART: supply the adapter side separately and capture the complete log.
   Start with the vendor image's configured baud rate (saved reference uses 921600).
   Verify idle levels and no phantom powering with each side powered alone.
5. Boot from a known, checksummed vendor SD image compatible with IF memory size.
   Save image/build IDs, straps, serial log and cold-start conditions. Check detected
   memory; stress usable RAM without overwriting reserved firmware/device regions.
   Repeat cold boots, warm reset, slow power ramps and brownouts.
6. With power off, fit J6 only and test USB host ISP/recovery using the vendor's exact
   recovery media procedure. Confirm enumeration, VBUS ramp, overload response and
   recovery from a deliberately nonbootable removable SD card. Do not program OTP.
7. Exercise SD read/write and USB transfer under CPU/memory load. Measure regulator,
   inductor and SoC temperature across intended ambient/load. Check crystal startup,
   reset integrity and SD/USB margins. Log failures as well as successful boots.

Current upstream support, reproducible firmware builds and board-specific tests are
not established by this schematic. The earlier software audit remains in the recovery
report; no claim of upstream-ready boot, working hardware or successful RAM tests is made.

## Reproduce static checks

Run from this folder. Unsetting APPDIR/APPIMAGE avoids Orca's unrelated KiCad library lookup.

```sh
python3 scripts/generate.py
python3 scripts/footprints.py
env -u APPDIR -u APPIMAGE kicad-cli sch erc --exit-code-violations -o review/erc.rpt sp7021.kicad_sch
env -u APPDIR -u APPIMAGE kicad-cli sch export netlist --format kicadxml -o review/sp7021.net.xml sp7021.kicad_sch
env -u APPDIR -u APPIMAGE kicad-cli sch export pdf -o review/sp7021-schematic.pdf sp7021.kicad_sch
python3 scripts/verify.py
```

The five rendered pages were visually reviewed. Native PDF/netlist/ERC output is from
KiCad 10.0.6. `review/artifact-sha256.json` identifies this review's CAD/output files.

## Primary references

The SoC pin/source comparison, V3 schematics, package drawing, software provenance
and conflicting rail guidance are preserved in `../recovery-2026-12-10/`.
Downloaded component manufacturer PDFs are in `datasheets/`; see BOM source URLs.
Additional checked sources:

- [Littelfuse 1812L family, 2024 revision](https://www.littelfuse.com/assetdocs/resettable-ptcs-1812l-datasheet?assetguid=ca5c80cb-504e-4a8a-8e74-0107520a1717)
- [Panasonic EEEFT1C151AP dimensions and ratings](https://industrial.panasonic.com/ww/products/pt/aluminum-cap-smd/models/EEEFT1C151AP)
- [Wurth 74437346047](https://www.we-online.com/components/products/datasheet/74437346047.pdf)
- [Wurth 74437346022](https://www.we-online.com/components/products/datasheet/74437346022.pdf)
- [Hirose DM3D-SF manufacturer drawing EDC3-156814, distributor-hosted](https://media.digikey.com/PDF/Data%20Sheets/Hirose%20PDFs/DM3D-SF.pdf)
