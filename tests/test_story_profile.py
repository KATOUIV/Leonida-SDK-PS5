"""Static profile and CLI checks. No package code or local interpreter runs here."""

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

ADDED = {
    "Events.onStop", "Task.cancel", "Task.status", "Task.result", "Lease.active", "Lease.release",
    "Player.ped", "World.waypoint", "World.clock", "Player.teleportToWaypoint", "Vehicle.repair",
    "Player.heal", "Player.invincible", "Player.suppressRagdoll", "World.slowMotion",
}


class StoryProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_registry()
        cls.story = sdk.story_profile(cls.data)
        cls.hud = sdk.hud_profile(cls.data)
        cls.canvas = sdk.canvas_profile(cls.data)
        cls.canvas_v2 = sdk.canvas_v2_profile(cls.data)
        cls.canvas_v3 = sdk.canvas_v3_profile(cls.data)
        cls.settings = sdk.settings_profile(cls.data)
        cls.map_v1 = sdk.map_profile(cls.data)
        cls.motion = sdk.motion_profile(cls.data)
        cls.canvas_v4 = sdk.canvas_v4_profile(cls.data)
        cls.status = sdk.status_profile(cls.data)
        cls.controls = sdk.controls_profile(cls.data)
        cls.analog = sdk.analog_profile(cls.data)
        cls.canvas_v5 = sdk.canvas_v5_profile(cls.data)
        cls.rider = sdk.rider_profile(cls.data)
        cls.canvas_v6 = sdk.canvas_v6_profile(cls.data)
        cls.pursuit = sdk.pursuit_profile(cls.data)
        cls.clock = sdk.clock_profile(cls.data)
        cls.notices = sdk.notices_profile(cls.data)
        cls.textures = sdk.textures_profile(cls.data)
        cls.symbols = sdk.symbols_profile(cls.data)

    def test_exact_extension_and_grants(self):
        story = self.story
        self.assertEqual(story["name"], "story-v1")
        self.assertFalse(story["liveVerified"])
        self.assertEqual(story["status"], "experimental")
        self.assertEqual(story["sdk"], self.data["profile"]["version"])
        self.assertEqual(story["limits"], self.hud["limits"])
        self.assertEqual(story["operations"], sorted(set(self.hud["operations"]) | ADDED))
        self.assertEqual(len(story["operations"]), 59)
        required = {cap for name in story["operations"] for cap in self.data["operations"][name]["permissions"]}
        self.assertEqual(story["permissions"], sorted(required))
        self.assertEqual(len(required), 10)

    def test_invalid_profiles_are_refused(self):
        with self.assertRaises(ValueError):
            sdk.host_profile(self.data, "unknown")
        ops = self.story["operations"]
        for change in (
            dict(name="hud-v1"), dict(sdk="0.0.0"), dict(liveVerified=True),
            dict(operations=ops[::-1]), dict(operations=ops+ops[-1:]),
            dict(operations=sorted(ops+["World.unknown"])), dict(permissions=[]),
            dict(limits=dict(self.story["limits"], textLines=2)),
        ):
            with self.subTest(field=next(iter(change))), patch.object(sdk, "load", return_value=dict(self.story, **change)):
                with self.assertRaises(ValueError):
                    sdk.story_profile(self.data)

    def test_profile_matrix(self):
        files = build.outputs(self.data)
        summary = json.loads(files["api/compatibility.json"])
        self.assertEqual(summary["evidence"],"profile-declarations-only")
        self.assertEqual(set(summary["operations"]),set(self.data["operations"]))
        for name, op in summary["operations"].items():
            required = self.data["operations"][name]["permissions"]
            if name in ("HUD.notify", "HUD.prompt", "HUD.updatePrompt"):
                required = ["hud.notify", "graphics.draw"]
            self.assertEqual(op["permissions"],required)
            self.assertEqual(op["profiles"],[p["name"] for p in (self.hud,self.story,self.canvas,self.canvas_v2,self.canvas_v3,self.settings,self.map_v1,self.motion,self.canvas_v4,self.status,self.controls,self.analog,self.canvas_v5,self.rider,self.canvas_v6,self.pursuit,self.clock,self.notices,self.textures,self.symbols) if name in p["operations"]])
            self.assertEqual(files["api/compatibility.md"].count(f"[{name}]("),1)

    def test_examples(self):
        for name in ("waypoint", "coordinates", "speedometer", "focus"):
            package = ROOT/"examples"/name
            with self.subTest(name=name):
                self.assertEqual(sdk.check_package(package, self.data, self.story), [])
                self.assertEqual(sdk.check_package(package/"manifest.json", self.data, self.story), [])
        errors = sdk.check_package(ROOT/"examples/settings", self.data, self.story)
        self.assertTrue(any("unsupported permission" in e and "storage.write" in e for e in errors))
        self.assertTrue(any("Storage.set" in e and "Story v1" in e for e in errors))
        self.assertTrue(sdk.check_package(ROOT/"examples/waypoint", self.data, self.hud))

    def test_no_extra_files_and_no_sibling_operations(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"demo"
            shutil.copytree(ROOT/"examples/coordinates", path)
            for area in ("assets", "scripts"):
                (path/area).mkdir()
                self.assertTrue(sdk.check_package(path, self.data, self.story))
                (path/area).rmdir()
            with (path/"main.lua").open("a", encoding="utf-8") as script:
                script.write("\n-- L.Draw.polygon(points, ink)\nL.Draw.arc(point, 5, 0, 360, ink)\n")
            self.assertEqual(sdk.check_package(path, self.data), [])
            errors = sdk.check_package(path, self.data, self.story)
            self.assertEqual(len(errors), 1)
            self.assertIn("Draw.arc", errors[0])

    def test_restricted_config_keeps_draft_unchanged(self):
        draft = simulate.configuration(self.data)
        hud = simulate.configuration(self.data, self.hud)
        story = simulate.configuration(self.data, self.story)
        self.assertEqual(story["hostProfile"], "story-v1")
        for host, profile in ((hud, self.hud), (story, self.story)):
            self.assertTrue(host["restricted"] and host["singleLine"])
            self.assertEqual(sorted(host["registry"]), profile["operations"])
            self.assertEqual(host["limits"]["draw"]["commands"], 48)
        self.assertEqual(story["registry"]["Player.heal"]["params"], ["integer?"])
        self.assertEqual(draft["limits"]["draw"]["commands"], 512)
        self.assertNotIn("restricted", draft)
        self.assertEqual(simulate.configuration(self.data), draft)

    def test_authoring_context_matches_restricted_contract(self):
        context = build.outputs(self.data)["llms-story.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", context, re.M), self.story["operations"])
        for expected in ("L.Player.heal()", "79 bytes", "L.Events.onStop(", "L.Task.result(",
                         "examples/waypoint/main.lua", "examples/coordinates/main.lua", "examples/speedometer/main.luau"):
            self.assertIn(expected, context)
        for absent in ("heal(points:", "Font.load", "Font.measure", "Storage.set", "2048 bytes",
                       "examples/settings", "no user stop callback", "requires the broader simulator"):
            self.assertNotIn(absent, context)
        self.assertIn("points:integer?", self.data["operations"]["Player.heal"]["signature"])

    def test_profile_commands(self):
        package = str(ROOT/"examples/waypoint")
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(sdk.main(["show", "--profile", "story-v1", "Player.heal"]), 0)
        self.assertEqual(json.loads(output.getvalue())["signature"], "heal() -> Task<boolean>")
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(sdk.main(["find", "heal", "--profile", "hud-v1"]), 0)
        self.assertEqual(output.getvalue(), "")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(sdk.main(["check", "--profile", "story-v1", package]), 0)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(sdk.main(["check", "--profile", "hud-v1", package]), 1)
        with patch.object(simulate, "run", return_value={"events":[]}) as run, patch.object(sys, "stdout"):
            self.assertEqual(simulate.main([package, "--profile", "story-v1", "--trusted", "--interpreter", "mock"]), 0)
            self.assertEqual(run.call_args.kwargs["target"], "story-v1")

    def test_reject_before_execution(self):
        with patch.object(simulate, "_invoke") as invoke:
            for package, target, reason in (("settings", "story-v1", "preflight failed"),
                                             ("waypoint", "hud-v1", "preflight failed"),
                                             ("waypoint", "unknown", "unknown runtime profile")):
                with self.assertRaisesRegex(ValueError, reason):
                    simulate.run(ROOT/"examples"/package, ROOT/"fixtures/default.json", "mock",
                                 trusted=True, target=target)
            invoke.assert_not_called()


if __name__ == "__main__":
    unittest.main()
