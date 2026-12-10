# SP7021 recovery and minimal-board brief — 2026-12-10

Historical recovery snapshot, taken before schematic reconstruction. The subsequent A0
implementation and current limitations are documented in [the design README](../sp7021/README.md).
The original-file observations below describe the recovered state, not the current schematic.
Hardware validation remains unfinished.
The owner reports owning the “512Mb version”. Intended target is **SP7021-IF, 512 MB DDR3**;
confirm the actual package marking before freezing the BOM. The vendor uses MB (bytes),
not Mb (bits). No evidence of a working custom SP7021 board was recovered.

## Project boundary and recovered state

The work scope is `/home/zk47/Project/4.sp7021` only. This is the intended standalone
project boundary, but it is **not currently a Git repository**: Git resolves to `/home/zk47`.
No staging, commits, initialization, checkout, reset, fetch or submodule updates were performed.
Do not use the home repository to version these files. A future standalone repository must
explicitly exclude or register nested third-party repositories, large reference assets and tool binaries.
This report and evidence are ordinary files under `5.Design/recovery-2026-12-10/`.
Other board projects are outside this boundary.

`repository-inventory.json` records all 20 nested repositories, their actual roots, HEADs,
remotes and tracked status. The BSP is a superproject with its own nested repositories;
Yocto, tool and symbol repositories are independent. None is the hardware project root.
The `.history` repository has one initial snapshot; its recorded files are absent inside
its own worktree and appear as deletions. It was read without repairing it.

| Material | Recovered result |
|---|---|
| `5.Design/sp7021/sp7021.kicad_sch` | 230 bytes; no symbols or wires |
| `5.Design/sp7021/sp7021.kicad_pcb` | 79 bytes; no footprints, tracks or outline |
| July and September KiCad backups | Same empty schematic and PCB; project/preferences only otherwise |
| `5.Design/sp7021/.history` | One commit, `e5c2d2a`; same empty CAD, 2-byte project file |
| `minimal-design/sp7021` | Settings/preferences; September 6 ZIP is empty; September 7 ZIP contains settings/preferences, no circuit |
| `SP7021_KICAD` | Third-party legacy library at `8fdd988`; not an implemented design |
| Documentation | Original pages are in **`4.Docs/page/`**, not `pages/`; many README/design-step relative links are stale |

`cad-inventory.json` preserves hashes, sizes and ZIP member hashes. Original CAD, archives,
proposal and library files have not been modified. An existing KiCad lock file was left alone.
The old `design-step.md` is historical intent, not approval: 65×30 mm, Pi headers, Ethernet,
HDMI, Wi-Fi, USB gadget and peripheral staging are not requirements for this restart.

## Primary sources and precedence

The following archived vendor sources were read as HTML/PDF/images, rather than relying
on the archive's summary. Several Markdown pages contain `[TABLE]` in place of actual data.

