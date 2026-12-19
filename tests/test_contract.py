"""Pure Python validation. No scripts from a package are executed."""
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from registry import read_registry, load, signature, validate_types, unique
from build import outputs
from manifest import validate, validate_package, compatible
from sdk import PROFILE_LABELS, explain, check_source, check_package

DATA=read_registry()
CAPS=set(DATA["capabilities"])

class Contract(unittest.TestCase):
    def test_profile_and_example_guides(self):
        roadmap=(ROOT/"docs/design/delivery.md").read_text(encoding="utf-8")
        self.assertIn(f"{len(PROFILE_LABELS)} experimental profiles", roadmap)
        for label in PROFILE_LABELS.values():
            self.assertIn(f"[{label}](../guides/", roadmap)
        packages=sorted((ROOT/"examples").glob("*/manifest.json"))
        index=(ROOT/"examples/README.md").read_text(encoding="utf-8")
        self.assertIn(f"{len(packages)} examples", index)
        self.assertIn(f"[{len(packages)} examples](examples/README.md)",
                      (ROOT/"README.md").read_text(encoding="utf-8"))
        for manifest in packages:
            self.assertIn(f"]({manifest.parent.name}/{load(manifest)['entry']})", index)

    def test_graphics_scalar_validators_match_registry(self):
        # The runtime handles these three records directly on each draw.
        for name,keys,kind in (("Color","r g b a","integer"),("Vec2","x y","number"),
                               ("Rect","x y width height","number")):
            with self.subTest(name=name):
                record=DATA["types"][name]
                self.assertEqual(record["kind"],"record")
                self.assertEqual(record["fields"],dict.fromkeys(keys.split(),kind))

    def test_examples(self):
        packages=sorted(p.parent for p in (ROOT/"examples").glob("*/manifest.json"))
        self.assertGreaterEqual(len(packages),3)
        for folder in packages:
            with self.subTest(package=folder.name):
                self.assertEqual([],check_package(folder,DATA))

    def test_all_fixtures(self):
        for kind in ("positive","negative"):
            fixtures=list((ROOT/"tests/fixtures/packages"/kind).glob("*.json"))
            self.assertTrue(fixtures)
            for path in fixtures:
                with self.subTest(fixture=path.name):
                    errors=validate(load(path),CAPS)
                    self.assertEqual(kind=="positive", not errors,errors)

    def test_compatibility(self):
        for want,host,expected in [("0.1.0","0.1.1",True), ("0.1.0","0.2.0",False),
                                   ("1.10.0","1.9.9",False), ("1.2.3","1.10.0",True),
                                   ("1.0.0","2.0.0",False)]:
            self.assertEqual(compatible(want,host),expected)

    def test_typo_and_grants(self):
        text = """-- L.Not.call()
        local example = "L.Mock.run()"
        --[=[ L.Bad.run() ]=]
        L.Vehicle.speed(car)
        L.Vehicle.fly(car)
        L.Debug:log('hi')"""
        errors=check_source(text,DATA,[])
        self.assertEqual(3,len(errors))
        self.assertIn("vehicle.read",errors[0])
        self.assertIn("Vehicle.fly",errors[1])
        self.assertIn("dot",errors[2])
        self.assertEqual([],check_source("L.Vehicle.speed(car)",DATA,["vehicle.read"]))
        self.assertEqual(1,len(check_source("L.Input.focus()",DATA,["input.focus"])))

    def test_constrained_phases(self):
        self.assertTrue(DATA["operations"])
        for path,op in DATA["operations"].items():
            self.assertEqual(op["status"],"proposed")
            if op["returns"].startswith("Task<"):
                self.assertFalse(set(op["phases"]) & {"draw","stop"},path)
            if path.startswith("Draw."):
                self.assertEqual(["draw"],op["phases"])
        self.assertEqual(CAPS,{cap for o in DATA["operations"].values() for cap in o["permissions"]})

    def test_diagnostics(self):
        for text in ["bad(a:Missing) -> string", "bad(a:string?, b:string) -> string",
                     "bad(a:Vec2, a:Vec3) -> void", "bad(x:void) -> void",
                     "bad() -> Task<Unknown>", "end() -> string"]:
            with self.assertRaises(ValueError,msg=text):
                signature(text,"Mod",DATA["types"])
        with self.assertRaises(ValueError):
            json.loads('{"a":1,"a":2}',object_pairs_hook=unique)
        with self.assertRaises(ValueError):
            validate_types({"Loop":{"kind":"record","fields":{"next":"Loop?"},"doc":"invalid"}})

    def test_ai_lookup(self):
        result=explain(DATA,"Player.teleportToWaypoint")
        self.assertIn("Task",result["types"])
        self.assertEqual("not-shipped",result["runtime"])
        self.assertIn("TIMEOUT",result["failures"])
        self.assertIn("DENIED",result["failures"])
        self.assertEqual({"player.teleport"},set(result["grants"]))

    def test_generated_files(self):
        self.assertEqual(load(ROOT/"api/catalog.json"),DATA)
        for name,value in outputs(DATA).items():
            with self.subTest(output=name):
                self.assertEqual(value.encode(),(ROOT/name).read_bytes())
        page=(ROOT/"api/explorer.html").read_text()
        payload=page.split('id="catalog">')[1].split('</script>')[0]
        self.assertEqual(DATA,json.loads(payload))

    def test_explorer_logo_uses_inline_paths(self):
        # The previous CSS filter on the header image crashed Safari on file URLs.
        page=(ROOT/"api/explorer.html").read_text()
        header=page.split("<header>",1)[1].split("</header>",1)[0]
        self.assertIn('<svg class="mark"',header)
        self.assertIn('<path ',header)
        self.assertNotIn('<filter ',page)
        self.assertNotRegex(page.split("</style>",1)[0],r"filter\s*:\s*url\(")

    def test_explorer_examples_match_sources(self):
        page=(ROOT/"api/explorer.html").read_text()
        payload=json.loads(page.split('id="directory">')[1].split('</script>')[0])
        examples=payload["examples"]
        self.assertEqual(len(examples),21)
        expected={path for path in (ROOT/"tools/preview_files.txt").read_text().splitlines()
                  if path.startswith("examples/") and path.endswith((".lua",".luau",".json"))}
        actual=set()
        for project,files in examples.items():
            manifest=json.loads(files["manifest.json"])
            self.assertIn(manifest["entry"],files)
            for name,source in files.items():
                path=f"examples/{project}/{name}"
                self.assertIn(path,expected)
                self.assertEqual(source,(ROOT/path).read_text(encoding="utf-8"))
                actual.add(path)
        self.assertEqual(actual,expected)

    def test_explorer_reader_comparison(self):
        page=(ROOT/"api/explorer.html").read_text()
        counts=json.loads(page.split('id="reborn">')[1].split('</script>')[0])
        directory=json.loads(page.split('id="directory">')[1].split('</script>')[0])
        adapters=directory["profiles"]["symbols-v1"]["adapters"]
        self.assertEqual(set(counts), set(adapters))
        self.assertTrue(all(type(v) is int and 0 <= v <= 24 for v in counts.values()))
        self.assertEqual(sum(counts[n]!=len(a["params"]) for n,a in adapters.items()),20)
        self.assertTrue(all(n["confirmed"] for n in directory["natives"] if n["name"] in counts))
        self.assertNotIn("blipPreview(",page)
        self.assertNotIn('type="range"',page)

    def test_studio_hints(self):
        page=(ROOT/"api/explorer.html").read_text()
        directory=json.loads(page.split('id="directory">')[1].split('</script>')[0])
        counts=json.loads(page.split('id="reborn">')[1].split('</script>')[0])
        hints=directory["research"]
        self.assertEqual(hints,load(ROOT/"spec/studio-natives.json"))
        natives={n["id"]:n for n in directory["natives"] if n["confirmed"]}
        self.assertEqual(set(hints),set(natives))
        self.assertEqual(len(hints),5641)
        self.assertEqual(sum(len(h["p"]) for h in hints.values()),12080)
        types={"unknown","boolean","integer","number","Ped","Vehicle","Entity","Vec3","void"}
        aliases=[]
        for key,h in hints.items():
            self.assertFalse(set(h)-{"p","r","e","a"})
            self.assertIn(h["e"],{"candidate","tentative","unresolved"})
            self.assertIn(h["r"].removesuffix("?"),types)
            for name,kind in h["p"]:
                self.assertRegex(name,r"^[A-Za-z_]\w*$")
                self.assertIn(kind.removesuffix("?"),types)
            for alias in h.get("a",[]):
                self.assertRegex(alias,r"^_[A-Z][A-Z_0-9]+$")
                aliases.append(alias)
            label=natives[key]["name"]
            if label in counts:
                self.assertEqual(len(h["p"]),counts[label])
        self.assertEqual(len(aliases),8)
        self.assertEqual(len(set(aliases)),8)
        self.assertTrue(set(aliases).isdisjoint(n["name"] for n in directory["natives"]))

    def test_studio_is_self_contained(self):
        page=(ROOT/"api/explorer.html").read_text()
        for asset in ("studio-analysis.js","studio-workspace.js","studio-editor.js","studio.css"):
            self.assertTrue((ROOT/"tools"/asset).read_text().strip() in page,asset)
        self.assertIn("default-src 'none'",page)
        self.assertNotIn("<script src=",page)
        for text in ("How to use Script reader","Gauge.luau","Call graph","Migration report",
                     "Create a mod","Find a function","Read a script","Starter prompt","Script Reborn by James Reborn"):
            self.assertIn(text,page)

    def test_studio_first_mod_path(self):
        page=(ROOT/"api/explorer.html").read_text()
        guide=(ROOT/"docs/guides/start.md").read_text()
        readme=(ROOT/"README.md").read_text()
        for text in (page,guide,readme):
            self.assertNotIn("python3 tools/",text)
            self.assertNotIn("--profile ",text)
            for label in ("Create a mod","Skip","Save project","Open project","Export for PS5"):
                self.assertIn(label,text)
        for label in ("Code editor","Mod name","Version","Author","Description (optional)",
                      "Download PS5 ZIP","Install your mod","Edit a copy"):
            self.assertIn(label,page)

    def test_studio_export_templates(self):
        from export_plugin import assemble, PERMISSIONS
        from simulate import lua
        from sdk import host_profile
        page=(ROOT/"api/explorer.html").read_text()
        index=json.loads(page.split('id="directory">')[1].split('</script>')[0])
        export=index["export"]
        target=host_profile(DATA,"symbols-v1")
        self.assertEqual(export["permissions"],list(PERMISSIONS))
        self.assertEqual(export["allowed"],target["permissions"])
        for sample in ("settings","gauge"):
            root=ROOT/"examples"/sample
            manifest=load(root/"manifest.json")
            entry=manifest["entry"]
            grants=sorted(manifest["permissions"])
            expected=assemble(root,manifest,DATA,target,grants)
            template=export["templates"]["settings" if sample=="settings" else "standard"]
            fields=dict(MANIFEST=lua(manifest),GRANTS=lua(grants),ID=manifest["id"],
                        LANG=lua(entry.split(".")[-1]),ENTRY=lua(entry),
                        SOURCE=(root/entry).read_text(encoding="utf-8-sig"))
            actual=re.sub(r"%%PROJECT_([A-Z]+)%%",lambda m:fields[m.group(1)],template)
            self.assertTrue(actual.encode("utf-8")==expected,sample)

    def test_studio_copyable_code(self):
        from directory import module
        page=(ROOT/"api/explorer.html").read_text()
        index=json.loads(page.split('id="directory">')[1].split('</script>')[0])
        parts=index["snippets"]
        for key,p in index["profiles"].items():
            names=sorted(p["adapters"])
            for lang in ("lua","luau"):
                if not names:
                    continue
                actual=parts["headers"][lang]
                actual+="".join(parts["parts"][p["snippets"][name][lang]] for name in names)
                actual+="\n\n    return N\nend)()\n"
                self.assertTrue(actual==module(p["adapters"],names,lang=="luau",inline=True),key)

    def test_explorer_profiles(self):
        from directory import adapters
        from sdk import host_profile, profile_reference
        page=(ROOT/"api/explorer.html").read_text()
        index=json.loads(page.split('id="directory">')[1].split('</script>')[0])
        self.assertEqual(index["natives"],load(ROOT/"spec/native-directory.json"))
        self.assertEqual(index["blips"],load(ROOT/"spec/blips.json"))
        self.assertEqual(set(index["profiles"]),set(PROFILE_LABELS))
        for key,target in index["profiles"].items():
            profile=host_profile(DATA,key)
            expected=profile_reference(DATA,profile)
            self.assertEqual(target["names"],profile["operations"])
            self.assertEqual(target["adapters"],adapters(DATA,profile))
            for group in ("operations","types"):
                actual=DATA[group] | target["overrides"][group]
                for name,value in expected[group].items():
                    self.assertEqual(actual[name],value)

    def test_doc_links(self):
        for path in ROOT.rglob("*.md"):
            if ".git" in path.parts:
                continue
            for link in re.findall(r"\[[^]]+\]\(([^)]+)\)",path.read_text()):
                if link.startswith(("https://","http://","#","mailto:")):
                    continue
                target=(path.parent/link.split("#")[0]).resolve()
                self.assertTrue(target.is_relative_to(ROOT) and target.exists(),f"{path.name}: {link}")

    def test_docs_reference_real_calls(self):
        for path in (ROOT/"docs/design").glob("*.md"):
            for name in re.findall(r"\bL\.([A-Z]\w*\.[a-z]\w*)\s*\(",path.read_text()):
                self.assertTrue(name in DATA["operations"],f"{path.name}: {name}")

class Package(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)/"example"
        shutil.copytree(ROOT/"examples/waypoint",self.root)

    def test_duplicate_keys(self):
        path=self.root/"manifest.json"
        path.write_text('{"name":"ambiguous",'+path.read_text()[1:])
        self.assertIn("duplicate JSON key",validate_package(self.root,CAPS)[0])

    def test_unsupported_source(self):
        (self.root/"main.lua").write_bytes(b"\xff")
        self.assertTrue(validate_package(self.root,CAPS))
        (self.root/"main.lua").write_bytes(b" "*131073)
        self.assertTrue(validate_package(self.root,CAPS))

    def test_language_mismatch(self):
        (self.root/"scripts").mkdir()
        (self.root/"scripts/utils.lua").write_text("return {}")
        (self.root/"scripts/view.luau").write_text("return {}")
        self.assertTrue(validate_package(self.root,CAPS))

    def test_link(self):
        (self.root/"scripts").mkdir()
        link=self.root/"scripts/again.lua"
        try:
            link.symlink_to(self.root/"main.lua")
        except OSError:
            self.skipTest("symlinks unavailable")
        self.assertTrue(validate_package(self.root,CAPS))

if __name__=="__main__":
    unittest.main()
