"""Static checks of Map v1, its examples and the profile-specific authoring context."""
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

ADDED = {"Vehicle.entity", "Blip.place", "Blip.track", "Blip.move", "Blip.restyle"}


class MapProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_registry()
        cls.base = sdk.settings_profile(cls.data)
        cls.target = sdk.map_profile(cls.data)

    def test_exact_extension(self):
        self.assertEqual(len(self.target["operations"]), 77)
        self.assertEqual(self.target["operations"], sorted(set(self.base["operations"]) | ADDED))
        self.assertEqual(self.target["permissions"], sorted(self.base["permissions"] + ["blip.write"]))
        self.assertEqual(self.target["limits"], dict(self.base["limits"], blips=24, sharedBlips=48))
        self.assertIs(self.target["liveVerified"], False)
        self.assertEqual(self.target["status"], "experimental")
        for key in sdk.PROFILE_LABELS:
            if key not in ("map-v1", "motion-v1", "canvas-v4", "status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"):
                profile = sdk.host_profile(self.data, key)
                self.assertTrue(ADDED.isdisjoint(profile["operations"]), key)
                self.assertNotIn("blip.write", profile["permissions"])

    def test_reject_profile_drift(self):
        for change in (dict(operations=sorted(set(self.target["operations"]) - {"Vehicle.entity"})),
                       dict(limits=dict(self.target["limits"], blips=25)),
                       dict(limits=dict(self.target["limits"], sharedBlips=49)),
                       dict(permissions=self.base["permissions"]), dict(liveVerified=True)):
            def load(path):
                return dict(self.target, **change) if path.stem == "map-v1" else json.loads(path.read_text())
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=load), self.assertRaises(ValueError):
                sdk.map_profile(self.data)

    def test_configuration(self):
        cfg = simulate.configuration(self.data, self.target)
        self.assertEqual(sorted(cfg["registry"]), self.target["operations"])
        self.assertEqual(cfg["hostProfile"], "map-v1")
        self.assertTrue(cfg["canvas"] and cfg["layout"] and not cfg["singleLine"])
        self.assertEqual(cfg["limits"]["storage"], self.base["limits"]["storage"])
        self.assertEqual(cfg["limits"]["gameplay"]["blips"], 24)
        self.assertEqual(cfg["limits"]["gameplay"]["sharedBlips"], 48)
        self.assertNotIn("sharedBlips", self.data["profile"]["limits"]["gameplay"])
        self.assertEqual(cfg["registry"]["Vehicle.entity"]["permissions"], ["vehicle.read"])
        self.assertEqual(cfg["registry"]["Blip.track"]["permissions"], ["blip.write"])
        package = ROOT / "examples/settings"
        manifest = json.loads((package / "manifest.json").read_text())
        source = simulate.bootstrap(package, manifest, self.data, {}, self.target)
        self.assertIn("config.codec=", source)

    def test_packages(self):
        for name in ("settings", "fieldnotes", "stopwatch", "routecard", "waypoint"):
            with self.subTest(package=name):
                self.assertEqual(sdk.check_package(ROOT / "examples" / name, self.data, self.target), [])
        notes = ROOT / "examples/fieldnotes"
        report = sdk.inspect_package(notes, self.data, self.target)
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["permissions"]["missing"], [])
        self.assertEqual(report["permissions"]["unobserved"], [])
        self.assertTrue(ADDED <= {c["operation"] for c in report["calls"]})
        self.assertTrue(sdk.check_package(notes, self.data, self.base))

    def test_profile_reference(self):
        reference = sdk.profile_reference(self.data, self.target)
        track = sdk.explain(reference, "Blip.track")
        self.assertIn("seated", track["doc"])
        self.assertIn("after exiting", track["doc"])
        self.assertIn("friendly", track["types"]["BlipIcon"]["doc"])
        for word in ("ASCII", "alpha 255", "nearbyOnly", "0.5", "~", "<", ">"):
            self.assertIn(word, track["types"]["BlipStyle"]["doc"])
        self.assertNotIn("ASCII", self.data["types"]["BlipStyle"]["doc"])

    def test_generated_context_and_matrix(self):
        files = build.outputs(self.data)
        context = files["llms-map.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", context, re.M), self.target["operations"])
        for example in ("fieldnotes", "settings", "routecard"):
            self.assertIn(f"examples/{example}/main.lua", context)
        self.assertNotIn("examples/fieldnotes/main.lua", files["llms-settings.txt"])
        self.assertIn("llms-map.txt", files["llms.txt"])
        self.assertIn("Map v1 operation allowlist", files["llms-full.txt"])
        matrix = json.loads(files["api/compatibility.json"])["operations"]
        for op in ADDED:
            self.assertEqual(matrix[op]["profiles"], ["map-v1", "motion-v1", "canvas-v4", "status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])

    def test_hud_composition(self):
        trace = dict(language="lua", profile="map-v1", supported=self.target["operations"], events=[],
                     frames=[dict(width=1920, height=1080, commands=[], map=dict(blips=[]))])
        _, report = compose.compose([("Notes.lua", trace, 0)])
        self.assertEqual((report["profile"], report["remaining"]), ("map-v1", 72))
        trace["supported"] = self.base["operations"]
        with self.assertRaises(ValueError):
            compose.compose([("Notes.lua", trace, 0)])
