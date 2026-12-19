"""Canvas v2 budget boundaries and backwards compatibility. No mod execution."""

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


class CanvasV2Profile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_registry()
        cls.base = sdk.canvas_profile(cls.data)
        cls.profile = sdk.canvas_v2_profile(cls.data)

    def test_only_budgets_change(self):
        expected = dict(self.base, name="canvas-v2",
                        limits=dict(self.base["limits"], drawCommands=72, sourceFiles=32,
                                    vmBytes=16777216, bundleBytes=1048576, activeScripts=16))
        self.assertEqual(self.profile, expected)
        self.assertEqual(len(self.profile["operations"]), 65)
        self.assertEqual(len(self.profile["permissions"]), 10)
        self.assertEqual(sdk.host_profile(self.data, "canvas-v2"), self.profile)

    def test_drift_rejected(self):
        limits = self.profile["limits"]
        changes = [dict(limits=dict(limits, **{key: value})) for key, value in
                   (("drawCommands", 71), ("sourceFiles", 33), ("textBytes", 80), ("assets", 1),
                    ("vmBytes", 8388608), ("activeScripts", 8), ("bundleBytes", 131072))]
        changes.append(dict(operations=sorted(set(self.profile["operations"]) - {"Color.hex"})))
        for change in changes:
            altered = dict(self.profile, **change)
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=[altered, self.base]):
                with self.assertRaises(ValueError):
                    sdk.canvas_v2_profile(self.data)

    def test_32_sources_including_entry(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"coordinates"
            shutil.copytree(ROOT/"examples/coordinates", path)
            nested = path/"scripts/parts"
            nested.mkdir(parents=True)
            for i in range(31):
                (nested/f"p{i}.lua").write_text("return true\n", encoding="utf-8")
            self.assertEqual(sdk.check_package(path, self.data, self.profile), [])
            self.assertTrue(any("8 source files" in s for s in sdk.check_package(path, self.data, self.base)))
            (path/"scripts/extra.lua").write_text("return true\n", encoding="utf-8")
            self.assertEqual(sdk.check_package(path, self.data), [])
            errors = sdk.check_package(path/"manifest.json", self.data, self.profile)
            self.assertTrue(any("32 source files" in s for s in errors))
            with patch.object(simulate, "_invoke") as invoke:
                with self.assertRaisesRegex(ValueError, "32 source files"):
                    simulate.run(path, ROOT/"fixtures/default.json", "mock", trusted=True, target="canvas-v2")
                invoke.assert_not_called()

    def test_public_source_byte_limits_unchanged(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"coordinates"
            shutil.copytree(ROOT/"examples/coordinates", path)
            modules = path/"scripts"
            modules.mkdir()
            chunk = b" " * (128 * 1024)
            (path/"main.lua").write_bytes(chunk)
            for i in range(7):
                (modules/f"p{i}.lua").write_bytes(chunk)
            self.assertEqual(sdk.check_package(path, self.data, self.profile), [])
            (modules/"one.lua").write_bytes(b" ")
            self.assertTrue(any("1 MiB" in e for e in sdk.check_package(path, self.data, self.profile)))
            (modules/"one.lua").write_bytes(chunk+b" ")
            self.assertTrue(any("128 KiB" in e for e in sdk.check_package(path, self.data, self.profile)))

    def test_simulator_and_preflight(self):
        config = simulate.configuration(self.data, self.profile)
        self.assertEqual(config["hostProfile"], "canvas-v2")
        self.assertTrue(config["canvas"] and config["restricted"] and config["singleLine"])
        self.assertEqual(config["registry"], simulate.configuration(self.data, self.base)["registry"])
        self.assertEqual(config["limits"]["draw"]["commands"], 72)
        self.assertEqual(config["limits"]["script"]["vmBytes"], 16777216)
        self.assertEqual(self.data["profile"]["limits"]["script"]["vmBytes"], 8388608)
        self.assertEqual(simulate.configuration(self.data, self.base)["limits"]["draw"]["commands"], 48)
        self.assertEqual(simulate.configuration(self.data)["limits"]["draw"]["commands"], 512)
        package = str(ROOT/"examples/stopwatch")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(sdk.main(["check", "--profile", "canvas-v2", package]), 0)
        with patch.object(simulate, "run", return_value={"events": []}) as run, patch.object(sys, "stdout"):
            self.assertEqual(simulate.main([package, "--profile", "canvas-v2",
                                            "--trusted", "--interpreter", "mock"]), 0)
            self.assertEqual(run.call_args.kwargs["target"], "canvas-v2")

    def test_reference_and_matrix(self):
        files = build.outputs(self.data)
        context = files["llms-canvas-v2.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", context, re.M), self.profile["operations"])
        for text in ("72 commands", "32 source files", "up to 31 optional local modules", "79 bytes",
                     "128 KiB", "1 MiB", "16 MiB", "Active scripts", "shared across mods",
                     "Player.heal()", "examples/stopwatch/scripts/panel.luau"):
            self.assertIn(text, context)
        self.assertNotIn("up to seven optional local modules", context)
        self.assertIn("llms-canvas-v2.txt", files["llms.txt"])
        self.assertIn("Canvas v2 operation allowlist", files["llms-full.txt"])
        matrix = json.loads(files["api/compatibility.json"])
        for name, row in matrix["operations"].items():
            self.assertEqual("canvas-v2" in row["profiles"], name in self.base["operations"])


if __name__ == "__main__":
    unittest.main()
