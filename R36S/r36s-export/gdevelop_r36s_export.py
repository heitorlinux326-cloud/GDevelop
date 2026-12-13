#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""
gdevelop-r36s-export — turn a GDevelop HTML5 export into a PortMaster
port (.zip) for the R36S handheld.

This is the export module of the GDevelop R36S fork. It reuses only the
headless logic of HTML2R36S (analysis + conversion, vendored next to this
file as html2r36s_core.py) — no GUI code is involved.

Pipeline:
  1. In GDevelop: Share/Export -> Publish on Stores -> Web ->
     Export as HTML5 Game, into an empty folder.
  2. gdevelop-r36s-export <that folder> [output.zip]
  3. Copy the .zip, unextracted, to PortMaster's autoinstall folder
     on the R36S SD card.

Defaults tuned for GDevelop games on the R36S:
  - analog-stick-as-mouse ON (GDevelop games very often use the mouse;
    left stick moves the cursor, A = left click, B = right click,
    L2/R2 = wheel). Disable with --no-mouse.
  - keyboard shim ON (D-pad/stick = arrows, A = Space, B = X, ...),
    combined with the mouse shim.
  - game resolution taken from the export itself.
"""

import argparse
import os
import shutil
import sys
from pathlib import Path

if os.name == "nt":
    # Python 3.12+ shutil.copy2 uses the Win32 CopyFile2 API, which
    # older Wine versions do not implement (crash on copy). A plain
    # buffered copy is plenty for game assets and works everywhere.
    def _copy2_compat(src, dst, *, follow_symlinks=True):
        if os.path.isdir(dst):
            dst = os.path.join(dst, os.path.basename(src))
        if not follow_symlinks and os.path.islink(src):
            os.symlink(os.readlink(src), dst)
        else:
            with open(src, "rb") as fsrc, open(dst, "wb") as fdst:
                shutil.copyfileobj(fsrc, fdst, 1024 * 256)
        shutil.copystat(src, dst, follow_symlinks=follow_symlinks)
        return dst

    shutil.copy2 = _copy2_compat
    _copytree_orig = shutil.copytree

    def _copytree_compat(src, dst, *args, **kwargs):
        kwargs.setdefault("copy_function", _copy2_compat)
        return _copytree_orig(src, dst, *args, **kwargs)

    shutil.copytree = _copytree_compat

sys.path.insert(0, str(Path(__file__).resolve().parent))

import html2r36s_core as core  # noqa: E402

VERSION = "0.1.1"


def is_gdevelop(info):
    """True when the analyzed export looks like a GDevelop HTML5 game."""
    return info.engine == "gdevelop"


def export_r36s(source, out_zip=None, title="", portname="", mouse=True,
                controls="auto", fps=60, scaling="sharp", genre="other",
                description="", developer="", cover="", force=False,
                lang="en", log=print):
    """Convert a GDevelop HTML5 export folder/.zip into a PortMaster zip.

    Returns the Path of the generated zip. Raises ValueError when the
    input does not look like a GDevelop export (unless force=True).
    """
    core.set_lang(lang)
    info = core.analyze_game(source)
    try:
        log(core.describe(info))
        if not is_gdevelop(info) and not force:
            if lang == "pt":
                raise ValueError(
                    "Isso não parece um jogo exportado do GDevelop em "
                    f"HTML5 (engine detectada: {info.engine}). No "
                    "GDevelop, use Share/Export -> Publish on Stores "
                    "-> Web -> Export as HTML5 Game, ou passe --force "
                    "para converter mesmo assim.")
            raise ValueError(
                "This does not look like a GDevelop HTML5 export "
                f"(detected engine: {info.engine}). Export from GDevelop "
                "with Share/Export -> Publish on Stores -> Web -> "
                "Export as HTML5 Game, or pass --force to convert anyway."
            )
        if mouse:
            if lang == "pt":
                log("• Analógico como mouse: LIGADO (analógico esquerdo "
                    "= cursor, A = clique esquerdo, B = clique direito, "
                    "L2/R2 = roda do mouse).")
            else:
                log("• Analog stick as mouse: ON (left stick = cursor, "
                    "A = left click, B = right click, L2/R2 = wheel). "
                    "Use --no-mouse to disable.")
        opts = core.ConvertOptions(
            title=title, portname=portname, fps=fps, genre=genre,
            description=description, developer=developer,
            controls=controls, mouse=mouse, scaling=scaling,
            include_runtime=True, shrink_images=True, cover_image=cover)
        out = out_zip or f"{core.slugify(title or info.title)}.zip"
        result = core.convert(info, opts, out, log=log)
        if lang == "pt":
            log(f"Pronto: {Path(result).resolve()}")
            log("Copie esse .zip (sem extrair) para a pasta autoinstall "
                "do PortMaster no cartão SD e abra o PortMaster no R36S.")
        else:
            log(f"Done: {result}")
            log("Copy this .zip (do not extract) to PortMaster's "
                "autoinstall folder on the SD card, then open PortMaster "
                "on the R36S.")
        return Path(result)
    finally:
        info.cleanup()


def _pause():
    """Wait for Enter so a double-clicked console window stays open."""
    try:
        input("\nPressione Enter para fechar...")
    except (EOFError, KeyboardInterrupt):
        pass


def _ask(prompt):
    """input() that returns None on EOF/Ctrl+C instead of crashing."""
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        return None


def _clean_path(text):
    """Normalize a path typed or dragged into the terminal.

    Dragging a folder into a Windows console pastes its path, quoted
    when it contains spaces; strip surrounding quotes/whitespace.
    """
    text = (text or "").strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1].strip()
    return text


def _valid_source(path):
    p = Path(path)
    return p.is_dir() or (p.is_file() and p.suffix.lower() == ".zip")


def interactive_main():
    """Guided mode for double-clicking the executable (no arguments)."""
    print("=" * 60)
    print(f"  GDevelop -> R36S Exporter {VERSION}")
    print("  Converte seu jogo do GDevelop para o R36S (PortMaster)")
    print("=" * 60)
    print()
    print("Primeiro, no GDevelop, exporte o jogo em HTML5:")
    print("  Share/Export -> Publish on Stores -> Web ->")
    print("  Export as HTML5 Game (numa pasta vazia)")
    print()
    print("Depois arraste a pasta do jogo exportado para dentro desta")
    print("janela (ou digite/cole o caminho dela) e pressione Enter.")
    print("Também aceita o .zip do jogo. Dica: arrastar a pasta sobre")
    print("o ícone deste programa também funciona.")
    print()
    while True:
        answer = _ask("Pasta (ou .zip) do jogo: ")
        if answer is None:
            return 1
        source = _clean_path(answer)
        if not source:
            print("Nenhum caminho informado. Arraste a pasta do jogo "
                  "para esta janela e pressione Enter.")
            continue
        if _valid_source(source):
            break
        print(f"Não encontrei '{source}'. Confira se é a pasta do "
              "jogo exportado (ou um arquivo .zip) e tente de novo.")
    title = _ask("Título do jogo (Enter para manter o detectado): ")
    if title is None:
        return 1
    print()
    print("Convertendo...")
    try:
        export_r36s(source, title=title.strip(), lang="pt")
    except (FileNotFoundError, ValueError) as exc:
        print(f"\nErro: {exc}", file=sys.stderr)
        _pause()
        return 1
    _pause()
    return 0


def _dragged_main(source):
    """Folder/.zip dragged onto the executable icon: convert with the
    defaults and pause at the end so the result stays visible."""
    print(f"GDevelop -> R36S Exporter {VERSION}")
    print(f"Convertendo: {source}")
    print()
    try:
        export_r36s(source, lang="pt")
    except (FileNotFoundError, ValueError) as exc:
        print(f"\nErro: {exc}", file=sys.stderr)
        _pause()
        return 1
    _pause()
    return 0


def main(argv=None):
    # Windows consoles default to cp1252, which cannot encode the ⚠/•
    # characters used in warnings; force UTF-8 (replacing anything the
    # terminal still cannot show) instead of crashing mid-conversion.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        # Double-clicked: guide the user instead of printing usage
        # into a console window that closes immediately.
        return interactive_main()
    if len(argv) == 1 and not argv[0].startswith("-"):
        # Folder/.zip dragged onto the executable icon.
        return _dragged_main(_clean_path(argv[0]))
    parser = argparse.ArgumentParser(
        prog="gdevelop-r36s-export",
        description="Export a GDevelop HTML5 game as a PortMaster port "
                    "(.zip) for the R36S handheld.")
    parser.add_argument("game", metavar="GAME_FOLDER",
                        help="folder (or .zip) of the GDevelop HTML5 export")
    parser.add_argument("output", nargs="?", metavar="OUTPUT.zip",
                        help="output zip (default: <game title>.zip)")
    parser.add_argument("--title", default="", help="game title override")
    parser.add_argument("--portname", default="",
                        help="internal port folder name override")
    parser.add_argument("--no-mouse", dest="mouse", action="store_false",
                        help="disable analog-stick-as-mouse "
                             "(on by default for GDevelop games)")
    parser.add_argument("--controls", default="auto",
                        choices=("auto", "launcher", "gamepad"),
                        help="control profile (default: auto = keyboard shim)")
    parser.add_argument("--fps", type=int, choices=(30, 60), default=60)
    parser.add_argument("--scaling", default="sharp",
                        choices=("sharp", "smooth", "pixel_perfect"))
    parser.add_argument("--genre", default="other", choices=core.GENRES)
    parser.add_argument("--description", default="")
    parser.add_argument("--developer", default="")
    parser.add_argument("--cover", default="", help="cover image path")
    parser.add_argument("--force", action="store_true",
                        help="convert even if GDevelop is not detected")
    parser.add_argument("--lang", default="en", choices=("en", "pt"),
                        help="language of messages/port texts (default: en)")
    parser.add_argument("--version", action="version",
                        version=f"gdevelop-r36s-export {VERSION} "
                                f"(HTML2R36S core {core.APP_VERSION}, "
                                f"quixjs {core.QUIXJS_VERSION})")
    args = parser.parse_args(argv)
    # Reuse an already-downloaded/bundled quixjs runtime when the caller
    # (e.g. the editor integration) points us at one; otherwise the core
    # downloads it once into ~/.cache/html2r36s.
    try:
        export_r36s(args.game, args.output, title=args.title,
                    portname=args.portname, mouse=args.mouse,
                    controls=args.controls, fps=args.fps,
                    scaling=args.scaling, genre=args.genre,
                    description=args.description, developer=args.developer,
                    cover=args.cover, force=args.force, lang=args.lang)
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
