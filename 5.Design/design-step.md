# SP7021 Open Board — Step-by-Step Design Guide

A practical, KiCad-based recipe for an **SP7021 single-board computer that boots Linux from SD**,
in a Raspberry Pi Zero-class 65×30 mm footprint, released as open hardware.

> **Boot-critical:** UART0 console · microSD · USB OTG · boot-select DIP · 27 MHz crystal · reset · SWD+JTAG
> **Staged (DNP on first boards):** HDMI TX · SDIO Wi-Fi · SPI-NOR recovery · 2× Ethernet · 40-pin header · CH340C bridge
> **Expansion HATs (§17):** EtherCAT/industrial (LAN9252) · device-driver practice (course kit)

**Design philosophy: one PCB spin, populated in stages.** Time is not the constraint; money is. So the
board carries every feature, but the first two assemblies are stuffed boot-critical-only, and everything
else is marked DNP until a rail-by-rail bring-up passes. See [§8](#8-dnp-staging--the-bring-up-plan).

Primary sources (all offline in this repo):
- Pin numbers & functions: [7. SP7021 Reference Circuit](../pages/002_7-sp7021-reference-circuit/page.md), [4. Pin Description](../pages/009_4-pin-description/page.md)
- Feature set: [2. Features](../pages/004_2-features/page.md) · [1. Overview](../pages/003_1-overview/page.md)
- Boot straps: [Selection of boot devices](../pages/016_selection-of-boot-devices-of-sp7021/page.md)
- Reset/power timing: [9. Power On/Down Reset Sequence](../pages/007_9-power-ondown-reset-sequence/page.md)
- Pinmux in DT: [How to setup pins of SP7021 in device tree](../pages/056_how-to-setup-pins-of-sp7021-in-device-tree-source/page.md)
- Reference schematic (PDF + OrCAD `.DSN` + BOM): [pages/074_sp7021-schematic/files/](../pages/074_sp7021-schematic/files/)

---

## 0. Verified silicon facts — read before writing any spec sheet

Every row below was checked against the offline mirror. Several widely-repeated claims about this chip
are wrong in ways that will embarrass you on a product page or cost you BOM budget.

| Claim you'll see | What the datasheet actually says | Source |
|---|---|---|
| "512 MB RAM" | **Variant-dependent.** `SP7021-IS` = 128 MB DDR3, `SP7021-IF` = 512 MB DDR3-1066. **Confirm which part number your $27 Tibbo order ships.** Highest-cost mistake available. | [2. Features](../pages/004_2-features/page.md) |
| "Dual Ethernet" | **A 2-port L2 switch**, not two independent NICs: 2× IEEE 802.3 10/100 with **RMII**, plus 1 SoC/CPU port. Supports **daisy-chain** and NIC modes, VLAN, 1K MAC table. Daisy-chain is the real selling point. RMII means **2 external PHYs + 2 magjacks** — budget $6–10 of BOM that most estimates omit. | [2. Features](../pages/004_2-features/page.md) |
| "HDMI 1.4" | HDMI **TX** 1.4, **resolution up to 720p**. Always write "720p". Readers assume 1080p otherwise. | [2. Features](../pages/004_2-features/page.md) |
| "5 V-tolerant GPIO" | Real but **not blanket**. Abs-max table splits pins: 5 V-tolerant inputs → 5.5 V; **non**-5 V-tolerant → V_DVD33+0.3. GPIO ports are spec'd "3.3 V with 5 V tolerance" and GPIO0 has 16 mA strong drive. **Verify per pin** before printing it on a 40-pin header. | [8. Electrical Characteristics:33-34](../pages/006_8-electrical-characteristics/page.md) |
| "OTP, no extra hardware" | 128 B total: vendor writes device ID/rev (16b), serial, and **two registered MAC addresses** (48b each, for the two MAC controllers). **64 B user** OTP for IDs/hash. Programmed via an **OTP program-voltage pin — `OTP_AVDDQ`, package pin 173 — which you must route.** Not zero hardware. | [2. Features:178-194](../pages/004_2-features/page.md) |
| "UART ISP recovery" | **"UART isp is currently not supported."** Mode #7 (`01101`, UART_ISP) exists in the table but does nothing. Your recovery path is **USB ISP**. See [§7.5](#75-boot-straps--boot-switch-). | [Selection of boot devices](../pages/016_selection-of-boot-devices-of-sp7021/page.md) |
| "One USB OTG" | **Two** USB 2.0 OTG ports (USB0 pins 125–128, USB1 pins 130–133), both boot-capable, UVC-capable. | [2. Features](../pages/004_2-features/page.md) |
| "SD and Wi-Fi share a controller" | **Three separate MMC/SD/SDIO controllers**: port 1 = eMMC 4.41 (104 MB/s, primary boot disk), port 2 = SD 2.0 removable, **port 3 = SDIO 2.0 explicitly for a Wi-Fi module**. No contention. | [2. Features:198-204](../pages/004_2-features/page.md) |

Other confirmed specs worth quoting accurately: quad Cortex-A7 **up to 960 MHz**, 512 KB L2, NEON/VFPv4;
ARM926EJ-S up to 202 MHz; 8051 supervisory core (500 µA @ 32 kHz whole-IC); single 3.3 V supply with
embedded DC-DC; embedded temp sensor (−40 … 125 °C, 1 °C); 5 UARTs, 4 SPI, 4 I²C, MIPI CSI-2 RX, I²S/SPDIF.

## 1. Reference designs — you have two, use both

You are **not** designing this from a blank sheet. Two independent, known-good designs exist:

1. **Sunplus MP1484 demo board V3** — OrCAD `.DSN`, schematic PDF, and BOM `.xlsx`, all local at
   [pages/074_sp7021-schematic/files/](../pages/074_sp7021-schematic/files/). This is the authority for power
   networks, DC-DC component values, and strap wiring.
2. **Banana Pi BPI-F2S / BPI-F2P** — a shipping commercial product on the same silicon, officially
   referenced by Sunplus ([SP7021 on Banana-Pi F2S/F2P](../pages/078_sp7021-on-banana-pi-f2sf2p-board/page.md),
   [Purchasing Information](../pages/115_purchasing-information/page.md)). Proves HDMI, Ethernet, and the
   BSP work together on a 4-layer board.

**Cross-check every uncertain net against both.** Where the community KiCad symbol and the datasheet
disagree, the MP1484 schematic PDF breaks the tie. This is what reduces the pin-mapping risk from
"project-ending" to "an afternoon of checking."

> **Competitive note:** BPI-F2S already sells on AliExpress with the same chip. You will not win on
> price-per-spec. Differentiate on **published KiCad sources, a real BSP layer, Vietnamese documentation,
> and the course** — not on being a cheaper F2S.

## 2. What `kicad-happy` is, and what it isn't

The `kicad-happy/` folder is an **AI design-*review* toolset**, not a schematic generator. It parses KiCad
S-expression files and audits them: builds the power tree, traces nets, computes divider/crystal/filter
values, runs EMC and DFM rule checks, sizes the BOM, and exports JLCPCB/PCBWay order files. **It reads a
project you have drawn** — it will not place the parts for you.

So the loop is: **you draw in KiCad → point the agent at the project → it finds the bugs → you fix → repeat → order.**
The pure-Python analyzers need no KiCad install; drawing does (the `kicad-10.0.0-1-x86_64.AppImage` here).

## 3. Assets already in this folder

| Path | Use |
|---|---|
| `SP7021_KICAD/SP7021.lib` + `sp7021_lib.lib` | schematic symbol (`DEF SP7021`) — 176-pin part |
| `SP7021_KICAD/SP7021.kicad_mod` | 176-pad LQFP footprint (declares *LQFP176 CASE 566DB*) |
| `SP7021_KICAD/SP7021.STEP` | 3D model for the LQFP176 |
| `SP7021_KICAD/IMPORT.csv`, `PINOUT.xlsx` | pin-name ↔ pin-number map (**community-sourced — see [§14](#14-open-items-to-verify-before-you-order)**) |
| `kicad-10.0.0-1-x86_64.AppImage` | KiCad 10 to draw the schematic/PCB |
| `kicad-happy/skills/` | 11 review skills (kicad, spice, emc, bom, jlcpcb, …) |

> The bundled symbol/footprint are community-made (ccadic/SP7021_KICAD). Treat them as a **starting point**.
> [§14](#14-open-items-to-verify-before-you-order) lists what to double-check before trusting pin-to-pad mapping.

## 4. Environment setup

```bash
cd /home/zk47/Project/sp7021/minimal-design

# 1) Launch KiCad 10
chmod +x kicad-10.0.0-1-x86_64.AppImage
./kicad-10.0.0-1-x86_64.AppImage &

# 2) Make kicad-happy's skills available to Claude Code (local symlink install)
mkdir -p ~/.claude/skills
for s in kicad spice emc datasheets bom digikey mouser lcsc element14 jlcpcb pcbway; do
  ln -sf "$(pwd)/kicad-happy/skills/$s" ~/.claude/skills/$s
done

# 3) (optional) a SPICE engine so the 'spice' skill can verify your dividers/crystal
sudo apt install -y ngspice
```

Then create a KiCad project, e.g. `minimal-design/sp7021/sp7021.kicad_pro`, and add
`SP7021_KICAD/` as a symbol + footprint library (Preferences → Manage Symbol/Footprint Libraries → project-scope).

## 5. Why this board is realistic on a first spin

The SP7021 ("Plus1") is built for this — **the DRAM is inside the package**:

- **Embedded DDR3** (128 MB on `-IS`, 512 MB on `-IF`, DDR3-1066) → **no external DRAM, no fly-by topology,
  no length matching, no DDR routing at all.** DDR routing is ~90 % of why people reach for a SoM on an
  i.MX6 or STM32MP1. You only supply the DDR *power* rail (1.5 V) and two reference pins.
  **This is also why a SoM makes no sense here** — a module would add cost, connectors, and thickness for
  zero benefit. Build one integrated board.
- **Embedded DC-DC** → the chip makes its own 0.9 V / 1.2 V / 1.5 V from **a single 3.3 V input** (you add
  the inductors/beads + feedback). External 1.2 V is only needed if that rail draws >1200 mA — it won't here.
- **176-pin LQFP, 0.5 mm-class pitch** → hand- or JLCPCB-assemblable, routable on a cheap **4-layer** board.

That means the whole board is: SoC + 3 tiny DC-DC networks + a crystal + connectors.

### 5.1 Form factor — and why not a USB stick

**Decision: 65×30 mm Raspberry Pi Zero class with a 40-pin header. Rejected: an iCEstick-style USB-A
dongle.** Recorded here because the reasoning is datasheet-backed and worth not re-litigating:

- **Power (decisive).** [8. Electrical Characteristics:76](../pages/006_8-electrical-characteristics/page.md)
  states the **1.2 V rail alone draws up to 1700 mA worst case** (FF corner, 90 °C) — ~2 W on one rail,
  which is roughly **480 mA of 5 V input** through the internal DC-DC. USB-A supplies **500 mA** (USB 2.0)
  or 900 mA (USB 3.0). One of three rails consumes the entire USB-A budget, before the 0.9 V core, the
  1.5 V DDR, and all the 3.3 V I/O. **This is why USB-C with 5.1 kΩ CC resistors is mandatory, not
  stylistic** — it buys 1.5–3 A instead of 500 mA.
- **Geometry.** Measured from `SP7021.kicad_mod`: **20×20 mm body, 22.9 mm courtyard**, matching the
  datasheet's "20mm×20mm LQFP176-EP package". A USB-A plug is 12 mm wide. Add routing keepout and the
  minimum board width is ~28 mm — already the Pi Zero's 30 mm. The stick converges on the chosen shape.
- **Thermal + mechanical.** The LQFP's exposed pad heatsinks into board copper; a stick has little, and a
  USB socket has no airflow. A ~28×65 mm board with a microSD card also levers hard on the socket.

The goal behind the idea — *fewer external things* — is met instead by the USB-gadget workflow (§9.7, §15):
one USB-C cable delivers power, console, network, and shell.

## 6. Architecture

```
      USB-C #1 ──► CH340C ──► UART0 (98/99)      [power + console, always alive]
      USB-C #2 ──────────────► USB0 OTG (125-128) [adb / USB ISP flashing]
                 +3V3 (single rail in)
                   │
     ┌─────────────┼───────────────────────────── AO33V(121) + all VDD33 pins
     │             │
     │   ┌─────────┴─── DCDC09: L+bead → VDD09_A (A7 core 0.9V)
     │   ├───────────── DCDC12: L+bead → 1.2V (CPU/periph/DDR-PHY core)
     │   └───────────── DCDC15: L+bead → 1.5V (in-package DDR3 + PHY IO)
     │
   SP7021 ──── XTAL 27 MHz (110/111)         ──── microSD (P8 group 80-87)
     │    ──── RESET btn + supervisor (119)  ──── HDMI TX 720p (134-142)   [DNP-1]
     │    ──── IV_MX boot DIP (112-118)      ──── SDIO Wi-Fi module        [DNP-1]
     │    ──── SWD hdr (102/103)             ──── SPI-NOR recovery         [DNP-1]
     │    ──── JTAG hdr (104-107,112,113)    ──── OTP_AVDDQ (173)
     │    ──── USB1 (130-133) ──► USB-A host socket
     │    ──── L2SW RMII ──► 2× PHY + magjack (2× 10/100)                  [DNP-1]
     │    ──── 40-pin RPi-compatible header (§7.4) ──► HAT (§17)
```

**SPI-NOR is DNP on the first boards.** Pins 102–107 are shared between SPI-NOR and SWD/JTAG. You cannot
SWD-debug the A7 while a NOR actively drives those pins. Leave NOR unpopulated during bring-up, boot from
SD, and populate it later only if you want the recovery image. Silkscreen the jumper accordingly.

## 7. Master connection table (LQFP176 pin numbers)

### 7.1 Power — inputs & the three internal DC-DCs
| Net | Pins | Notes |
|---|---|---|
| **+3V3 in** | AO33V **121** (always-on), VDD33 **4, 24, 45, 78, 109**, USB_VDD33 **129**, PLL_AVDD33 **155** | all from your single 3.3 V rail; 100 nF per pin + bulk |
| **DCDC 0.9 V** | VI=DCDC09_VI_VDD33 **59**, VO=DCDC09_VO **60**, FB=DCDC09_FB **58** → loads VDD09_A **33, 36, 57** | inductor + feedback bead **ACMS160808A600 (60 Ω)**; FB closes the loop |
| **DCDC 1.2 V** | VI **172**, VO **171**, GND **170** → loads VDD12_A **35, 56**, CVDD12 **23, 46, 79, 108, 154**, VDD12_STH **34**, VDD12_EST **55**, PLL_CVDD12 **156**, DDR3-PHY-1.2Core **159, 161**, HDMITX_PLL_AVDD12 **136** | external 1.2 V only if load >1200 mA |
| **DCDC 1.5 V** | VI **167**, VO **168**, GND **169** → loads DDR3-K-VDDQ **157, 166**, DDR3-PHY-VDDQ **158, 160, 162** | powers the in-package DDR3 + PHY IO |
| **DDR refs** | DDR3-PHY-VREF **164** (= VDDQ/2 ≈ 0.75 V divider), DDR3-PHY-PZQ **165** (240 Ω ±1 % to GND), DDR3-PHY-3.3PLL **163** | see [§14](#14-open-items-to-verify-before-you-order) for the 163 voltage caveat |
| **Analog / misc** | MIPIAVDD **153**, OTP_AVDDQ **173** | 173 is the OTP program-voltage pin — route it even if unused at first |

All three DC-DCs use the same recommended bead (ACMS160808A600, 60 Ω @100 MHz, 3 A). Read the exact
L/C values off the reference-circuit figures: [../pages/002_7-sp7021-reference-circuit/media/](../pages/002_7-sp7021-reference-circuit/media/).

### 7.2 Boot-critical interfaces
| Block | Signal → Pin | Notes |
|---|---|---|
| **Crystal (main)** | XTAL_IN **110**, XTAL_OUT **111** | 27 MHz, ESR<100 Ω, CL=20 pF → R_FB **4.7 kΩ**, C_IN=C_OUT **18 pF** (low-EMI alt: R_FB 1 MΩ, 10 pF; **don't use a 3rd-overtone xtal**) |
| **RTC xtal (opt.)** | XTAL32K_IN **123**, XTAL32K_OUT **124**, RTC_VBAT **122** | 32.768 kHz — optional for rev1 |
| **Reset** | RESET **119** (active-LOW) | VT+ ≈ 1.61 V; add supervisor + button + RC (see §8.3) |
| **Power enable** | PWR_EN **120** | verify role ([§14](#14-open-items-to-verify-before-you-order)); tie per reference |
| **Wake** | WAKE_IN **115** = **IV_MX[1]** | dual-function: S3 wake input (LOW wakes to S0). **Not a boot strap** — straps are MX[6:2] only |
| **Boot straps** | IV_MX[2] **112**, IV_MX[6] **113**, IV_MX[0] **114**, IV_MX[3] **116**, IV_MX[4] **117**, IV_MX[5] **118** | latched at reset; see §7.5. **Pin-number mapping of MX[2]/MX[6] is verify-item #1** |
| **UART0** | UA0_TX **98**, UA0_RX **99** | console lifeline → CH340C + header |
| **USB0 OTG** | USB0_VBUS **125**, USB0_ID **126**, USB0_DM **127**, USB0_DP **128**, USB0_VBUS_EN **100** | device mode = `adb` + USB ISP; 90 Ω diff pair + ESD |
| **USB1 OTG** | USB1_DP **130**, USB1_DM **131**, USB1_ID **132**, USB1_VBUS **133**, USB1_VBUS_EN **101** | second port — optional on rev1 |
| **microSD** | GPIO_P8 group, pins **80–87** (SD_D1 81, SD_D0 82, SD_CLK 83, SD_CMD 84, SD_D3 85, SD_D2 86, SD_SEN 87) | the community symbol names these `GPIO_P8_00..07`; SD is the **pinmuxed function** of port 8 |
| **eMMC (opt.)** | EMMC_CMD **88**, D5 **89**, D3 **90**, D4 **91**, D0 **92**, D1 **93**, CLK **94**, D2 **95**, D7 **96**, D6 **97** | dedicated controller, separate from SD — populate only if you want onboard eMMC |
| **SWD (A7/kernel)** | SWD_CLK **102**, SWD_DAT **103** | free because no NOR populated; this is what debugs Linux |
| **JTAG (926/8051)** | JTAG_TDO_A926 **104**, JTAG_RTCK_A926 **105**, JTAG_TCK_A926 **106**, JTAG_TMS_A926 **107**, JTAG_TDI_A926 **112**, JTAG_TRST_A926 **113** | 112/113 shared with straps IV_MX[2]/[6] |

### 7.3 Staged interfaces (DNP on first assemblies)
| Block | Signal → Pin | Notes |
|---|---|---|
| **HDMI TX** | HDMITX_CN **134**, HDMITX_CP **135**, HDMITX_PLL_AVDD12 **136**, DN0 **137**, DP0 **138**, DN1 **139**, DP1 **140**, DN2 **141**, DP2 **142** | 720p max. 4 pairs (clock + 3 data) at **100 Ω differential**, referenced to solid ground on L2 — never cross a power-plane split |
| **HDMI sideband** | HPD / DDC-SCL / DDC-SDA are **pinmuxed**, not dedicated | selectable to GPIO groups **[86, 97, 98]**, **[67, 70, 69]**, or **[60, 63, 62]** — these are *GPIO numbers*, map them to package pins via the pinmux table before routing ([DT pin setup:436](../pages/056_how-to-setup-pins-of-sp7021-in-device-tree-source/page.md)) |
| **Wi-Fi (SDIO)** | third MMC controller, SDIO 2.0 — 6 lines (CLK, CMD, D0–D3) | pins are pinmuxed; assign in DT. **Driver risk:** the only Wi-Fi the mirror documents working is a **USB RTL8188E dongle** ([page 060](../pages/060_install-realtek-80211n-rtl8188e-wifi-usb-dongle-on-sp7021-de/page.md)). Confirm an SDIO RTL8723DS/8189FS driver exists in the 5.10 BSP **before** committing it to copper |
| **SPI-NOR** | shares **102–107** with SWD/JTAG | 16 MB recovery image. Jumper or DNP so it never fights the debug port |
| **40-pin header** | GPIO ports, pinmuxed | check 5 V tolerance **per pin** ([§0](#0-verified-silicon-facts--read-before-writing-any-spec-sheet)) before advertising it |

> **Shared-pin map to remember:** 102–107 = SWD/JTAG **or** SPI-NOR. 112/113 = JTAG_TDI/TRST **and** boot
> straps IV_MX[2]/[6] (both coexist — see §7.5). 115 = WAKE_IN **and** IV_MX[1] (not a strap).

### 7.4 40-pin expansion header — clone the BPI-F2S pinout ⭐

**Match the Banana Pi BPI-F2S header exactly.** BPI-F2S deliberately mapped SP7021's GPIOs onto the
**Raspberry Pi 40-pin functional pinout**, and every Sunplus peripheral how-to in the mirror is written
against it (see §17.3). Clone it and those tutorials work on your board *verbatim* — same DTS snippets,
same pin numbers, same wiring tables. Invent your own pinout and every tutorial needs rewriting, and every
student's confusion becomes your support ticket. This is the highest-leverage decision on the whole board.

Transcribed from the header schematic in
[053 BH1750 how-to](../pages/053_install-rohm-digital-ambient-light-sensor-ic-bh1750-on-sp702/media/image-20200217-110843.png):

| RPi function | Header pin | SP7021 GPIO |
|---|:--:|---|
| SDA1 | 3 | `GPIO_P1_4` |
| SCL1 | 5 | `GPIO_P1_5` |
| GPIO_GCLK | 7 | `GPIO_P1_7` |
| TXD0 | 8 | `GPIO_P1_6` |
| RXD0 | 10 | `GPIO_P2_0` |
| GPIO_GEN0 | 11 | `GPIO_P2_2` |
| GPIO_GEN1 | 12 | `GPIO_P2_1` |
| GPIO_GEN2 | 13 | `GPIO_P2_3` |
| GPIO_GEN3 | 15 | `GPIO_P2_5` |
| GPIO_GEN4 | 16 | `GPIO_P2_4` |
| GPIO_GEN5 | 18 | `GPIO_P2_6` |
| SPI_MOSI | 19 | `GPIO_P2_7` |
| SPI_MISO | 21 | `GPIO_P3_1` |
| GPIO_GEN6 | 22 | `GPIO_P3_0` |
| SPI_SCLK | 23 | `GPIO_P3_3` |
| SPI_CE0_N | 24 | `GPIO_P3_2` |
| SPI_CE1_N | 26 | `GPIO_P3_4` |
| (spare) | 27,28,29 | `GPIO_P3_6, P3_5, P3_7` |
| (spare) | 31–40 | `GPIO_P4_0 … P4_7` |

Power/ground follow standard RPi positions: **+5 V on 2 and 4**, 3V3 on 1 and 17, GND on 6, 9, 14, 20, 25,
30, 34, 39. Decoupling: 0.1 µF on each supply rail at the connector.

- [ ] **Verify the full mapping against the BPI-F2S schematic before committing** — the table above is read
      off a tutorial figure, not a released schematic ([§14](#14-open-items-to-verify-before-you-order)).
- [ ] **Silkscreen the GPIO port/bit names** (`P1_4`, `P2_7`, …) next to the pin numbers, not just RPi
      names. When a student's DTS doesn't match the silkscreen, that is an hour of support you pay for.
- [ ] Check **5 V tolerance per pin** before the silkscreen or the datasheet claims it ([§0](#0-verified-silicon-facts--read-before-writing-any-spec-sheet)).

Because I²C sits at pins 3/5 and SPI at 19/21/23/24/26 — exactly the RPi positions — **standard Raspberry
Pi SSD1306 and ST7789 breakout modules plug in physically.**

## 7.5 Boot straps + boot switch ⭐

The 5 strap bits **IV_MX[6:2]** are latched at reset. Table below is transcribed from the authoritative
figure `image-20190821-083137.png` in [Selection of boot devices](../pages/016_selection-of-boot-devices-of-sp7021/page.md).
`C/P` = boots via **C**-chip (Cortex-A7) or **P**-chip (ARM926). **MX[2] is always 1** in every valid mode.

| # | MX6 | MX5 | MX4 | MX3 | MX2 | C/P | Boot sequence | Mode define |
|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|---|
| 15 | 1 | 1 | 1 | 1 | 1 | P | [eMMC boot]×5 → [SDcard isp] → [USB isp] | EMMC_BOOT |
| 12 | 1 | 1 | 0 | 0 | 1 | – | [External boot] | EXT_BOOT |
| **11** | **1** | **0** | **1** | **1** | **1** | P | **[USB boot/isp]** | **USB_ISP** |
| 10 | 1 | 0 | 1 | 0 | 1 | **C** | [UART isp] → [SPI_bare/NOR/eMMC/NAND ×5] → [SDcard boot/isp] → [USB boot/isp] | AUTO_SCAN_ACHIP ¹ |
| 8 | 1 | 0 | 0 | 0 | 1 | P | [SPI_NOR_X2 boot]×5 → [SDcard boot/isp] → [USB boot/isp] | SPI_NOR_BOOT |
| 7 | 0 | 1 | 1 | 0 | 1 | P | [UART isp] — **not supported** | UART_ISP |
| 4 | 0 | 1 | 0 | 0 | 1 | P | [SPI_NAND_X1 boot]×5 → [SDcard boot/isp] → [USB boot/isp] | SPINAND_BOOT |
| **3** | **0** | **0** | **1** | **1** | **1** | P | **[SDcard boot/isp]** | **SDCARD_ISP** |
| 0 | 0 | 0 | 0 | 0 | 1 | P | [UART isp] → [SPI_bare/NOR/eMMC/NAND ×5] → [SDcard boot/isp] → [USB boot/isp] | AUTO_SCAN |

¹ Remark in the datasheet figure: *"This mode will be set to AUTO_SCAN forcibly."*

The `#` column is the value of the MX[6:3] nibble (MX[2] must be 1). Modes #1, #2, #5, #6, #9, #13, #14 are
**undefined** — only **9 of the 16** combinations are valid, and every MX[2]=0 position is invalid outright.
A 5-position DIP can select all of those, so **silkscreen the valid table next to the switch.**

**Pin mapping:** MX[6]=**113**, MX[5]=**118**, MX[4]=**117**, MX[3]=**116**, MX[2]=**112**.

**Recommended wiring** — a **5-position DIP** on IV_MX[6:2], each strap with its own **10 kΩ** resistor
(switch selects pull-up vs pull-down to 3V3/GND):

- **Normal operation: `0 0 1 1 1` (#3, SDCARD_ISP).** Goes straight to SD. This is your default.
- **Recovery/flashing: `1 0 1 1 1` (#11, USB_ISP).** Flash over USB0 in device mode.
- **Try-everything: `1 0 1 0 1` (#10) or `0 0 0 0 1` (#0), AUTO_SCAN.**

> ⚠️ **Correction to earlier guidance:** auto-scan is *not* the right default here, and the reason usually
> given for it is wrong. The datasheet states **"UART isp is currently not supported"** — the auto-scan
> chain's UART stage does nothing, so a blank board is **not** recoverable over the console. Recovery is
> **USB ISP**. And with no NOR/NAND/eMMC populated, auto-scan burns 5 retries on each absent device before
> reaching SD. Use #3 for normal boot and #11 for recovery.

> **The 112/113 overlap:** IV_MX[2]=112 and IV_MX[6]=113 are the same pins as JTAG_TDI/TRST. The strap is
> only *sampled at reset*, then the pin reverts to JTAG. Keep strap resistors at **10 kΩ** (weak) so a
> connected JTAG adapter can still drive them. Zero-JTAG-risk alternative — the **demo-board
> simplification**: hardwire IV_MX[4:2]=1 (10 kΩ pull-ups on 117/116/112) and put a **2-position DIP only
> on IV_MX[6],[5]** → gives modes #3, #11, #15 from two switches, exactly what Sunplus ships on the
> MP1484 demo board.

## 8. DNP staging — the bring-up plan ⭐

One PCB, four stuffing stages. This is the money-saving move: it costs nothing extra at fab time and
means a short on the HDMI rail can't stop you finding out whether the SoC boots.

**Design-for-bring-up requirements (put these in the schematic now):**
- [ ] **0 Ω / jumper in series with each of the three DC-DC outputs** (0.9 / 1.2 / 1.5 V) so each rail can
      be brought up and measured independently before the SoC sees it.
- [ ] **Test points** on: +3V3, all three internal rails, RESET, every IV_MX strap, XTAL_IN, UA0_TX/RX, and GND (several).
- [ ] Separate DNP-able blocks: HDMI, Wi-Fi module, SPI-NOR, 40-pin header, USB1.
- [ ] A **current-limited bench supply** on 3V3 for first power-up — not a USB-C port.

| Stage | Boards | Populate | Success criterion |
|---|---|---|---|
| **A** | 2 | SoC, power tree, decoupling, xtal, reset, straps, UART0 header | Rails measure correct with SoC unpowered; then **X-Boot banner on UART0** |
| **B** | same 2 | + microSD, USB-C #1 + CH340C | **Kernel log and a shell prompt from SD** |
| **C** | +4 | + USB-C #2 / USB0 OTG, SWD + JTAG headers | `adb` enumerates; OpenOCD attaches to the A7 |
| **D** | remaining | + HDMI, Wi-Fi, SPI-NOR, 40-pin header | Display output; `wlan0` up; NOR recovery boot |

If stage A fails, you have 8 unpopulated boards and 3 unused chips left — not a dead batch.

## 9. Schematic entry — block by block

Use a hierarchical schematic (one sheet per block). Order below is the order I'd draw them.

### 9.1 SoC symbol + bulk power
- [ ] Place `U1 = SP7021`. Use the multi-unit/"grouped by function" symbol so power pins cluster.
- [ ] Wire **all** VDD33 pins (§7.1) to `+3V3`. Missing a power pin is the #1 dead-board cause — kicad-happy's power-tree audit flags any VDDxx pin left floating.
- [ ] Decoupling: **100 nF per power pin**, plus **10 µF bulk** per rail (0.9/1.2/1.5/3.3). A couple of 100 nF right at the DC-DC feedback nodes.

### 9.2 Power tree (the three DC-DCs)
For each of 0.9 V / 1.2 V / 1.5 V, replicate the reference network exactly:
- [ ] `VI` pin ← +3V3 (each DC-DC input is its own 3.3 V-fed pin: 59, 172, 167).
- [ ] `VO` pin → inductor + **ACMS160808A600 bead** → **series 0 Ω jumper (§8)** → the load pins + output caps.
- [ ] 0.9 V only: route the **FB (58)** node back per the reference divider — a closed feedback loop, not a bare LDO.
- [ ] DDR extras on the 1.5 V sheet: **PZQ (165)** = 240 Ω to GND; **VREF (164)** = VDDQ/2 divider (2×1 kΩ + 100 nF).
- [ ] Sequencing: AO33V + VDD33 come up together from +3V3; the internal POR needs **TMODE ≥ 15 ms** after 3.3 V is stable. A single clean 3.3 V rail satisfies this.

### 9.3 Reset
- [ ] `RESET (119)` is **active-LOW**. Rising threshold VT+ ≈ 1.51–1.67 V (typ 1.61 V), min high/low ~1 µs.
- [ ] **Voltage supervisor** (open-drain, trip ~2.9–3.0 V on 3.3 V) driving RESET, in parallel with a **momentary button to GND** and a **10 kΩ pull-up + 100 nF** debounce. Bring RESET to the debug header.

### 9.4 Clock
- [ ] 27 MHz crystal across **110/111**, **18 pF** load caps to GND, **4.7 kΩ** feedback resistor. Keep the loop tiny; guard with ground.
- [ ] (Optional) 32.768 kHz across **123/124** for RTC, with `RTC_VBAT (122)` to a coin cell or tied per reference.

### 9.5 Boot straps
See [§7.5](#75-boot-straps--boot-switch-). 5-position DIP, 10 kΩ per strap, silkscreen the valid mode table.

### 9.6 UART0 console + CH340C
- [ ] `UA0_TX (98)`, `UA0_RX (99)` → **CH340C** → USB-C #1. Also break out to a **3-pin header (TX/RX/GND)**
      so a plain 3.3 V USB-UART cable works if the CH340C is DNP or dead. Do not rely solely on the bridge
      during stage A.
- [ ] Optional 22–33 Ω series on each line; light pull on RX.
- [ ] The SP7021 UART does **921600 baud with <3 % deviation** — worth setting as the console default.
      ~92 KB/s raw: fine for `.ko` files, DT patches, and fast kernel-log dumps; not for rootfs updates.

### 9.7 USB-C ports
**Two ports, no MUX.** Port 1 = power + CH340C console (stays alive through a kernel panic). Port 2 =
native USB0 OTG for `adb` and USB ISP flashing. Merging them behind an analog switch risks the D+/D− pair
and can lock you out of the console at exactly the wrong moment.

- [ ] Use **16-pin (or 12-pin) USB 2.0 Type-C** receptacles — **not** 24-pin USB 3.2 parts, which are
      dual-row and hard to hand-rework. Prefer a **hybrid SMT + through-hole-shell** part (e.g. TYPE-C-31-M-12,
      GCT USB4105): reflow the signal pins, then solder the 4 shield legs by hand for mechanical strength.
- [ ] **CC resistors: 5.1 kΩ from CC1→GND and 5.1 kΩ from CC2→GND** (device/sink role, gets you 5 V).
- [ ] **Reversibility:** tie A6+B6 together (D+) and A7+B7 together (D−).
- [ ] `USB0_ID (126)` → floating = device/B-role, which is what `adb` needs.
- [ ] **USB ESD array** (e.g. USBLC6-2SC6) on D+/D−/VBUS, placed right at the connector.
- [ ] `USB0_VBUS (125)` → VBUS through the reference sensing network ([§14](#14-open-items-to-verify-before-you-order)).

**Power OR-ing (required for the one-cable workflow).** Port 2 must be able to power the board too, not
just carry data — otherwise "plug in one USB-C and develop" needs a second cable for power.

- [ ] OR the two VBUS rails into the 3.3 V regulator input — Schottky OR-ing, or a proper ideal-diode
      power-mux IC. Decide which before layout; it cannot be bodged later.
- [ ] Budget the draw: a quad A7 at 960 MHz plus HDMI plus Wi-Fi will strain a weak laptop port. Measure it
      on stage-A boards and document the minimum supply in the user guide.

**Do not strand USB1.** With both USB-C ports committed to console and gadget, the board has **no USB host
port** unless you add one. Two reasons that matters: the only Wi-Fi the mirror documents actually working
is a **USB RTL8188E dongle** ([page 060](../pages/060_install-realtek-80211n-rtl8188e-wifi-usb-dongle-on-sp7021-de/page.md)),
so a host port is the fallback if SDIO Wi-Fi doesn't pan out; and an unreachable peripheral is the thing
you regret at rev 2.

- [ ] Bring **USB1 (130–133)** to a **USB-A host socket** on the main board (cheapest option), or reserve
      4 header pins for it. Add `USB1_VBUS_EN (101)` for port power control and an ESD array.

### 9.8 microSD (boot + rootfs)
- [ ] Wire SD_D0–3 (**82/81/86/85**), SD_CLK (**83**), SD_CMD (**84**) to a push-pull microSD socket; **SD_SEN (87)** gates card power.
- [ ] **Pull-ups** (10–50 kΩ to 3V3) on CMD and all four DATA lines; series **22–33 Ω** on CLK helps SI.
- [ ] Keep the SD bus short and away from the crystal.

### 9.9 SWD + JTAG debug
- [ ] **SWD header** (debugs Linux on the A7): SWD_CLK **102**, SWD_DAT **103**, + RESET **119** + 3V3/GND. OpenOCD + gdb.
- [ ] **JTAG header** (ARM926 + 8051): TDO **104**, RTCK **105**, TCK **106**, TMS **107**, TDI **112**, TRST **113** (+ RESET/3V3/GND).
- [ ] Free only because SPI-NOR is DNP. If you populate NOR later, jumper 102–107 (flash ↔ debug) and boot from SD while debugging.

### 9.10 HDMI TX (staged)
- [ ] 4 differential pairs at **100 Ω**: clock (134/135) + data0 (137/138) + data1 (139/140) + data2 (141/142).
- [ ] `HDMITX_PLL_AVDD12 (136)` from the **1.2 V** rail with its own filter.
- [ ] Assign **HPD / DDC-SCL / DDC-SDA** via pinmux (§7.3) — HDMI will not detect a display without DDC/EDID.
- [ ] ESD protection on all pairs at the connector.

### 9.11 Wi-Fi (staged)
- [ ] SDIO controller #3, 6 lines, 12×12 mm castellated LGA module beside the SoC.
- [ ] **IPEX/U.FL connector** for an external antenna — avoids designing a PCB trace antenna.
- [ ] **Resolve the driver question first** (§7.3). If SDIO support is unproven, a USB dongle on USB1 is the
      documented-working fallback.

## 10. ERC & annotation
- [ ] Annotate, assign every symbol a footprint, run **ERC** to zero — fix unconnected power pins, driver conflicts, missing power flags.
- [ ] Add an MPN (`LCSC`/`MPN` field) to every part now; makes BOM and datasheet-sync painless later.
- [ ] Mark staged parts **DNP** in the fields so the CPL export is stage-correct.

## 11. PCB layout guidance

- **Stackup:** 4-layer `Sig / GND / PWR / Sig`. Solid GND under everything. 4-layer is near 2-layer price at
  JLCPCB and makes layout far easier — L2 ground and L3 power handle noise and distribution for you.
- **Placement order:** SoC first; then the three DC-DC networks *hugging* their VI/VO/FB pins; crystal within
  a few mm of 110/111 with a ground guard; USB connectors at the board edge with a straight shot to 127/128;
  microSD near the P8 pins; HDMI at the opposite edge; UART/debug headers wherever convenient.
- **Power:** wide pours for 3V3 and the three internal rails; keep DC-DC inductor loops tight; via-stitch the
  ground pour and the exposed pad. If you split L3 into 3V3/5V zones, **keep HDMI and USB pairs off the split**
  and referenced to L2 ground.
- **Crystal:** short, symmetric traces; local ground; no fast signals underneath.
- **USB:** 90 Ω differential D+/D−, matched length, ESD part right at the connector.
- **HDMI:** 100 Ω differential, all four pairs matched, solid ground reference, no stubs.
- **microSD:** keep CLK/CMD/DAT lengths similar; series R on CLK near the SoC.
- **Thermal:** LQFP exposed pad → GND with a via array (also the DDR/DC-DC heat path).
- **Debug/straps:** route 102–107 and 112–118 to headers/DIP with short stubs; silkscreen the boot table.

## 12. Design-review loop with kicad-happy ⭐

After the schematic (and again after layout), point the agent at the project:

```
"Analyze my KiCad project at minimal-design/sp7021/"
```

Targeted asks that fit this board exactly:
```
"Trace every power pin on U1 and tell me which ones are unconnected or under-decoupled"
"Check my 27 MHz crystal load caps against the SP7021 20 pF / 18 pF recommendation"
"Are my USB0 D+/D- routed as a proper 90-ohm pair with ESD protection?"
"Are all four HDMI TX pairs 100-ohm and length-matched over solid ground?"
"Verify my IV_MX boot straps have a defined pull for modes #3 and #11"
"Confirm every DNP-staged block is isolated and cannot brown out the 3V3 rail"
"Run the fab release gate for JLCPCB"
```
Fix findings, re-run, use diff mode to confirm each issue is gone before you spend money.

## 13. Fabrication & assembly

**Quantities for spin 1: 10 PCBs, 5 chips.** Three assembly routes:

1. **Turnkey** — the fab sources everything. Works for the passives; SP7021 is niche enough that JLC/PCBWay
   global sourcing may not find it.
2. **Consignment** — you buy chips from Tibbo, mail them to Shenzhen, they load them into pick-and-place.
   Adds shipping logistics and risk for a 5-chip run.
3. **Partial PCBA (recommended)** — the fab supplies and machine-solders all the tedious 0402 passives,
   the microSD socket, and the connectors. You mark the **SP7021 and the Wi-Fi module DNP**. Semi-finished
   boards arrive; you place the SoC yourself with flux and a mini hot plate. Avoids shipping expensive
   chips abroad, avoids placing 60 passives with tweezers, and keeps the hands-on bring-up experience.

- [ ] `"Sync datasheets for minimal-design/sp7021/"` → pulls PDFs for every MPN.
- [ ] `"Generate the BOM and CPL for JLCPCB assembly"` → JLC's exact format, flags basic vs extended.
- [ ] `"Is this board ready to order?"` → fab release gate (routing, BOM, DFM, gerber, schematic↔PCB match, EMC).
- [ ] Export Gerbers + drill, order 4-layer + partial assembly.

## 14. Open items to verify before you order

**Resolved since the first draft** — no longer blocking: reference designs exist (§1), the boot table is
transcribed from the authoritative figure (§7.5), UART ISP is confirmed unsupported (§0), HDMI/USB1/eMMC/OTP
pin numbers are read from `IMPORT.csv` (§7.3).

**Still open, in priority order:**

1. ⭐ **IV_MX[2] / IV_MX[6] package pins.** `IMPORT.csv` labels pins 112/113 as `JTAG_TDI_A926` /
   `JTAG_TRST_A926` only, with **no IV_MX annotation**, while the datasheet's GPIO map lists IV_MX[6]→GPIO[97]
   and IV_MX[2]→GPIO[98] (an out-of-order placement that's consistent with 113/112, but not proof).
   **The straps are boot-critical: get this wrong and the board never boots.** Settle it against the
   **MP1484 demo board schematic PDF**, which shows the actual DIP wiring.
2. **Footprint package.** `SP7021.kicad_mod` declares *LQFP176 CASE 566DB*. Confirm body size **and pitch**
   against the SP7021 mechanical drawing — a wrong pitch means an unsolderable board.
3. **Pin-to-pad mapping** of the community symbol. Spot-check ~10 pins (power + UART + USB + HDMI) in
   `SP7021.lib` against the Reference-Circuit table and the MP1484 schematic.
4. **Part variant: `-IS` (128 MB) vs `-IF` (512 MB).** Confirm before ordering from Tibbo.
5. **DDR3-PHY-3.3PLL (pin 163).** Listed in the *1.5 V* power-tree table but named "3.3PLL". Almost certainly
   a **3.3 V** pin — confirm on the reference image.
6. **PWR_EN (120) role** — output/enable vs input; wire per the reference schematic, not a guess.
7. **USB0_VBUS (125)** — confirm it's a 5 V-tolerant *sense* input; follow the reference VBUS network exactly.
8. **Exact DC-DC L/C values** — read off the 0.9/1.2/1.5 V figures in the reference-circuit media folder.
   The text gives only the bead (ACMS160808A600). Don't improvise the inductor.
9. **DDR VREF/PZQ values** (VDDQ/2 divider, 240 Ω PZQ) — verify against the 1.5 V figure.
10. **5 V tolerance per header pin** — before the 40-pin header silkscreen claims it.
11. **SDIO Wi-Fi driver** in the 5.10 BSP — before committing the module footprint.
12. **HDMI HPD/DDC pinmux group** — pick one of the three GPIO groups and confirm no conflict with SD or straps.
13. **40-pin header mapping (§7.4)** — the RPi-function ↔ `GPIO_Pn_m` table is transcribed from a figure in
    a tutorial page, not a released schematic. Confirm all 40 pins against the **BPI-F2S schematic** before
    layout. Getting this wrong breaks compatibility with the entire Sunplus tutorial library.
14. **USB-C VBUS OR-ing topology** — Schottky vs ideal-diode power-mux. Decide before layout; it cannot be
    bodged afterwards (§9.7).
15. **Board power draw at 5 V** — measure on stage-A boards. Needed to specify the minimum supply and to
    confirm a laptop port is adequate.
16. **LAN9252 variant** — order the version with **two integrated 100BASE-TX PHYs**, not the MII version
    that needs external PHYs (§17.1).

## 15. Software — the SD image that pairs with this board

Boot chain: **ROM → X-Boot → draminit → U-Boot → kernel**, packaged as `ISPBOOOT.BIN`. X-Boot + draminit
(in-package DDR init) are vendor-only and mandatory — this is normal for the class (i.MX8 ships
`lpddr4_pmu_train_*.bin`; Rockchip ships a DDR init blob). Wrap them as one opaque binary and do genuine
U-Boot/kernel porting above that line.

**Buildroot is the primary path** — `make menuconfig`, fast rebuilds, and a learning curve a beginner can
finish. Yocto stays as the advanced track.

Yocto (advanced) via the Tibbo layer already cloned at [../repo/meta-sunplus](../repo/meta-sunplus):

```bash
OEBR=scarthgap; BBBR=2.8
W=~/workspace/tibbo.$OEBR.0; mkdir -p $W/layers; cd $W/layers
git clone -b $OEBR https://git.openembedded.org/meta-openembedded
git clone -b $OEBR https://git.openembedded.org/openembedded-core
git clone       https://github.com/tibbotech/meta-sunplus.git
git clone -b $BBBR https://git.openembedded.org/bitbake
cd $W
TEMPLATECONF=$PWD/layers/meta-sunplus/conf/templates/sp7021 . layers/openembedded-core/oe-init-build-env ./build.sp7021
MACHINE=sp7021 bitbake mc:sp7021:core-image-minimal
```

- Use the **5.10 kernel recipe** (`PREFERRED_VERSION_linux-sp = 5.10%`) — it has the **SD-card driver**
  (mainline/6.12 does *not*).
- Retarget the reference machine (LTPP3G2) to your board: fork `conf/machine/sp7021.conf`, write a
  **device tree** for your pinmux (UART0 98/99, SD port 8, USB0, HDMI sideband, SDIO Wi-Fi, IV_MX straps),
  pick an X-Boot config, set boot device = SD.
- `dd` the resulting image to microSD, set the DIP to **#3 `00111` (SDCARD_ISP)**, power up, watch UART0 at 921600.
- **Write the device tree to upstream quality** even if you never submit it — proper bindings, no vendor
  hacks where mainline conventions exist. It is the most legible artifact of the whole project.

### 15.1 Start from the BPI-F2S defconfig, not LTPP3G2

The BSP already ships `sp7021_chipC_bpi-f2s_defconfig` and `bpi-f2p_defconfig` in
`repo/SP7021/linux/kernel/arch/arm/configs/`, plus `arch/arm/boot/dts/sp7021-bpi-f2s.dts`. Since you are
cloning the F2S header pinout (§7.4), fork **those**, not the LTPP3G2 reference — you start far closer to
your board and every vendor tutorial's DTS snippet drops straight in.

Note all SP7021 defconfigs ship **`CONFIG_PREEMPT=y`** — low-latency preemptible, **not PREEMPT_RT**. That
is soft real-time: typical latency fine, worst case can spike into milliseconds under USB + Ethernet load.
Relevant for the EtherCAT HAT (§17.1).

### 15.2 USB gadget — the one-cable development workflow ⭐

Plug one USB-C and the host PC sees a **network interface** (`ssh root@192.168.7.2`), a **serial port**, and
a **mass-storage device**. This is the BeagleBone experience and it is the single biggest reduction in
student support load: no CH340 driver install, no hunting for a COM port, no baud-rate mistakes.

Everything needed is already in the BSP tree — this is configuration, not driver porting:

- **`sunplus,sp7021-usb-udc.yaml`** — a dedicated Sunplus USB device-controller driver with an
  upstream-style DT binding (plus `-usb-otg`, `-usb-phy`). The peripheral controller is properly supported.
- Gadget functions: `f_ecm.c`, `f_ncm.c`, `f_acm.c`, `f_fs.c`, `f_mass_storage.c`, `f_rndis.c`
- **`legacy/multi.c`** — that is `g_multi`, the composite network + serial + mass-storage gadget
- Vendor how-to for the mass-storage case:
  [046 USB mass storage device](../pages/046_how-to-configure-sp7021-board-as-an-usb-mass-storage-device/page.md)

- [ ] Enable `USB_CONFIGFS`, `CONFIGFS_FS`, `USB_GADGET_SP7021` (the UDC), and the function drivers.
- [ ] Ship a default composite: **CDC-NCM + CDC-ACM + mass storage**, brought up by an init script.
- [ ] Pairs with **USB ISP boot** (strap mode #11): the *same* port flashes the board and then develops on
      it. One cable, whole workflow.

> **This does not replace UART.** The gadget driver runs *inside Linux*. Before Linux is up — X-Boot,
> U-Boot — or during a panic, USB gadget is dead and UART0 is your only view. Keep the CH340C **and** the
> bare 3-pin header (§9.6).

## 16. Project plan & batch strategy

**Timeline: 6–12 months, self-funded, open source.** The primary deliverable is not the board — it's the
**public bring-up log**. NDA'd BSP work is invisible in an interview; a board you designed, with a public
BSP and a written record of every failure and fix, is not. Log the dead rails, the swapped divider, the
scope shots. That log is what proves the skill, and it cannot be faked retroactively.

**Batch sequencing — never carry inventory you haven't sold:**

| Stage | Qty | Chip cost | Purpose |
|---|---|---|---|
| Spin 1 | 5 chips / 10 PCBs | $27 (Tibbo, 1-off) | Bring-up. Keep them all. |
| Spin 2 | 10–20 | $22–24 | Fix rev-1 findings; seed reviewers and early students |
| Batch 3 | 50–100 | $18–20 | Only against **pre-orders / deposits already taken** |

**Pricing reality check.** At ~$30 landed BOM (chip at $18, no Ethernet PHYs), a **$40 sale price is
break-even, not a $10 margin** — subtract payment fees (3–5 %), shipping, packaging, and 5–10 % early-run
yield loss, and one RMA erases several boards of profit. Either price the standalone board at **$59–69**,
or don't sell it standalone and make the **$100 board + course bundle** the product. The bundle is the
defensible offer: $30 of hardware and $70 for structured teaching.

**Course scope:** 10 lessons, Buildroot-based, using this board's exact hardware — boot chain and CH340C
console, Buildroot fundamentals, device tree and pinmux, rootfs and networking, and an out-of-tree
character driver for the onboard LED. Selling it is fully OSHWA-compliant: OSHWA *requires* that open
hardware licenses permit commercial sale. Publish the KiCad sources, schematics, and Buildroot configs
under an open license and you are compliant — you're charging for parts, assembly labour, and teaching time.

**Cap the first cohort at 10–15 students.** The hidden cost is not video production — it's being personally
on-call for "my board doesn't boot" on a niche SoC with vendor blobs. Treat the ceiling as a feature.

**Language split:** free written posts in Vietnamese (fills a real gap, builds local trust, and markets the
course); paid video in English (larger market, higher purchasing power).

## 17. Expansion HATs

Two HATs, two audiences, one shared 40-pin header (§7.4). Keep them separate — the industrial HAT sells to
buyers, the driver HAT ships with the course.

### 17.1 EtherCAT / industrial HAT

**What SP7021 can and cannot do here.** There are **zero mentions of EtherCAT** across all 146 pages of
Sunplus documentation. The SoC has no EtherCAT Slave Controller. Two distinct roles:

- **Master** — pure software (SOEM, IgH) on a normal Ethernet MAC. No extra silicon, but it consumes one of
  your only two Ethernet ports, and the L2 switch in the path hurts cycle jitter.
- **Slave** — requires an **ESC**: Beckhoff ET1100 or, practically, **Microchip LAN9252**. Cannot be done in
  software on a general MAC. **This is the chosen path.**

Because the LAN9252 brings its own two ports and PHYs, EtherCAT does **not** contend with the SoC's two
Ethernet MACs. `2× EtherCAT + 2× Ethernet + USB` is architecturally sound.

**Ethernet lives on the main board, not the HAT.** Pin-budget arithmetic settles it:

| HAT contents | Header pins |
|---|:--:|
| 2× RMII (if Ethernet were on the HAT) | ~17 |
| LAN9252: SPI + IRQ + SYNC0/SYNC1 | ~7 |
| CAN (MCP2515, shares SPI + CS + IRQ) | ~2 |
| RS-485 (UART TX/RX + DE) | ~3 |
| I²C + IRQ for I/O expander | ~3 |
| Power + grounds | ~8 |

**Ethernet on HAT: exactly 40 pins — full, no margin. Ethernet on main board: 23 — comfortable.** It also
keeps the 50 MHz RMII reference clock as short controlled traces instead of crossing a stacking connector,
which is the part that would actually bite.

**Mandatory — LAN9252 will not function without these:**
- [ ] **I²C EEPROM (24C32/24C64)** holding the EtherCAT SII/ESI data (vendor ID, product code, PDO mapping).
      Without it a master cannot identify the slave. Hangs off the LAN9252's own EEPROM interface — **zero
      SoC pins**.
- [ ] **25 MHz crystal** for the ESC.
- [ ] **2× RJ45 magjacks with integrated magnetics.** Order the LAN9252 variant with two integrated
      100BASE-TX PHYs ([§14](#14-open-items-to-verify-before-you-order)).
- [ ] **Status LEDs: RUN, ERR, and Link/Activity per port** — mandated by ETG conformance guidelines.
- [ ] **SYNC0/SYNC1 to SoC GPIO** — the distributed-clock outputs; this is what makes EtherCAT worth using
      over plain Ethernet.
- [ ] Dedicate an SPI controller (you have 4). Keep it **off** the one wired to SPI-NOR on pins 102–107,
      which is shared with SWD/JTAG.

**High value — what makes it industrial rather than a dev board:**
- [ ] **24 V input with an isolated DC-DC** — machines run on 24 VDC. Probably the most important addition
      here. Reverse-polarity protection + TVS.
- [ ] **Isolated digital I/O, 8 in / 8 out** — this is what an EtherCAT slave *is*. Drive it through an I²C
      expander (MCP23017 = 16 lines for 2 pins + IRQ) rather than burning 16 header pins. Opto-isolate
      inputs at 24 V levels; MOSFET or relay drivers on outputs.
- [ ] **CAN via MCP2515** — documented working on SP7021:
      [049](../pages/049_install-spi-can-bus-module-mcp2515-on-sp7021-demo-board-v3/page.md).
- [ ] **RS-485** — documented on a Banana Pi board specifically:
      [039](../pages/039_how-to-setup-and-use-rs-485-interfaces-on-sp7021-bpi-f2p-boa/page.md).

Prioritise CAN and RS-485 precisely *because* the driver work is already documented — real industrial
interfaces with no unknown BSP risk.

**Nice to have:** external hardware watchdog (the internal one is disabled by default), pluggable screw
terminals instead of pin headers, SPI ADC for analog input.

**Determinism is the real constraint, not throughput.** Aggregate load is ~25 MB/s (2× 10/100) + ~35 MB/s
(USB) + ~1 MB/s (ESC over SPI) ≈ 60 MB/s against DDR3-1066 — single-digit percent of memory bandwidth, and
roughly 1–1.5 of 4 A7 cores. Plenty of headroom. The problem is jitter: a missed 1 ms cycle drops you from
the ring. Two options:

1. Patch **PREEMPT_RT** onto the 5.10 BSP — realistic, but vendor drivers often fight RT.
2. ⭐ **Run the cyclic task on the ARM926.** Architecturally correct and the chip's real differentiator. The
   pieces are in the tree: `repo/SP7021/nonos/Bchip-non-os` (926 bare-metal), a documented **mailbox**
   peripheral for A7↔926 IPC ([140_29-mailbox](../pages/140_29-mailbox/page.md)), and an
   [ARM926 Arduino framework](../pages/064_how-to-complie-arm926-arduino-framework/page.md). The 926 owns
   the SPI to the LAN9252 and runs the PDI exchange with zero Linux jitter; Linux takes process data over
   the mailbox.

Realistic cycle times over SPI: ~1 ms comfortable, 250 µs with tuning; sub-100 µs would want the LAN9252's
parallel HBI instead of SPI. EtherCAT is 100BASE-TX by spec, so 10/100 is exactly right.

> **Naming discipline.** A board called an EtherCAT board with no ESC is master-only. Say **"EtherCAT master
> capable"** without a LAN9252, and **"2× EtherCAT slave ports (LAN9252)"** only once the chip is fitted.

### 17.2 Device-driver practice HAT (ships with the course)

**Design principle: sockets, not solder.** Put standard-pinout headers on the HAT and let students buy $2
modules. Cheaper per kit, better margins, and a student destroys a $2 module instead of your $15 HAT.

**Permanently populated:**

| Subsystem taught | Part | Pins |
|---|---|:--:|
| GPIO / char driver | 4× LED + 4× button (2 on IRQ lines) | 8 |
| Input subsystem | rotary encoder | 3 |
| PWM | buzzer | 1 |
| 1-Wire | DS18B20 socket | 1 |
| I²C | pull-ups + 3× 4-pin sockets | 2 |
| SPI | display header + 2nd CS + DC/RST/BL | 8 |
| Power | 3V3 / 5V / GND | 6 |

**~29 of 40 pins** — comfortable, with headroom.

**Sockets (students supply the modules):**
- 4-pin I²C header matching the ubiquitous 0.96" **SSD1306** OLED (GND/VCC/SCL/SDA)
- 8-pin SPI display header matching standard **ST7789 / ILI9341** breakouts
- 2–3 spare 4-pin I²C sockets — BH1750, BMP280, ADXL345 and HMC5883L all share this footprint, so one
  socket type covers every vendor-validated sensor

**The thing most people forget:** an **8-pin logic-analyzer breakout** exposing
SCL/SDA/MOSI/MISO/SCK/CS/DC/RST. A $10 USB analyser plus that header lets students *see* their driver toggling the bus. Teaching
drivers without visibility into the wire is enormously harder — highest value-per-pin on the board.

Also: a **jumper per peripheral** so a misbehaving device can be isolated, and **silkscreen the GPIO
port/bit names that match the device tree**, not just RPi names.

### 17.3 The vendor tutorial library — what it gives you, and what it doesn't

Sunplus has already documented these working **on BPI-F2S against the same 40-pin header you are cloning**:

| Peripheral | Bus / subsystem | Page |
|---|---|---|
| BH1750 ambient light | I²C / IIO | [053](../pages/053_install-rohm-digital-ambient-light-sensor-ic-bh1750-on-sp702/page.md) |
| BMP280 pressure | I²C / IIO | [028](../pages/028_install-bosch-digital-pressure-sensor-bmp280-on-sp7021-demo/page.md) |
| ADXL345 accelerometer | I²C / IIO | [029](../pages/029_install-analog-devices-3-axis-digital-accelerometer-adxl345/page.md) |
| HMC5883L compass | I²C / IIO | [051](../pages/051_install-honeywell-3-axis-digital-compass-ic-hmc5883l-on-sp70/page.md) |
| PWM | pwm subsystem | [042](../pages/042_how-to-setup-and-use-pwm-on-sp7021-demo-board-v3/page.md) |
| MCP2515 CAN | SPI / socketcan | [049](../pages/049_install-spi-can-bus-module-mcp2515-on-sp7021-demo-board-v3/page.md) |
| RS-485 | UART | [039](../pages/039_how-to-setup-and-use-rs-485-interfaces-on-sp7021-bpi-f2p-boa/page.md) |
| OV5647 camera | MIPI CSI | [027](../pages/027_install-video-sensor-ov5647-module-on-sp7021-demo-board-v3/page.md) |
| USB keyboard + HDMI console | USB / fbcon | [050](../pages/050_how-to-enable-usb-keyboard-and-video-console-hdmi-display-of/page.md) |

Each page gives: module schematic, wiring table against the 40-pin header, the **DTS node and pinmux
snippet** in Sunplus's `SPPCTL_IOPAD(...)` syntax, menuconfig steps, build/boot, sysfs reads, and example
C code.

**These are your lab manual, not your curriculum.** They teach *using an existing in-tree driver via device
tree and sysfs*. They do not teach probe/remove, regmap, the IIO subsystem, the device model, or debugging
when it fails. The value is that **every lab is guaranteed to work on the hardware** — which is what
usually kills hardware courses. The teaching is still yours to write.

The three-step lesson structure this unlocks:
1. Wire it up, add the DTS node, use the mainline `rohm,bh1750` driver, read sysfs — *vendor doc covers this*
2. Remove that driver from the config and **write your own I²C client driver** for the same chip
3. Diff yours against `drivers/iio/light/bh1750.c` and discuss what mainline does that you didn't

Lesson 1 costs almost no prep; lessons 2–3 are the actual product.

**Displays give a three-generation ladder**, all already in the BSP tree:

| Level | Driver in `repo/SP7021/linux/kernel` | Teaches |
|---|---|---|
| 1. staging/fbtft | `fb_ssd1306.c`, `fb_ili9341.c`, `fb_st7789v.c` | Small enough to read end-to-end in one lesson |
| 2. proper fbdev | `drivers/video/fbdev/ssd1307fb.c` | A clean, complete I²C fbdev driver in ~350 lines |
| 3. DRM tiny | `drm/tiny/ili9341.c`, `st7735r.c`, `mi0283qt.c` | Modern `mipi_dbi` helpers — what you'd write today |

> **Attribution:** the Confluence space is public and procedures are not strongly copyrightable, but the
> specific text and screenshots are Sunplus's. Use them as reference, write your own prose, photograph
> **your** board, and link the originals.

---

### One-screen checklist
- [ ] Strap pins 112/113 settled vs MP1484 schematic (**verify-item #1**) · [ ] footprint pitch verified · [ ] `-IS`/`-IF` variant confirmed
- [ ] all VDD33 tied · [ ] 3 DC-DCs w/ beads + series jumpers · [ ] DDR PZQ+VREF · [ ] OTP_AVDDQ (173) routed
- [ ] 27 MHz xtal (18 pF/4.7 k) · [ ] RESET supervisor+button · [ ] IV_MX DIP w/ 10 k (default `00111`) · [ ] boot table on silkscreen
- [ ] UART0 → CH340C **+ bare 3-pin header** · [ ] 2× USB-C 16-pin w/ 5.1 k CC · [ ] microSD + pull-ups · [ ] SWD + JTAG headers
- [ ] HDMI 4 pairs @100 Ω + DDC/HPD pinmux · [ ] Wi-Fi driver confirmed before layout · [ ] test points on every rail
- [ ] DNP fields set for stages A–D · [ ] ERC clean · [ ] kicad-happy review clean · [ ] fab release gate PASS
- [ ] Buildroot image boots from SD · [ ] device tree written to upstream quality · [ ] bring-up log published
- [ ] 40-pin header matches BPI-F2S verbatim (**§7.4**) · [ ] GPIO port/bit names on silkscreen · [ ] USB1 → USB-A host
- [ ] USB-C VBUS OR-ing chosen · [ ] `g_multi` gadget composite ships by default · [ ] UART kept as the panic lifeline
- [ ] HAT: Ethernet PHYs on **main board** · [ ] LAN9252 + SII EEPROM + 25 MHz + ETG LEDs · [ ] 24 V isolated input
- [ ] Driver HAT: sockets not solder · [ ] logic-analyzer breakout · [ ] per-peripheral jumpers
