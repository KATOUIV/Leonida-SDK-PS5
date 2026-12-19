"""Static profile checks for Canvas v4, including Motion v1 inheritance."""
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

ADDED = {"Layout.inset", "Layout.point", "Layout.fit", "Layout.contains", "Layout.intersect", "Draw.clip"}


class CanvasV4Profile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_registry()
        cls.base = sdk.motion_profile(cls.data)
        cls.target = sdk.canvas_v4_profile(cls.data)

    def test_strict_extension(self):
        target = self.target
        self.assertEqual(len(target["operations"]), 88)
        self.assertEqual(target["operations"], sorted(set(self.base["operations"]) | ADDED))
        self.assertEqual(target["permissions"], self.base["permissions"])
        self.assertEqual(target["limits"], self.base["limits"])
        self.assertIs(target["liveVerified"], False)
        self.assertEqual(target["status"], "experimental")
        for key in sdk.PROFILE_LABELS:
            if key not in ("canvas-v4", "status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"):
                profile = sdk.host_profile(self.data, key)
                self.assertTrue(ADDED.isdisjoint(profile["operations"]), key)

    def test_reject_drift(self):
        wrong = set(self.target["operations"]) - {"Layout.fit"}
        for change in (dict(operations=sorted(wrong)), dict(operations=sorted(wrong | {"Draw.rotate"})),
                       dict(limits=dict(self.target["limits"], drawCommands=73)),
                       dict(permissions=self.target["permissions"] + ["graphics.assets"]),
                       dict(liveVerified=True)):
            def load(path):
                return dict(self.target, **change) if path.stem == "canvas-v4" else json.loads(path.read_text())
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=load), self.assertRaises(ValueError):
                sdk.canvas_v4_profile(self.data)

    def test_configuration(self):
        old = simulate.configuration(self.data, self.base)
        cfg = simulate.configuration(self.data, self.target)
        self.assertEqual(cfg["hostProfile"], "canvas-v4")
        self.assertTrue(cfg["canvas"] and cfg["layout"] and cfg["panelClip"] and not cfg["singleLine"])
        self.assertFalse(old.get("panelClip"))
        for key in ("limits", "types", "catalog"):
            self.assertEqual(cfg[key], old[key], key)
        self.assertEqual(len(cfg["catalog"]), 40)
        self.assertEqual(len(cfg["aliases"]), 22)
        self.assertEqual(len(old["aliases"]), 2)
        for name, info in old["aliases"].items():
            self.assertEqual(cfg["aliases"][name], info)
        registry = cfg["registry"]
        self.assertEqual(sorted(registry), self.target["operations"])
        self.assertEqual({name: row for name, row in registry.items() if name not in ADDED}, old["registry"])
        self.assertEqual(registry["Draw.clip"]["permissions"], ["graphics.draw"])
        self.assertEqual(registry["Draw.clip"]["phases"], ["draw"])
        for name in ADDED - {"Draw.clip"}:
            self.assertEqual(registry[name]["permissions"], [])
            self.assertEqual(registry[name]["phases"], ["start", "tick", "draw", "stop"])

    def test_previous_packages(self):
        for name in ("clipmeter", "coordinates", "fieldnotes", "focus", "routecard", "settings",
                     "speedometer", "stopwatch", "waypoint"):
            with self.subTest(package=name):
                self.assertEqual(sdk.check_package(ROOT / "examples" / name, self.data, self.target), [])

    def test_splitboard(self):
        folder = ROOT / "examples/splitboard"
        self.assertEqual(sdk.check_package(folder, self.data, self.target), [])
        report = sdk.inspect_package(folder, self.data)
        self.assertEqual(report["package"]["entry"], "main.lua")
        self.assertEqual([name for name, errors in report["profiles"].items() if not errors], ["canvas-v4", "status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
        self.assertEqual(report["permissions"]["missing"], [])
        self.assertIn("Draw.clip", {call["operation"] for call in report["calls"]})
        fixture = simulate.load_fixture(ROOT / "fixtures/splitboard.json", report["permissions"]["declared"])
        self.assertTrue(any(step["op"] == "draw" for step in fixture["steps"]))

    def test_reference_and_matrix(self):
        ref = sdk.profile_reference(self.data, self.target)
        old = sdk.profile_reference(self.data, self.base)
        self.assertEqual(ref["types"], old["types"])
        self.assertIn("clip", ref["operations"]["Draw.push"]["doc"])
        doc = ref["operations"]["Draw.clip"]["doc"]
        for phrase in ("screen coordinates", "Draw.pop", "rounded rectangles", "text lines", "budget"):
            self.assertIn(phrase, doc)
        markdown, raw = build.compatibility(self.data)
        self.assertIn("Canvas v4", markdown)
        self.assertIn("docs/guides/canvas-v4.md", markdown)
        matrix = json.loads(raw)["operations"]
        for name in ADDED:
            self.assertEqual(matrix[name]["profiles"], ["canvas-v4", "status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])

    def test_generated_context(self):
        files = build.outputs(self.data)
        context = files["llms-canvas-v4.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", context, re.M), self.target["operations"])
        self.assertIn((ROOT / "docs/guides/canvas-v4.md").read_text().strip(), context)
        for name in ("splitboard/main.lua", "splitboard/manifest.json", "clipmeter/main.luau",
                     "fieldnotes/main.lua", "settings/main.lua", "stopwatch/scripts/panel.luau"):
            self.assertIn("examples/" + name, context)
        for item in sdk.load(ROOT / "spec/motion-catalog.json")["assets"]:
            self.assertIn(item["id"], context)
        self.assertNotIn("examples/splitboard/", files["llms-motion.txt"])
        self.assertIn("llms-canvas-v4.txt", files["llms.txt"])
        self.assertIn("spec/canvas-v4.json", files["llms.txt"])
        self.assertIn("Canvas v4 operation allowlist", files["llms-full.txt"])
