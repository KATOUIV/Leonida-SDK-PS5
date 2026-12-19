"""Static profile checks for Canvas v5, including Analog v1 inheritance."""
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import sdk
import simulate
from registry import read_registry

ADDED = {"Draw.arc", "Draw.polygon"}


class CanvasV5Profile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_registry()
        cls.base = sdk.analog_profile(cls.data)
        cls.target = sdk.canvas_v5_profile(cls.data)

    def test_strict_extension(self):
        target = self.target
        self.assertEqual(len(target["operations"]), 105)
        self.assertEqual(target["operations"], sorted(set(self.base["operations"]) | ADDED))
        self.assertEqual(len(target["permissions"]), 17)
        self.assertEqual(target["permissions"], self.base["permissions"])
        self.assertEqual(target["limits"], self.base["limits"])
        self.assertIs(target["liveVerified"], False)
        self.assertEqual(target["status"], "experimental")
        for key in sdk.PROFILE_LABELS:
            if key not in ("canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"):
                old = sdk.host_profile(self.data, key)
                self.assertTrue(ADDED.isdisjoint(old["operations"]), key)
                self.assertFalse(simulate.configuration(self.data, old).get("paths"), key)

    def test_reject_drift(self):
        wrong = set(self.target["operations"]) - {"Draw.arc"}
        for change in (dict(operations=sorted(wrong)), dict(operations=sorted(wrong | {"Draw.rotate"})),
                       dict(limits=dict(self.target["limits"], drawCommands=73)),
                       dict(permissions=self.target["permissions"] + ["graphics.assets"]),
                       dict(liveVerified=True)):
            def load(path):
                return dict(self.target, **change) if path.stem == "canvas-v5" else json.loads(path.read_text())
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=load), self.assertRaises(ValueError):
                sdk.canvas_v5_profile(self.data)

    def test_configuration(self):
        base = simulate.configuration(self.data, self.base)
        cfg = simulate.configuration(self.data, self.target)
        self.assertEqual(cfg["hostProfile"], "canvas-v5")
        self.assertTrue(cfg["paths"] and cfg["canvas"] and cfg["layout"] and cfg["panelClip"])
        self.assertFalse(cfg["singleLine"])
        for key in ("limits", "types", "catalog", "aliases"):
            self.assertEqual(cfg[key], base[key], key)
        self.assertEqual(len(cfg["aliases"]), 29)
        registry = cfg["registry"]
        self.assertEqual(sorted(registry), self.target["operations"])
        self.assertEqual({name: row for name, row in registry.items() if name not in ADDED}, base["registry"])
        self.assertEqual(registry["Draw.arc"]["params"], ["Vec2", "number", "number", "number", "Color", "number?"])
        self.assertEqual(registry["Draw.polygon"]["params"], ["Vec2[]", "Color"])
        for name in ADDED:
            self.assertEqual(registry[name]["permissions"], ["graphics.draw"])
            self.assertEqual(registry[name]["phases"], ["draw"])

    def test_reference_and_grants(self):
        ref = sdk.profile_reference(self.data, self.target)
        ops = ref["operations"]
        for name, phrases in {
            "Draw.line": ("diagonal", "±16384", "(0, 256]"),
            "Draw.polyline": ("2..256", "9 segments", "one rectangle per segment"),
            "Draw.arc": ("+X", "clockwise", "zero sweep", "10 degrees", "36 segments"),
            "Draw.polygon": ("strictly convex", "3..256", "8 triangles"),
            "Draw.clip": ("entire vector shape", "budget"),
            "Input.stick": ("positive Y points down",),
        }.items():
            for phrase in phrases:
                self.assertIn(phrase, ops[name]["doc"], name)
        previous = sdk.profile_reference(self.data, self.base)["operations"]
        self.assertIn("Diagonal lines are unsupported", previous["Draw.line"]["doc"])
        self.assertIn("horizontal or vertical", previous["Draw.polyline"]["doc"])
        self.assertNotIn("entire vector shape", previous["Draw.clip"]["doc"])
        calls = "L.Draw.arc(p, 20, 0, 90, c)\nL.Draw.polygon(points, c)"
        self.assertEqual(sdk.check_source(calls, ref, set()),
                         ["1: Draw.arc requires graphics.draw", "2: Draw.polygon requires graphics.draw"])
        self.assertEqual(sdk.check_source(calls, ref, {"graphics.draw"}), [])

    def test_previous_packages(self):
        for name in ("clipmeter", "coordinates", "dial", "fieldnotes", "focus", "pulse", "routecard",
                     "settings", "speedometer", "splitboard", "stopwatch", "studio", "vector", "waypoint"):
            with self.subTest(package=name):
                self.assertEqual(sdk.check_package(ROOT / "examples" / name, self.data, self.target), [])

    def test_gauge(self):
        folder = ROOT / "examples/gauge"
        self.assertEqual(sdk.check_package(folder, self.data, self.target), [])
        report = sdk.inspect_package(folder, self.data)
        self.assertEqual([name for name, errors in report["profiles"].items() if not errors], ["canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
        self.assertEqual(report["permissions"]["missing"], [])
        self.assertEqual(sorted(report["permissions"]["declared"]), ["graphics.draw", "player.read", "vehicle.read"])
        self.assertTrue(ADDED <= {call["operation"] for call in report["calls"]})
        fixture = simulate.load_fixture(ROOT / "fixtures/gauge.json", report["permissions"]["declared"])
        self.assertTrue(any(step["op"] == "draw" for step in fixture["steps"]))

    def test_matrix(self):
        markdown, raw = build.compatibility(self.data)
        self.assertIn("Canvas v5", markdown)
        self.assertIn("docs/guides/canvas-v5.md", markdown)
        matrix = json.loads(raw)["operations"]
        for name in ADDED:
            self.assertEqual(matrix[name]["profiles"], ["canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
            self.assertEqual(matrix[name]["permissions"], ["graphics.draw"])

    def test_generated_context(self):
        files = build.outputs(self.data)
        context = files["llms-canvas-v5.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", context, re.M), self.target["operations"])
        self.assertIn((ROOT / "docs/guides/canvas-v5.md").read_text().strip(), context)
        entry = sdk.load(ROOT / "examples/gauge/manifest.json")["entry"]
        for name in ("gauge/" + entry, "gauge/manifest.json", "vector/main.luau", "dial/main.luau", "studio/main.luau",
                     "pulse/main.luau", "splitboard/main.lua", "clipmeter/main.luau", "fieldnotes/main.lua",
                     "settings/main.lua", "stopwatch/scripts/panel.luau"):
            self.assertIn("examples/" + name, context)
        for alias in simulate.configuration(self.data, self.base)["aliases"]:
            self.assertIn(f"- {alias} → ", context)
        self.assertNotIn("examples/gauge/", files["llms-analog.txt"])
        self.assertIn("llms-canvas-v5.txt", files["llms.txt"])
        self.assertIn("spec/canvas-v5.json", files["llms.txt"])
        self.assertIn("Canvas v5 operation allowlist", files["llms-full.txt"])
