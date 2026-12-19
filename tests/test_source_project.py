"""Static checks for portable symbol projects and all-or-nothing directory creation."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import sdk
import source_project


class SourceProject(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.dest = self.root / "Demo"
        self.files = {"manifest.json": b"{}", "main.lua": b"entry", "scripts/symbols.lua": b"component"}

    def cli(self, *args, status=0):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            result = sdk.main(list(map(str, args)))
        self.assertEqual(result, status, (out.getvalue(), err.getvalue()))
        if status:
            self.assertTrue(err.getvalue())
            self.assertEqual(out.getvalue(), "")
        else:
            return json.loads(out.getvalue())

    def init(self, dest, language, *extra, status=0):
        return self.cli("init", dest, "--id", "org.example.symbols", "--name", 'Test "Symbols"',
                        "--author", "Café", "--language", language, "--template", "symbols",
                        *extra, status=status)

    def test_portable_entry_and_component(self):
        for language in ("lua", "luau"):
            with self.subTest(language=language):
                dest = self.root / "projects" / language
                report = self.init(dest, language, "--profile", "canvas-v5")
                entry, module = "main." + language, "scripts/symbols." + language
                self.assertEqual(report["template"], "symbols")
                self.assertEqual(report["entry"], entry)
                self.assertEqual(report["permissions"], ["graphics.draw"])
                self.assertEqual(report["files"], [entry, "manifest.json", module])
                expected = {entry: (ROOT/"templates/symbols.lua").read_bytes(),
                            module: (ROOT/"components/symbols.lua").read_bytes(),
                            "manifest.json": (dest/"manifest.json").read_bytes()}
                self.assertEqual({f.relative_to(dest).as_posix(): f.read_bytes()
                                  for f in dest.rglob("*") if f.is_file()}, expected)
                manifest = json.loads(expected["manifest.json"])
                self.assertEqual(manifest["entry"], entry)
                self.assertEqual(manifest["permissions"], ["graphics.draw"])
                self.assertIn(b'require("./scripts/symbols")', expected[entry])
                inspection = self.cli("inspect", dest)
                self.assertEqual(inspection["errors"], [])
                self.assertEqual(inspection["permissions"]["observed"], ["graphics.draw"])
                self.assertEqual(inspection["sizes"]["sourceFiles"], 2)
                self.assertIn((entry, module), [(r["file"], r["target"]) for r in inspection["imports"]])
                self.assertEqual(tuple(k for k, v in inspection["profiles"].items() if not v), sdk.PATH_PROFILES)
                archive = self.root / (language + ".zip")
                self.cli("pack", dest, "--profile", "notices-v1", "--out", archive)
                with zipfile.ZipFile(archive) as source:
                    self.assertEqual({path: source.read(path) for path in source.namelist()}, expected)

    def test_profiles_and_unrestricted_init(self):
        for profile in sdk.PROFILE_LABELS:
            with self.subTest(profile=profile):
                dest = self.root / profile / "project"
                if profile in sdk.PATH_PROFILES:
                    self.init(dest, "luau", "--profile", profile)
                    if profile in sdk.SYMBOLS_PROFILES:
                        src = (dest/"main.luau").read_text()
                        self.assertIn("L.Draw.button(", src)
                        self.assertIn("L.Draw.blip(", src)
                        self.assertFalse((dest/"scripts").exists())
                    else:
                        self.assertTrue((dest/"scripts/symbols.luau").is_file())
                else:
                    self.init(dest, "luau", "--profile", profile, status=1)
                    self.assertFalse(dest.parent.exists())
        self.init(self.dest, "lua")
        self.assertTrue((self.dest/"scripts/symbols.lua").is_file())

    def test_preflight_sees_both_sources_before_publication(self):
        def reject(path):
            self.assertFalse(self.dest.exists())
            for key, raw in self.files.items():
                self.assertEqual((path/key).read_bytes(), raw)
            return {"errors": ["not supported"]}
        with self.assertRaisesRegex(ValueError, "not supported"):
            source_project.write_new_directory(self.dest, self.files, inspect=reject)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_unexpected_and_escaping_paths(self):
        for name in ("", ".", "..", "scripts/../outside", "../outside", str(self.root/"outside"),
                     "scripts\\symbols.lua", "other/symbols.lua", "scripts//symbols.lua",
                     "scripts/./symbols.lua", "scripts/other.lua", "C:/outside", "scripts/symbols.lua/child"):
            with self.subTest(path=name), self.assertRaises(ValueError):
                source_project.write_new_directory(self.dest, {**self.files, name: b"bad"})
            self.assertEqual(list(self.root.iterdir()), [])

    def test_failed_write_and_publication_cleanup(self):
        original = Path.open
        def fail_component(path, *args, **kwargs):
            if path.name == "symbols.lua":
                self.assertFalse(self.dest.exists())
                raise OSError("component failed")
            return original(path, *args, **kwargs)
        with patch.object(Path, "open", fail_component), self.assertRaisesRegex(OSError, "component failed"):
            source_project.write_new_directory(self.dest, self.files)
        self.assertEqual(list(self.root.iterdir()), [])
        with patch.object(Path, "rename", side_effect=OSError("publish failed")), self.assertRaises(OSError):
            source_project.write_new_directory(self.dest, self.files)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_existing_directory_appears_during_preflight(self):
        def claim(_):
            self.dest.mkdir()
            return {"errors": []}
        with self.assertRaises(FileExistsError):
            source_project.write_new_directory(self.dest, self.files, inspect=claim)
        self.assertTrue(self.dest.is_dir())
        self.assertEqual(list(self.dest.iterdir()), [])
        self.assertEqual(list(self.root.iterdir()), [self.dest])

    def test_symbolic_links_are_never_followed(self):
        external = self.root / "outside"
        external.mkdir()
        (external/"keep").write_bytes(b"untouched")
        try:
            self.dest.symlink_to(external, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        with self.assertRaises(FileExistsError):
            source_project.write_new_directory(self.dest, self.files)
        self.assertTrue(self.dest.is_symlink())
        self.assertEqual(list(external.iterdir()), [external/"keep"])
        (self.root/"templates").mkdir()
        (self.root/"templates/symbols.lua").write_bytes(b"entry")
        (self.root/"components").mkdir()
        (self.root/"components/symbols.lua").symlink_to(external/"keep")
        with patch.object(source_project, "ROOT", self.root):
            self.init(self.root/"copy", "lua", status=1)
        self.assertFalse((self.root/"copy").exists())
