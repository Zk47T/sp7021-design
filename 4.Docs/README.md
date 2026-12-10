# SP7021 — Offline Technical Reference

Offline mirror of the Sunplus **SP7021 Released Document** Confluence space
(<https://sunplus.atlassian.net/wiki/spaces/doc/overview>), assembled on **2026-07-13**
so the whole thing can be read, searched, and grepped locally instead of through the wiki UI.

The space is public through Confluence's anonymous REST API, so everything here was pulled
straight from the API — no login required.

## Start here

| I want to… | Open |
|---|---|
| Read the whole thing as one searchable PDF | **manual/manual.pdf** — all 146 Confluence pages as one ~1750-page book: bookmarked TOC, curated hierarchy, wrapping register tables, in-PDF cross-links |
| Browse pages as a clickable tree | **index.md** |
| Find a datasheet / schematic / slide / source file | **documents.md** |
| Read one page's text (greppable) | `pages/<NNN_slug>/page.md` |
| Get the source code | `repo/` (see below) |
| **Design a minimal bootable board** | **Minimal SP7021 board — approach & prep** |
| **Port Linux / U-Boot / Yocto (newest)** | **Software: BSP → mainline → Yocto** |

## Layout

```
sunplus/
├── README.md            ← you are here
├── index.md             ← hierarchical index of all 146 pages -> page.md
├── documents.md         ← every PDF / schematic / spreadsheet / slide / source archive
├── manual/
│   ├── manual.pdf       ← the whole space compiled into one book (xelatex)
│   ├── manual.tex       ← standalone LaTeX source (pandoc); rebuild with xelatex
│   ├── combined.html    ← intermediate: all pages stitched into one HTML
│   └── robust_header.tex
├── pages/
│   └── NNN_slug/        ← one folder per page, NNN = position in the doc tree
│       ├── page.md      ← readable Markdown (images point at ./media/)
│       ├── page.html    ← raw Confluence export_view HTML (full fidelity)
│       ├── media/       ← images used by the page
│       └── files/       ← non-image attachments on the page (pdf, dsn, xlsx, ...)
├── repo/                ← cloned Git source (see "Source code" below)
├── _meta/
│   ├── manifest.json    ← full metadata: pages, hierarchy, every attachment + source URL
│   └── dir_for.json
└── _scripts/            ← the exact scripts used to build this mirror (reproducible)
    ├── download.py  convert.py  build_manual.py  gen_index.py
```

## What was captured

- **146 pages** — rendered HTML + clean Markdown, keeping the Confluence page tree
  (3 top pages → Datasheet, Functional Description, Registers/Technical Manual — with
  Board Support Package, Software User Guide, Application Notes, AI demos, etc. beneath).
- **1,390 attachments (~337 MB)** — 1,311 images, **9 PDFs** (incl. `PLUS1 SP7021 Datasheet.pdf`
  and `SP7021_EVB_User_Guide`), the **OrCAD schematic** `PLUS1 SP7021 176 DEMO BOARD MP1484 V3.DSN`
  with its **PDF + BOM `.xlsx`**, 9 workshop `.pptx` decks, and assorted source archives/snippets.
- Every attachment's original filename and Confluence download URL is preserved in
  `_meta/manifest.json`.

## Source code (`repo/`)

Cloned from the **public** `github.com/sunplus-plus1` org (referenced throughout the guides):

- **`repo/SP7021/`** — the SP7021 BSP *superproject* (git submodules). The actual source was
  shallow-fetched into its submodules: `linux/kernel` (Sunplus Linux fork), `boot/uboot`,
  `boot/xboot`, `boot/draminit`, `boot/trusted-firmware-a`, `optee`, `freertos`, `firmware/iop`,
  `firmware/arduino_core_sunplus`, `nonos/*`, `build`, `ipack`.
- `repo/demo-board/` — same superproject, demo-board variant.
- `repo/armnn_test/`, `repo/wiringpiforsp7021/` — as referenced by the AI / wiringPi guides.

**Tibbo Yocto BSP** (Tibbo co-designed the SP7021 / "Plus1"; `github.com/tibbotech`):
- **`repo/meta-sunplus/`** — a maintained **Yocto/OpenEmbedded BSP layer** (dunfell → kirkstone →
  nanbield → **scarthgap**). Kernel recipes 4.19 / 5.4 / 5.10 / **6.12**, U-Boot, X-Boot, the a926
  firmware, and the **ISPBOOOT.BIN** assembler. This is the practical path to a modern Yocto build.
- **`repo/repo-manifests/`** — Google-`repo` manifests + `clone.sh` that bootstrap the whole
  multi-layer workspace in one command.

**Deliberately skipped** (kept the disk sane — root FS was ~98% full):
- `crossgcc` submodule (prebuilt ARM GCC toolchain binaries) and `linux/rootfs` (prebuilt rootfs).
  To add them later: `cd repo/SP7021 && git submodule update --init --depth 1 crossgcc linux/rootfs`
  then run `./init.sh` to unpack the toolchain.

**Could NOT be cloned:** some guides use `repo init -u ssh://git@113.196.136.131:22/qac628/...`.
That is **Sunplus's internal Git server** — it is unreachable from the public internet
(connection times out). You would need Sunplus VPN / SSH access to fetch it. All the source
mirrored above comes from their public GitHub instead, which is the intended equivalent.

## Minimal SP7021 board — approach & prep

Notes distilled from this mirror for a **minimal, self-built, bootable SP7021 board (rev1)**.
Primary sources: 7. SP7021 Reference Circuit,
Selection of boot devices,
9. Power On/Down Reset Sequence,
4. Pin Description, and the **demo-board schematic**
(`pages/074_sp7021-schematic/files/` — PDF + OrCAD `.DSN` + BOM `.xlsx`).

**Why a minimal board is realistic** — the SP7021 is built for it:
- **Embedded DDR3** (128 MB on SP7021-**IS**, 512 MB on SP7021-**IF**, DDR3-1066, in-package) →
  **no external DRAM, no length-matching**.
- **Embedded DC-DC** → generates 0.9 V / 1.2 V / 1.5 V from **a single 3.3 V input**.
- 176-pin LQFP, so hand/JLCPCB assembly is feasible.

**Minimal bootable block list**

| Block | Pins (176-pin) | Notes |
|---|---|---|
| 3.3 V input | AO33V (always-on) **and** VDD33 | both from your 3.3 V rail |
| 0.9 V DC-DC (A7 core) | VI=59, VO=60, FB=58 → VDD09_A 33/36/57 | inductor + feedback bead (ACMS160808A600, 60 Ω) |
| 1.2 V DC-DC (CPU/periph/DDR-PHY) | VI=172, VO=171 | external 1.2 V only if >1200 mA |
| 1.5 V DC-DC (built-in DDR) | VI=167, VO=168 (+VREF/PZQ net) | DDR3 KGD/PHY IO power |
| Main clock | XTAL_IN=110, XTAL_OUT=111 | **27 MHz** crystal + load caps |
| Reset | RSTN (active-LOW) | pull-up + optional POR supervisor/button (trip ≈1.6 V), TMODE ≥15 ms after 3.3 V |
| Boot straps | IV_MX[6:2] | 5 pull-up/down resistors — **wire all 5 to a DIP switch** (demo board wires only 2) |
| SPI-NOR flash | CLK=103, CEN=106, D0=107, D1=104, D2=102, D3=105 | 3.3 V QSPI NOR (8–16 MB) |
| UART0 console | UA0_TX=98, UA0_RX=99 | bring-up lifeline → USB-UART header |
| Recovery | microSD **or** USB device/OTG | to program a blank NOR via ISP — **don't skip this** |

RTC crystal (32.768 kHz, 123/124), USB host, HDMI, MIPI, Ethernet are all optional for rev1.

**Boot device selection** — 5 strap pins `IV_MX[6:2]` pick the boot device *sequence* (e.g.
NOR → SD → USB); the exact combos are in the boot-selection page's table image. A blank NOR can't
boot, so keep a fallback (SD/USB) and flash NOR via ISP.

**Debugging the kernel — read this carefully** (2. Features → Debug Interfaces):
- The **Linux kernel runs on the Cortex-A7 → debug it over SWD** (2-wire) with OpenOCD + gdb.
- **JTAG debugs the ARM926 + 8051**, *not* the A7.
- Both debug ports are **muxed onto the SPI-NOR pins** ("pin mux … when production"):

  | Pin | Debug | SPI-NOR |
  |---|---|---|
  | 102 | **SWD_CLK** (A7/kernel) | SPI_NOR_D2 |
  | 103 | **SWD_DATA** (A7/kernel) | SPI_NOR_CLK |
  | 104–107 | JTAG_TDO/RTCK/TCLK/TMS (926/8051) | SPI_NOR_D1/D3/CEN/D0 |
  | 112, 113 | JTAG_TDI, JTAG_TRST | *(dedicated — no conflict)* |

  → You **cannot** SWD-debug the kernel while those pins drive an active NOR. Design fix: put a
  **jumper/mux on 102–107** (flash ↔ debug header) and, for a debug session, **boot from SD** so the
  NOR is idle and the pins are free for SWD/JTAG. Bring SWD + JTAG + RSTN + 3V3/GND to a header.
- Low-effort alternative that needs zero extra pins: **kgdb/kdb over UART0**.

## Software: BSP → mainline → Yocto (newest)

For **newest Linux / U-Boot / Yocto**, the vendor BSP is the *reference*, but mainline + the Tibbo
Yocto layer are the *base*. Everything here is **public — no private git access is required.**

**Vendor BSP baseline** (`repo/SP7021`): kernel **5.10.201**, U-Boot **2021.04**. Boot flow is
**ROM → X-Boot → draminit → U-Boot → kernel**, packaged as **`ISPBOOOT.BIN`** (see the
*"…booting from SPI-NOR flash"* and *"Layout of storage devices and ISPBOOOT.BIN"* pages). X-Boot +
draminit (in-package DDR init) are vendor-only and **mandatory** — newest U-Boot still sits behind them.

**Mainline status** (Linux Drivers Submitted to Main-line) —
Sunplus upstreamed most of the SoC by ~kernel 6.4:
- **In mainline**: SoC (mach-sunplus) 6.0, DT+defconfig 6.0, Clock 6.4, IRQ/Reset 6.0, UART 5.18,
  PinCtrl 5.18, PWM 5.19, SPI-combo 5.18, **eMMC 6.2**, Ethernet/L2SW 5.19, USB2-PHY 6.1, OTP 5.18,
  RTC 5.17, Watchdog 5.19.
- **NOT upstreamed / rejected**: **SPI-NOR**, SPI-NAND, MIPI-RX, Audio (to-be-submitted); **SD card**
  (rejected), IOP (rejected), USB EHCI/OHCI (use generic).

**Tibbo Yocto layer** (`repo/meta-sunplus`) is the practical path to a modern build — supports up to
**scarthgap (Yocto 5.0 LTS)** and has kernel recipes through **6.12**. Set up newest with:

```bash
OEBR=scarthgap; BBBR=2.8
W=~/workspace/tibbo.$OEBR.0; mkdir -p $W/layers; cd $W/layers
git clone -b $OEBR https://git.openembedded.org/meta-openembedded
git clone -b $OEBR https://git.openembedded.org/openembedded-core
git clone       https://github.com/tibbotech/meta-sunplus.git
git clone -b $BBBR https://git.openembedded.org/bitbake
cd $W
TEMPLATECONF=$PWD/layers/meta-sunplus/conf/templates/sp7021 . layers/openembedded-core/oe-init-build-env ./build.sp7021
install -m 0644 ../layers/meta-sunplus/conf/templates/site.conf conf/
MACHINE=sp7021 bitbake mc:sp7021:core-image-minimal   # multiconfig: A7 Linux + ARM926 fw; ~12 min, ~21 GB
```
(or `curl …/tibbotech/repo-manifests/master/clone.sh | bash` for the fuller Tibbo stack.)
Output is a flashable **ISPBOOOT.BIN**. Reference machine = **LTPP3G2** board.

**The kernel-vs-drivers tradeoff** — pick with `PREFERRED_VERSION_linux-sp`:

| Recipe | Source | Drivers you get |
|---|---|---|
| **5.4 / 5.10** | Sunplus vendor kernel | **everything** — SPI-NOR, SPI-NAND, **SD card**, MIPI, audio |
| **6.12** | `linux-yocto` (mainline) | only upstreamed set (no SPI-NOR / SD / NAND / MIPI / audio) |

→ For a **SPI-NOR-boot** board: use **5.10** (works today), *or* 6.12 + backport the vendor SPI-NOR
driver (or boot **eMMC**, which is mainlined).

**U-Boot reality**: the recipe pulls `github.com/tibbotech/plus1_uboot` (the SP7021 "pentagram" board
fork), not mainline — so U-Boot stays ~2021.04 regardless of Yocto version; there's no upstream
alternative for the SP7021 board yet.

**No private access needed** — the u-boot recipe literally comments out the internal
`git@113.196.136.131` URL and uses the public GitHub mirror instead. FAE access after purchase is a
*bonus* (full register manual, help backporting the un-upstreamed drivers), **not a blocker**.

**Your remaining work**: retarget from LTPP3G2 to your board — fork `conf/machine/sp7021.conf`
→ `yourboard.conf` (boot device, DTB, `XBOOT_CONFIGS`), write a **device tree** for your pinmux
(SPI-NOR 102–107, UART0, SD, USB, IV_MX straps), pick an X-Boot config (`q628_defconfig` revA /
`q628_Rev2_*` revB), then `bitbake` → flash the ISPBOOOT.BIN to NOR.

## Not downloaded (too large — you said skip these)

The VM images and AI-demo archive on the *Quick Start* / *virtual machine* pages were skipped
(≈21 GB of tooling, not reference material). They remain on Confluence; URLs are in
`_meta/manifest.json` under `stats.skipped_big`:
`SP7021_AI_Demo.7z` (6.65 GB), `ubuntu18.04-desktop.7z` (4.90 GB), `Ubuntu16.04-64bit.7z` (2.27 GB).

## Caveats

- **34 images 404'd on Confluence itself** (already-broken references in the source pages);
  they show as `[image not archived: …]` in the PDF. Logged in `_meta/manifest.json` → `stats.errors`.
- Register/peripheral tables wrap to fit the page (each cell reflows, last column never runs
  off the margin), images sit centered on their own line scaled to the text width, and long
  code lines wrap. A handful of pages still show minor overflow (long hex dumps inside
  syntax-highlighted code, one row-spanning cell) — cosmetic; the raw `page.html` is the
  fidelity fallback.
- ~100 glyphs (a few emoji/symbols) that Noto CJK lacks render blank — text is intact.
- Chinese text renders via the Noto Serif/Sans CJK fonts.

## Taking this to another PC

**Does `manual.tex` work on its own?** No. The PDF is the only self-contained file — the
`.tex` references images (`../pages/**/media/*.png`, paths are *relative* to `manual/`) and
needs the LaTeX + font toolchain. Pick one of the three options below.

### Option 1 — Just read it (nothing to install)
Copy the single file **`manual/manual.pdf`** (~76 MB). It opens in any PDF viewer on any OS,
with the bookmarked table of contents and working in-PDF cross-links. That's it.

### Option 2 — Regenerate everything on the new PC (recommended; no big transfer)
You only copy the **4 tiny scripts in `_scripts/`** (~30 KB). They re-download the whole space
from the public Confluence API and rebuild the PDF locally — no need to zip/send the 3.6 GB folder.

```bash
# --- 1. install dependencies (Ubuntu/Debian) ---
sudo apt-get update
sudo apt-get install -y python3 texlive-xetex texlive-latex-extra \
     texlive-fonts-recommended fonts-noto-cjk
#   (if a package is ever reported missing at build time, `sudo apt-get install texlive-full`)

# --- 2. get pandoc 3.x (apt ships an old 2.x; grab the standalone binary) ---
cd ~ && wget https://github.com/jgm/pandoc/releases/download/3.10/pandoc-3.10-linux-amd64.tar.gz
tar xzf pandoc-3.10-linux-amd64.tar.gz
export PANDOC=~/pandoc-3.10/bin/pandoc

# --- 3. drop the scripts in and run the pipeline ---
mkdir -p ~/sunplus/_scripts
cp download.py convert.py build_manual.py gen_index.py ~/sunplus/_scripts/   # the 4 files
cd ~/sunplus/_scripts
python3 download.py         # pulls 146 pages + ~1,390 attachments (~340 MB) from Confluence
python3 convert.py          # HTML -> per-page Markdown (pages/**/page.md)
python3 build_manual.py     # -> ~/sunplus/manual/manual.tex  (curates tree, wraps tables/code, sizes images)
python3 gen_index.py        # -> index.md + documents.md

# --- 4. build the PDF (run FROM manual/ so the relative image paths resolve) ---
cd ~/sunplus/manual
xelatex -interaction=nonstopmode manual.tex
xelatex -interaction=nonstopmode manual.tex     # 2nd pass fills the TOC + cross-references
#   -> ~/sunplus/manual/manual.pdf
```

The scripts find their target folder automatically (the parent of `_scripts/`), so as long as
they sit in `<somewhere>/sunplus/_scripts/`, everything lands under `<somewhere>/sunplus/`.
To use a different location, set `export SUNPLUS_DIR=/path/to/output` before running them.

### Option 3 — Copy the built folder as-is
Because image paths are relative, you can copy the folder anywhere and just recompile.
Minimum set to transfer if you want to keep the built artifacts:

| Copy | For |
|---|---|
| `manual/` + `pages/` + `_meta/` | rebuild the PDF (`cd manual && xelatex manual.tex ×2`) |
| `index.md` `documents.md` `README.md` | navigation |
| `repo/` (3 GB) | the SP7021 source — **optional**, or re-clone it (below) |

> Rebuild gotcha: always `rm -f manual/manual.{toc,aux,out}` before recompiling after any
> structural change — a stale `.toc` from a previous build causes spurious LaTeX errors.

### Getting the source code too (`repo/`)
Not carried by the scripts — clone it fresh on the new PC (it's public GitHub):

```bash
cd ~/sunplus && mkdir -p repo && cd repo
git clone --depth 1 https://github.com/sunplus-plus1/SP7021.git
cd SP7021 && git submodule update --init --depth 1 \
  build ipack boot/uboot boot/xboot boot/draminit boot/trusted-firmware-a \
  optee freertos firmware/iop firmware/arduino_core_sunplus \
  nonos/Achip-non-os nonos/Bchip-non-os linux/kernel
# also, if wanted: git clone --depth 1 https://github.com/sunplus-plus1/{armnn_test,demo-board,wiringpiforsp7021}.git

# Tibbo Yocto BSP (for the modern build path):
git clone https://github.com/tibbotech/meta-sunplus.git
git clone https://github.com/tibbotech/repo-manifests.git
```

### Dependencies at a glance
- **python3** (standard library only — no pip packages needed)
- **pandoc 3.x** (standalone binary is easiest)
- **xelatex** with packages: fontspec, fvextra, adjustbox, booktabs, longtable, array,
  etoolbox, hyperref, xcolor, geometry, parskip, letltxmacro, upquote, ulem, unicode-math
  (all in `texlive-xetex` + `texlive-latex-extra`)
- **fonts-noto-cjk** (Noto Serif/Sans CJK — for the Chinese text)
