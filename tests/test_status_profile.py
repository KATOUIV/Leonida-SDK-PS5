"""Static checks for Status v1 and its Canvas v4 inheritance. No mod code runs."""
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

ADDED = {"Player.vitals", "Player.pursuit", "Ped.entity", "Ped.vitals", "Ped.vehicle", "Vehicle.driver",
         "Entity.exists", "Entity.kind", "Entity.same", "Entity.asPed", "Entity.asVehicle"}


class StatusProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_registry()
        cls.base = sdk.canvas_v4_profile(cls.data)
        cls.target = sdk.status_profile(cls.data)

    def test_strict_extension(self):
        target = self.target
        self.assertEqual(len(target["operations"]), 99)
        self.assertEqual(target["operations"], sorted(set(self.base["operations"]) | ADDED))
        self.assertEqual(target["permissions"], sorted(self.base["permissions"] + ["entity.read", "ped.read"]))
        self.assertEqual(target["limits"], self.base["limits"])
        self.assertIs(target["liveVerified"], False)
        self.assertEqual(target["status"], "experimental")
        for key in sdk.PROFILE_LABELS:
            if key not in ("status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"):
                self.assertTrue(ADDED.isdisjoint(sdk.host_profile(self.data, key)["operations"]), key)

    def test_reject_drift(self):
        wrong = set(self.target["operations"]) - {"Entity.same"}
        for change in (dict(operations=sorted(wrong)), dict(operations=sorted(wrong | {"Draw.rotate"})),
                       dict(limits=dict(self.target["limits"], drawCommands=73)),
                       dict(permissions=self.base["permissions"]), dict(liveVerified=True)):
            def load(path):
                return dict(self.target, **change) if path.stem == "status-v1" else json.loads(path.read_text())
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=load), self.assertRaises(ValueError):
                sdk.status_profile(self.data)

    def test_configuration(self):
        base = simulate.configuration(self.data, self.base)
        cfg = simulate.configuration(self.data, self.target)
        self.assertEqual(cfg["hostProfile"], "status-v1")
        self.assertTrue(cfg["canvas"] and cfg["layout"] and cfg["panelClip"] and not cfg["singleLine"])
        for key in ("limits", "catalog"):
            self.assertEqual(cfg[key], base[key], key)
        for name, info in base["aliases"].items():
            self.assertEqual(cfg["aliases"][name], info)
        registry = cfg["registry"]
        self.assertEqual(sorted(registry), self.target["operations"])
        self.assertEqual({name: row for name, row in registry.items() if name not in ADDED}, base["registry"])
        for name in ADDED:
            self.assertEqual(registry[name]["permissions"], [name.split(".")[0].lower() + ".read"])
            self.assertEqual(registry[name]["phases"], ["tick", "draw"])
        self.assertEqual(cfg["types"], sdk.profile_reference(self.data, self.target)["types"])

    def test_restricted_reference(self):
        ref = sdk.profile_reference(self.data, self.target)
        types = ref["types"]
        self.assertEqual(types["EntityKind"]["values"], ["ped", "vehicle"])
        self.assertEqual(types["VitalStats"]["fields"], {"health": "integer", "maxHealth": "integer", "alive": "boolean"})
        self.assertEqual(types["PursuitState"]["fields"], {"level": "integer", "maximum": "integer"})
        ops = ref["operations"]
        self.assertIn("false", ops["Entity.exists"]["doc"])
        self.assertNotIn("STALE_HANDLE", ops["Entity.exists"]["errors"])
        self.assertIn("nil", ops["Vehicle.driver"]["doc"])
        self.assertIn("local character", ops["Vehicle.driver"]["doc"])
        self.assertIn("No armour", ops["Player.vitals"]["doc"])
        self.assertIn("No active or searching", ops["Player.pursuit"]["doc"])
        self.assertIn("Status v1", ops["Native.describe"]["doc"])
        self.assertIn("screen coordinates", ops["Draw.clip"]["doc"])
        self.assertIn("local character", sdk.explain(ref, "Entity.kind")["grants"]["entity.read"])
        full = self.data["types"]
        self.assertIn("object", full["EntityKind"]["values"])
        for key in ("armour", "maxArmour"):
            self.assertEqual(full["VitalStats"]["fields"][key], "integer?")
        for key in ("active", "searching"):
            self.assertEqual(full["PursuitState"]["fields"][key], "boolean?")

    def test_permission_boundaries(self):
        ref = sdk.profile_reference(self.data, self.target)
        calls = "local ped = L.Player.ped()\nlocal entity = L.Ped.entity(ped)\nL.Entity.exists(entity)"
        grants = {"player.read"}
        self.assertEqual(sdk.check_source(calls, ref, grants),
                         ["2: Ped.entity requires ped.read", "3: Entity.exists requires entity.read"])
        self.assertEqual(sdk.check_source(calls, ref, grants | {"ped.read"}),
                         ["3: Entity.exists requires entity.read"])
        self.assertEqual(sdk.check_source(calls, ref, grants | {"ped.read", "entity.read"}), [])

    def test_packages(self):
        for name in ("clipmeter", "coordinates", "fieldnotes", "focus", "pulse", "routecard",
                     "settings", "speedometer", "splitboard", "stopwatch", "waypoint"):
            with self.subTest(package=name):
                self.assertEqual(sdk.check_package(ROOT / "examples" / name, self.data, self.target), [])
        report = sdk.inspect_package(ROOT / "examples/pulse", self.data)
        self.assertEqual(report["package"]["entry"], "main.luau")
        self.assertEqual([name for name, errors in report["profiles"].items() if not errors], ["status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
        self.assertEqual(report["permissions"]["missing"], [])
        self.assertEqual(sorted(report["permissions"]["declared"]), ["graphics.draw", "player.read"])
        self.assertTrue({"Player.vitals", "Player.pursuit"} <= {call["operation"] for call in report["calls"]})
        fixture = simulate.load_fixture(ROOT / "fixtures/pulse.json", report["permissions"]["declared"])
        self.assertTrue(any(step["op"] == "draw" for step in fixture["steps"]))

    def test_matrix(self):
        markdown, raw = build.compatibility(self.data)
        self.assertIn("Status v1", markdown)
        self.assertIn("docs/guides/status.md", markdown)
        matrix = json.loads(raw)["operations"]
        for name in ADDED:
            self.assertEqual(matrix[name]["profiles"], ["status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
            self.assertEqual(matrix[name]["permissions"], self.data["operations"][name]["permissions"])

    def test_generated_context(self):
        files = build.outputs(self.data)
        context = files["llms-status.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", context, re.M), self.target["operations"])
        self.assertIn((ROOT / "docs/guides/status.md").read_text().strip(), context)
        for name in ("pulse/main.luau", "pulse/manifest.json", "splitboard/main.lua", "clipmeter/main.luau",
                     "fieldnotes/main.lua", "settings/main.lua", "stopwatch/scripts/panel.luau"):
            self.assertIn("examples/" + name, context)
        self.assertNotIn("examples/pulse/", files["llms-canvas-v4.txt"])
        self.assertIn("llms-status.txt", files["llms.txt"])
        self.assertIn("spec/status-v1.json", files["llms.txt"])
        self.assertIn("Status v1 operation allowlist", files["llms-full.txt"])
