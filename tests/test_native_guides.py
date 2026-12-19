"""Static migration reports, discovery boundaries and offline documentation."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import native_guides as guides
import sdk
import simulate


class Migration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=sdk.read_registry()
        cls.profiles=[sdk.host_profile(cls.data,k) for k in sdk.PROFILE_LABELS]
        cls.guides=guides.read_guides(cls.data)

    def cli(self, *args, profile="canvas-v4"):
        output=StringIO()
        with redirect_stdout(output):
            self.assertEqual(sdk.main([*map(str,args),"--profile",profile]),0)
        return json.loads(output.getvalue())

    def test_native_search_and_generation_boundaries(self):
        def lookup(term):
            return self.cli("native",term,profile="symbols-v1")["directory"]
        row, = lookup("native.2425")["entries"]
        self.assertEqual(row["name"],"GET_ENTITY_SPEED")
        self.assertEqual(set(row["generate"]),{"lua","luau"})
        for name,status in [("GET_VEHICLE_CLASS","guide"),("IS_PED_ON_ANY_BIKE","reference")]:
            row, = lookup(name)["entries"]
            self.assertEqual(row["status"],status)
            self.assertNotIn("generate",row)
        partial = lookup("GET_")
        self.assertTrue(partial["truncated"])
        self.assertEqual(len(partial["entries"]),50)

    def test_native_output_matches_profile_file_limit(self):
        import directory
        for profile in self.profiles:
            key = profile["name"]
            with self.subTest(profile=key):
                report = self.cli("native","entity::get_entity_speed()",profile=key)
                row, = report["directory"]["entries"]
                self.assertEqual(row["name"],"GET_ENTITY_SPEED")
                self.assertEqual(len(report["matches"]),1)
                inline = profile["limits"]["sourceFiles"] == 1
                self.assertEqual(row["placement"],"inline" if inline else "module")
                for lang,cmd in row["generate"].items():
                    self.assertIn("--profile "+key,cmd)
                    output = "--inline ../MyMod-natives." if inline else "--module ../MyMod/scripts/natives."
                    self.assertTrue(cmd.endswith(output+lang))
        rows=directory.directory("natives",self.data,self.profiles[-1])
        for term in ("ENTITY.GET_ENTITY_SPEED","ENTITY::GET_ENTITY_SPEED()","entity:get_entity_speed"):
            self.assertEqual([r["name"] for r in directory.select(rows,[term])],["GET_ENTITY_SPEED"])
        for bad in ("()","GET_ENTITY_SPEED(car)","GET_ENTITY_SPEED()()"):
            with self.assertRaises(ValueError):
                guides.search_term(bad)

    def test_scoped_results(self):
        for profile in self.profiles:
            key=profile["name"]
            ref=sdk.profile_reference(self.data,profile)
            aliases=simulate.configuration(self.data,profile).get("aliases",{})
            for name,row in self.guides.items():
                with self.subTest(target=key,name=name):
                    detail=guides.describe(row,ref,profile)
                    expected=[x for x in [*row["needs"],row["operation"]] if x not in profile["operations"]]
                    self.assertEqual(detail["missing"],expected)
                    self.assertEqual(detail["discovery"],name in aliases)
                    if expected:
                        self.assertNotIn("steps",detail)
                        self.assertNotIn("permissions",detail)
                    else:
                        self.assertEqual(detail["steps"][-1]["limits"],ref["operations"][row["operation"]]["doc"])
                        self.assertTrue(set(detail["permissions"])<=set(profile["permissions"]))

    def test_lookup(self):
        match,=self.cli("native","entity::get_entity_speed")["matches"]
        self.assertEqual([s["operation"] for s in match["steps"]],["Player.vehicle","Vehicle.speed"])
        self.assertEqual(match["permissions"],["player.read","vehicle.read"])
        self.assertTrue(match["discovery"])
        self.assertEqual(len(self.cli("native","World.clock")["matches"]),3)
        match,=self.cli("native","SET_ENTITY_HEALTH")["matches"]
        self.assertIn("UNSUPPORTED",match["steps"][0]["limits"])
        self.assertFalse(match["discovery"])
        self.assertEqual(self.cli("native","not_a_registered_name")["matches"],[])

    def test_analog_workflow_is_not_a_discovery_alias(self):
        old, = self.cli("native", "GET_CONTROL_NORMAL", profile="controls-v1")["matches"]
        new, = self.cli("native", "GET_CONTROL_NORMAL", profile="analog-v1")["matches"]
        self.assertEqual(old["missing"], ["Input.stick"])
        self.assertEqual(new["missing"], [])
        self.assertEqual(new["operation"], "Input.stick")
        self.assertEqual(new["permissions"], ["input.read"])
        self.assertFalse(new["discovery"])

    def test_rider_lookup(self):
        for name, operation in (("IS_PED_RAGDOLL", "Ped.isRagdoll"), ("GET_SEAT_PED_IS_USING", "Ped.seat")):
            with self.subTest(name=name):
                old, = self.cli("native", name, profile="canvas-v5")["matches"]
                new, = self.cli("native", name, profile="rider-v1")["matches"]
                self.assertIn(operation, old["missing"])
                self.assertFalse(old["discovery"])
                self.assertEqual(new["missing"], [])
                self.assertEqual(new["operation"], operation)
                self.assertEqual(new["needs"], ["Player.ped"])
                self.assertEqual(new["permissions"], ["ped.read", "player.read"])
                self.assertTrue(new["discovery"])

    def test_source_is_inert_and_report_redacted(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/"source.lua"
            raw=(b'\xef\xbb\xbf-- GET_GAME_TIMER()\nENTITY.GET_ENTITY_SPEED(car)\n'
                 b'WRONG.GET_ENTITY_SPEED("dummy_literal_735")\nUNLISTED_HELPER("test")\n'
                 b'GET_ENTITY_SPEED(car)\nGET_ENTITY_HEALTH(ped)\n'
                 b'game.player.ped():heal()\nui.unlisted()\n')
            src.write_bytes(raw)
            result=self.cli("migrate",src,"--framework","gta6")
            self.assertEqual(src.read_bytes(),raw)
            self.assertEqual(result["unknownLines"],[4])
            self.assertEqual(result["namespaceMismatchLines"],[3])
            self.assertEqual(result["frameworkUnknownLines"],[8])
            self.assertEqual(result["frameworkCandidates"],3)
            self.assertEqual(result["matches"][0]["lines"],[2,5])
            self.assertEqual(result["matches"][1]["missing"],["Player.vitals"])
            self.assertEqual(result["suggestedPermissions"],["player.health","player.read","vehicle.read"])
            for fragment in ("UNLISTED_HELPER","WRONG","dummy_literal_735","ui.unlisted",str(src)):
                self.assertNotIn(fragment,json.dumps(result))
            self.assertNotIn("framework",self.cli("migrate",src))

    def test_refuse_non_source_and_invalid_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            (base/"link.lua").symlink_to(base/"bad.lua")
            for name,raw in (("bad.lua",bytes([255])),("wrong.txt",b""),("large.luau",b"x"*(1048576+1)),
                             ("link.lua",None),("bad.luau",b"--[[unterminated")):
                path=base/name
                if raw is not None:
                    path.write_bytes(raw)
                with self.subTest(name=name),redirect_stderr(StringIO()),self.assertRaises(SystemExit):
                    self.cli("migrate",path)

    def test_schema_rejections(self):
        rows=list(self.guides.values())
        for change in (dict(name="BAD_0XDEADBEEF"),dict(extra="unsupported"),
                       dict(namespace=""),dict(operation="Missing.method"),dict(needs=["Unknown.call"]),
                       dict(discovery="unknown"),dict(discovery="controls-v1"),dict(discovery="analog-v1"),dict(discovery="canvas-v5"),dict(discovery="canvas-v6"),
                       dict(discovery="pursuit-v1"),dict(discovery="clock-v1"),dict(discovery="notices-v1"),dict(discovery="textures-v1"),dict(discovery="symbols-v1"),
                       dict(guidance="file:///not-allowed")):
            with self.subTest(change=change),patch.object(guides,"load",return_value=[dict(rows[0],**change)]):
                with self.assertRaises(ValueError):
                    guides.read_guides(self.data)
        for bad in (rows[::-1],rows[:1]*2,[]):
            with patch.object(guides,"load",return_value=bad),self.assertRaises(ValueError):
                guides.read_guides(self.data)

    def test_index_and_explorer_agree(self):
        text,index=guides.reference(self.data,self.profiles)
        self.assertEqual(index,sdk.load(ROOT/"api/migration.json"))
        page=(ROOT/"api/explorer.html").read_text()
        self.assertEqual(json.loads(page.split('id="migration">')[1].split('</script>')[0]),index)
        self.assertEqual(len(index["guides"]),89)
        self.assertEqual(len(index["framework"]),44)
        self.assertEqual(sum("canvas-v4" in r["profiles"] for r in index["guides"]),35)
        self.assertEqual(sum("status-v1" in r["profiles"] for r in index["guides"]),49)
        self.assertEqual(sum("status-v1" in r["profiles"] for r in index["framework"]),33)
        for table in ("guides", "framework"):
            for row in index[table]:
                self.assertEqual("controls-v1" in row["profiles"], "status-v1" in row["profiles"], row["name"])
                expected = "controls-v1" in row["profiles"] or row["name"] == "GET_CONTROL_NORMAL"
                self.assertEqual("analog-v1" in row["profiles"], expected, row["name"])
                self.assertEqual("canvas-v5" in row["profiles"], expected, row["name"])
                rider = row["name"] in ("IS_PED_RAGDOLL", "GET_SEAT_PED_IS_USING")
                self.assertEqual("rider-v1" in row["profiles"], expected or rider, row["name"])
                self.assertEqual("canvas-v6" in row["profiles"], expected or rider, row["name"])
                pursuit = row["operation"] in ("Player.clearPursuit", "Player.limitWanted")
                self.assertEqual("pursuit-v1" in row["profiles"], expected or rider or pursuit, row["name"])
                clock = row["operation"] == "World.advance"
                self.assertEqual("clock-v1" in row["profiles"], expected or rider or clock, row["name"])
                self.assertEqual("symbols-v1" in row["profiles"], expected or rider or clock, row["name"])
                self.assertEqual("textures-v1" in row["profiles"], expected or rider or clock, row["name"])
                self.assertEqual("notices-v1" in row["profiles"], expected or rider or clock, row["name"])
                if rider:
                    self.assertEqual(row["profiles"], ["rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
                    self.assertEqual(row["discovery"], "rider-v1")
        aliases=simulate.configuration(self.data,sdk.status_profile(self.data))["aliases"]
        self.assertEqual(len(aliases),29)
        self.assertIn("GET_ENTITY_HEALTH",aliases)
        self.assertFalse(any(r["discovery"] for r in index["framework"]))
        self.assertNotIn("0x",text)
        self.assertNotIn("__MIGRATION__",page)
