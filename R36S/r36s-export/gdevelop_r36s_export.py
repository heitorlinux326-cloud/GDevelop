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

VERSION = "0.1.0"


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
            raise ValueError(
                "This does not look like a GDevelop HTML5 export "
                f"(detected engine: {info.engine}). Export from GDevelop "
                "with Share/Export -> Publish on Stores -> Web -> "
                "Export as HTML5 Game, or pass --force to convert anyway."
            )
        if mouse:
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
        log(f"Done: {result}")
        log("Copy this .zip (do not extract) to PortMaster's autoinstall "
            "folder on the SD card, then open PortMaster on the R36S.")
        return Path(result)
    finally:
        info.cleanup()


def main(argv=None):
    # Windows consoles default to cp1252, which cannot encode the ⚠/•
    # characters used in warnings; force UTF-8 (replacing anything the
    # terminal still cannot show) instead of crashing mid-conversion.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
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
