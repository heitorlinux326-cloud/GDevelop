# r36s-export (GPL-3.0-or-later)

Standalone exporter: GDevelop HTML5 export folder → PortMaster `.zip`
for the R36S.

- `gdevelop-r36s-export` — launcher script
- `gdevelop_r36s_export.py` — CLI + GDevelop defaults (mouse on,
  engine check); importable as `export_r36s(...)`
- `html2r36s_core.py` — vendored headless logic of HTML2R36S 1.3.0
  (analysis/conversion only; its GUI functions are never called)
- `LICENSE` — GPL-3.0 full text

Requires Python 3.11+. On first conversion it downloads the quixjs
0.7.0 aarch64 runtime into `~/.cache/html2r36s`, unless
`HTML2R36S_ASSETS` points to a folder containing `runtime-aarch64/`.

This component is GPL-3.0 and must remain a separate process from the
MIT GDevelop editor — see ../README.md "Licenses".
