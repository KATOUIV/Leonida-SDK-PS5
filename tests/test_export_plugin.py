"""Static packaging checks. No plugin code is executed."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from hashlib import sha256
from unittest.mock import patch
import json
from pathlib import Path
import shlex
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import export_plugin as plugin


class ExportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.dest = self.root/"out"

    def run_export(self, sample="legend", **kw):
        args = dict(name="Test", profile="symbols-v1", allow=["graphics.draw"])
        return plugin.export(ROOT/"samples"/sample, self.dest, **{**args, **kw})

    def test_plan_is_static_and_predicts_export(self):
        for folder,profile,stem,ext in [
                ("samples/legend","symbols-v1","Legend",".luau"),
                ("samples/atlas-game","symbols-v1","Atlas",".lua"),
                ("examples/speedometer","hud-v1","Speed",".luau"),
                ("examples/settings","settings-v1","Trip",".lua")]:
            with self.subTest(package=folder):
                package = ROOT/folder
                target = self.root/stem
                args = dict(name=stem,profile=profile)
                with patch.object(plugin,"receipt",side_effect=AssertionError("unexpected grant")), \
                     patch.object(plugin,"write_new_directory",side_effect=AssertionError("unexpected output")):
                    info = plugin.plan(package,**args)
                self.assertEqual(info["script"],stem+ext)
                self.assertIsNone(info["vmUsedBytes"])
                self.assertTrue(info["fits"])
                self.assertEqual(info["overBytes"],0)
                self.assertEqual(info["remainingBytes"]+info["scriptBytes"],info["limitBytes"])
                declared = json.loads((package/"manifest.json").read_text())["permissions"]
                self.assertEqual(info["permissions"]["declared"],sorted(declared))
                built = plugin.export(package,target,allow=declared,**args)
                self.assertEqual(info["receiptRequired"],stem+ext+".grant" in built["files"])
                self.assertEqual(built["files"][stem+ext],
                                 dict(bytes=info["scriptBytes"],sha256=info["scriptSha256"]))

    def test_plan_requires_no_permissions_or_destination(self):
        args=[str(ROOT/"samples/legend"),"--profile","symbols-v1","--name","Legend","--plan"]
        for extra in (["--out",str(self.dest)],["--verify",str(self.dest)],["--allow","graphics.draw"]):
            with redirect_stderr(StringIO()),self.assertRaises(SystemExit) as failure:
                plugin.main(args+extra)
            self.assertEqual(failure.exception.code,2)
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(plugin.main(args),0)
        self.assertEqual(json.loads(output.getvalue())["action"],"plan")
        self.assertFalse(self.dest.exists())

    def test_oversize_plan_reports_exact_gap_and_cannot_export(self):
        folder = self.root/"mod"
        folder.mkdir()
        (folder/"manifest.json").write_text(json.dumps(dict(id="org.test.large",entry="main.lua",
            version="0.1.0",sdk="0.1.0",permissions=[],name="Large",author="SDK")))
        src=folder/"main.lua"
        src.write_text("--"+"x"*50000+"\n")
        args=[str(folder),"--profile","hud-v1","--name","Large"]
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(plugin.main(args+["--plan"]),1)
        result=json.loads(output.getvalue())
        self.assertFalse(result["fits"])
        self.assertGreater(result["overBytes"],0)
        self.assertEqual(result["remainingBytes"],0)
        self.assertEqual(result["scriptBytes"]-result["limitBytes"],result["overBytes"])
        with self.assertRaisesRegex(ValueError,"export limit"):
            plugin.export(folder,self.dest,name="Large",profile="hud-v1",allow=[])
        self.assertFalse(self.dest.exists())

    def test_quick_starts_use_one_profile_through_verification(self):
        # Parse published instructions as data. Never execute commands from docs.
        starts = [("docs/guides/create.md", "../HelloPanel", "hud-v1", "HelloPanel"),
                  ("docs/guides/export.md", "../Pad", "symbols-v1", "Pad")]
        for doc,package,profile,stem in starts:
            with self.subTest(doc=doc, package=package):
                commands = [shlex.split(line) for line in (ROOT/doc).read_text().splitlines()
                            if line.strip().startswith("python3 tools/") and package in line.split()]
                for args in commands:
                    self.assertIn("--profile", args)
                    self.assertEqual(args[args.index("--profile")+1],profile)
                exports = [args for args in commands if args[1]=="tools/export_plugin.py"]
                self.assertEqual(len(exports),3)
                for args,action in zip(exports,("--plan","--out","--verify")):
                    self.assertIn(action,args)
                    self.assertEqual(args[args.index("--name")+1],stem)
                    self.assertEqual(args.count("--allow"),int(action!="--plan"))
                    if action!="--plan":
                        self.assertEqual(args[args.index("--allow")+1],"graphics.draw")
                        self.assertEqual(args[args.index(action)+1],"../"+stem+"-export")

    def test_notice_follows_settings_header(self):
        plugin.export(ROOT/"examples/settings",self.dest,name="Trip",profile="symbols-v1",
                      allow=["storage.read","storage.write"])
        prefix = "-- LeonidaSDK Canvas v2\n-- Settings v1 org.example.settings\n"
        self.assertTrue((self.dest/"Trip.lua").read_text().startswith(prefix+plugin.SDK_NOTICE))

    def test_exact_bytes_and_review(self):
        result = self.run_export()
        script = self.dest/"Test.luau"
        data = script.read_bytes()
        self.assertTrue(data.startswith(b"-- LeonidaSDK Canvas v2\n"))
        self.assertIn(b"L.Draw.button", data)
        self.assertNotIn(str(ROOT).encode(),data)
        mask = (1 << 5).to_bytes(4,"little")
        record = self.dest/"Test.luau.grant"
        self.assertEqual(record.read_bytes(), mask+sha256(mask+data).digest())
        self.assertEqual(result["files"], self.run_export(verify=True)["files"])
        with self.assertRaises(FileExistsError):
            self.run_export()
        for path in (script,record):
            saved = path.read_bytes()
            path.write_bytes(bytes(len(saved)))
            with self.assertRaises(ValueError):
                self.run_export(verify=True)
            path.write_bytes(saved)
        (self.dest/"unknown").touch()
        with self.assertRaises(ValueError):
            self.run_export(verify=True)

    def test_atlas_reproducible_across_permission_order(self):
        grants = ["player.read","graphics.draw","graphics.assets","world.read","input.read","blip.write"]
        a = self.run_export("atlas-game", allow=grants)
        b = self.run_export("atlas-game", allow=grants[::-1],verify=True)
        self.assertEqual(a["files"], b["files"])
        source = (self.dest/"Test.lua").read_text()
        self.assertIn("assets/dial.png",source)
        self.assertIn("N.SET_BLIP_SPRITE",source)
        self.assertNotIn("sim_world.lua",source)

    def test_no_implicit_access(self):
        for bad in ([],["graphics.draw"]*2,["graphics.draw","player.read"],["unknown"]):
            with self.assertRaises(ValueError):
                self.run_export(allow=bad)
        for name in ("../outside","NUL","abc.lua","", "a"*52):
            with self.assertRaises(ValueError):
                self.run_export(name=name)
        with self.assertRaises(ValueError):
            self.run_export(profile="pursuit-v1")
        self.assertFalse(self.dest.exists())

    def test_package_boundaries(self):
        folder = self.root/"mod"
        folder.mkdir()
        (folder/"manifest.json").write_text(json.dumps(dict(id="org.test.sample",entry="main.lua",
            version="0.1.0",sdk="0.1.0",permissions=[],name="Test",author="SDK")))
        (folder/"main.lua").write_text('local L = require("@leonida/sdk")\nerror("must never run")\n')
        args = dict(name="Test",allow=[],profile="hud-v1")
        with self.assertRaises(ValueError):
            plugin.export(folder,folder/"target",**args)
        plugin.export(folder,self.dest,**args)
        self.assertEqual([p.name for p in self.dest.iterdir()],["Test.lua"])
        self.assertIn("must never run",(self.dest/"Test.lua").read_text())
        other = self.root/"other"
        other.symlink_to(self.dest, target_is_directory=True)
        with self.assertRaises(ValueError):
            plugin.export(folder,other,verify=True,**args)

    def test_time_requires_distinct_review(self):
        self.assertNotEqual(plugin.receipt(b"x",["world.time"],[]),
                            plugin.receipt(b"x",["world.time"],["World.advance"]))
        with self.assertRaises(ValueError):
            plugin.receipt(b"x",["unknown"],[])


if __name__ == "__main__":
    unittest.main()
