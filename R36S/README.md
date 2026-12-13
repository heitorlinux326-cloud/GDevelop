# GDevelop for R36S (fork module)

Export games made with [GDevelop](https://github.com/4ian/GDevelop) to the
**R36S** retro handheld as ready-to-install [PortMaster](https://portmaster.games)
ports.

This repository content is the R36S export module that lives inside the
GDevelop fork. It reuses only the **headless logic** (game analysis +
PortMaster packaging) of [HTML2R36S](https://github.com/heitorlinux326-cloud/R36shtmlconverttool)
— no GUI code. The game runs on the R36S through the embedded
[quixjs](https://github.com/lowlevel-1989/quixjs) runtime
(JavaScriptCore + SDL2 + OpenGL ES 2, no browser).

## How to use it today

1. In GDevelop, export your game as HTML5 to a local folder:
   **Share/Export → Publish on Stores → Web → Export as HTML5 Game**
   (local HTML5 export is unlimited, unlike the free cloud export).
2. Run the exporter on that folder:

   ```sh
   r36s-export/gdevelop-r36s-export /path/to/html5-export [MyGame.zip]
   ```

   Options: `--title`, `--no-mouse`, `--controls auto|launcher|gamepad`,
   `--fps 30|60`, `--lang en|pt`, `--force` — see `--help`.
3. Copy the generated `.zip` **without extracting it** into PortMaster's
   `autoinstall` folder on the SD card
   (ArkOS/dArkOS: `roms/tools/PortMaster/autoinstall/`;
   ROCKNIX/AmberELEC: `roms/ports/PortMaster/autoinstall/`),
   open PortMaster on the R36S, and the game appears in the Ports menu.

Defaults tuned for GDevelop games:

- **Analog stick as mouse is ON** (GDevelop games very often use the
  mouse): left stick moves the cursor, **A** = left click, **B** = right
  click, **L2/R2** = mouse wheel. Disable with `--no-mouse`.
- Keyboard shim: D-pad/stick = arrows, A = Space, B = X, X = Z, Y = C,
  L1/R1 = Q/E, Start = Enter, Select = Esc.
- Game resolution is taken from the export itself.
- The exporter refuses folders that don't look like a GDevelop export
  (use `--force` to convert anyway) and warns about `fetch()`, WebGL2
  and WebAssembly usage detected in the game.

## Limitations (honest list)

quixjs is **not a full browser**. Expect trouble with:

- `fetch()` / network calls, WebGL2, WebAssembly (e.g. physics engines
  compiled to WASM) — the exporter warns when it detects these;
- HTML/CSS menus (only the canvas is displayed);
- touch-only controls (the R36S has no touchscreen; mouse games work
  through the analog-stick mouse);
- heavy games: the R36S is an RK3326 with 1 GB of RAM. Prefer 2D,
  640×480-friendly projects.

Not yet tested on a physical R36S with a real GDevelop game — reports
welcome.

## Editor integration

See [INTEGRATION.md](INTEGRATION.md) for where this module plugs into the
GDevelop editor (`newIDE/app/src/ExportAndShare/…`) and what remains to
make "Export to R36S (PortMaster)" a native button in the Share dialog.
Today the exporter is a standalone CLI; the editor patch is documented
and sketched in `editor-patch/`, not yet compiled into the editor.

## Licenses — read this

- **GDevelop** (editor, Core, GDJS, extensions) is **MIT**.
- **This module** (`r36s-export/`, including the vendored HTML2R36S core)
  is **GPL-3.0-or-later**, and the **quixjs** runtime embedded in every
  generated port is **GPL-3.0**.
- That is why the module is a **separate component** invoked as an
  external process: the MIT editor code must not link/copy GPL code into
  itself, or the combined editor build would fall under GPL terms.
  Keeping the boundary at "editor runs `gdevelop-r36s-export` as a
  subprocess" keeps the rest of the fork MIT.
- Games you export are yours: running on the GPL runtime does not make
  your game GPL (each port ships the runtime licenses in `licenses/`).

## Resumo (PT-BR)

Módulo de exportação do fork do GDevelop para o R36S: exporte o jogo em
HTML5 no GDevelop, rode `r36s-export/gdevelop-r36s-export <pasta>` e
copie o `.zip` gerado para a pasta `autoinstall` do PortMaster no cartão.
Analógico-como-mouse vem ligado por padrão. O módulo reaproveita só a
lógica (sem interface) do HTML2R36S e é GPL-3.0, separado do editor MIT —
veja INTEGRATION.md para o plano de virar botão nativo no editor.
