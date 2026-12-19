"""Static authoring reports. No mod or interpreter is run."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import sdk
from registry import read_registry

DATA = read_registry()


class Inspector(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name) / 'package'
        self.root.mkdir()
        self.bundle = Path(work.name) / 'Counter.lua'
        self.entry = self.root/"main.lua"
        self.entry.write_text("return 1")
        self.manifest = self.root/"manifest.json"
        self.manifest.write_bytes((ROOT/"examples/settings/manifest.json").read_bytes())
        self.ui = self.root/"scripts/ui"
        self.ui.mkdir(parents=True)

    def report(self):
        return sdk.inspect_package(self.manifest,DATA)

    def inspect_cli(self, *args, status=0):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            actual = sdk.main(["inspect", str(self.manifest), *map(str, args)])
        self.assertEqual(actual, status, out.getvalue())
        report = json.loads(out.getvalue())
        self.assertEqual(bool(report["errors"]), bool(status))
        return report

    def test_raw_sizes_and_budgets(self):
        main = b"\xef\xbb\xbf--\xc3\xa9\r\nreturn 1\r\n"
        helper = b"return {}\r\n"
        self.entry.write_bytes(main)
        (self.ui / "unused.lua").write_bytes(helper)
        r = self.report()
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["files"][0]["sha256"], hashlib.sha256(main).hexdigest())
        self.assertEqual(r["sizes"], dict(manifestBytes=self.manifest.stat().st_size, assetBytes=0,
            sourceFiles=2, sourceBytes=len(main)+len(helper), largestSourceBytes=len(main),
            sourceFileLimitBytes=131072, sourceLimitBytes=1048576, sourceFileOverBytes=0,
            sourceOverBytes=0, sourceRemainingBytes=1048576-len(main)-len(helper)))
        self.assertIsNone(r["bundle"])
        self.assertEqual(set(r["budgets"]), set(sdk.PROFILE_LABELS))
        self.assertEqual(r["budgets"]["analog-v1"], dict(sourceFileCountLimit=32, vmBytes=16777216,
            vmUsedBytes=None, bundleBytes=1048576, drawCommands=72, activeScripts=16))
        self.assertEqual(r["budgets"]["hud-v1"]["vmBytes"], 8388608)
        self.assertIsNone(r["budgets"]["hud-v1"]["bundleBytes"])
        self.assertIsNone(r["budgets"]["hud-v1"]["activeScripts"])
        assets = self.root / "assets"
        assets.mkdir()
        (assets / "panel.png").write_bytes(b"fixture")
        r = self.report()
        self.assertEqual(r["sizes"]["assetBytes"], 7)
        self.assertEqual(r["sizes"]["sourceBytes"], len(main)+len(helper))
        self.assertTrue(r["profiles"]["analog-v1"])

    def test_source_file_and_total_are_independent(self):
        block = b" " * 131072
        self.entry.write_bytes(block + b"x")
        r = self.report()
        self.assertTrue(any("128 KiB" in e for e in r["errors"]))
        self.assertEqual(r["sizes"]["sourceFileOverBytes"], 1)
        self.assertEqual(r["sizes"]["sourceOverBytes"], 0)
        self.entry.write_bytes(block)
        for i in range(7):
            (self.ui / f"part{i}.lua").write_bytes(block)
        r = self.inspect_cli("--profile", "settings-v1")
        self.assertEqual(r["sizes"]["sourceBytes"], 1048576)
        self.assertEqual(r["sizes"]["sourceRemainingBytes"], 0)
        self.assertIsNone(r["bundle"])
        (self.ui / "extra.lua").write_bytes(b" ")
        r = self.inspect_cli("--profile", "settings-v1", status=1)
        self.assertTrue(any("total source exceeds 1 MiB" in e for e in r["errors"]))
        self.assertEqual(r["sizes"]["sourceFileOverBytes"], 0)
        self.assertEqual(r["sizes"]["sourceOverBytes"], 1)
        self.assertEqual(r["sizes"]["sourceRemainingBytes"], 0)
        self.assertEqual(r["files"], [])

    def test_finished_file_is_hashed_as_bytes(self):
        raw = b"\xef\xbb\xbf-- synthetic bundle\r\nerror('must not execute')\r\n"
        self.bundle.write_bytes(raw)
        r = self.inspect_cli("--bundle", self.bundle, "--profile", "settings-v1")
        self.assertEqual(set(r["budgets"]), {"settings-v1"})
        self.assertEqual(r["bundle"], dict(bytes=len(raw), limitBytes=1048576,
            overBytes=0, remainingBytes=1048576-len(raw), sha256=hashlib.sha256(raw).hexdigest(),
            identityVerified=False))
        self.assertEqual(r["sizes"]["sourceBytes"], len(b"return 1"))
        self.assertNotIn(str(self.bundle), json.dumps(r))
        self.assertNotIn("must not execute", json.dumps(r))

    def test_bundle_boundaries(self):
        args = ("--profile", "analog-v1", "--bundle", self.bundle)
        raw = b" " * 1048576
        self.bundle.write_bytes(raw)
        r = self.inspect_cli(*args)
        self.assertEqual(r["bundle"]["remainingBytes"], 0)
        self.assertEqual(r["bundle"]["sha256"], hashlib.sha256(raw).hexdigest())
        for data, over in ((raw+b"x", 1), (b"", 0)):
            self.bundle.write_bytes(data)
            with self.subTest(size=len(data)), patch.object(sdk.os, "open", side_effect=AssertionError):
                r = self.inspect_cli(*args, status=1)
            self.assertEqual(r["bundle"]["bytes"], len(data))
            self.assertEqual(r["bundle"]["overBytes"], over)
            self.assertIsNone(r["bundle"]["sha256"])
            self.assertEqual(r["profiles"]["analog-v1"], r["errors"])

    def test_bundle_requires_profile_with_limit(self):
        self.bundle.write_bytes(b"return {}")
        with patch.object(sdk.os, "open", side_effect=AssertionError):
            for args in ([], ["--profile", "canvas-v1"]):
                r = self.inspect_cli(*args, "--bundle", self.bundle, status=1)
                self.assertIsNone(r["bundle"])
                self.assertIn("bundleBytes", r["errors"][0])

    def test_bundle_types_and_language(self):
        wrong = self.bundle.with_suffix(".luau")
        wrong.write_bytes(b"return 1")
        other = self.bundle.with_suffix(".txt")
        other.write_bytes(b"not a bundle")
        folder = self.bundle.with_name("folder.lua")
        folder.mkdir()
        invalid = [wrong, other, folder, self.bundle]
        if hasattr(os, "mkfifo"):
            fifo = self.bundle.with_name("pipe.lua")
            os.mkfifo(fifo)
            invalid.append(fifo)
        for path in invalid:
            with self.subTest(name=path.name), patch.object(sdk.os, "open", side_effect=AssertionError):
                r = self.inspect_cli("--profile", "analog-v1", "--bundle", path, status=1)
                self.assertIsNone(r["bundle"])
                self.assertNotIn(str(path), json.dumps(r))
        r = sdk.inspect_package(ROOT/"examples/vector", DATA, sdk.analog_profile(DATA), bundle=wrong)
        self.assertEqual(r["errors"], [])
        self.assertFalse(r["bundle"]["identityVerified"])

    def test_bundle_symlink(self):
        try:
            self.bundle.symlink_to(self.entry)
        except OSError:
            self.skipTest("symlinks unavailable")
        with patch.object(sdk.os, "open", side_effect=AssertionError):
            r = self.inspect_cli("--profile", "analog-v1", "--bundle", self.bundle, status=1)
        self.assertIsNone(r["bundle"])
        self.assertIn("symlinks", r["errors"][0])

    def test_examples(self):
        report = sdk.inspect_package(ROOT/"examples/routecard",DATA)
        self.assertEqual([k for k,v in report["profiles"].items() if not v], ["canvas-v3","settings-v1","map-v1","motion-v1","canvas-v4","status-v1","controls-v1","analog-v1","canvas-v5","rider-v1","canvas-v6","pursuit-v1","clock-v1","notices-v1","textures-v1","symbols-v1"])
        self.assertEqual(report["permissions"]["missing"],[])
        self.assertEqual(report["permissions"]["unobserved"],[])
        report = sdk.inspect_package(ROOT/"examples/stopwatch",DATA)
        self.assertEqual([k for k,v in report["profiles"].items() if not v],
                         ["canvas-v1","canvas-v2","canvas-v3","settings-v1","map-v1","motion-v1","canvas-v4","status-v1","controls-v1","analog-v1","canvas-v5","rider-v1","canvas-v6","pursuit-v1","clock-v1","notices-v1","textures-v1","symbols-v1"])
        self.assertIn("scripts/panel.luau",[i["target"] for i in report["imports"]])
        self.assertTrue(any(c["operation"]=="Draw.gradient" for c in report["calls"]))

    def test_nested_imports_and_digest(self):
        source = b"local L = require '@leonida/sdk'\r\nrequire( -- comment\r\n './scripts/ui/item')"
        self.entry.write_bytes(source)
        (self.ui/"item.lua").write_text('return require("./color")')
        (self.ui/"color.lua").write_text('return false')
        r = self.report()
        self.assertEqual(r["errors"],[])
        self.assertEqual(r["files"][0],dict(path="main.lua",bytes=len(source),sha256=hashlib.sha256(source).hexdigest()))
        self.assertEqual([i["target"] for i in r["imports"]],
                         ["@leonida/sdk","scripts/ui/item.lua","scripts/ui/color.lua"])
        self.assertEqual(r["imports"][1]["line"],2)
        self.assertEqual(self.report(),r)

    def test_missing_and_invalid_literals(self):
        for target in ("wrong", "./wrong", "./scripts/missing", "./scripts/../out", "./scripts//a",
                       "./scripts/.bad", "./scripts/bad.", "./scripts/other.lua", "./scripts/λ"):
            with self.subTest(target=target):
                self.entry.write_text(f'require("{target}")')
                r=self.report()
                self.assertIn("main.lua:1:",r["errors"][0])
                self.assertTrue(all(r["profiles"].values()))

    def test_cycle_in_unreachable_sources(self):
        (self.ui/"item.lua").write_text('return require("./color")')
        (self.ui/"color.lua").write_text('return require("./item")')
        self.assertIn("scripts/ui/color.lua -> scripts/ui/item.lua -> scripts/ui/color.lua",
                      self.report()["errors"][0])

    def test_dynamic_and_masked(self):
        self.entry.write_text("""-- require("bad")
