"""Static checks for Pursuit v1 and its inherited editor and migration surface."""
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


ADDED = {"Player.clearPursuit", "Player.limitWanted"}


class PursuitProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sdk.read_registry()
        cls.base = sdk.canvas_v6_profile(cls.data)
        cls.target = sdk.pursuit_profile(cls.data)
        cls.ref = sdk.profile_reference(cls.data, cls.target)

    def test_strict_extension(self):
        target = self.target
        self.assertEqual(target["name"], "pursuit-v1")
        self.assertEqual(sdk.PROFILE_LABELS[target["name"]], "Pursuit v1")
        self.assertEqual(sdk.PURSUIT_PROFILES, ("pursuit-v1",))
        self.assertEqual(target["status"], "experimental")
        self.assertIs(target["liveVerified"], False)
        self.assertEqual(target["operations"], sorted(set(self.base["operations"]) | ADDED))
        self.assertEqual(len(target["operations"]), 111)
        self.assertEqual(target["permissions"], sorted(self.base["permissions"] + ["player.wanted"]))
        self.assertEqual(len(target["permissions"]), 18)
        self.assertEqual(target["limits"], self.base["limits"])
        for name in sdk.PROFILE_LABELS:
            if name != "pursuit-v1":
                with self.subTest(previous=name):
                    previous = sdk.host_profile(self.data, name)
                    self.assertTrue(ADDED.isdisjoint(previous["operations"]))
                    self.assertNotIn("player.wanted", previous["permissions"])
                    self.assertFalse(simulate.configuration(self.data, previous).get("pursuit"))

    def test_reject_drift(self):
        for change in (
            dict(operations=self.base["operations"], permissions=self.base["permissions"]),
            dict(operations=sorted(self.base["operations"] + ["Player.clearPursuit"])),
            dict(permissions=self.base["permissions"]),
            dict(limits=dict(self.target["limits"], drawCommands=73)),
            dict(ranges={}), dict(ranges={"Player.limitWanted": {"maximum": [0, 7]}}),
            dict(ranges={"Player.limitWanted": {"maximum": [False, 6]}}),
            dict(liveVerified=True),
        ):
            def load(path):
                return dict(self.target, **change) if path.stem == "pursuit-v1" else json.loads(path.read_text())
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=load), self.assertRaises(ValueError):
                sdk.pursuit_profile(self.data)

    def test_configuration(self):
        base = simulate.configuration(self.data, self.base)
        cfg = simulate.configuration(self.data, self.target)
        self.assertEqual(cfg["hostProfile"], "pursuit-v1")
        for flag in ("pursuit", "rotation", "paths", "canvas", "layout", "panelClip", "restricted"):
            self.assertIs(cfg[flag], True, flag)
        for key in ("limits", "types", "catalog", "aliases"):
            self.assertEqual(cfg[key], base[key], key)
        self.assertEqual(len(cfg["aliases"]), 31)
        self.assertEqual(sorted(cfg["registry"]), self.target["operations"])
        self.assertEqual({k: v for k, v in cfg["registry"].items() if k not in ADDED}, base["registry"])
        for key in ADDED:
            row = cfg["registry"][key]
            self.assertEqual(row["permissions"], ["player.wanted"])
            self.assertEqual(row["phases"], ["tick"])
            self.assertEqual(row["params"], ["integer"] if key == "Player.limitWanted" else [])

    def test_reference_and_grants(self):
        clear = sdk.explain(self.ref, "Player.clearPursuit")
        limit = sdk.explain(self.ref, "Player.limitWanted")
        self.assertEqual(clear["signature"], "clearPursuit() -> Task<boolean>")
        self.assertEqual(limit["signature"], "limitWanted(maximum:integer) -> Task<Lease>")
        self.assertEqual(limit["ranges"], {"maximum": [0, 6]})
        self.assertEqual(self.data["operations"]["Player.limitWanted"]["ranges"], {})
        self.assertIn("Existing stars remain", limit["doc"])
        self.assertIn("current maximum", limit["doc"])
        for op in (clear, limit):
            self.assertTrue({"DENIED", "NOT_READY", "CONFLICT"} <= set(op["errors"]))
            self.assertIn("snapshot.player.mission", op["doc"])
        calls = "L.Player.clearPursuit()\nL.Player.limitWanted(2)"
        self.assertEqual(sdk.check_source(calls, self.ref, {"player.read"}), [
            "1: Player.clearPursuit requires player.wanted", "2: Player.limitWanted requires player.wanted"])
        self.assertEqual(sdk.check_source(calls, self.ref, {"player.wanted"}), [])

    def test_literal_limits_and_phases(self):
        for arg in ("0", "6", "level", "-1", "7", "2.5", "false"):
            with self.subTest(arg=arg):
                source = f"L.Events.onTick(function() L.Player.limitWanted({arg}) end)"
                issues = lua_contract.check(source, self.ref)
                expected = [] if arg in ("0", "6", "level") else ["ArgumentError"]
                self.assertEqual([row["kind"] for row in issues], expected)
        for phase in ("Start", "Tick", "Draw", "Stop"):
            source = f"L.Events.on{phase}(function() L.Player.clearPursuit() L.Player.limitWanted(3) end)"
            issues = lua_contract.check(source, self.ref)
            self.assertEqual([row["kind"] for row in issues], [] if phase == "Tick" else ["PhaseError"] * 2)

    def test_fixture_distinguishes_absent_and_false_mission(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "scenario.json"
            def load(player):
                steps = [dict(op="start"), dict(op="tick", time=1, snapshot=dict(player=player)), dict(op="stop")]
                path.write_text(json.dumps(dict(steps=steps)))
                return simulate.load_fixture(path, [])["steps"][1]["snapshot"]["player"]

            for player in ({}, {"mission": False}, {"mission": True}, {"wanted": 5, "maxWanted": 1}):
                self.assertEqual(load(player), player)
            for key in ("mission", "ordinaryPursuit"):
                for flag in (1, 0, "false", {}, []):
                    with self.subTest(flag=flag), self.assertRaisesRegex(ValueError, key):
                        load({key: flag})
            for key in ("pursuitId", "limitRevision"):
                for bad in (True, 0, -1, 1.2, 2147483648, "1"):
                    with self.subTest(value=bad), self.assertRaisesRegex(ValueError, key):
                        load({key: bad})

    def test_migration_gains_do_not_create_native_aliases(self):
        profiles = [sdk.host_profile(self.data, name) for name in sdk.PROFILE_LABELS]
        _, index = native_guides.reference(self.data, profiles)
        for category, size, count, additions in (
            ("guides", 89, 54, {"CLEAR_PLAYER_WANTED_LEVEL", "SET_MAX_WANTED_LEVEL"}),
            ("framework", 44, 35, {"game.player.clearWanted", "game.player.setMaxWanted"}),
        ):
            rows = index[category]
            self.assertEqual(len(rows), size)
            available = {r["name"] for r in rows if "pursuit-v1" in r["profiles"]}
            previous = {r["name"] for r in rows if "canvas-v6" in r["profiles"]}
            self.assertEqual(len(available), count)
            self.assertEqual(available, previous | additions)
            for row in rows:
                if row["name"] in additions:
                    self.assertEqual(row["profiles"], ["pursuit-v1"])
                    self.assertIsNone(row["discovery"])
                    self.assertFalse(native_guides.discoverable(row, "pursuit-v1"))

    def test_all_packages(self):
        packages = sorted(p for p in (ROOT / "examples").glob("*/manifest.json") if p.parent.name not in ("hourglass", "beacon", "base-menu"))
        self.assertEqual(len(packages), 18)
        for manifest in packages:
            with self.subTest(package=manifest.parent.name):
                self.assertEqual(sdk.check_package(manifest.parent, self.data, self.target), [])
                if manifest.parent.name != "truce":
                    self.assertEqual(sdk.check_package(manifest.parent, self.data, self.base), [])

    def test_truce(self):
        folder = ROOT / "examples/truce"
        report = sdk.inspect_package(folder, self.data)
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["package"]["entry"], "main.lua")
        self.assertEqual([name for name, errors in report["profiles"].items() if not errors], ["pursuit-v1"])
        self.assertEqual(report["permissions"]["declared"], ["graphics.draw", "input.read", "player.read", "player.wanted"])
        self.assertEqual(report["permissions"]["observed"], report["permissions"]["declared"])
        self.assertTrue(ADDED <= {row["operation"] for row in report["calls"]})
        source = (folder / "main.lua").read_text(encoding="utf-8")
        self.assertEqual(lua_contract.check(source, self.ref), [])
        fixture = simulate.load_fixture(ROOT / "fixtures/truce.json", report["permissions"]["declared"])
        players = [step.get("snapshot", {}).get("player") for step in fixture["steps"]]
        self.assertTrue(any(isinstance(p, dict) and p.get("mission") is False for p in players))

    def test_matrix(self):
        markdown, raw = build.compatibility(self.data)
        self.assertIn("docs/guides/pursuit.md", markdown)
        self.assertIn("| Canvas v6 | Pursuit v1 |", markdown)
        matrix = json.loads(raw)["operations"]
        for key in ADDED:
            self.assertEqual(matrix[key]["profiles"], ["pursuit-v1"])
            self.assertEqual(matrix[key]["permissions"], ["player.wanted"])

    def test_generated_context(self):
        files = build.outputs(self.data)
        context = files["llms-pursuit.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", context, re.M), self.target["operations"])
        self.assertIn((ROOT / "docs/guides/pursuit.md").read_text().strip(), context)
        self.assertIn("`maximum` 0 to 6 inclusive", context)
        for name, count in (("llms-pursuit.txt", 18), ("llms-canvas-v6.txt", 17)):
            self.assertEqual(len(re.findall(r"^## examples/[^/]+/manifest\.json$", files[name], re.M)), count)
        self.assertNotIn("examples/hourglass/", context)
        self.assertIn("examples/truce/main.lua", context)
        self.assertIn("examples/truce/manifest.json", context)
        self.assertNotIn("examples/truce/", files["llms-canvas-v6.txt"])
        self.assertIn("examples/compass/main.lua", context)
        self.assertIn("examples/pulse/main.luau", context)
        for alias, info in simulate.configuration(self.data, self.base)["aliases"].items():
            self.assertIn(f"- {alias} → {info['operation']} · ", context)
        for key in ADDED:
            self.assertNotIn("### " + key + "\n", files["llms-canvas-v6.txt"])
        self.assertIn("llms-pursuit.txt", files["llms.txt"])
        self.assertIn("spec/pursuit-v1.json", files["llms.txt"])
        self.assertIn("Pursuit v1 operation allowlist", files["llms-full.txt"])
