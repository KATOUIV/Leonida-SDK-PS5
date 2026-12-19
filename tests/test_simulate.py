"""Discovery runs static checks only. Explicit CLI mode runs reviewed local module probes."""

import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import simulate


class Driver(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.package = self.folder / "counter"
        shutil.copytree(ROOT / "examples/settings", self.package)
        self.fixture = self.folder / "scenario.json"
        self.data = simulate.read_registry()
        self.manifest = simulate.load(self.package / "manifest.json")
        self.grants = self.manifest["permissions"]

    def scenario(self, value):
        self.fixture.write_text(json.dumps(value), encoding="utf-8")
        return simulate.load_fixture(self.fixture, self.grants)

    @patch.object(simulate, "_invoke")
    def test_trust_and_preflight_are_mandatory(self, invoke):
        for trusted in (False, None, "true", 1):
            with self.assertRaisesRegex(ValueError, "trusted"):
                simulate.run(self.package, self.fixture, "unused", trusted=trusted)
        for seconds in (0, -1, 31, float("nan")):
            with self.assertRaisesRegex(ValueError, "timeout"):
                simulate.run(self.package, self.fixture, "unused", trusted=True, timeout=seconds)
        (self.package / "main.lua").write_text("L.Unknown.method()", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unknown operation"):
            simulate.run(self.package, self.fixture, "unused", trusted=True)
        (self.package / "manifest.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "required"):
            simulate.run(self.package, self.fixture, "unused", trusted=True)
        invoke.assert_not_called()

    def test_shipped_fixtures(self):
        for name in ("settings", "speedometer", "waypoint"):
            folder = ROOT / "examples" / name
            manifest = simulate.load(folder / "manifest.json")
            for case in (name, "default"):
                with self.subTest(name=name, case=case):
                    fixture = simulate.load_fixture(ROOT / "fixtures" / (case + ".json"), manifest["permissions"])
                    self.assertEqual(fixture["steps"][0]["op"], "start")
                    self.assertEqual(fixture["steps"][-1]["op"], "stop")

    def test_status_samples(self):
        def case(player):
            return self.scenario({"steps":[{"op":"start"},
                {"op":"tick","time":0,"snapshot":{"player":player}},{"op":"stop"}]})
        for value in (True, [], "hero", {"health":True}, {"maxHealth":0}, {"wanted":-1},
                      {"maxWanted":7}, {"health":0.5}, {"health":121,"maxHealth":120}):
            with self.subTest(player=value),self.assertRaisesRegex(ValueError, "player"):
                case(value)
        for value in (False, {"health":0}, {"maxHealth":90}, {"wanted":6,"maxWanted":0}):
            self.assertTrue(case(value))

    def test_fixture_shape(self):
        start, stop = {"op": "start"}, {"op": "stop"}
        tick = {"op": "tick", "time": 10}
        for invalid in (
            {}, [], {"steps": [stop, start]}, {"steps": [start, stop], "grants": ["vehicle.read"]},
            {"steps": [start, stop], "grants": [self.grants[0]] * 2},
            {"steps": [start, stop], "store": {"bad/key": 3}},
            {"steps": [start, stop], "store": {"bad": None}},
            {"steps": [start, stop], "store": {"big": "z" * 65536}},
            {"steps": [start] + [tick] * simulate.STEP_LIMIT + [stop]},
        ):
            with self.assertRaises(ValueError):
                self.scenario(invalid)
        for step in ({"op": "grants", "grants": ["example.unknown"]}, {"op": "tick"},
                     {"op": "tick", "time": -1}, {"op": "tick", "time": True},
                     {"op": "tick", "time": 10, "snapshot": []}, {"op": "start"},
                     {"op": "stop"}, {"op": "run"}, {"op": "reload", "path": "foo"},
                     {"op": "draw", "time": 20, "width": 0, "height": 720},
                     {"op": "draw", "time": 9, "width": 1280, "height": 720}):
            with self.subTest(step=step), self.assertRaises(ValueError):
                self.scenario({"steps": [start, tick, step, stop]})
        valid = self.scenario({"grants": [], "steps": [start, tick, stop]})
        self.assertEqual(valid["steps"][1]["snapshot"], {})
        self.assertEqual(valid["grants"], [])

    def test_fixture_byte_limit_and_duplicate_fields(self):
        for raw in (b" " * (simulate.FIXTURE_LIMIT + 1),
                    b'{"steps":[{"op":"start","op":"start"},{"op":"stop"}]}'):
            self.fixture.write_bytes(raw)
            with self.assertRaises(ValueError):
                simulate.load_fixture(self.fixture, [])

    def test_literal_encoder(self):
        self.assertEqual(simulate.lua({"end": [1, False, "é"]}), '{["end"]={1,false,"é"}}')
        self.assertEqual(simulate.lua('"\n\0\\0'), '"\\034\\010\\000\\0920"')
        for bad in (None, float("nan"), float("inf"), 2**53, {1: "not a string"}):
            with self.assertRaises(ValueError):
                simulate.lua(bad)

    def test_registry_projection(self):
        cfg = simulate.configuration(self.data)
        self.assertEqual(cfg["limits"], self.data["profile"]["limits"])
        self.assertEqual(cfg["types"], self.data["types"])
        self.assertEqual(cfg["registry"]["Vehicle.speed"]["params"], ["VehicleRef"])
        self.assertIn("input.read", cfg["registry"]["Input.focus"]["permissions"])

    @patch.object(simulate, "chunk", side_effect=lambda name: f"-- {name}\n")
    def test_bootstrap(self, unused):
        scripts = self.package / "scripts" / "ui"
        scripts.mkdir(parents=True)
        (scripts / "badge.lua").write_text("return true", encoding="utf-8")
        fixture = self.scenario({"grants": [], "steps": [{"op": "start"}, {"op": "stop"}]})
        src = simulate.bootstrap(self.package, self.manifest, self.data, fixture)
        self.assertIn('["scripts/ui/badge.lua"]=function(require)\nreturn true\nend,', src)
        self.assertIn('["grants"]={}', src)
        self.assertNotIn(str(self.package), src)
        order = ["core.lua", "graphics.lua", "sim_world.lua", "gameplay.lua", "simulator.lua"]
        positions = [src.index("-- " + name) for name in order]
        self.assertEqual(positions, sorted(positions))

    def test_asset_metadata(self):
        png = self.folder / "test.png"
        png.write_bytes(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR\0\0\0\x20\0\0\0\x40\x08\x06")
        self.assertEqual(simulate._asset_metadata(png), dict(kind="png", bytes=26, width=32, height=64))
        png.write_bytes(b"bad")
        with self.assertRaises(ValueError):
            simulate._asset_metadata(png)

    @patch.object(simulate, "bootstrap", return_value="-- test")
    @patch.object(simulate, "_invoke")
    def test_output_contract(self, invoke, unused):
        expected = dict(id=self.manifest["id"], language="lua", frames=[], events=[],
                        store={}, supported=[], state="stopped")
        invoke.return_value = json.dumps(dict(expected,stepsSha256="ignored"))
        scenario=simulate.load(simulate.DEFAULT_FIXTURE)
        for step in scenario["steps"]:
            if step["op"]=="tick": step.setdefault("snapshot",{})
        digest=hashlib.sha256(json.dumps(scenario["steps"],sort_keys=True,separators=(",",":")).encode()).hexdigest()
        observed=simulate.run(self.package, simulate.DEFAULT_FIXTURE, "unused", trusted=True)
        self.assertEqual(observed, dict(expected,stepsSha256=digest))
        scenario["store"]={"counter":1}
        self.fixture.write_text(json.dumps(scenario,sort_keys=True,indent=3),encoding="utf-8")
        self.assertEqual(simulate.run(self.package,self.fixture,"unused",trusted=True),observed)
        scenario["steps"][1]["snapshot"]["player"]["position"]["x"]=1
        self.fixture.write_text(json.dumps(scenario),encoding="utf-8")
        self.assertNotEqual(simulate.run(self.package,self.fixture,"unused",trusted=True)["stepsSha256"],digest)
        self.assertFalse(invoke.call_args.args[1].exists())
        for raw in ("{}", "stray output", json.dumps(dict(expected, id="org.example.other"))):
            invoke.return_value = raw
            with self.assertRaises(ValueError):
                simulate.run(self.package, simulate.DEFAULT_FIXTURE, "unused", trusted=True)

    @patch.object(simulate, "run")
    def test_fault_preserves_the_trace(self, run):
        from contextlib import redirect_stderr
        import io
        run.return_value = {"events": [{"kind": "fault", "data": {"phase": "tick", "message": "test"}}]}
        output = self.folder / "result.json"
        with redirect_stderr(io.StringIO()) as errors:
            status = simulate.main([str(self.package), "--interpreter", "unused", "--trusted", "--out", str(output)])
        self.assertEqual(status, 3)
        self.assertEqual(simulate.load(output), run.return_value)
        self.assertIn("Script fault in tick", errors.getvalue())


def module_probe(language, interpreter):
    """Explicit opt-in integration checks for the reviewed source below and the local runtime."""
    class Imports(unittest.TestCase):
        def setUp(self):
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            self.root = Path(tmp.name)
            self.scripts = self.root / "scripts" / "ui"
            self.scripts.mkdir(parents=True)
            self.entry = self.root / ("main." + language)
            manifest = dict(id="org.example.preview", name="Preview test", author="SDK tests", version="1.0.0",
                            sdk="0.1.0", entry=self.entry.name, permissions=[])
            (self.root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            self.badge = self.scripts / ("badge." + language)
            self.theme = self.scripts / ("theme." + language)
            self.entry.write_text('local a = require("./scripts/ui/badge")\n'
                                  'assert(a == require("./scripts/ui/badge"))\n'
                                  'assert(a.color == "blue")', encoding="utf-8")

        def preview(self):
            result = simulate.run(self.root, simulate.DEFAULT_FIXTURE, interpreter, trusted=True)
            return [e["data"]["message"] for e in result["events"] if e["kind"] == "fault"]

        def test_relative_import_and_cache(self):
            self.badge.write_text('return {color = require("./theme")}', encoding="utf-8")
            self.theme.write_text('return "blue"', encoding="utf-8")
            self.assertEqual(self.preview(), [])

        def test_draw_accounting(self):
            manifest = self.root / "manifest.json"
            manifest.write_text(json.dumps(dict(simulate.load(manifest),permissions=["graphics.draw"])))
            self.entry.write_text("""
local L=require("@leonida/sdk")
local area=L.Math.rect(10,20,80,40)
local color=L.Color.hex("#FFAA33")
L.Events.onDraw(function()
    L.Draw.rect(area,color)
    L.Draw.clip(L.Math.rect(0,0,0,0))
    for i=1,70 do L.Draw.rect(area,color) end
    L.Draw.outline(area,color)
    L.Draw.rect(area,color)
    L.Draw.text("a\\nb",L.Math.vec2(10,30),color,{size=12})
    L.Draw.rect(area,color)
    local u=L.Graphics.usage()
    assert(u.commands==72 and u.rejectedCalls==nil)
end)
""", encoding="utf-8")
            draw = dict(op="draw", time=1, width=1920, height=1080)
            steps = [dict(op="start"),dict(op="tick",time=0),draw,dict(op="suspend"),draw,
                     dict(op="resume"),dict(op="tick",time=1),draw,dict(op="stop")]
            with tempfile.TemporaryDirectory() as folder:
                fixture = Path(folder)/"hud.json"
                fixture.write_text(json.dumps(dict(steps=steps)))
                result = simulate.run(self.root,fixture,interpreter,trusted=True,target="status-v1")
            self.assertFalse(any(e["kind"]=="fault" for e in result["events"]))
            first,paused,resumed=result["frames"]
            self.assertEqual(first["hud"],resumed["hud"])
            self.assertEqual(len(first["commands"]),1)
            stats=first["hud"]
            self.assertEqual((stats["charged"],stats["culled"],stats["points"]),(72,71,288))
            self.assertEqual((stats["rejectedCalls"],stats["rejectedCommands"]),(3,7))
            self.assertEqual(stats["firstReject"],dict(operation="Draw.outline",resource="commands",
                                                       charged=71,commands=4,points=16,glyphs=0))
            self.assertTrue(all(v==0 for v in paused["hud"].values()))

        def test_missing_import(self):
            self.assertIn("unknown local module", self.preview()[0])

        def test_circular_import(self):
            self.badge.write_text('return require("./theme")', encoding="utf-8")
            self.theme.write_text('return require("./badge")', encoding="utf-8")
            self.assertIn("circular import", self.preview()[0])

        def test_parent_path(self):
            self.badge.write_text('return require("../theme")', encoding="utf-8")
            self.assertIn("expected a relative module", self.preview()[0])
            self.badge.write_text('return require("./../theme")', encoding="utf-8")
            self.assertIn("invalid module path", self.preview()[0])

        def test_no_return(self):
            self.badge.write_text('local value = 42', encoding="utf-8")
            self.assertIn("module must return a value", self.preview()[0])

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Imports)
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Optional reviewed module tests", allow_abbrev=False)
    parser.add_argument("--trusted", action="store_true", required=True, help="I trust the test code and CLI")
    parser.add_argument("--language", choices=["lua", "luau"], required=True)
    parser.add_argument("--interpreter", required=True)
    args = parser.parse_args()
    raise SystemExit(module_probe(args.language, args.interpreter))
