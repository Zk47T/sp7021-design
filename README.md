# SP7021 minimal boot board

Standalone hardware-design repository for the SP7021 project. The repository root
is this folder, not `/home/zk47` and not any of the nested vendor/tool repositories.

The current A4 engineering candidate is **90 x 50 mm**, with HDMI and microSD at
opposite short edges, two aligned 2x20 headers (BPI-F2S GPIO and custom GPIO/rail sense), and three USB-C ports for
power, OTG and onboard CH347F A7 SWD/UART. Passives are 0603 imperial or larger on both
sides. All 80 J9/J10 pins and six J7 pins have silkscreen names. Power/debug USB-C
flank microSD on the left; OTG is on the bottom. The target is the owner's reported **SP7021-IF / 512 MB**.

The updated schematic and placement include edge RESET/BOOT buttons, separate
ARM926/8051 JTAG service pads, a fitted J7 SWD header, and 206 fitted parts (10 fewer than A1). **Routing approval remains
on hold; this is not a fabrication or quotation release.** Native ERC and placement
DRC pass, but electrical qualification and the layer stack still need closure.

- [Current design status, checks and first-article plan](5.Design/sp7021/README.md)
- [Ten-sheet schematic PDF](5.Design/sp7021/review/sp7021-schematic.pdf)
- [Top placement](5.Design/sp7021/review/placement-top.png) / [bottom placement](5.Design/sp7021/review/placement-bottom.png)
- [Engineering review and remaining gates](5.Design/sp7021/review/compact-review.md)
- [Assembly and pin map](5.Design/sp7021/review/assembly-map.pdf)

The former 100 x 90 mm design is superseded. Its CAD remains in Git history;
its retained review reports are explicitly under `review/history-a0/`.
Milestone commits represent engineering progress, not successful hardware tests.

The [recovery and source audit](5.Design/recovery-2026-12-10/README.md) records the
empty recovered CAD, package/pin-map corrections, software-support evidence and
unresolved electrical-specification questions. Earlier proposals, including
`5.Design/design-step.md`, are historical material, not current design approval.

`external-repositories.json` records the origins and exact inspected commits of
20 independent local repositories. They remain separate, ignored checkouts; this
repository does not absorb them or silently create Git submodules.

The large `1.Hardware-BPI/` and `4.Docs/` offline collections, BSP/tool checkouts,
KiCad AppImage, editor locks, preferences and autosave backups are not versioned.
Their existing files are retained locally. The three archived documentation indexes
are included for provenance; their local attachment links need the offline archive.
Primary-source URLs and hashes are recorded in the recovery audit.

Third-party documents, footprints, models and source excerpts retain their original
licensing and attribution; this repository does not assign a blanket new license.
