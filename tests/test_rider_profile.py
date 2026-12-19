"""Static Rider v1 contract, authoring, migration and synthetic trace checks."""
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
import native_guides
import render
import sdk
import simulate
from registry import read_registry

ADDED = {"Player.seat", "Ped.seat", "Ped.isRagdoll"}
ALIASES = {"GET_SEAT_PED_IS_USING": "Ped.seat", "IS_PED_RAGDOLL": "Ped.isRagdoll"}


class RiderProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_registry()
        cls.base = sdk.canvas_v5_profile(cls.data)
        cls.target = sdk.rider_profile(cls.data)

    def test_unknown_sample_and_invalid_fixture(self):
        ref=sdk.profile_reference(self.data,self.target)
        self.assertIn("NOT_READY",ref["operations"]["Ped.isRagdoll"]["errors"])
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"fixture.json"
            for key,invalid in (("seat",[-1,16,True,"1",0.5]),("ragdoll",[1,0,"yes",{}])):
                for value in invalid:
                    steps=[dict(op="start"),dict(op="tick",time=0,snapshot=dict(player={key:value})),dict(op="stop")]
                    path.write_text(json.dumps(dict(steps=steps)))
                    with self.assertRaisesRegex(ValueError,key):
                        simulate.load_fixture(path,[])

    def test_strict_extension(self):
        target = self.target
        self.assertEqual(target["name"], "rider-v1")
        self.assertEqual(len(target["operations"]), 108)
        self.assertEqual(target["operations"], sorted(set(self.base["operations"]) | ADDED))
        self.assertEqual(len(target["permissions"]), 17)
        self.assertEqual(target["permissions"], self.base["permissions"])
        self.assertEqual(target["limits"], self.base["limits"])
        self.assertIs(target["liveVerified"], False)
        self.assertEqual(target["status"], "experimental")
        for key in sdk.PROFILE_LABELS:
            if key not in ("rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"):
                previous = sdk.host_profile(self.data, key)
                self.assertTrue(ADDED.isdisjoint(previous["operations"]), key)
                cfg = simulate.configuration(self.data, previous)
                self.assertTrue(ALIASES.keys().isdisjoint(cfg.get("aliases", {})), key)

    def test_reject_drift(self):
        wrong = set(self.target["operations"]) - {"Ped.seat"}
        for change in (dict(operations=sorted(wrong)), dict(operations=sorted(wrong | {"Draw.rotate"})),
                       dict(limits=dict(self.target["limits"], drawCommands=73)),
                       dict(permissions=self.target["permissions"] + ["graphics.assets"]),
                       dict(liveVerified=True)):
            def load(path):
                return dict(self.target, **change) if path.stem == "rider-v1" else json.loads(path.read_text())
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=load), self.assertRaises(ValueError):
                sdk.rider_profile(self.data)

    def test_configuration(self):
        base = simulate.configuration(self.data, self.base)
        cfg = simulate.configuration(self.data, self.target)
        self.assertEqual(cfg["hostProfile"], "rider-v1")
        self.assertTrue(cfg["paths"] and cfg["canvas"] and cfg["layout"] and cfg["panelClip"])
        self.assertFalse(cfg["singleLine"])
        for key in ("limits", "catalog"):
            self.assertEqual(cfg[key], base[key], key)
        self.assertEqual(cfg["types"]["EntityKind"]["values"], ["ped", "vehicle"])
        registry = cfg["registry"]
        self.assertEqual(sorted(registry), self.target["operations"])
        self.assertEqual({name: row for name, row in registry.items() if name not in ADDED}, base["registry"])
        for name in ADDED:
            ped = name.startswith("Ped.")
            self.assertEqual(registry[name]["params"], ["PedRef"] if ped else [])
            self.assertEqual(registry[name]["permissions"], ["ped.read" if ped else "player.read"])
            self.assertEqual(registry[name]["phases"], ["tick", "draw"])

    def test_aliases_and_migration(self):
        old = simulate.configuration(self.data, self.base)["aliases"]
        aliases = simulate.configuration(self.data, self.target)["aliases"]
        self.assertEqual(len(old), 29)
        self.assertEqual(len(aliases), 31)
        self.assertEqual({key: value for key, value in aliases.items() if key not in ALIASES}, old)
        guides = native_guides.read_guides(self.data)
        self.assertEqual(len(guides), 89)
        for name, operation in ALIASES.items():
            self.assertEqual(aliases[name]["operation"], operation)
            self.assertEqual(aliases[name]["capability"], "ped.read")
            self.assertEqual(guides[name]["discovery"], "rider-v1")
            self.assertEqual(guides[name]["operation"], operation)
            targets = [key for key in sdk.PROFILE_LABELS if native_guides.discoverable(guides[name], key)]
            self.assertEqual(targets, ["rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])

    def test_signatures_and_permissions(self):
        ref = sdk.profile_reference(self.data, self.target)
        for name in ADDED:
            operation = sdk.explain(ref, name)
            self.assertEqual(operation["returns"], "boolean" if name == "Ped.isRagdoll" else "integer?")
            if name.startswith("Ped."):
                self.assertIn("STALE_HANDLE", operation["errors"])
        calls = "L.Player.seat()\nL.Ped.seat(ped)\nL.Ped.isRagdoll(ped)"
        self.assertEqual(sdk.check_source(calls, ref, {"player.read"}),
                         ["2: Ped.seat requires ped.read", "3: Ped.isRagdoll requires ped.read"])
        self.assertEqual(sdk.check_source(calls, ref, {"ped.read"}), ["1: Player.seat requires player.read"])
        self.assertEqual(sdk.check_source(calls, ref, {"player.read", "ped.read"}), [])

    def test_previous_packages(self):
        for name in ("clipmeter", "coordinates", "dial", "fieldnotes", "focus", "gauge", "pulse",
                     "routecard", "settings", "speedometer", "splitboard", "stopwatch", "studio", "vector", "waypoint"):
            with self.subTest(package=name):
                self.assertEqual(sdk.check_package(ROOT / "examples" / name, self.data, self.target), [])

    def test_rider_example(self):
        folder = ROOT / "examples/rider"
        self.assertEqual(sdk.check_package(folder, self.data, self.target), [])
        report = sdk.inspect_package(folder, self.data)
        self.assertEqual(report["package"]["entry"], "main.lua")
        self.assertEqual([name for name, errors in report["profiles"].items() if not errors], ["rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
        self.assertEqual(report["permissions"]["missing"], [])
        self.assertEqual(sorted(report["permissions"]["declared"]), ["graphics.draw", "ped.read", "player.read"])
        self.assertTrue(ADDED <= {call["operation"] for call in report["calls"]})

    def test_matrix(self):
        markdown, raw = build.compatibility(self.data)
        self.assertIn("Rider v1", markdown)
        self.assertIn("docs/guides/rider.md", markdown)
        matrix = json.loads(raw)["operations"]
        for name in ADDED:
            self.assertEqual(matrix[name]["profiles"], ["rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
            self.assertEqual(matrix[name]["permissions"], self.data["operations"][name]["permissions"])

    def test_inherited_vector_preview(self):
        stroke = dict(op="polyline", closed=False, width=3, order=1, layer=0, opacity=1,
                      transform=dict(a=1, b=0, c=0, d=1, tx=0, ty=0),
                      clip=compose.VIEW, color=dict(r=50, g=120, b=190, a=255),
                      points=[dict(x=10, y=10), dict(x=20, y=20), dict(x=30, y=12)])
        trace = dict(profile="rider-v1", language="lua", supported=self.target["operations"], events=[],
                     frames=[dict(width=1920, height=1080, commands=[stroke])])
        combined, report = compose.compose([("Rider.lua", trace, 0)])
        self.assertEqual((report["profile"], report["used"]), ("rider-v1", 1))
        for svg in (combined, render.render(trace)):
            self.assertIn('stroke-linecap="round"', svg)
            self.assertIn('stroke-linejoin="round"', svg)

    def test_generated_context(self):
        files = build.outputs(self.data)
        context = files["llms-rider.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", context, re.M), self.target["operations"])
        self.assertIn((ROOT / "docs/guides/rider.md").read_text().strip(), context)
        for name in ("rider/main.lua", "rider/manifest.json", "gauge/main.luau", "vector/main.luau",
                     "dial/main.luau", "studio/main.luau", "pulse/main.luau", "splitboard/main.lua", "clipmeter/main.luau"):
            self.assertIn("examples/" + name, context)
        for alias, info in simulate.configuration(self.data, self.target)["aliases"].items():
            line = f"- {alias} → {info['operation']} · "
            self.assertIn(line, context)
            if alias in ALIASES:
                self.assertNotIn(line, files["llms-canvas-v5.txt"])
        self.assertNotIn("examples/rider/", files["llms-canvas-v5.txt"])
        self.assertIn("llms-rider.txt", files["llms.txt"])
        self.assertIn("spec/rider-v1.json", files["llms.txt"])
        self.assertIn("Rider v1 operation allowlist", files["llms-full.txt"])
