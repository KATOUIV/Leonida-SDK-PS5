"""Static Canvas v6 contract, diagnostics and authoring checks. No package is run."""
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import lua_contract
import sdk
import simulate


class CanvasV6Profile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sdk.read_registry()
        cls.base = sdk.rider_profile(cls.data)
        cls.target = sdk.canvas_v6_profile(cls.data)
        cls.reference = sdk.profile_reference(cls.data, cls.target)

    def test_strict_extension(self):
        self.assertEqual(sdk.PROFILE_LABELS["canvas-v6"], "Canvas v6")
        self.assertEqual(sdk.ROTATION_PROFILES, ("canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"))
        self.assertEqual(sdk.RIDER_PROFILES, ("rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"))
        self.assertEqual(self.target["name"], "canvas-v6")
        self.assertEqual(self.target["status"], "experimental")
        self.assertIs(self.target["liveVerified"], False)
        self.assertEqual(len(self.target["operations"]), 109)
        self.assertEqual(self.target["operations"], sorted(self.base["operations"] + ["Draw.rotate"]))
        self.assertEqual(len(self.target["permissions"]), 17)
        self.assertEqual(self.target["permissions"], self.base["permissions"])
        self.assertEqual(self.target["limits"], self.base["limits"])
        for name in sdk.PROFILE_LABELS:
            if name not in ("canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"):
                with self.subTest(previous=name):
                    previous = sdk.host_profile(self.data, name)
                    self.assertNotIn("Draw.rotate", previous["operations"])
                    self.assertFalse(simulate.configuration(self.data, previous).get("rotation"))

    def test_reject_drift(self):
        for change in (
            dict(operations=self.base["operations"]),
            dict(operations=sorted(self.base["operations"] + ["Draw.image"])),
            dict(permissions=self.target["permissions"] + ["graphics.assets"]),
            dict(limits=dict(self.target["limits"], drawCommands=73)),
            dict(liveVerified=True),
        ):
            def load(path):
                return dict(self.target, **change) if path.stem == "canvas-v6" else json.loads(path.read_text())
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=load), self.assertRaises(ValueError):
                sdk.canvas_v6_profile(self.data)

    def test_configuration(self):
        base = simulate.configuration(self.data, self.base)
        cfg = simulate.configuration(self.data, self.target)
        self.assertEqual(cfg["hostProfile"], "canvas-v6")
        for flag in ("rotation", "paths", "canvas", "layout", "panelClip", "restricted"):
            self.assertIs(cfg[flag], True, flag)
        self.assertIs(cfg["singleLine"], False)
        self.assertEqual(len(cfg["aliases"]), 31)
        for key in ("limits", "types", "catalog", "aliases"):
            self.assertEqual(cfg[key], base[key], key)
        self.assertEqual(sorted(cfg["registry"]), self.target["operations"])
        inherited = dict(cfg["registry"])
        rotation = inherited.pop("Draw.rotate")
        self.assertEqual(inherited, base["registry"])
        self.assertEqual(rotation["params"], ["number", "Vec2?"])
        self.assertEqual(rotation["permissions"], ["graphics.draw"])
        self.assertEqual(rotation["phases"], ["draw"])

    def test_signature_and_grants(self):
        op = sdk.explain(self.reference, "Draw.rotate")
        self.assertEqual(op["signature"], "rotate(degrees:number, pivot:Vec2?) -> void")
        self.assertEqual(op["types"]["Vec2"]["fields"], {"x": "number", "y": "number"})
        for phrase in ("clockwise", "degrees", "local origin", "Draw.pop", "UNSUPPORTED"):
            self.assertIn(phrase, op["doc"])
        self.assertIn("INVALID_ARGUMENT", op["errors"])
        call = "L.Draw.rotate(90, pivot)"
        self.assertEqual(sdk.check_source(call, self.reference, set()), ["1: Draw.rotate requires graphics.draw"])
        self.assertEqual(sdk.check_source(call, self.reference, {"graphics.draw"}), [])

    def test_rotation_guidance_is_profile_specific(self):
        previous = sdk.profile_reference(self.data, self.base)["operations"]
        for name, phrase in (("Draw.push", "rotation"), ("Draw.text", "unrotated"),
                             ("Draw.clip", "90 degrees"), ("Draw.rect", "polygon")):
            with self.subTest(operation=name):
                self.assertIn(phrase, self.reference["operations"][name]["doc"])
                self.assertNotIn(phrase, previous[name]["doc"])

    def test_lua_call_diagnostics(self):
        for phase in ("Start", "Tick", "Draw", "Stop"):
            source = f"L.Events.on{phase}(function() L.Draw.rotate(90) end)"
            issues = lua_contract.check(source, self.reference)
            self.assertEqual([row["kind"] for row in issues], [] if phase == "Draw" else ["PhaseError"], phase)
        for args, expected in (("-90, {x=10, y=15}", []), ("0, nil", []), ("", ["ArityError"]),
                               ('"90"', ["ArgumentError"]), ("90, false", ["ArgumentError"])):
            with self.subTest(args=args):
                source = f"L.Events.onDraw(function() L.Draw.rotate({args}) end)"
                issues = lua_contract.check(source, self.reference)
                self.assertEqual([row["kind"] for row in issues], expected)

    def test_previous_examples(self):
        for name in ("clipmeter", "coordinates", "dial", "fieldnotes", "focus", "gauge", "pulse",
                     "rider", "routecard", "settings", "speedometer", "splitboard", "stopwatch", "studio", "vector", "waypoint"):
            with self.subTest(package=name):
                self.assertEqual(sdk.check_package(ROOT / "examples" / name, self.data, self.target), [])

    def test_compass(self):
        folder = ROOT / "examples/compass"
        report = sdk.inspect_package(folder, self.data)
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["package"]["entry"], "main.lua")
        self.assertEqual([name for name, errors in report["profiles"].items() if not errors], ["canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
        self.assertTrue(any("Draw.rotate" in e for e in report["profiles"]["rider-v1"]))
        self.assertEqual(report["permissions"]["declared"], ["graphics.draw", "input.read"])
        self.assertEqual(report["permissions"]["observed"], report["permissions"]["declared"])
        self.assertIn("Draw.rotate", {row["operation"] for row in report["calls"]})
        source = (folder / "main.lua").read_text(encoding="utf-8")
        self.assertEqual(lua_contract.check(source, self.reference), [])
        fixture = simulate.load_fixture(ROOT / "fixtures/compass.json", report["permissions"]["declared"])
        self.assertTrue({"tick", "draw"} <= {step["op"] for step in fixture["steps"]})

    def test_matrix(self):
        markdown, raw = build.compatibility(self.data)
        self.assertIn("Canvas v6", markdown)
        self.assertIn("docs/guides/canvas-v6.md", markdown)
        matrix = json.loads(raw)["operations"]
        self.assertEqual(matrix["Draw.rotate"]["profiles"], ["canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
        self.assertEqual(matrix["Draw.rotate"]["permissions"], ["graphics.draw"])
        self.assertEqual(sorted(key for key, row in matrix.items() if "canvas-v6" in row["profiles"]),
                         self.target["operations"])

    def test_generated_context(self):
        files = build.outputs(self.data)
        context = files["llms-canvas-v6.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", context, re.M), self.target["operations"])
        self.assertIn((ROOT / "docs/guides/canvas-v6.md").read_text().strip(), context)
        for name in ("compass/main.lua", "compass/manifest.json", "rider/main.lua", "gauge/main.luau",
                     "vector/main.luau", "dial/main.luau", "studio/main.luau", "pulse/main.luau", "splitboard/main.lua"):
            self.assertIn("examples/" + name, context)
        for alias, info in simulate.configuration(self.data, self.base)["aliases"].items():
            self.assertIn(f"- {alias} → {info['operation']} · ", context)
        self.assertNotIn("examples/compass/", files["llms-rider.txt"])
        self.assertNotIn("### Draw.rotate\n", files["llms-rider.txt"])
        self.assertIn("llms-canvas-v6.txt", files["llms.txt"])
        self.assertIn("spec/canvas-v6.json", files["llms.txt"])
        self.assertIn("Canvas v6 operation allowlist", files["llms-full.txt"])
