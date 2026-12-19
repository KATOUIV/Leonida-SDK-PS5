"""Static checks for Analog v1 and its Controls v1 inheritance."""
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import compose
import sdk
import simulate
from registry import read_registry

ADDED = {"Input.stick", "Input.trigger"}


class AnalogProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_registry()
        cls.base = sdk.controls_profile(cls.data)
        cls.target = sdk.analog_profile(cls.data)

    def test_strict_extension(self):
        target = self.target
        self.assertEqual(len(target["operations"]), 103)
        self.assertEqual(target["operations"], sorted(set(self.base["operations"]) | ADDED))
        self.assertEqual(len(target["permissions"]), 17)
        self.assertEqual(target["permissions"], self.base["permissions"])
        self.assertEqual(target["limits"], self.base["limits"])
        self.assertIs(target["liveVerified"], False)
        self.assertEqual(target["status"], "experimental")
        for key in sdk.PROFILE_LABELS:
            if key not in ("analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"):
                self.assertTrue(ADDED.isdisjoint(sdk.host_profile(self.data, key)["operations"]), key)

    def test_reject_drift(self):
        wrong = set(self.target["operations"]) - {"Input.trigger"}
        for change in (dict(operations=sorted(wrong)), dict(operations=sorted(wrong | {"Draw.rotate"})),
                       dict(limits=dict(self.target["limits"], drawCommands=73)),
                       dict(permissions=self.target["permissions"] + ["graphics.assets"]),
                       dict(liveVerified=True)):
            def load(path):
                return dict(self.target, **change) if path.stem == "analog-v1" else json.loads(path.read_text())
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=load), self.assertRaises(ValueError):
                sdk.analog_profile(self.data)

    def test_configuration(self):
        base = simulate.configuration(self.data, self.base)
        cfg = simulate.configuration(self.data, self.target)
        self.assertEqual(cfg["hostProfile"], "analog-v1")
        self.assertTrue(cfg["canvas"] and cfg["layout"] and cfg["panelClip"] and not cfg["singleLine"])
        for key in ("limits", "types", "catalog", "aliases"):
            self.assertEqual(cfg[key], base[key], key)
        self.assertEqual(len(cfg["aliases"]), 29)
        self.assertNotIn("GET_CONTROL_NORMAL", cfg["aliases"])
        registry = cfg["registry"]
        self.assertEqual(sorted(registry), self.target["operations"])
        self.assertEqual({name: row for name, row in registry.items() if name not in ADDED}, base["registry"])
        self.assertEqual(registry["Input.stick"]["params"], ["PadStick", "number?"])
        self.assertEqual(registry["Input.trigger"]["params"], ["PadTrigger"])
        for name in ADDED:
            self.assertEqual(registry[name]["permissions"], ["input.read"])
            self.assertEqual(registry[name]["phases"], ["tick"])

    def test_reference_and_grants(self):
        ref = sdk.profile_reference(self.data, self.target)
        stick = sdk.explain(ref, "Input.stick")
        trigger = sdk.explain(ref, "Input.trigger")
        self.assertEqual(stick["returns"], "Vec2")
        self.assertEqual(stick["types"]["PadStick"]["values"], ["left", "right"])
        self.assertEqual(trigger["returns"], "number")
        self.assertEqual(trigger["types"]["PadTrigger"]["values"], ["l2", "r2"])
        for phrase in ("positive Y points down", "0..0.95", "0.15", "Input.available"):
            self.assertIn(phrase, stick["doc"])
        self.assertIn("0 released to 1 fully pressed", trigger["doc"])
        self.assertIn("next tick", ref["operations"]["Input.focus"]["doc"])
        calls = 'L.Input.stick("right", 0.1)\nL.Input.trigger("r2")'
        self.assertEqual(sdk.check_source(calls, ref, {"input.focus"}),
                         ["1: Input.stick requires input.read", "2: Input.trigger requires input.read"])
        self.assertEqual(sdk.check_source(calls, ref, {"input.read"}), [])
        errors = sdk.profile_errors(ROOT / "examples/dial", {"permissions": ["input.focus"]}, {}, self.target)
        self.assertIn("input.focus requires input.read", errors)

    def test_previous_packages(self):
        for name in ("clipmeter", "coordinates", "dial", "fieldnotes", "focus", "pulse", "routecard",
                     "settings", "speedometer", "splitboard", "stopwatch", "studio", "waypoint"):
            with self.subTest(package=name):
                self.assertEqual(sdk.check_package(ROOT / "examples" / name, self.data, self.target), [])

    def test_vector(self):
        folder = ROOT / "examples/vector"
        self.assertEqual(sdk.check_package(folder, self.data, self.target), [])
        report = sdk.inspect_package(folder, self.data)
        self.assertEqual(report["package"]["entry"], "main.luau")
        self.assertEqual([name for name, errors in report["profiles"].items() if not errors], ["analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
        self.assertEqual(report["permissions"]["missing"], [])
        self.assertEqual(sorted(report["permissions"]["declared"]), ["graphics.draw", "input.read"])
        self.assertTrue(ADDED <= {call["operation"] for call in report["calls"]})
        fixture = simulate.load_fixture(ROOT / "fixtures/vector.json", report["permissions"]["declared"])
        inputs = [step["snapshot"].get("input", {}) for step in fixture["steps"] if step["op"] == "tick"]
        for stick in ("left", "right"):
            values = [sample[stick]["y"] for sample in inputs if stick in sample]
            self.assertTrue(min(values) < 0 < max(values), stick)
        for trigger in ("l2", "r2"):
            self.assertTrue(any(0 < sample.get(trigger, 0) < 1 for sample in inputs), trigger)
        source = simulate.bootstrap(folder, sdk.load(folder / "manifest.json"), self.data, fixture, self.target)
        for marker in ("config.codec=", "config.motion=", "config.installStatus="):
            self.assertIn(marker, source)

    def test_matrix_and_saved_trace(self):
        markdown, raw = build.compatibility(self.data)
        self.assertIn("Analog v1", markdown)
        self.assertIn("docs/guides/analog.md", markdown)
        matrix = json.loads(raw)["operations"]
        for name in ADDED:
            self.assertEqual(matrix[name]["profiles"], ["analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
            self.assertEqual(matrix[name]["permissions"], ["input.read"])
        trace = dict(profile="analog-v1", language="luau", supported=self.target["operations"], events=[],
                     frames=[dict(width=1920, height=1080, commands=[])])
        _, report = compose.compose([("Vector.luau", trace, 0)])
        self.assertEqual(report["profile"], "analog-v1")
        self.assertEqual(report["remaining"], 72)
        trace["supported"] = self.base["operations"]
        with self.assertRaises(ValueError):
            compose.compose([("Vector.luau", trace, 0)])

    def test_generated_context(self):
        files = build.outputs(self.data)
        context = files["llms-analog.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", context, re.M), self.target["operations"])
        self.assertIn((ROOT / "docs/guides/analog.md").read_text().strip(), context)
        for name in ("vector/main.luau", "vector/manifest.json", "dial/main.luau", "studio/main.luau", "pulse/main.luau",
                     "splitboard/main.lua", "clipmeter/main.luau", "fieldnotes/main.lua", "settings/main.lua",
                     "stopwatch/scripts/panel.luau"):
            self.assertIn("examples/" + name, context)
        for alias in simulate.configuration(self.data, self.base)["aliases"]:
            self.assertIn(f"- {alias} → ", context)
        self.assertNotIn("- GET_CONTROL_NORMAL → ", context)
        self.assertNotIn("examples/vector/", files["llms-controls.txt"])
        self.assertIn("llms-analog.txt", files["llms.txt"])
        self.assertIn("spec/analog-v1.json", files["llms.txt"])
        self.assertIn("Analog v1 operation allowlist", files["llms-full.txt"])
