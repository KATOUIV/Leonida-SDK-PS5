"""Static checks for the Motion v1 contract and authoring tools. No interpreter required."""
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import compose
import motion_data
import sdk
import simulate
from registry import read_registry

ADDED = {"Animation.current", "Catalog.browse", "Catalog.find", "Native.aliases", "Native.describe"}


class MotionProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_registry()
        cls.base = sdk.map_profile(cls.data)
        cls.target = sdk.motion_profile(cls.data)

    def test_exact_extension(self):
        target = self.target
        self.assertEqual(len(target["operations"]), 82)
        self.assertEqual(target["operations"], sorted(set(self.base["operations"]) | ADDED))
        self.assertEqual(target["permissions"], sorted(self.base["permissions"] + ["animation.read"]))
        self.assertEqual(target["limits"], self.base["limits"])
        self.assertIs(target["liveVerified"], False)
        self.assertEqual(target["status"], "experimental")
        for key in sdk.PROFILE_LABELS:
            if key not in ("motion-v1", "canvas-v4", "status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"):
                profile = sdk.host_profile(self.data, key)
                self.assertTrue(ADDED.isdisjoint(profile["operations"]), key)
                self.assertNotIn("animation.read", profile["permissions"])

    def test_reject_profile_drift(self):
        # Dropping an operation that needs no grant must also fail.
        for change in (dict(operations=sorted(set(self.target["operations"]) - {"Native.describe"})),
                       dict(limits=dict(self.target["limits"], sharedBlips=49)),
                       dict(permissions=self.base["permissions"]), dict(liveVerified=True)):
            def load(path):
                return dict(self.target, **change) if path.stem == "motion-v1" else json.loads(path.read_text())
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=load), self.assertRaises(ValueError):
                sdk.motion_profile(self.data)

    def test_configuration(self):
        cfg = simulate.configuration(self.data, self.target)
        self.assertEqual(cfg["hostProfile"], "motion-v1")
        self.assertEqual(cfg["limits"], simulate.configuration(self.data, self.base)["limits"])
        self.assertTrue(cfg["canvas"] and cfg["layout"] and not cfg["singleLine"])
        registry = cfg["registry"]
        self.assertEqual(sorted(registry), self.target["operations"])
        self.assertEqual(registry["Animation.current"]["permissions"], ["animation.read"])
        self.assertEqual(registry["Animation.current"]["phases"], ["tick", "draw"])
        for name in ADDED - {"Animation.current"}:
            self.assertEqual(registry[name]["permissions"], [])
            self.assertEqual(registry[name]["phases"], ["start", "tick"])

    def test_older_examples(self):
        for name in ("coordinates", "fieldnotes", "focus", "routecard", "settings",
                     "speedometer", "stopwatch", "waypoint"):
            with self.subTest(package=name):
                self.assertEqual(sdk.check_package(ROOT / "examples" / name, self.data, self.target), [])

    def test_clipmeter(self):
        folder = ROOT / "examples/clipmeter"
        self.assertEqual(sdk.check_package(folder, self.data, self.target), [])
        report = sdk.inspect_package(folder, self.data)
        self.assertEqual(report["package"]["entry"], "main.luau")
        self.assertEqual([name for name, errors in report["profiles"].items() if not errors], ["motion-v1", "canvas-v4", "status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
        self.assertEqual(report["permissions"]["missing"], [])
        self.assertIn("Animation.current", {call["operation"] for call in report["calls"]})
        self.assertIn("animation.read", report["permissions"]["observed"])

    def test_author_reference(self):
        reference = sdk.profile_reference(self.data, self.target)
        self.assertEqual(reference["types"]["AnimationLayer"]["values"], ["fullBody"])
        self.assertEqual(reference["types"]["AssetKind"]["values"], ["animation"])
        self.assertIn("upperBody", self.data["types"]["AnimationLayer"]["values"])
        self.assertIn("vehicle", self.data["types"]["AssetKind"]["values"])
        self.assertIn("40", reference["operations"]["Catalog.browse"]["doc"])
        for name in ("GET_ENTITY_ANIM_CURRENT_TIME", "IS_ENTITY_PLAYING_ANIM"):
            self.assertIn(name, reference["operations"]["Native.describe"]["doc"])
        base = sdk.profile_reference(self.data, self.base)
        for key in self.base["operations"]:
            if key != "Graphics.usage":
                self.assertEqual(base["operations"][key], reference["operations"][key])
        for key in ("BlipStyle", "BlipIcon", "TextStyle"):
            self.assertEqual(base["types"][key], reference["types"][key])

    def test_catalog(self):
        catalog = sdk.load(ROOT / "spec/motion-catalog.json")
        items, aliases = catalog["assets"], catalog["aliases"]
        self.assertEqual(len(items), 40)
        self.assertEqual(len({item["id"] for item in items}), 40)
        self.assertEqual({item["kind"] for item in items}, {"animation"})
        self.assertTrue(all("fullBody" in item["tags"] for item in items))
        self.assertEqual(sorted(alias["name"] for alias in aliases),
                         ["GET_ENTITY_ANIM_CURRENT_TIME", "IS_ENTITY_PLAYING_ANIM"])
        for alias in aliases:
            self.assertEqual(alias["operation"], "Animation.current")
            self.assertEqual(alias["capability"], "animation.read")

    def test_reject_invalid_directory(self):
        record = sdk.load(ROOT / "spec/motion-catalog.json")
        items, aliases = record["assets"], record["aliases"]
        invalid = [dict(record, assets=items[::-1]), dict(record, assets=items[:-1]),
                   dict(record, assets=[items[1]] + items[1:]), dict(record, aliases=aliases[:1]),
                   dict(record, aliases=aliases[:1] * 2),
                   dict(record, aliases=[dict(aliases[0], capability="player.read"), aliases[1]])]
        for change in (dict(id="dance..a"), dict(label="✗"), dict(tags=["dance"]),
                       dict(extra=True), dict(kind="vehicle")):
            invalid.append(dict(record, assets=[dict(items[0], **change)] + items[1:]))
        for i, bad in enumerate(invalid):
            with self.subTest(case=i), patch.object(motion_data, "load", return_value=bad):
                with self.assertRaises(ValueError):
                    motion_data.motion_directory(self.data)

    def test_animation_fixture(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "animation.json"
            def validate(value):
                step = dict(op="tick", time=1, snapshot=dict(player=dict(animation=value)))
                path.write_text(json.dumps(dict(steps=[dict(op="start"), step, dict(op="stop")])))
                simulate.load_fixture(path, [])
            sample = dict(clip="fitness.pushups", progress=0, rate=0.25, looping=True)
            validate(False)
            validate(sample)
            validate(dict(sample, progress=1, rate=2))
            for change in (dict(progress=True), dict(progress=-0.1), dict(progress=1.1),
                           dict(progress=float("nan")), dict(rate=False), dict(rate=0.24),
                           dict(rate=2.1), dict(looping=1), dict(clip=""), dict(clip="a/b"),
                           dict(clip="a"*97), dict(other=1)):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    validate(dict(sample, **change))
            for value in (None, True, 0, {}):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    validate(value)
            path.write_bytes(b'{"steps":"\xff"}')
            with self.assertRaises(UnicodeDecodeError):
                simulate.load_fixture(path, [])

    def test_matrix(self):
        markdown, raw = build.compatibility(self.data)
        self.assertIn("Motion v1", markdown)
        matrix = json.loads(raw)["operations"]
        for op in ADDED:
            self.assertEqual(matrix[op]["profiles"], ["motion-v1", "canvas-v4", "status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])

    def test_generated_context(self):
        files = build.outputs(self.data)
        context = files["llms-motion.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", context, re.M), self.target["operations"])
        self.assertIn((ROOT / "docs/guides/motion.md").read_text().strip(), context)
        for name in ("clipmeter/main.luau", "clipmeter/manifest.json", "fieldnotes/main.lua", "settings/main.lua"):
            self.assertIn("examples/" + name, context)
        self.assertNotIn("examples/clipmeter/", files["llms-map.txt"])
        self.assertIn("llms-motion.txt", files["llms.txt"])
        self.assertIn("spec/motion-catalog.json", files["llms.txt"])
        for item in sdk.load(ROOT / "spec/motion-catalog.json")["assets"]:
            self.assertIn(item["id"], context)
        self.assertIn("Motion v1 operation allowlist", files["llms-full.txt"])

    def test_hud_composition(self):
        trace = dict(language="luau", profile="motion-v1", supported=self.target["operations"], events=[],
                     frames=[dict(width=1920, height=1080, commands=[])])
        _, report = compose.compose([("Clip.luau", trace, 0)])
        self.assertEqual((report["profile"], report["remaining"]), ("motion-v1", 72))
        trace["supported"] = self.base["operations"]
        with self.assertRaises(ValueError):
            compose.compose([("Clip.luau", trace, 0)])
