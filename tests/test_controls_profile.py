"""Static checks for controller focus and the inherited Status v1 contract."""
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
import verify_editors
from registry import read_registry

ADDED = {"Input.focus", "Input.focused"}


class ControlsProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_registry()
        cls.base = sdk.status_profile(cls.data)
        cls.target = sdk.controls_profile(cls.data)

    def test_strict_extension(self):
        target = self.target
        self.assertEqual(len(target["operations"]), 101)
        self.assertEqual(target["operations"], sorted(set(self.base["operations"]) | ADDED))
        self.assertEqual(target["permissions"], sorted(self.base["permissions"] + ["input.focus"]))
        self.assertEqual(target["limits"], self.base["limits"])
        self.assertIs(target["liveVerified"], False)
        self.assertEqual(target["status"], "experimental")
        for key in sdk.PROFILE_LABELS:
            if key not in ("controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"):
                previous = sdk.host_profile(self.data, key)
                self.assertTrue(ADDED.isdisjoint(previous["operations"]), key)
                self.assertNotIn("input.focus", previous["permissions"], key)

    def test_reject_drift(self):
        wrong = set(self.target["operations"]) - {"Input.focused"}
        for change in (dict(operations=sorted(wrong)), dict(operations=sorted(wrong | {"Input.trigger"})),
                       dict(limits=dict(self.target["limits"], drawCommands=73)),
                       dict(permissions=self.base["permissions"]), dict(liveVerified=True)):
            def load(path):
                return dict(self.target, **change) if path.stem == "controls-v1" else json.loads(path.read_text())
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=load), self.assertRaises(ValueError):
                sdk.controls_profile(self.data)

    def test_configuration(self):
        base = simulate.configuration(self.data, self.base)
        cfg = simulate.configuration(self.data, self.target)
        self.assertEqual(cfg["hostProfile"], "controls-v1")
        self.assertTrue(cfg["canvas"] and cfg["layout"] and cfg["panelClip"] and not cfg["singleLine"])
        for key in ("limits", "types", "catalog", "aliases"):
            self.assertEqual(cfg[key], base[key], key)
        self.assertEqual(len(cfg["aliases"]), 29)
        registry = cfg["registry"]
        self.assertEqual(sorted(registry), self.target["operations"])
        self.assertEqual({name: row for name, row in registry.items() if name not in ADDED}, base["registry"])
        self.assertEqual(registry["Input.focus"]["permissions"], ["input.focus", "input.read"])
        self.assertEqual(registry["Input.focused"]["permissions"], ["input.focus"])
        for name in ADDED:
            self.assertEqual(registry[name]["phases"], ["tick"])
        self.assertEqual(cfg["types"]["EntityKind"]["values"], ["ped", "vehicle"])

    def test_focus_permissions_and_reference(self):
        ref = sdk.profile_reference(self.data, self.target)
        focus = sdk.explain(ref, "Input.focus")
        self.assertEqual(focus["returns"], "Task<Lease>")
        self.assertIn("CONFLICT", focus["errors"])
        self.assertIn("next tick", focus["doc"])
        self.assertIn("Game and system controls stay active", focus["doc"])
        self.assertEqual(sdk.explain(ref, "Input.focused")["returns"], "boolean")
        calls = "L.Input.focus()\nL.Input.focused()"
        self.assertEqual(sdk.check_source(calls, ref, {"input.focus"}), ["1: Input.focus requires input.read"])
        self.assertEqual(sdk.check_source(calls, ref, {"input.read"}),
                         ["1: Input.focus requires input.focus", "2: Input.focused requires input.focus"])
        self.assertEqual(sdk.check_source(calls, ref, {"input.read", "input.focus"}), [])

    def test_focus_permission_requires_read_even_without_direct_calls(self):
        manifest={"permissions":["input.focus"]}
        self.assertIn("input.focus requires input.read",
                      sdk.profile_errors(ROOT/"examples/dial",manifest,{},self.target))

    def test_previous_packages(self):
        for name in ("clipmeter", "coordinates", "fieldnotes", "focus", "pulse", "routecard",
                     "settings", "speedometer", "splitboard", "stopwatch", "waypoint"):
            with self.subTest(package=name):
                self.assertEqual(sdk.check_package(ROOT / "examples" / name, self.data, self.target), [])

    def test_dial(self):
        folder = ROOT / "examples/dial"
        self.assertEqual(sdk.check_package(folder, self.data, self.target), [])
        report = sdk.inspect_package(folder, self.data)
        self.assertEqual(report["package"]["entry"], "main.luau")
        self.assertEqual([name for name, errors in report["profiles"].items() if not errors], ["controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
        self.assertEqual(report["permissions"]["missing"], [])
        self.assertEqual(sorted(report["permissions"]["declared"]), ["graphics.draw", "input.focus", "input.read"])
        self.assertTrue(ADDED <= {call["operation"] for call in report["calls"]})
        fixture = simulate.load_fixture(ROOT / "fixtures/dial.json", report["permissions"]["declared"])
        self.assertTrue(any(step["op"] == "tick" for step in fixture["steps"]))
        manifest = sdk.load(folder / "manifest.json")
        source = simulate.bootstrap(folder, manifest, self.data, fixture, self.target)
        for marker in ("config.codec=", "config.motion=", "config.installStatus="):
            self.assertIn(marker, source)

    def test_studio(self):
        folder = ROOT / "examples/studio"
        self.assertEqual(verify_editors.EXAMPLES["studio"], "controls-v1")
        self.assertEqual(sdk.check_package(folder, self.data, self.target), [])
        report = sdk.inspect_package(folder, self.data)
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["package"], {"id": "org.example.studio", "entry": "main.luau"})
        self.assertEqual(report["permissions"]["declared"], ["graphics.draw", "input.focus", "input.read"])
        self.assertEqual(report["permissions"]["missing"], [])
        self.assertEqual(report["permissions"]["unobserved"], [])
        self.assertEqual([name for name, errors in report["profiles"].items() if not errors],
                         ["controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6",
                          "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
        operations = {row["operation"] for row in report["calls"]}
        self.assertTrue({"Events.onTick", "Events.onDraw", "Input.focus", "Lease.release"} <= operations)
        fixture = simulate.load_fixture(ROOT / "fixtures/studio.json", report["permissions"]["declared"])
        self.assertTrue({"tick", "draw"} <= {step["op"] for step in fixture["steps"]})

    def test_matrix_and_saved_trace(self):
        markdown, raw = build.compatibility(self.data)
        self.assertIn("Controls v1", markdown)
        self.assertIn("docs/guides/controls.md", markdown)
        matrix = json.loads(raw)["operations"]
        for name in ADDED:
            self.assertEqual(matrix[name]["profiles"], ["controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
            self.assertEqual(matrix[name]["permissions"], self.data["operations"][name]["permissions"])
        trace = dict(profile="controls-v1", language="luau", supported=self.target["operations"], events=[],
                     frames=[dict(width=1920, height=1080, commands=[])])
        _, report = compose.compose([("Dial.luau", trace, 0)])
        self.assertEqual(report["profile"], "controls-v1")
        self.assertEqual(report["remaining"], 72)
        trace["supported"] = self.base["operations"]
        with self.assertRaises(ValueError):
            compose.compose([("Dial.luau", trace, 0)])

    def test_generated_context(self):
        files = build.outputs(self.data)
        context = files["llms-controls.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", context, re.M), self.target["operations"])
        self.assertIn((ROOT / "docs/guides/controls.md").read_text().strip(), context)
        for name in ("dial/main.luau", "dial/manifest.json", "studio/main.luau", "studio/manifest.json",
                     "pulse/main.luau", "splitboard/main.lua",
                     "clipmeter/main.luau", "fieldnotes/main.lua", "settings/main.lua", "stopwatch/scripts/panel.luau"):
            self.assertIn("examples/" + name, context)
        for alias in simulate.configuration(self.data, self.base)["aliases"]:
            self.assertIn(f"- {alias} → ", context)
        self.assertNotIn("examples/dial/", files["llms-status.txt"])
        self.assertNotIn("examples/studio/", files["llms-status.txt"])
        self.assertIn("## examples/studio/main.luau", files["llms-full.txt"])
        self.assertIn("llms-controls.txt", files["llms.txt"])
        self.assertIn("spec/controls-v1.json", files["llms.txt"])
        self.assertIn("Controls v1 operation allowlist", files["llms-full.txt"])
