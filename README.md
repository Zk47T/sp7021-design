# SP7021 minimal boot board

Standalone hardware-design repository for the SP7021 project. The repository root
is this folder, not `/home/zk47` and not any of the nested vendor/tool repositories.

**Design correction in progress:** the requested board is compact and elongated,
with HDMI and microSD at opposite ends, one BPI-F2S-mapped 2x20 GPIO header,
and three USB-C ports for power, OTG and onboard debug/UART on the opposite
long edge. 0603 passives may occupy both sides. See the
[confirmed requirements and verified header map](5.Design/sp7021/review/compact-redesign/README.md).

The existing 100 x 90 mm boot-test schematic/placement is **superseded as the
product design**. It remains an unrouted engineering baseline while the corrected
schematic and placement are rebuilt. It does not contain the requested HDMI,
three USB-C ports or GPIO header. No fabrication or quotation release exists.

- [Design notes, checks and first-article plan](5.Design/sp7021/README.md)
- [Schematic PDF](5.Design/sp7021/review/sp7021-schematic.pdf)
- [Placement preview](5.Design/sp7021/review/placement-top.png)
- [Placement review](5.Design/sp7021/review/placement-review.json)

Local history is organized into recovery/source audit, schematic implementation,
and reviewed placement milestones. These commits group the existing work; they are
not claims of tested hardware. The schematic milestone retains the saved empty PCB,
and the placement milestone supplies the current board. Current CAD is authoritative;
older milestone files and pre-placement ZIPs are historical evidence.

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