- [Features](https://sunplus.atlassian.net/wiki/spaces/doc/pages/452984874): archive `004_2-features`.
- [Pin description](https://sunplus.atlassian.net/wiki/spaces/doc/pages/453181579): `009_4-pin-description/page.html`.
- [Reference circuits](https://sunplus.atlassian.net/wiki/spaces/doc/pages/444989441): `002_7-sp7021-reference-circuit`.
- [Electrical characteristics](https://sunplus.atlassian.net/wiki/spaces/doc/pages/453116097): `006_8-electrical-characteristics`.
- [Reset sequence](https://sunplus.atlassian.net/wiki/spaces/doc/pages/453116106/9.+Power+On+Down+Reset+Sequence): use the archived `007_9-power-ondown-reset-sequence/page.md` source link if this URL changes.
- [Package drawing](https://sunplus.atlassian.net/wiki/spaces/doc/pages/453181652): `010_10-physical-dimension/media/1.jpg` through `4.jpg`.
- [Boot selection](https://sunplus.atlassian.net/wiki/spaces/doc/pages/460981046): `016_selection-of-boot-devices-of-sp7021`, especially `image-20190821-083137.png`.
- [SD boot guide](https://sunplus.atlassian.net/wiki/spaces/doc/pages/455180332): `015_sdcard-boot-user-guide`.
- [Vendor schematic](https://sunplus.atlassian.net/wiki/spaces/doc/pages/447414282): `074_sp7021-schematic/files/plus1 sp7021 176 demo board mp1484 V3_191119.pdf`, sheets 2–4 visually inspected.

All archive paths above are relative to `4.Docs/page/`. The separate datasheet PDF is
`001_sp7021-datasheet/files/PLUS1 SP7021 Datasheet.pdf`. It contains older electrical
limits that conflict with the web tables; do not merge these into invented limits.
The locally saved BPI-F2S schematic is byte-identical to the vendor reference.
These are one source, not independent confirmations.

## Package and library audit

The vendor specifies **20×20 mm LQFP176-EP**, 22×22 mm lead span, 0.4 mm lead pitch,
and a **9.3×9.3 mm exposed pad** in the package drawing. The exact purchased marking
and applicable package revision remain to be checked. IS is 128 MB; IF is 512 MB;
there is no external DDR bus to route, but external DDR supply/reference circuits remain necessary.

`pin-audit.csv` compares all 176 lead numbers/names against the vendor HTML table.
Every community name is contained in the corresponding normalized vendor aliases;
this is a name/number consistency check, not a verification of all mux modes or ERC types.
The symbol uses 140 unspecified electrical pin types, 34 power inputs and two outputs.
It is a single large legacy symbol with an unresolved generic footprint identifier.

**Confirmed defect:** both the symbol and footprint omit **177 / E-PAD / GND**.
Vendor schematic sheet 4 explicitly connects E-PAD 177 to ground. The community
footprint contains exactly 176 pads; its description cites ON Semiconductor CASE
566DB instead of the SP7021 package. Do not use it as-is. Its 0.23 mm lead lands at
0.4 mm pitch leave 0.17 mm gaps, below the owner's general 0.2 mm clearance target.
A local lead-pad exception will be needed if those dimensions are retained after checking
Sunplus's package/assembly requirements. The STEP file is not dimensional approval.

Next library work: project-local functional multi-unit symbol including EP, correct electrical
types and all mux/strap aliases; independently checked land pattern, pin-1 orientation,
EP paste segmentation, courtyard and 3D alignment. The no-via-in-pad rule applies to
this large EP too. A surface ground path with off-pad vias must be evaluated electrically
and thermally; no thermal-via array is implicitly authorized.

## Power networks — verified mapping, unresolved operating limits

Names such as DCDC09/12/15_VO denote switch outputs at the package. The filtered
rail is **after the inductor**. Do not connect a load directly to the switch node or
use one net name for both sides merely because the reference reuses “VO”.

| Domain | Package pins / implementation evidence |
|---|---|
| 3.3 V I/O | 4, 24, 45, 78, 109; filtered/decoupled VDD33 branch |
| Always-on 3.3 V | AO33V 121; keep reset/startup valid as this supply rises |
| USB/PLL 3.3 V | USB 129, PLL 155, DDR PLL 163; separate vendor filter branches |
| Core “0.9 V” | VIN 59, SW 60, feedback 58, return 61; loads 33/36/57; V3 uses 4.7 µH/2.5 A L20, output capacitors and filtered core branch |
| Peripheral “1.2 V” | VIN 172, SW 171, return 170; loads 23/46/79/108/154, 34/55, 35/56, 136/153/156, DDR PHY 159/161 |
| DDR 1.5 V | VIN 167, SW 168, return 169; 4.7 µH/2.5 A L21, capacitors; KGD 157/166 and PHY I/O 158/160/162 have filtered branches |
| DDR reference | 164: V3 has 2 kΩ 1% / 2 kΩ 1% divider from DDR3_VDDQ and two 100 nF capacitors; 165: 240 Ω to GND |
| Ground | EP 177 plus converter returns 61/169/170; deliberate low-inductance connections |
| OTP | 173: vendor pin table says pull to GND normally; 2.5 V only for OTP programming. V3 uses 0 Ω to ground. No OTP programming is needed for initial bring-up. |
| RTC / power control | RTC_VBAT 122 and PWR_EN 120 require explicit treatment even if battery/suspend features are omitted; do not leave them to accidental defaults |

The V3 reference uses an **external MP1484 supply labelled 1.25 V / 3 A**. Internal
1.2 V input bead L9 and output inductor L22 are NC in the reference. Do not populate
both sources or assume all three internal converters suffice. The vendor says external
1.2 V power is needed above 1200 mA, while its electrical-characteristics note quotes
about 1700 mA at the worst case. Preliminary architecture: external regulated peripheral
rail, internal core/DDR converters, with exact regulator and sequencing still to be designed.

Important source conflicts:

1. Web DC table calls the “0.9 V” rail 0.90–1.00 V, nominal 0.95 V, and the “1.2 V”
   rail 1.18–1.32 V, nominal 1.25 V. The older PDF lists different values, including
   a 0.945 V core absolute maximum. These cannot safely be combined. Obtain the
   applicable IF/revision limits before selecting limits, feedback or undervoltage thresholds.
2. The web 1.5 V diagram places a branch labelled DDR3_1.2CORE on 1.5 V. Vendor V3
   sheet 3 instead feeds DDR3_1.2CORE from DCDC12_VO, through L16; sheet 4 maps it to
   pins 159/161. Use the V3 topology as the working interpretation, retain this discrepancy
   for vendor confirmation, and never silently power those pins from 1.5 V.
3. Pin 163 is explicitly **3.3 V** DDR PLL despite appearing in the 1.5 V section.
4. Crystal guidance differs: V3 uses 27 MHz, 4.7 kΩ feedback and 22 pF loads; web text
   offers 18 pF and an alternative 1 MΩ/10 pF EMI circuit. Choose an actual crystal
   and verify load, ESR and startup rather than combining values from separate examples.

Provide accessible, labelled top-side test lands for input, AO33V, VDD33, filtered core,
peripheral rail, DDR KGD, DDR PHY I/O, DDR PHY core, PLL branches and DDR VREF, with
nearby ground lands. Keep them off switch nodes and out of sensitive high-speed paths.
Make low-risk branch isolation possible for fault finding; define fitted defaults in the BOM.

## Reset, clock, boot and debug

RESET_B is package pin **119**, active low. The vendor's roughly 1.61 V rising threshold
is the reset input threshold, **not** a recommendation for a 1.6 V 3.3-V supply supervisor.
Reset low and high qualification times are at least 1 µs. Supply ramp table gives
AO33V/VDD33 ramps up to 5 ms and TMODE at least 15 ms including internal ramp/reset.
Verify the complete startup waveform; a nominal RC delay alone is not proof.
Use an accessible reset button and ground/reference header, with proper reset supervision.
Main crystal is 27 MHz on 110/111. RTC crystal is on 123/124; decide unused RTC oscillator
and VBAT treatment from the exact device reference before declaring RTC hardware optional.

| Strap (MSB first) | MX6 | MX5 | MX4 | MX3 | MX2 |
|---|---|---|---|---|---|
| Physical pin | 113 | 118 | 117 | 116 | 112 |
| SD boot/ISP, mode #3 | 0 | 0 | 1 | 1 | 1 |
| USB boot/ISP, mode #11 | 1 | 0 | 1 | 1 | 1 |
| NOR boot, mode #8 | 1 | 0 | 0 | 0 | 1 |
| eMMC boot, mode #15 | 1 | 1 | 1 | 1 | 1 |

This agrees with the SP7021 branch of X-Boot `include/config.h`: SD 0x07, USB 0x17,
NOR 0x11, eMMC 0x1f. Do not use constants for other SoCs in that same file.
The old proposal incorrectly describes UART mode #7 as 01101; the actual pattern is
**01111** (0x0f), and the vendor explicitly states UART ISP is unsupported.
MX1 = pin 115 / WAKE_IN; MX0 = pin 114. They are not the five boot-device bits, but
still need defined treatment. Label switch positions with actual **pin levels** and bit order;
“ON” need not mean logic 1. Do not permit a switch to short a push-pull debug output.

UART0: SoC TX **98**, RX **99**. Use a clearly labelled 3.3 V UART header and a powered-off-safe
external adapter connection. A directly connected, independently powered adapter can backfeed RX.
Start with X-Boot's configured **921600** baud; its source also supports 115200. Record
baud for each stage rather than assuming ROM, X-Boot, U-Boot and Linux all match.

SD mapping: D1=81, D0=82, CLK=83, CMD=84, D3=85, D2=86, SD_SEN=87;
confirm card detect/power policy in the board DT and chosen connector. Vendor SD guide
requires a card larger than 2 GB and describes an SD image with FAT boot area, rootfs,
and ISPBOOOT.BIN. This is a viable first boot/recovery path with removable media.

USB0: VBUS=125, ID=126, DM=127, DP=128; USB PHY supply=129.
The boot-selection text and X-Boot `usb/ehci_usb.c` describe **USB mass-storage boot**.
Do not equate USB ISP to a PC-side USB-device flashing protocol. For alternate recovery,
plan a USB0 host-capable connector with current-limited VBUS and correct ID behavior,
then validate the supported image format. Connector, power role, switch and protection
selection remain open; do not connect two host VBUS supplies together. Linux USB gadget
support is a separate software feature and is not required for initial recovery.

Cortex-A7 debug: SWD 102/103. ARM926/8051 JTAG: 104–107, 112/113. Pins 102–107
share NOR functions; **112/113 also share MX2/MX6 boot straps**. Omit NOR from the
minimal first assembly and boot from SD to reduce contention; still verify pinmux and
probe reset behavior before connecting a debugger. Separate SWD from JTAG strap-bearing
signals, provide isolation where necessary, and keep probes high-impedance during strap
sampling. OpenOCD/probe compatibility and actual target attach are untested.

## Software status checked against remote source, not old notes

`remote-heads.json`, `software-sources.json` and saved source files capture checks on
2026-12-10. HTTP failures were not treated as absence of support; the U-Boot conclusion
below uses its complete, non-truncated recursive tree as well as failed guessed paths.
No toolchain build, DT validation, boot image creation or hardware boot was performed.

| Source | Current evidence | Implication |
|---|---|---|
| Sunplus BSP | Remote superproject remains `11ed99f`; local Linux `1adee3239`, X-Boot `0405123`, draminit `04a3a5e`, U-Boot `97a7586f` | Preserve as a pinned reference; a current superproject HEAD is not proof that all remote submodules are unchanged |
| [Upstream Linux](https://github.com/torvalds/linux/tree/07aa4b02beee4a457f4d96b3a26d1a51faa2538f) | SP7021 SoC/CA7/demo DTs and `sunplus-mmc.c` are present; MMC binding matches `sunplus,sp7021-mmc` | Substantial source support exists, but inspected demo/SoC DTs do not instantiate storage or USB controllers; this is not a ready custom SD boot image |
| Upstream USB gadget | No SP7021/Sunplus entry in inspected UDC Kconfig | Do not promise the vendor gadget setup on mainline; full driver audit/build remains open |
| [Upstream U-Boot](https://github.com/u-boot/u-boot/tree/ddb50d58ee013903c11cb9a8f066cfe0b845b842) | SP7021 matches are confined to imported DT sources/bindings; no native SP7021 board/config/driver path found | Earlier “mainline U-Boot as the base” assumption is unsupported; use vendor boot chain first |
| [Tibbo layer](https://github.com/tibbotech/meta-sunplus/tree/874c60059c1452f7bf596e8c1a3c590633cc5d93) | Remote newer than local `8e9d524`; declares dunfell/kirkstone/nanbield/scarthgap; 6.12 recipe + board patches; append declares 6.12.60 | Plausible modern port path, not a proven build; inspect effective BitBake variables and patch application |
| Tibbo manifests | Remote `77c61325`, local `8c7b5ca` | Pin a coherent manifest/layer combination before attempting a reproducible build |

The 6.12 append contains both SRCREV_machine and a suspicious backslash-prefixed SRCREV;
check effective BitBake expansion and fetch success rather than claiming it works from filenames.
The old table's historical “SD rejected” statement is not a present-day support matrix:
the current MMC driver and binding alone do not prove the required SD controller instance,
pinmux, removable-card behavior or rootfs boot. NOR/SPI-NAND support was not fully re-audited.

First software milestone: pin vendor boot components and an SD-capable 512 MB board
configuration; build cleanly, archive config/toolchain/commit/image hashes, then validate
on a known reference board if available. Adapt DT to this minimal board instead of copying
BPI peripheral enables. Match DRAM initialization to the actual silicon/DDR variant.
Run the vendor chain before attempting a newer kernel; compare the same hardware and
rootfs with each change. No hardware test logs were found among the recovered design assets.

## Minimal scope and implementation order

1. Resolve IF marking/revision, conflicting electrical limits and EP implementation.
2. Create corrected project-local libraries; complete a pin-to-net map including all
   supplies, reset, straps, unused pins and ground. Choose actual regulator/crystal/connector
   parts and review their datasheets. Confirm power budget and startup/disabled-converter behavior.
3. Draw readable functional sheets: power entry/converters; SoC supplies/clock/reset;
   SD/UART/recovery/debug. Keep local regulator feedback, crystal and reset circuits wired visibly.
   Exclude Ethernet, HDMI, Wi-Fi, eMMC, NOR and Pi header from the initial scope unless later requested.
4. ERC, netlist-to-pin-map check including 177, then PDF inspection before placement.
5. Use a practical board size with edge connectors, room for probing and top-side assembly.
   Four layers with a continuous GND reference are a working proposal; stackup and outline
   are not frozen. Do not inherit the former 65×30 mm size constraint.
6. Plan converter loops, crystal, pin escape and SD/USB bundles before placement/routing.
   Apply owner 0.2 mm different-net clearance, centred pad entry, 45-degree directions,
   few bends and uniform run widths. No via-in-pad, including EP. No current board-specific
   exceptions are approved. Document any required QFP lead/fanout or USB pair exception by
   location and value; supplier minima do not override owner requirements.
7. Include rail and connector labels, voltage/polarity, actual boot-bit patterns and pin-1
   marks; inspect populated views for access and readable label ownership.
8. Before fabrication: native DRC/ERC/parity, pin coverage, independent via/pad/hole audit,
   return-path/rail checks, layer renders and same-revision BOM/CPL/Gerbers. The empty
   project's lack of errors would not constitute a successful design check.

## First-article test plan

Prepare a build manifest, known-good SD card/image, USB recovery storage, 3.3 V UART
adapter with power-off isolation, current-limited supply, DMM, oscilloscope with short
probe grounds and a thermal camera/thermocouple. Record board serial, assembly revision,
chip marking, fitted options and instrument settings. Fill the rail acceptance limits only
after the source conflict above is resolved; do not treat absolute maxima as test targets.

| Stage | Procedure and evidence | Pass / stop criterion |
|---|---|---|
| Unpowered | Inspect pin-1, all QFP leads, EP solder process, polarities, regulator options; measure each rail-to-GND and adjacent-rail resistance | No unintended shorts or simultaneously fitted regulator sources; low core resistance alone is not proof of a short |
| Supply-only qualification | Where isolation allows, test external input/peripheral regulator with appropriate dummy load; measure setpoint, ripple and sequencing | Reviewed regulator specification met; no power applied to an unpowered SoC through an isolated branch |
| First power | Debug cables disconnected; controlled input, log current and temperature; scope input/AO/core/peripheral/DDR/reset startup | All reviewed rail limits and reset timing met; stop on overvoltage, persistent current limit, unexpected heating or repeated reset |
| Clock and straps | Check 27 MHz with a low-loading probe or buffered observable signal; measure strap levels during reset and verify switch truth table | Correct mode #3 and stable startup; probe loading must not be mistaken for oscillator failure |
| UART / boot stages | Capture cold boot from before power-up; identify ROM/X-Boot, DRAM init, U-Boot and kernel milestones | Reproducible console and DRAM initialization; no stage inferred from a power LED |
| RAM | Confirm detected 512 MB before reservations, then test safe free-memory ranges using bootloader tests and Linux stress/memtester | No data errors or resets; do not overwrite executing code, stacks, reserved firmware or DT memory |
| Linux SD | Boot shell; verify DT, CPU count, console, SD/rootfs; exercise disposable-file read/write and checksum | Stable system and storage; record image/config hashes and actual boot logs |
| Recovery | Remove/replace bad SD image; boot prepared SD recovery; separately validate USB0 mass-storage boot and VBUS role | Recover without working onboard flash; do not claim UART or PC-device recovery |
| Repetition/load | Proposed qualification: 20 cold starts and 20 reset cycles, then 1 hour RAM/CPU/SD load while logging rail minima and temperature | Zero unexplained failures at recorded conditions; this is first-article evidence, not industrial qualification |
| Debug/backfeed | After strap and pinmux review, test SWD attach and reset; power target off with adapter connected, measure target rails | No unintended powering or changed boot mode; JTAG is a separate test |

Outstanding work is the circuit/library implementation, power/part decisions, reproducible
firmware build, placement/routing and every physical test above. No manufacture-ready
outputs or claims of successful hardware testing are made by this recovery pass.
