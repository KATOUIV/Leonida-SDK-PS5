"""Profile and permission checks for static authoring tools. No interpreter required."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
import sdk
import authoring


class Authoring(unittest.TestCase):
    def cli(self, *args, fail=None):
        proc = subprocess.run([sys.executable, "-B", "tools/sdk.py", *map(str,args)],
                              cwd=ROOT, timeout=15, capture_output=True, text=True)
        if fail is not None:
            self.assertNotEqual(proc.returncode, 0)
            self.assertFalse(proc.stdout)
            self.assertNotIn("Traceback", proc.stderr)
            self.assertIn(fail, proc.stderr)
            return
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_exact_profile_and_permission_closure(self):
        data = sdk.read_registry()
        for name in sdk.PROFILE_LABELS:
            with self.subTest(name=name):
                profile = sdk.host_profile(data, name)
                ref = sdk.profile_reference(data, profile)
                complete = self.cli("context", "--profile", name)
                self.assertIsNone(complete["declared"])
                self.assertEqual(complete["profile"], name)
                self.assertEqual(complete["runtime"], "not-shipped")
                self.assertFalse(complete["liveVerified"])
                self.assertEqual(complete["limits"], profile["limits"])
                self.assertEqual(sorted(complete["operations"]), profile["operations"])
                self.assertEqual(sorted(complete["permissions"]), profile["permissions"])
                self.assertEqual(complete["helpers"], [])
                expected = {"Error", "ErrorCode"}
                for key in profile["operations"]:
                    op = sdk.explain(ref,key)
                    expected.update(op["types"])
                    documented = complete["operations"][key]
                    self.assertEqual(documented, {k:op[k] for k in documented})
                    self.assertTrue(set(op["errors"]) <= complete["errors"].keys())
                self.assertEqual(set(complete["types"]), expected)
                self.assertNotIn("AudioOptions", complete["types"])
                # Every operation and helper must keep its full set of required grants.
                for missing in profile["permissions"]:
                    allowed = set(profile["permissions"]) - {missing}
                    scoped = authoring.select(ref, profile, allowed, [], sdk.explain)
                    self.assertEqual(set(scoped["operations"]), {k for k in profile["operations"]
                                     if missing not in ref["operations"][k]["permissions"]})

    def test_text_style_and_signature_are_for_the_actual_profile(self):
        hud = self.cli("context", "--profile", "hud-v1", "--operation", "Draw.text")
        self.assertEqual(hud["types"]["TextStyle"]["fields"], {"size":"number?"})
        self.assertEqual(hud["helpers"], ["Events.onDraw", "SDK.has", "SDK.supports"])
        self.assertNotIn("stop", hud["phases"])
        self.assertNotIn("VehicleRef", hud["types"])
        self.assertEqual(hud["limits"]["drawCommands"], 48)
        result = self.cli("context", "--profile", "rider-v1", "--operation", "Player.heal",
                          "--operation", "Draw.text", "--operation", "Player.heal")
        self.assertEqual(result["requested"], ["Draw.text", "Player.heal"])
        self.assertIn("align", result["types"]["TextStyle"]["fields"])
        self.assertNotIn("font", result["types"]["TextStyle"]["fields"])
        self.assertEqual(result["operations"]["Player.heal"]["params"], {})
        self.assertIn("Task.result", result["helpers"])
        self.assertNotIn("Lease.release", result["helpers"])
        self.assertNotIn("armour", result["permissions"]["player.health"])
        self.assertEqual(result["limits"]["drawCommands"], 72)

    def test_focus_lifecycle_and_package(self):
        args = ("context", "--profile", "rider-v1", "--package", "examples/dial", "--operation", "Input.focus")
        result = self.cli(*args)
        self.assertEqual(result, self.cli(*args))
        self.assertEqual(set(result["permissions"]), {"input.focus", "input.read"})
        self.assertEqual(set(result["declared"]), {"input.focus", "input.read", "graphics.draw"})
        self.assertTrue({"Events.onTick", "Events.onStop", "Task.result", "Task.cancel",
                         "Lease.active", "Lease.release"} <= set(result["helpers"]))
        self.assertTrue({"Lease", "Task", "ErrorCode", "TickHandler", "Tick"} <= result["types"].keys())
        self.assertNotIn("Player.seat", result["operations"])
        self.cli(*args, "--operation", "Player.seat", fail="player.read")
        self.cli("context", "--profile", "canvas-v5", "--operation", "Player.seat", fail="unavailable")
        self.cli("context", "--profile", "rider-v1", "--operation", "Player.unknown", fail="unavailable")
        self.cli("context", "--profile", "hud-v1", "--package", "examples/dial", fail="input.focus")
        self.cli("context", fail="--profile")

    def test_private_package_text_never_enters_reference_or_editor_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            package = root/"PrivateSample"
            package.mkdir()
            manifest = dict(name="PrivateSample", author="PrivateSample", id="org.example.privatesample",
                            permissions=[], sdk="0.1.0", entry="main.lua", version="0.1.0")
            (package/"manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            (package/"main.lua").write_text('error("PrivateSample must never run")\n', encoding="utf-8")
            args = ("--package", package, "--profile", "rider-v1")
            result = self.cli("context", *args)
            self.assertEqual(result["declared"], [])
            self.assertEqual(result["permissions"], {})
            self.assertNotIn("privatesample", json.dumps(result).lower())
            self.assertNotIn(temp, json.dumps(result))
            out = root/"types"
            report = self.cli("types", *args, "--out", out)
            self.assertEqual(report["operations"], len(result["operations"]))
            for p in out.iterdir():
                self.assertNotIn("privatesample", p.read_text(encoding="utf-8").lower())
            self.cli("types", *args, "--out", package/"scripts"/"editor", fail="outside")
            self.assertFalse((package/"scripts").exists())
            self.cli("types", "--profile", "hud-v1", "--out", package/"docs", fail="outside")
            self.assertFalse((package/"docs").exists())
