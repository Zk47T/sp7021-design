# SP7021 minimal boot board

Standalone hardware-design repository for the SP7021 project. The repository root
is this folder, not `/home/zk47` and not any of the nested vendor/tool repositories.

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
