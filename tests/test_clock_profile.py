"""Static checks for Clock v1, a sibling of Pursuit v1. No package is executed."""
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
import lua_contract
import native_guides
import sdk
import simulate
import verify_editors


class ClockProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sdk.read_registry()
        cls.base = sdk.canvas_v6_profile(cls.data)
        cls.target = sdk.clock_profile(cls.data)
        cls.ref = sdk.profile_reference(cls.data, cls.target)

    def test_strict_extension(self):
        target = self.target
        self.assertEqual(target["name"], "clock-v1")
        self.assertEqual(sdk.PROFILE_LABELS["clock-v1"], "Clock v1")
        self.assertEqual(sdk.CLOCK_PROFILES, ("clock-v1", "notices-v1", "textures-v1", "symbols-v1"))
        self.assertIs(target["liveVerified"], False)
        self.assertEqual(target["status"], "experimental")
        self.assertEqual(target["operations"], sorted(self.base["operations"] + ["World.advance"]))
        self.assertEqual(len(target["operations"]), 110)
        self.assertEqual(target["permissions"], self.base["permissions"])
        self.assertEqual(len(target["permissions"]), 17)
        self.assertEqual(target["limits"], self.base["limits"])
        for name in sdk.PROFILE_LABELS:
            if name not in ("clock-v1", "notices-v1", "textures-v1", "symbols-v1"):
                with self.subTest(profile=name):
                    previous = sdk.host_profile(self.data, name)
                    self.assertNotIn("World.advance", previous["operations"])
                    self.assertFalse(simulate.configuration(self.data, previous).get("advanceClock"))

    def test_reject_drift(self):
        for change in (
            dict(operations=self.base["operations"]),
            dict(operations=sorted(self.base["operations"] + ["World.clockAt"])),
            dict(permissions=sorted(self.target["permissions"] + ["player.wanted"])),
            dict(limits=dict(self.target["limits"], drawCommands=73)), dict(liveVerified=True),
            dict(ranges={}), dict(ranges={"World.advance": {"seconds": [True, 86400]}}),
            dict(ranges={"World.advance": {"seconds": [0, 86400]}}),
            dict(ranges={"World.advance": {"seconds": [1, 86401]}}),
        ):
            def load(path):
                return dict(self.target, **change) if path.stem == "clock-v1" else json.loads(path.read_text())
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=load), self.assertRaises(ValueError):
                sdk.clock_profile(self.data)

    def test_configuration(self):
        base = simulate.configuration(self.data, self.base)
        cfg = simulate.configuration(self.data, self.target)
        self.assertEqual(cfg["hostProfile"], "clock-v1")
        for flag in ("advanceClock", "rotation", "paths", "canvas", "layout", "panelClip", "restricted"):
            self.assertIs(cfg[flag], True, flag)
        self.assertFalse(cfg.get("pursuit"))
        for key in ("limits", "types", "catalog", "aliases"):
            self.assertEqual(cfg[key], base[key], key)
        self.assertEqual(len(cfg["aliases"]), 31)
        self.assertEqual(sorted(cfg["registry"]), self.target["operations"])
        inherited = dict(cfg["registry"])
        advance = inherited.pop("World.advance")
        self.assertEqual(inherited, base["registry"])
        self.assertEqual(advance["params"], ["integer"])
        self.assertEqual(advance["permissions"], ["world.time"])
        self.assertEqual(advance["phases"], ["tick"])

    def test_reference_and_grants(self):
        advance = sdk.explain(self.ref, "World.advance")
        self.assertEqual(advance["signature"], "advance(seconds:integer) -> Task<boolean>")
        self.assertEqual(advance["ranges"], {"seconds": [1, 86400]})
        self.assertEqual(self.data["operations"]["World.advance"]["ranges"], {})
        self.assertIn("CONFLICT", advance["errors"])
        for token in ("midnight", "frozen clock", "synchronization", "another clock change", "do not retry"):
            self.assertIn(token, advance["doc"])
        for token in ("slow motion", "advance"):
            self.assertIn(token, advance["grants"]["world.time"])
        for profile in (self.base, sdk.pursuit_profile(self.data)):
            ref = sdk.profile_reference(self.data, profile)
            self.assertEqual(ref["capabilities"]["world.time"], "Request temporary slow motion.")
        call = "L.World.advance(60)"
        self.assertEqual(sdk.check_source(call, self.ref, {"world.read"}), ["1: World.advance requires world.time"])
        self.assertEqual(sdk.check_source(call, self.ref, {"world.time"}), [])

    def test_literal_limits_and_phases(self):
        for arg in ("1", "86400", "duration", "-1", "0", "86401", "1.5", "true"):
            with self.subTest(arg=arg):
                source = f"L.Events.onTick(function() L.World.advance({arg}) end)"
                issues = lua_contract.check(source, self.ref)
                expected = [] if arg in ("1", "86400", "duration") else ["ArgumentError"]
                self.assertEqual([row["kind"] for row in issues], expected)
        for phase in ("Start", "Tick", "Draw", "Stop"):
            source = f"L.Events.on{phase}(function() L.World.advance(60) end)"
            issues = lua_contract.check(source, self.ref)
            self.assertEqual([row["kind"] for row in issues], [] if phase == "Tick" else ["PhaseError"])

    def test_clock_fixture(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "clock.json"

            def load(world):
                steps = [dict(op="start"), dict(op="tick", time=1, snapshot=dict(world=world)), dict(op="stop")]
                path.write_text(json.dumps(dict(steps=steps)))
                return simulate.load_fixture(path, [])["steps"][1]["snapshot"]["world"]

            midnight = dict(hour=0, minute=0, second=0)
            for world in ({}, {"clockOverride": False}, {"clockOverride": True, "clock": midnight},
                          {"clock": dict(hour=23, minute=59, second=59)}):
                self.assertEqual(load(world), world)
            for flag in (1, 0, "false", {}, []):
                with self.subTest(flag=flag), self.assertRaisesRegex(ValueError, "clockOverride"):
                    load({"clockOverride": flag})
            for bad in (False, 0, {}, [], {"hour": 15, "minute": 30}, dict(midnight, day=1)):
                with self.subTest(clock=bad), self.assertRaisesRegex(ValueError, "clock"):
                    load({"clock": bad})
            for field, outside in (("hour", 24), ("minute", 60), ("second", 60)):
                for value in (True, -1, 1.5, "1", outside):
                    with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, field):
                        load({"clock": {**midnight, field: value}})

    def test_migrations_and_compatibility(self):
        profiles = [sdk.host_profile(self.data, name) for name in sdk.PROFILE_LABELS]
        _, index = native_guides.reference(self.data, profiles)
        for category, size, count, addition in (("guides", 89, 53, "ADD_TO_CLOCK_TIME"),
                                                 ("framework", 44, 34, "game.clock.add")):
            rows = index[category]
            self.assertEqual(len(rows), size)
            available = {r["name"] for r in rows if "clock-v1" in r["profiles"]}
            previous = {r["name"] for r in rows if "canvas-v6" in r["profiles"]}
            self.assertEqual(len(available), count)
            self.assertEqual(available, previous | {addition})
            row, = [r for r in rows if r["name"] == addition]
            self.assertEqual(row["profiles"], ["clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
            self.assertIsNone(row["discovery"])
            self.assertFalse(native_guides.discoverable(row, "clock-v1"))
        markdown, raw = build.compatibility(self.data)
        self.assertIn("docs/guides/clock.md", markdown)
        self.assertIn("| Canvas v6 | Pursuit v1 | Clock v1 |", markdown)
        row = json.loads(raw)["operations"]["World.advance"]
        self.assertEqual(row, {"profiles": ["clock-v1", "notices-v1", "textures-v1", "symbols-v1"], "permissions": ["world.time"]})

    def test_editor_targets(self):
        examples = verify_editors.LUA_EXAMPLES
        self.assertEqual(verify_editors.lua_profiles(examples["hourglass"]), ("clock-v1", "notices-v1", "textures-v1", "symbols-v1"))
        self.assertEqual(verify_editors.lua_profiles(examples["truce"]), ("pursuit-v1",))
        self.assertEqual(verify_editors.lua_profiles(examples["compass"]), ("canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"))
        self.assertEqual(len(examples) + len(verify_editors.EXAMPLES), 21)

    def test_all_packages(self):
        packages = sorted((ROOT / "examples").glob("*/manifest.json"))
        self.assertEqual(len(packages), 21)
        for manifest in packages:
            name = manifest.parent.name
            with self.subTest(package=name):
                errors = sdk.check_package(manifest.parent, self.data, self.target)
                self.assertEqual(bool(errors), name in ("truce", "beacon", "base-menu"), errors)

    def test_hourglass(self):
        folder = ROOT / "examples/hourglass"
        report = sdk.inspect_package(folder, self.data)
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["package"]["entry"], "main.lua")
        self.assertEqual([name for name, errors in report["profiles"].items() if not errors], ["clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
        self.assertIn("world.time", report["permissions"]["declared"])
        self.assertEqual(report["permissions"]["missing"], [])
        self.assertIn("World.advance", {row["operation"] for row in report["calls"]})
        source = (folder / "main.lua").read_text(encoding="utf-8")
        self.assertEqual(lua_contract.check(source, self.ref), [])
        fixture = simulate.load_fixture(ROOT / "fixtures/hourglass.json", report["permissions"]["declared"])
        self.assertTrue(any("clock" in step.get("snapshot", {}).get("world", {}) for step in fixture["steps"]))

    def test_generated_context(self):
        files = build.outputs(self.data)
        context = files["llms-clock.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", context, re.M), self.target["operations"])
        self.assertIn((ROOT / "docs/guides/clock.md").read_text().strip(), context)
        self.assertIn("`seconds` 1 to 86400 inclusive", context)
        self.assertEqual(len(re.findall(r"^## examples/[^/]+/manifest\.json$", context, re.M)), 18)
        self.assertIn("examples/hourglass/main.lua", context)
        self.assertIn("examples/hourglass/manifest.json", context)
        self.assertIn("examples/compass/main.lua", context)
        self.assertNotIn("examples/truce/", context)
        for parent in ("llms-canvas-v6.txt", "llms-pursuit.txt"):
            self.assertNotIn("examples/hourglass/", files[parent])
            self.assertNotIn("### World.advance\n", files[parent])
        self.assertIn("llms-clock.txt", files["llms.txt"])
        self.assertIn("spec/clock-v1.json", files["llms.txt"])
        self.assertIn("Clock v1 operation allowlist", files["llms-full.txt"])
