"""Static public projection and source adapter checks."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import directory as catalog
import sdk

class DirectoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = catalog.read_registry()
        cls.target = catalog.host_profile(cls.data, "notices-v1")

    def test_blips(self):
        rows = catalog.directory("blips",self.data,self.target)
        self.assertEqual([x["id"] for x in rows],[f"blip.{i:04d}" for i in range(1,1610)])
        self.assertTrue(all(set(r)=={"id","label","kind","background"} for r in rows))
        self.assertEqual(sum(r["label"] is None for r in rows),402)
        self.assertEqual(next(catalog.select(rows,["STORE","gun","blip.0001"]))["id"],"blip.0001")

    def test_natives(self):
        raw = catalog.load(catalog.ROOT/"spec/native-directory.json")
        self.assertEqual([x["id"] for x in raw],[f"native.{i:04d}" for i in range(1,6830)])
        self.assertTrue(all(set(x)=={"id","name","namespace","confirmed"} for x in raw))
        self.assertEqual(sum(x["confirmed"] for x in raw),5641)
        self.assertEqual(len({x["name"] for x in raw if x["name"]}),6825)
        rows = catalog.directory("natives",self.data,self.target)
        bound = [row for row in rows if row["status"]=="adapter"]
        self.assertEqual(len(bound),51)
        self.assertTrue(all(r["confirmed"] for r in bound))
        self.assertEqual(sum(r["status"]!="reference" for r in rows),89)
        self.assertEqual(next(catalog.select(rows,["set_entity_health"]))["status"],"guide")
        self.assertEqual(next(catalog.select(rows,["GET_ENTITY_SPEED"]))["permissions"],["vehicle.read"])

    def test_local_workflow_permissions(self):
        entries = catalog.adapters(self.data, self.target)
        for name,expected in [("GET_ENTITY_TYPE",["entity.read","ped.read","player.read"]),
                              ("GET_DRIVER_OF_VEHICLE",["player.read","vehicle.read"]),
                              ("GET_PED_MAX_HEALTH",["ped.read","player.read"]),
                              ("_GET_ACTIVE_WAYPOINT_COORDS",["world.read"])]:
            self.assertEqual(entries[name]["workflowPermissions"],expected)
        for luau in [True,False]:
            code = catalog.module(entries,list(entries),luau)
            self.assertEqual(code.count('if select("#", ...) > 0 then return extra('),len(entries))
            self.assertIn("value.maxHealth",code)

    def test_new_adapter_signatures_and_dependencies(self):
        entries = catalog.adapters(self.data, self.target)
        def signature(name, params, result):
            self.assertEqual(entries[name]["signature"],f"{name}({params}) -> {result}, Error?")
        signature("IS_PED_IN_VEHICLE","ped:PedRef, vehicle:VehicleRef","boolean")
        signature("IS_PLAYER_WANTED_LEVEL_GREATER","level:integer","boolean?")
        signature("IS_CONTROL_RELEASED","button:PadButton","boolean")
        signature("IS_CONTROL_JUST_RELEASED","button:PadButton","boolean")
        signature("SET_SCRIPT_GFX_DRAW_ORDER","index:integer","void")
        signature("_BLIP_SET_STYLE","marker:Lease, style:BlipStyle","Task<boolean>")
        signature("_VECTOR_DISTANCE","a:Vec3, b:Vec3","number")
        signature("_VECTOR_DOT","a:Vec3, b:Vec3","number")
        signature("_VECTOR_NORMALIZE","v:Vec3","Vec3")
        code = catalog.module(entries,list(entries),True)
        self.assertIn("return L.Input.released(button, true)",code)
        self.assertIn("return L.Input.released(button)",code)
        self.assertNotIn("L.void",code)
        self.assertIn("SET_SCRIPT_GFX_DRAW_ORDER(index: number, ...: never): (nil, L.Error?)",code)
        self.assertEqual(entries["SET_SCRIPT_GFX_DRAW_ORDER"]["phases"],["draw"])
        self.assertEqual(entries["IS_CONTROL_RELEASED"]["phases"],["tick"])
        member = entries["IS_PED_IN_VEHICLE"]
        self.assertEqual(member["permissions"],["entity.read","ped.read","vehicle.read"])
        required = ["entity.read","ped.read","player.read","vehicle.read"]
        self.assertEqual(member["workflowPermissions"],required)
        for omit in required:
            partial = [cap for cap in required if cap != omit]
            try:
                selected = catalog._permission_names(entries,self.target,partial)
            except ValueError as exc:
                self.assertIn("no complete adapter workflow",str(exc))
            else:
                self.assertNotIn("IS_PED_IN_VEHICLE",selected)
        self.assertIn("IS_PED_IN_VEHICLE",catalog._permission_names(entries,self.target,required))

    def test_profiles(self):
        for profile in catalog.PROFILE_LABELS:
            target = catalog.host_profile(self.data, profile)
            entries = catalog.adapters(self.data,target)
            self.assertTrue(all(s["operation"] in target["operations"] for s in entries.values()))
            self.assertEqual("ADD_TO_CLOCK_TIME" in entries, "World.advance" in target["operations"])
            for luau in [False, True]:
                source = catalog.module(entries, list(entries), luau)
                self.assertEqual(source.count("function N."),len(entries))
                self.assertNotIn("L.Native",source)
            for names in [[], ["GET_GAME_TIMER"]*2, ["native.0001"], ["SET_PED_CAN_RAGDOLL"]]:
                with self.assertRaises(ValueError):
                    catalog.module(entries,names,False)

    def cli(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = catalog.main(list(map(str, args)))
        self.assertEqual(code, status, err.getvalue())
        if status:
            self.assertEqual(out.getvalue(), "")
            self.assertTrue(err.getvalue())
            return err.getvalue()
        self.assertEqual(err.getvalue(), "")
        return json.loads(out.getvalue())

    def test_inline_block_and_module_fit_their_targets(self):
        import export_plugin
        with tempfile.TemporaryDirectory() as temp:
            for profile in catalog.PROFILE_LABELS:
                target = catalog.host_profile(self.data, profile)
                inline = catalog.generation(target)["inline"]
                self.assertEqual(inline,profile in ("hud-v1","story-v1"))
                entries = catalog.adapters(self.data,target)
                requested = sorted({cap for item in entries.values() for cap in item["workflowPermissions"]})
                for language in ("lua","luau"):
                    folder = Path(temp)/profile/language
                    folder.mkdir(parents=True)
                    entry = folder/("main."+language)
                    script = catalog.module(entries,list(entries),language=="luau",inline=inline)
                    if inline:
                        entry.write_text(script + "return N\n")
                    else:
                        (folder/"scripts").mkdir()
                        (folder/"scripts"/("natives."+language)).write_text(script)
                        entry.write_text('return require("./scripts/natives")\n')
                    (folder/"manifest.json").write_text(json.dumps(dict(id="org.example.package",
                        name="Test",author="SDK",sdk="0.1.0",version="0.1.0",entry=entry.name,permissions=requested)))
                    with self.subTest(profile=profile,language=language):
                        report = sdk.inspect_package(folder,self.data,target)
                        self.assertEqual(report["errors"]+report["warnings"],[])
                        self.assertEqual(report["permissions"]["missing"],[])
                        if profile in export_plugin.PROFILES:
                            self.assertTrue(export_plugin.plan(folder,name="Test",profile=profile)["fits"])

    def test_single_file_output_keeps_the_entry_open(self):
        with tempfile.TemporaryDirectory() as temp:
            for language in ("lua","luau"):
                path = Path(temp)/("block."+language)
                args = ["natives","--name","GET_GAME_TIMER","--profile","hud-v1","--inline",path]
                result = self.cli(*args)
                self.assertEqual(list(result),["GET_GAME_TIMER"])
                text = path.read_text()
                self.assertIn("local N = (function()",text)
                self.assertTrue(text.endswith("end)()\n"))
                self.assertNotIn('require("./scripts/',text)
                self.cli(*args,status=1)
                self.assertEqual(text,path.read_text())

    def test_generated_marker_helpers_bind_the_issuer(self):
        entries = catalog.adapters(self.data,self.target)
        for name,method in [("DOES_BLIP_EXIST","active"),("REMOVE_BLIP","release")]:
            self.assertEqual(entries[name]["params"],{"lease":"Lease"})
            for dialect in (False,True):
                text = catalog.module(entries,[name],dialect)
                self.assertIn(f'L.Lease.{method}(lease, "Blip")',text)
        for sample in ("atlas","atlas-game"):
            import re
            source=(catalog.ROOT/"samples"/sample/"scripts/natives.lua").read_text()
            names=re.findall(r"^function N\.(\w+)\(",source,re.M)
            self.assertEqual(source,catalog.module(entries,names,False))

    def test_permission_selection_checks_whole_workflows(self):
        target = catalog.host_profile(self.data, "symbols-v1")
        entries = catalog.adapters(self.data, target)
        with tempfile.TemporaryDirectory() as root:
            for language in ("lua", "luau"):
                folder = Path(root)/language
                filename = folder/"scripts"/("natives."+language)
                result = self.cli("natives", "--module", filename, "--profile", "symbols-v1",
                                  "--with-permission", "vehicle.read", "--with-permission", "player.read")
                self.assertEqual(len(result), 16)
                for name in ("GET_GAME_TIMER", "GET_ENTITY_SPEED", "GET_DRIVER_OF_VEHICLE", "PLAYER_PED_ID"):
                    self.assertIn(name, result)
                for name in ("SET_VEHICLE_FIXED", "GET_PED_MAX_HEALTH", "GET_ENTITY_TYPE", "SET_PLAYER_INVINCIBLE"):
                    self.assertNotIn(name, result)
                self.assertEqual(result["GET_DRIVER_OF_VEHICLE"]["workflowPermissions"],
                                 ["player.read", "vehicle.read"])
                self.assertEqual(result["GET_DRIVER_OF_VEHICLE"]["permissions"], ["vehicle.read"])
                self.assertEqual(list(result), sorted(result))
                self.assertEqual(filename.read_text(), catalog.module(entries,list(result),language=="luau"))
                manifest = dict(id="org.example.vehicle", name="Vehicle", author="SDK", version="0.1.0",
                                sdk="0.1.0", entry="main."+language, permissions=["player.read","vehicle.read"])
                (folder/"manifest.json").write_text(json.dumps(manifest))
                (folder/manifest["entry"]).write_text('return require("./scripts/natives")')
                self.assertEqual(sdk.check_package(folder, self.data, target), [])
                original = filename.read_bytes()
                self.cli("natives","--module",filename,"--with-permission","world.read",status=1)
                self.assertEqual(filename.read_bytes(),original)

    def test_filters_never_grant_missing_dependencies(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/"clock.lua"
            result = self.cli("natives", "--profile", "symbols-v1", "--with-permission", "world.read",
                              "--with-permission", "graphics.draw", "--with-permission", "vehicle.read",
                              "--module",path)
            self.assertEqual(set(result), {"GET_CLOCK_HOURS","GET_CLOCK_MINUTES","GET_CLOCK_SECONDS",
                                           "IS_WAYPOINT_ACTIVE","_GET_ACTIVE_WAYPOINT_COORDS","GET_GAME_TIMER",
                                           "_VECTOR_DISTANCE","_VECTOR_DOT","_VECTOR_NORMALIZE",
                                           "SET_SCRIPT_GFX_DRAW_ORDER"})
            self.assertNotIn("L.Vehicle.speed", path.read_text())
            self.assertNotIn("L.World.advance", path.read_text())
            # The named API remains available for individual adapters and permission-free helpers.
            named = self.cli("natives", "--module", Path(root)/"timer.lua", "--name", "GET_GAME_TIMER")
            self.assertEqual(named, {"GET_GAME_TIMER":result["GET_GAME_TIMER"]})

    def test_complete_selection_is_explicit_and_profile_scoped(self):
        with tempfile.TemporaryDirectory() as root:
            for key in catalog.PROFILE_LABELS:
                target = catalog.host_profile(self.data,key)
                entries = catalog.adapters(self.data,target)
                flags = [value for cap in reversed(target["permissions"]) for value in ("--with-permission",cap)]
                path = Path(root)/(key+".lua")
                with self.subTest(profile=key):
                    result = self.cli("natives","--profile",key,"--module",path,*flags)
                    self.assertEqual(result,entries)
                    self.assertEqual(path.read_text(),catalog.module(entries,list(entries),False))

    def test_reject_ambiguous_or_unusable_filters_before_creating_output(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/"absent"/"natives.lua"
            output = ["--module",path]
            read = ["--with-permission","player.read"]
            for args in (
                ["natives",*output],
                ["natives",*read],
                ["blips",*output,*read],
                ["natives","GET_PLAYER",*output,*read],
                ["natives",*output,*read,"--adapters"],
                ["natives",*output,*read,"--name","PLAYER_PED_ID"],
                ["natives",*output,*read,*read],
                ["natives",*output,*read,"--with-permission","player.raed"],
                ["natives",*output,*read,"--with-permission","*"],
                ["natives",*output,"--with-permission","graphics.assets"],
                ["natives",*output,"--with-permission","ped.read"],
                ["natives","--profile","notices-v1",*output,*read,"--with-permission","graphics.assets"],
                ["natives","--module",path.with_suffix(".txt"),*read],
            ):
                with self.subTest(args=args):
                    self.cli(*args,status=1)
                    self.assertFalse(path.parent.exists())
            message = self.cli("natives",*output,"--with-permission","vehicle.read",status=1)
            self.assertIn("--with-permission player.read",message)
            self.assertFalse(path.parent.exists())

    def test_permission_module_does_not_follow_output_links(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root)
            output = folder/"natives.lua"
            other = folder/"target.lua"
            output.symlink_to(other)
            self.cli("natives","--module",output,"--with-permission","world.read",status=1)
            self.assertFalse(other.exists())
            (folder/"linked").symlink_to(folder,target_is_directory=True)
            self.cli("natives","--module",folder/"linked/target.lua","--with-permission","world.read",status=1)
            self.assertFalse(other.exists())

    def test_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root, contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            path = Path(root)/"scripts/natives.luau"
            args = ["natives","--name","GET_CLOCK_HOURS","--module",str(path)]
            self.assertEqual(catalog.main(args),0)
            written = path.read_text()
            self.assertIn("value.hour",written)
            self.assertEqual(catalog.main(args+["--name","GET_ENTITY_SPEED"]),1)
            self.assertEqual(written,path.read_text())

if __name__ == "__main__":
    unittest.main()
