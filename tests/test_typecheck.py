"""Package analyzer preflight and diagnostics. No external analyzer or mod runs here."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
import typecheck


class Typecheck(unittest.TestCase):
    def setUp(self):
        tree = tempfile.TemporaryDirectory()
        self.addCleanup(tree.cleanup)
        self.root = Path(tree.name).resolve()
        self.mod = self.root/"Author Example"
        self.mod.mkdir()
        self.entry = self.mod/"main.luau"
        self.manifest = dict(name="Author", id="org.example.author", author="SDK",
                             sdk="0.1.0", version="0.1.0", entry="main.luau", permissions=[])
        (self.mod/"manifest.json").write_text(json.dumps(self.manifest), encoding="utf-8")
        self.entry.write_text('local L = require("@leonida/sdk")\nerror("do not run")\n', encoding="utf-8")

    def test_strict_preflight_precedes_analyzer(self):
        for source, problem in (
            ("\ufeff-- header\r\n--!nocheck\r\nreturn 0", "main.luau:2"),
            ("--!nonstrict\nreturn 1", "nonstrict"),
            ('local dest = "./x"\nreturn require(dest)', "unresolved require"),
            ('return require("../outside")', "relative"),
            ('return require("./scripts/missing")', "missing module"),
            ('return L.Player.seat()', "player.read"),
        ):
            with self.subTest(problem=problem), patch.object(typecheck, "analyze") as analyzer:
                self.entry.write_bytes(source.encode("utf-8"))
                with self.assertRaisesRegex(ValueError, problem):
                    typecheck.check(self.mod, "rider-v1", sys.executable)
                analyzer.assert_not_called()

    def test_quoted_directive_and_inert_analyzer_cannot_silently_pass(self):
        self.entry.write_text('--!strict\nreturn "--!nocheck"\n', encoding="utf-8")
        with patch.object(typecheck, "analyze", return_value=[]) as analyzer:
            with self.assertRaisesRegex(ValueError, "typed SDK import"):
                typecheck.check(self.mod, "hud-v1", sys.executable)
            self.assertEqual(analyzer.call_count, 1)
        self.assertEqual(sorted(p.name for p in self.mod.iterdir()), ["main.luau","manifest.json"])

    def test_prepared_sources_and_alias(self):
        (self.mod/"scripts").mkdir()
        helper = self.mod/"scripts/unused.luau"
        helper.write_bytes(b'local L = require("@leonida/sdk")\r\nreturn L.SDK.version()\r\n')
        data = typecheck.sdk.read_registry()
        profile = typecheck.sdk.host_profile(data, "rider-v1")
        work = self.root/"staging"
        report, count = typecheck.prepare(work,self.mod,data,profile)
        self.assertEqual([f["path"] for f in report["files"]], ["main.luau","scripts/unused.luau"])
        for src in (self.entry, helper):
            self.assertEqual(src.read_bytes(), (work/src.relative_to(self.mod)).read_bytes())
        self.assertFalse((self.mod/".luaurc").exists())
        self.assertEqual(json.loads((work/".luaurc").read_bytes())["aliases"]["leonida"], "./types")
        stub = (work/"types/sdk.luau").read_text(encoding="utf-8")
        self.assertLess(count, len(profile["operations"]))
        self.assertIn("export type SDKAPI", stub)
        self.assertNotIn("export type PlayerAPI", stub)
        self.assertIn(":: SDK", stub)

    def test_gnu_diagnostic_locations_and_repeated_dependencies(self):
        known = {"main.luau", "scripts/panel.luau"}
        text = ("./main.luau:2.1-2.7: LocalUnused: Unused name\n"
                f"{self.root}/scripts/panel.luau:8.4-9.5: TypeError: Wrong type\n"
                "additional information\n")
        rows = typecheck.diagnostics(text+text,self.root,known)
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[1],dict(file="scripts/panel.luau",line=8,column=4,endLine=9,
                                      endColumn=5,kind="TypeError",message="Wrong type\nadditional information"))
        for bad in ("Unexpected format", "../outside:1.1-1.1: TypeError: Wrong type",
                    "other.luau:1.1-1.1: SyntaxError: Missing end"):
            with self.assertRaises(ValueError):
                typecheck.diagnostics(bad,self.root,known)

    def test_analyzer_exit_and_diagnostics_must_agree(self):
        for status, output in [(1,""), (3,""), (0,"main.luau:2.1-2.1: SyntaxError: Missing end")]:
            result = subprocess.CompletedProcess([],status,stdout=output,stderr="")
            with patch.object(subprocess, "run", return_value=result):
                with self.assertRaises(ValueError):
                    typecheck.analyze("unused",self.root,["main.luau"])

    def test_cli_fails_with_structured_errors(self):
        for folder, fragment in ((self.mod, "cannot find"), (ROOT/"examples/rider", "main.luau")):
            proc = subprocess.run([sys.executable, "-B", str(ROOT/"tools/typecheck.py"),
                                   str(folder), "--profile", "rider-v1", "--analyzer", str(self.root/"missing")],
                                  capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, 1)
            report = json.loads(proc.stdout)
            self.assertFalse(report["ok"])
            self.assertIn(fragment, report["errors"][0])
            self.assertEqual(proc.stderr, "")
