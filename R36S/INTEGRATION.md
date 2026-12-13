# Integrating the R36S exporter into the GDevelop editor

Status, honestly: **the exporter itself is ready and tested as a CLI**
(`r36s-export/gdevelop-r36s-export`). The native "Export to R36S
(PortMaster)" button in the editor is **not compiled yet** — this guide
maps exactly where it goes and what remains. The GDevelop editor is a
large React/Electron monorepo; building it was out of scope for the
first milestone.

## Where export lives in GDevelop (verified paths)

Upstream: https://github.com/4ian/GDevelop

| Path | Role |
| --- | --- |
| `newIDE/app/src/ExportAndShare/` | Share/export UI and pipelines in the React editor |
| `newIDE/app/src/ExportAndShare/LocalExporters/LocalHTML5Export` | `localHTML5ExportPipeline` — writes the HTML5 export folder on desktop |
| `newIDE/app/src/ExportAndShare/Headless/ExportLocalHtml5Headless` | headless HTML5 export (used by the `--run-command EXPORT_HTML5_EXTERNAL` CLI) |
| `newIDE/app/src/ExportAndShare/BrowserExporters/` | web-editor exporters (S3 preview etc.) |
| `newIDE/app/src/ExportAndShare/LocalExporters/LocalPreviewLauncher/` | local preview + debugger server |
| `GDJS/GDJS/IDE/ExporterHelper.cpp` / `Exporter.cpp` | C++ (→WASM) core that generates `index.html`, `data.js`, runtime includes |
| `newIDE/electron-app/app/main.js` | Electron main process (native dialogs, CLI, updater) |

Key insight: an R36S export does **not** need a new C++ exporter. It is
"HTML5 export to a temp folder, then package that folder as a
PortMaster zip" — exactly what `localHTML5ExportPipeline` +
`gdevelop-r36s-export` already do in sequence.

## Patch plan (desktop/Electron first)

1. **Ship the module**: add this repo's `r36s-export/` folder to the fork
   (e.g. `newIDE/electron-app/app/r36s-export/` as an Electron
   `extraResources` entry). It is GPL-3.0 and must stay a **separate
   process** — never import its code into the MIT editor bundle
   (see README "Licenses").
2. **New local exporter** `newIDE/app/src/ExportAndShare/LocalExporters/LocalR36SExport/index.js`
   (sketch in `editor-patch/LocalR36SExport.sketch.js`): runs
   `localHTML5ExportPipeline` into a temp dir, then asks the Electron
   main process (IPC) to spawn
   `python3 …/r36s-export/gdevelop_r36s_export.py <tempDir> <chosen>.zip --title <project name>`
   and streams stdout back as progress/log lines. Exit code ≠ 0 →
   show the exporter's error/warnings in the dialog.
3. **Share dialog entry**: add an "R36S (PortMaster)" card next to the
   HTML5/desktop options in the ExportAndShare dialog components,
   visible only in the Electron app (needs local filesystem + Python;
   the web editor cannot run it). Options UI: mouse on/off (default on),
   FPS, output file picker.
4. **Python dependency**: the exporter needs Python 3.11+ on the user's
   machine, or bundle a standalone Python (python-build-standalone, as
   HTML2R36S's AppImage does) inside `extraResources`. Bundling is the
   right call for end users; it adds ~30–60 MB.
5. **quixjs runtime**: on first run the exporter downloads quixjs 0.7.0
   aarch64 into `~/.cache/html2r36s` (or uses `HTML2R36S_ASSETS` if
   set). For an offline editor build, bundle the runtime and set that
   env var when spawning.
6. **i18n**: strings through Lingui like the rest of the editor
   (`newIDE/app/src/locales/`).

## What remains for a native button

- [ ] Implement `LocalR36SExport` for real against the current
      `localHTML5ExportPipeline` API (the sketch is pseudocode-shaped;
      signatures must be checked against the fork's HEAD).
- [ ] IPC handler in `newIDE/electron-app/app/main.js` + preload bridge.
- [ ] Share-dialog card + options form + progress/log view.
- [ ] Bundle Python + quixjs runtime in Electron packaging
      (`extraResources`), test on Windows/macOS/Linux builds.
- [ ] Build the editor (`cd newIDE/app && npm install && npm start`,
      Electron shell in `newIDE/electron-app`) and test end-to-end.
- [ ] Test the generated port on a physical R36S (mouse shim with a real
      GDevelop game is the big unknown).
- [ ] Web editor: out of scope (no local processes); could later reuse
      HTML2R36S's JS logic in-browser, as its mobile version does.

## Why Python, not a Node port?

The conversion logic already exists, is battle-tested (three bug-audit
rounds, 1.3.0) and is cleanly headless: `analyze_game()` +
`convert()` + `ConvertOptions`, stdlib-only. Porting ~3,300 lines to
Node/TS would duplicate a second implementation to maintain (HTML2R36S
already maintains a JS twin for mobile) and risk reintroducing fixed
bugs (shell injection via title, zip-slip, mouse-shim event delivery…).
Spawning Python as a subprocess also gives the clean GPL/MIT boundary
the licensing requires. The cost is the Python runtime dependency,
handled by bundling (step 4 above).
