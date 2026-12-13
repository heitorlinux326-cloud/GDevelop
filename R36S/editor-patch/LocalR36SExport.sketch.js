// SPDX-License-Identifier: MIT
// SKETCH — not compiled. Shape of the editor-side (MIT) glue that would
// live at:
//   newIDE/app/src/ExportAndShare/LocalExporters/LocalR36SExport/index.js
// It only orchestrates: HTML5 export (existing pipeline) -> spawn the
// GPL-3.0 r36s-export module as a separate process via Electron IPC.
// No GPL code is imported here; that boundary is intentional (see
// ../INTEGRATION.md and ../README.md "Licenses").
//
// Signatures of localHTML5ExportPipeline / IPC helpers MUST be checked
// against the fork's HEAD before this becomes real code.

import { localHTML5ExportPipeline } from '../LocalHTML5Export';

export const exportToR36S = async ({
  project,
  outputZipPath,
  mouse = true, // analog stick as mouse, on by default for GDevelop
  fps = 60,
  onLog,
}) => {
  // 1. Export HTML5 into a temp folder with the existing pipeline.
  const tempDir = await window.electron.makeTempDir('gdevelop-r36s-');
  await localHTML5ExportPipeline({ project, exportDir: tempDir, onLog });

  // 2. Package it as a PortMaster zip with the external exporter.
  //    The Electron main process resolves the bundled python3 +
  //    r36s-export/gdevelop_r36s_export.py and streams stdout/stderr.
  const { exitCode } = await window.electron.runR36SExporter({
    gameDir: tempDir,
    outputZipPath,
    title: project.getName(),
    mouse,
    fps,
    onLog,
  });
  if (exitCode !== 0) {
    throw new Error('R36S export failed — see log above.');
  }
  return { outputZipPath };
};