--[=[ require("ignored") L.Color.hex() ]=]
local s = 'require("bad")'
local b = [[require('bad')]]
obj.require("ignore")
require(name)
require("./scripts/" .. suffix)
require([[./scripts/ui/item]])
L.Storage.get("a")
L.Player.position()
""")
        r = self.report()
        self.assertEqual(r["imports"],[])
        self.assertEqual(len(r["warnings"]),3)
        self.assertEqual([c["line"] for c in r["calls"]],[9,10])
        self.assertEqual(r["permissions"]["missing"],["player.read"])
        self.assertEqual(r["permissions"]["unobserved"],["storage.write"])
        self.assertIn("requires player.read",r["errors"][0])

    def test_malformed_tree(self):
        self.entry.write_bytes(b"\0")
        r = self.report()
        self.assertTrue(r["errors"])
        self.assertEqual(r["files"],[])

    def test_cli_target(self):
        for args,expected in [([],0),(["--profile","canvas-v3"],1)]:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                status = sdk.main(["inspect",str(ROOT/"examples/settings"),*args])
            self.assertEqual(status,expected)
            report=json.loads(out.getvalue())
            self.assertEqual(bool(report["errors"]),bool(expected))
            if args:
                self.assertTrue(all(report["profiles"].values()))
            else:
                self.assertEqual([k for k,v in report["profiles"].items() if not v],["settings-v1","map-v1","motion-v1","canvas-v4","status-v1","controls-v1","analog-v1","canvas-v5","rider-v1","canvas-v6","pursuit-v1","clock-v1","notices-v1","textures-v1","symbols-v1"])
