"""Canvas profile, package preflight and reference checks. Never execute package code."""

import contextlib
import io
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build
import sdk
import simulate
from registry import read_registry

ADDED = {"Color.hex", "Draw.translate", "Draw.scale", "Draw.line", "Draw.gradient", "Draw.outline"}


class CanvasProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_registry()
        cls.story = sdk.story_profile(cls.data)
        cls.canvas = sdk.canvas_profile(cls.data)

    def test_exact_extension(self):
        canvas = self.canvas
        self.assertEqual(canvas["name"], "canvas-v1")
        self.assertEqual(canvas["status"], "experimental")
        self.assertFalse(canvas["liveVerified"])
        self.assertEqual(canvas["operations"], sorted(set(self.story["operations"]) | ADDED))
        self.assertEqual(len(canvas["operations"]), 65)
        self.assertEqual(canvas["permissions"], self.story["permissions"])
        self.assertEqual(canvas["limits"], dict(self.story["limits"], sourceFiles=8))
        for field, invalid in (("sourceFiles", 7), ("assets", 1), ("textStyle", ["size", "align"])):
            profile = dict(canvas, limits=dict(canvas["limits"], **{field: invalid}))
            with patch.object(sdk, "load", return_value=profile), self.assertRaises(ValueError):
                sdk.canvas_profile(self.data)

    def test_entry_and_seven_nested_modules(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)/"package"
            shutil.copytree(ROOT/"examples/coordinates", root)
            modules = root/"scripts/ui"
            modules.mkdir(parents=True)
            for i in range(7):
                (modules/f"p{i}.lua").write_text("return {}\n", encoding="utf-8")
            self.assertEqual(sdk.check_package(root, self.data, self.canvas), [])
            self.assertEqual(sdk.check_package(root/"manifest.json", self.data, self.canvas), [])
            for profile in (sdk.hud_profile(self.data), self.story):
                self.assertTrue(sdk.check_package(root, self.data, profile))
            (root/"scripts/eighth.lua").write_text("return {}\n", encoding="utf-8")
            self.assertEqual(sdk.check_package(root, self.data), [])
            errors = sdk.check_package(root, self.data, self.canvas)
            self.assertTrue(any("8 source files" in error for error in errors))
            with patch.object(simulate, "_invoke") as invoke:
                with self.assertRaisesRegex(ValueError, "8 source files"):
                    simulate.run(root, ROOT/"fixtures/default.json", "mock", trusted=True, target="canvas-v1")
                invoke.assert_not_called()

    def test_check_every_source_and_reject_assets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)/"package"
            shutil.copytree(ROOT/"examples/speedometer", root)
            modules = root/"scripts"
            modules.mkdir()
            source = modules/"ui.luau"
            source.write_text('local L = require("@leonida/sdk")\n'
                              'return {ink=L.Color.hex("#80A0FC")}\n', encoding="utf-8")
            self.assertEqual(sdk.check_package(root, self.data, self.canvas), [])
            source.write_text('-- L.Draw.circle()\nL.Draw.rotate(90)\nreturn true\n', encoding="utf-8")
            errors = sdk.check_package(root, self.data, self.canvas)
            self.assertEqual(len(errors), 1)
            self.assertIn("ui.luau", errors[0])
            self.assertIn("Draw.rotate", errors[0])
            source.write_text('return true\n', encoding="utf-8")
            (root/"assets").mkdir()
            self.assertTrue(any("assets" in e for e in sdk.check_package(root, self.data, self.canvas)))
            (root/"assets").rmdir()
            source.rename(source.with_suffix(".lua"))
            self.assertTrue(sdk.check_package(root, self.data, self.canvas))

    def test_simulator_config_and_cli(self):
        cfg = simulate.configuration(self.data, self.canvas)
        self.assertTrue(cfg["canvas"] and cfg["singleLine"] and cfg["restricted"])
        self.assertEqual(cfg["hostProfile"], "canvas-v1")
        self.assertEqual(sorted(cfg["registry"]), self.canvas["operations"])
        self.assertEqual(cfg["limits"]["draw"]["commands"], 48)
        for profile in (None, self.story, sdk.hud_profile(self.data)):
            self.assertFalse(simulate.configuration(self.data, profile).get("canvas", False))
        with patch.object(simulate, "run", return_value={"events": []}) as run, patch.object(sys, "stdout"):
            self.assertEqual(simulate.main(["example", "--profile", "canvas-v1",
                                            "--trusted", "--interpreter", "mock"]), 0)
            self.assertEqual(run.call_args.kwargs["target"], "canvas-v1")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(sdk.main(["show", "--profile", "canvas-v1", "Draw.outline"]), 0)
        self.assertIn("pass zero", json.loads(out.getvalue())["doc"])

    def test_context_and_matrix(self):
        files = build.outputs(self.data)
        context = files["llms-canvas.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", context, re.M), self.canvas["operations"])
        for text in ("eight bands", "pass zero", "Diagonal lines", "seven optional local modules",
                     "L.Player.heal()", "79 bytes", "examples/waypoint/main.lua"):
            self.assertIn(text, context)
        for text in ("heal(points:", "Storage.set", "Draw.rotate(", "Font.measure", "2048 bytes"):
            self.assertNotIn(text, context)
        self.assertIn("llms-canvas.txt", files["llms.txt"])
        self.assertIn("| HUD v1 | Story v1 | Canvas v1 | Canvas v2 |", files["api/compatibility.md"])
        matrix = json.loads(files["api/compatibility.json"])["operations"]
        for name in ADDED:
            self.assertEqual(matrix[name]["profiles"], ["canvas-v1", "canvas-v2", "canvas-v3", "settings-v1", "map-v1", "motion-v1", "canvas-v4", "status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
        self.assertEqual(matrix["Player.heal"]["profiles"], ["story-v1", "canvas-v1", "canvas-v2", "canvas-v3", "settings-v1", "map-v1", "motion-v1", "canvas-v4", "status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
        self.assertEqual(matrix["Draw.rect"]["profiles"], ["hud-v1", "story-v1", "canvas-v1", "canvas-v2", "canvas-v3", "settings-v1", "map-v1", "motion-v1", "canvas-v4", "status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
        self.assertEqual(matrix["Storage.set"]["profiles"], ["settings-v1", "map-v1", "motion-v1", "canvas-v4", "status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])

    def test_stopwatch_reference_includes_modules(self):
        package = ROOT/"examples/stopwatch"
        self.assertEqual(sdk.check_package(package, self.data, self.canvas), [])
        self.assertTrue(sdk.check_package(package, self.data, self.story))
        modules = sorted((package/"scripts").rglob("*.luau"))
        self.assertTrue(modules)
        files = build.outputs(self.data)
        for path in [package/"manifest.json", package/"main.luau", *modules]:
            heading = "## " + path.relative_to(ROOT).as_posix()
            for doc in ("llms-canvas.txt", "llms-canvas-v2.txt", "llms-full.txt"):
                self.assertEqual(files[doc].count(heading), 1)
                self.assertIn(path.read_text(encoding="utf-8").strip(), files[doc])
            self.assertNotIn(heading, files["llms-hud.txt"])
            self.assertNotIn(heading, files["llms-story.txt"])


if __name__ == "__main__":
    unittest.main()
