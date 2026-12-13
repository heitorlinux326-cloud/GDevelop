#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""End-to-end test: fake GDevelop HTML5 export -> PortMaster zip."""
import json
import os
import sys
import tempfile
import tomllib
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "r36s-export"))

# Reuse the converter's bundled quixjs runtime when available locally so
# the test does not need the network; otherwise the core downloads it.
_local_assets = Path.home() / "workspace/r36s-html-converter/src/assets"
if (_local_assets / "runtime-aarch64/quixjs.aarch64").is_file():
    os.environ.setdefault("HTML2R36S_ASSETS", str(_local_assets))

import gdevelop_r36s_export as exporter  # noqa: E402
import html2r36s_core as core  # noqa: E402


def make_fake_gdevelop_export(folder: Path):
    folder.mkdir(parents=True)
    (folder / "index.html").write_text(
        "<!DOCTYPE html><html><head><title>Slime Test</title></head>"
        "<body><canvas id=\"canvas\" width=\"640\" height=\"480\"></canvas>"
        "<script src=\"gdjs/runtimegame.js\"></script>"
        "<script src=\"data.js\"></script>"
        "<script src=\"code.js\"></script>"
        "</body></html>", encoding="utf-8")
    (folder / "gdjs").mkdir()
    (folder / "gdjs/runtimegame.js").write_text(
        "var gdjs = gdjs || {}; gdjs.RuntimeGame = function(){};",
        encoding="utf-8")
    (folder / "data.js").write_text(
        "gdjs.projectData = {properties:{name:'Slime Test',"
        "windowWidth:640,windowHeight:480}};", encoding="utf-8")
    (folder / "code.js").write_text(
        "gdjs.evtsExt__Slime = {}; fetch('save.json');", encoding="utf-8")
    (folder / "slime.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 64)


class TestGDevelopR36SExport(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.game = Path(self.tmp.name) / "game"
        make_fake_gdevelop_export(self.game)

    def tearDown(self):
        self.tmp.cleanup()

    def test_detects_gdevelop(self):
        info = core.analyze_game(self.game)
        try:
            self.assertEqual(info.engine, "gdevelop")
            self.assertTrue(exporter.is_gdevelop(info))
            self.assertEqual((info.width, info.height), (640, 480))
        finally:
            info.cleanup()

    def test_end_to_end_zip_mouse_on_by_default(self):
        out = Path(self.tmp.name) / "slimetest.zip"
        result = exporter.export_r36s(self.game, out, log=lambda m: None)
        self.assertTrue(result.is_file())
        with zipfile.ZipFile(result) as z:
            names = z.namelist()
            # launcher + port folder
            self.assertTrue(any(n.endswith(".sh") and "/" not in n
                                for n in names), names)
            port = next(n.split("/")[0] for n in names if "/" in n)
            for required in ("port.toml", "port.json", "gameinfo.xml",
                             "quixjs.aarch64", "screenshot.png",
                             "README.md", "r36s-controls.js",
                             "r36s-mouse.js"):
                self.assertIn(f"{port}/{required}", names)
            self.assertTrue(any(n.startswith(f"{port}/gamedata/")
                                and n.endswith("index.html") for n in names))
            # port.toml parses and wires the mouse shim
            toml = tomllib.loads(z.read(f"{port}/port.toml").decode())
            blob = json.dumps(toml)
            self.assertIn("r36s-mouse.js", blob)
            self.assertIn("r36s-controls.js", blob)
            meta = json.loads(z.read(f"{port}/port.json"))
            self.assertTrue(meta)

    def test_no_mouse_flag_removes_shim(self):
        out = Path(self.tmp.name) / "nomouse.zip"
        exporter.export_r36s(self.game, out, mouse=False,
                             log=lambda m: None)
        with zipfile.ZipFile(out) as z:
            self.assertFalse(any(n.endswith("r36s-mouse.js")
                                 for n in z.namelist()))

    def test_rejects_non_gdevelop_without_force(self):
        other = Path(self.tmp.name) / "other"
        other.mkdir()
        (other / "index.html").write_text(
            "<title>Plain</title><canvas width='320' height='240'>"
            "</canvas><script src='game.js'></script>", encoding="utf-8")
        (other / "game.js").write_text("console.log(1)", encoding="utf-8")
        with self.assertRaises(ValueError):
            exporter.export_r36s(other, Path(self.tmp.name) / "x.zip",
                                 log=lambda m: None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
