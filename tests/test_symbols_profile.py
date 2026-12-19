"""Static checks for game symbols, separate from the optional Canvas drawing module."""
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


ADDED = ("Draw.blip", "Draw.button")


class SymbolsProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sdk.read_registry()
        cls.base = sdk.textures_profile(cls.data)
        cls.target = sdk.symbols_profile(cls.data)
        cls.ref = sdk.profile_reference(cls.data, cls.target)

    def test_exact_extension(self):
        target = self.target
        self.assertEqual(len(self.data["operations"]), 221)
        self.assertEqual(len(sdk.PROFILE_LABELS), 20)
        self.assertEqual(sdk.SYMBOLS_PROFILES, ("symbols-v1",))
        self.assertEqual(sdk.PROFILE_LABELS[target["name"]], "Symbols v1")
        self.assertEqual((target["status"], target["liveVerified"]), ("experimental", False))
        self.assertEqual((len(target["operations"]), len(target["permissions"])), (119, 19))
        self.assertEqual(target["operations"], sorted([*self.base["operations"], *ADDED]))
        for field in ("permissions", "limits", "ranges", "alsoRequires"):
            self.assertEqual(target[field], self.base[field])
        for name in sdk.PROFILE_LABELS:
            if name != "symbols-v1":
                previous = sdk.host_profile(self.data, name)
                self.assertTrue(set(ADDED).isdisjoint(previous["operations"]))

    def test_reject_drift(self):
        for change in (dict(operations=self.base["operations"]), dict(permissions=[]),
                       dict(alsoRequires={}), dict(ranges={}), dict(liveVerified=True),
                       dict(limits=dict(self.target["limits"], drawCommands=73))):
            def load(path):
                return dict(self.target, **change) if path.stem == "symbols-v1" else json.loads(path.read_text())
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=load), self.assertRaises(ValueError):
                sdk.symbols_profile(self.data)

    def test_registry_and_static_contract(self):
        for name, first in (("Draw.button", {"button":"PadButton"}), ("Draw.blip", {"sprite":"string"})):
            op = self.ref["operations"][name]
            self.assertEqual(op["params"], dict(first, center="Vec2", size="number"))
            self.assertEqual(op["returns"], "void")
            self.assertEqual(op["phases"], ["draw"])
            self.assertEqual(op["permissions"], ["graphics.draw"])
            self.assertEqual(op["errors"], ["INVALID_ARGUMENT", "UNSUPPORTED", "LIMIT"])
            self.assertEqual(op["ranges"], {"size":[8,256]})
            value = "cross" if name == "Draw.button" else "blip.1160"
            for size in (7.99,8,24.5,256,256.01):
                call = f'L.{name}("{value}", {{x=210, y=130}}, {size})'
                code = f"L.Events.onDraw(function() {call} end)"
                issues = [i["kind"] for i in lua_contract.check(code, self.ref)]
                self.assertEqual(issues, [] if 8 <= size <= 256 else ["ArgumentError"])
            self.assertEqual(lua_contract.check(call, self.ref)[0]["kind"], "PhaseError")
        code = 'L.Events.onDraw(function() L.Draw.button("Cross", {x=20,y=20}, 32) end)'
        self.assertEqual(lua_contract.check(code, self.ref)[0]["kind"], "ArgumentError")

    def test_blip_kinds_use_exact_id_positions(self):
        directory = json.loads((ROOT / "spec/blips.json").read_text())
        self.assertEqual({row["id"] for row in directory}, {f"blip.{i:04d}" for i in range(1,1610)})
        bits = simulate.blip_kinds()
        self.assertEqual((len(bits), bits.count("1"), bits.count("0")), (1609,1555,54))
        for row in directory:
            self.assertEqual(bits[int(row["id"][5:])-1], "1" if row["kind"] == "static" else "0")
        with patch.object(simulate, "load", return_value=directory[::-1]):
            self.assertEqual(simulate.blip_kinds(), bits)
        for rows in (directory[:-1], [directory[1], *directory[1:]], [None, *directory[1:]],
                     *([dict(directory[0], id=bad), *directory[1:]] for bad in
                       ("blip.0000", "blip.1610", "blip.1", "blip.000１", "blip/0001")),
                     [dict(directory[0], kind="other"), *directory[1:]]):
            with patch.object(simulate, "load", return_value=rows), self.assertRaises(ValueError):
                simulate.blip_kinds()

    def test_config_excludes_kinds_from_older_profiles(self):
        cfg = simulate.configuration(self.data, self.target)
        draft = simulate.configuration(self.data)
        self.assertEqual(cfg["hostProfile"], "symbols-v1")
        self.assertIs(cfg["gameSymbols"], True)
        self.assertIs(cfg["textures"], True)
        self.assertEqual(cfg["blipKinds"], simulate.blip_kinds())
        self.assertEqual(draft["blipKinds"], cfg["blipKinds"])
        self.assertNotIn("gameSymbols", draft)
        self.assertEqual(cfg["aliases"], simulate.configuration(self.data,self.base)["aliases"])
        self.assertEqual(len(cfg["aliases"]),31)
        with patch.object(simulate, "blip_kinds", side_effect=AssertionError("unexpected directory read")):
            for name in sdk.PROFILE_LABELS:
                if name != "symbols-v1":
                    previous = simulate.configuration(self.data, sdk.host_profile(self.data,name))
                    self.assertNotIn("gameSymbols", previous)
                    self.assertNotIn("blipKinds", previous)

    def test_guide_package_and_inheritance(self):
        guide = (ROOT / "docs/guides/game-symbols.md").read_text()
        source = re.search(r"```lua\n(.*?)\n```", guide, re.S)[1]
        self.assertEqual(lua_contract.check(source, self.ref), [])
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            for ext in ("lua","luau"):
                path = root / ext
                path.mkdir()
                entry = "main."+ext
                (path/entry).write_text(source)
                m = dict(entry=entry,id="org.example.legend",name="Legend",author="SDK",
                         sdk="0.1.0",version="0.1.0",permissions=["graphics.draw"])
                (path/"manifest.json").write_text(json.dumps(m))
                report = sdk.inspect_package(path,self.data)
                self.assertFalse(report["errors"])
                self.assertEqual([k for k, errors in report["profiles"].items() if not errors], ["symbols-v1"])
                self.assertEqual(report["permissions"]["observed"],["graphics.draw"])
                m["permissions"] = []
                (path/"manifest.json").write_text(json.dumps(m))
                self.assertIn("graphics.draw"," ".join(sdk.check_package(path,self.data,self.target)))
        for manifest in (ROOT / "examples").glob("*/manifest.json"):
            errors = sdk.check_package(manifest.parent, self.data, self.target)
            self.assertEqual(bool(errors), manifest.parent.name == "truce", errors)

    def test_authoring_and_migration(self):
        files = build.outputs(self.data)
        text = files["llms-symbols.txt"]
        self.assertIn((ROOT/"docs/guides/game-symbols.md").read_text().strip(), text)
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", text, re.M), self.target["operations"])
        self.assertEqual(len(re.findall(r"^## examples/[^/]+/manifest\.json$", text, re.M)), 20)
        self.assertIn("## examples/base-menu/main.luau", text)
        self.assertIn("llms-symbols.txt", files["llms.txt"])
        self.assertIn("spec/symbols-v1.json",files["llms.txt"])
        self.assertIn("docs/guides/game-symbols.md",files["api/compatibility.md"])
        matrix = json.loads(files["api/compatibility.json"])["operations"]
        for name in ADDED:
            self.assertNotIn("### "+name,files["llms-textures.txt"])
            self.assertEqual(matrix[name],dict(profiles=["symbols-v1"], permissions=["graphics.draw"]))
        targets = [sdk.host_profile(self.data,key) for key in sdk.PROFILE_LABELS]
        _, index = native_guides.reference(self.data, targets)
        for table in ("guides", "framework"):
            self.assertTrue(all(("symbols-v1" in row["profiles"]) == ("textures-v1" in row["profiles"])
                                for row in index[table]))
