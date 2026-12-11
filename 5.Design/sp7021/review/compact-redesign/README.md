# Compact-board requirements and BPI header mapping

The owner's 2026-12-11 correction supersedes the large boot-test board's form
factor and reduced interface scope. The former 100 x 90 mm CAD is historical. The active A1 project now implements
the corrected schematic and a 90 x 50 mm two-sided placement. See the
[current engineering review](../compact-review.md); routing approval remains on hold.

## Required board

- Compact, elongated board following the supplied connector arrangement. Grow
  beyond the earlier 65 x 30 mm concept only as actual footprints, routing and
  hand-soldering access require. The current placement candidate measures 90 x 50 mm.
- HDMI at one short edge and microSD at the opposite short edge.
- One 2 x 20, 2.54 mm GPIO header along one long edge, as explicitly selected by
  the owner. A4 places power/debug USB-C beside microSD on the left; OTG remains on the bottom edge.
- USB-C functions: dedicated board power, SoC OTG, and onboard USB debug plus
  UART console. The debug port requires a real USB bridge, not raw JTAG signals
  on a USB connector. Keep A7 SWD distinct from ARM926/8051 JTAG and resolve
  boot-strap interference. CH347T mode3 and reset-cleared target isolation are now implemented;
  debug operation has not been tested.
- Preserve BPI-F2S header pin-to-SP7021-GPIO assignments so the archived BPI/
  Sunplus examples can be reused. Do not impose an independent Raspberry Pi
  pin map or promise Raspberry Pi software/HAT compatibility.
- Prefer 0603 passives on both sides, retaining larger parts where ratings and
  effective capacitance require them. Preserve practical soldering/inspection
  access, labelled pins and rail test points, reset and recovery access.
- No automatic inheritance of the old proposal's Ethernet, Wi-Fi, SPI-NOR,
  EtherCAT or FPGA additions. Those are outside this confirmed correction.
- Routing follows only after the complete corrected schematic and placement
  pass engineering review. A versioned quotation ZIP follows checked routing.

## Header: verified reference mapping

`bpi-f2s-header.csv` and `.json` give all 40 positions, all 28 unique GPIO package
pins and their G_MX/pinmux indices. Mapping was checked against BPI-F2S V3 J45,
the archived BH1750 header schematic, and the existing vendor package-pin audit.
The native A1 netlist is checked independently against every header position
and each associated SoC package pin.

Reference sources:

- `1.Hardware-BPI/1.Schematic/BPI-F2S-SCH_V3.0.pdf`, page 10, J45 / CON40A.
- `4.Docs/page/053_install-rohm-digital-ambient-light-sensor-ic-bh1750-on-sp702/media/image-20200217-110843.png`.
- `5.Design/recovery-2026-12-10/pin-audit.csv`.

Paths above are relative to the project root. The large archived documents remain
local; the JSON records the tutorial source paths and hashes.

| Example | Physical header pins | Required pinmux |
|---|---|---|
| BH1750 / I2C0 | SDA 3; SCL 5 | G_MX12 DAT; G_MX13 CLK |
| MCP2515 / SPI0 | CS 22; MISO 24; MOSI 26; SCK 28; IRQ 32 | G_MX24 EN; 26 DI; 28 DO; 29 CLK; 32 GPIO_INT0 |
| PWM0..3 | 35, 38, 37, 40 | G_MX36, 37, 38, 39 |

Eleven tutorial `SPPCTL_IOPAD` entries were independently matched to the derived
GPIO indices. This validates wiring/configuration correspondence, not a compiled
or hardware-tested example.

The MCP2515 example deliberately does not use the conventional SPI-labelled pins
19/21/23 in the header figure. Pinmux makes those labels configuration-dependent.
Silkscreen should prioritize physical numbers and `Pport_bit` identity; describe
selected peripheral roles in the firmware/example documentation.

The PWM tutorial introduction says pin36 once, but its schematic, detailed pin
mapping and mux entries identify **pin37** for PWM2/G_MX38. Pin36 is P4_3/G_MX35.
Use the resolved mapping rather than repeating the prose typo.

Header UART pins 8/10 are P1_6/P2_0, not the dedicated boot console on SoC pins
98/99. The onboard debug USB UART must serve the dedicated boot console; preserve
header UART availability and validate its configured peripheral separately.

Power pins: 3.3 V at 1/17; 5 V at 2/4; GND at 6/9/14/20/25/30/34/39. Match BPI's
I/O supply domain and review I2C pull-ups in the redesigned circuit. Header power
budget and backfeed behavior still require design; wiring compatibility alone
is not a safe external-load rating.

The original examples target particular BSP kernels. Reuse the same physical
wiring and GPIO assignment, then adapt device-tree bindings, enabled drivers,
bus numbering and userspace interfaces to the selected software revision. Do
not claim all examples run unchanged or can enable conflicting pinmux profiles
simultaneously. No build or hardware demonstration has been performed here.
