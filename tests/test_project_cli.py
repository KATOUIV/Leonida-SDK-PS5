"""Black-box tests for static project creation and archive inspection. No Lua is run."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


SDK = Path(__file__).resolve().parents[1] / "tools" / "sdk.py"
DETAILS = ("--id", "org.example.demo", "--name", "Demo", "--author", "Team")
PROFILE = ("--profile", "analog-v1")


class ProjectCLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.project = self.root / "Demo project"
        self.archive = self.root / "Demo source.zip"

    def cli(self, *args, status=0):
        proc = subprocess.run([sys.executable, "-B", str(SDK), *map(str, args)],
                              cwd=self.root, stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, encoding="utf-8", timeout=15, check=False)
        self.assertEqual(proc.returncode, status, (args, proc.stdout, proc.stderr))
        self.assertNotIn("Traceback", proc.stderr)
        return proc.stdout

    def init(self, dest, language, *extra):
        self.cli("init", dest, *DETAILS, "--language", language, *extra)

    def pack(self, project, mode, archive, *extra):
        report = json.loads(self.cli("pack", project, mode, archive, *extra))
        raw = archive.read_bytes()
        self.assertEqual(report["bytes"], len(raw))
        self.assertEqual(report["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(report["action"], "verify" if mode == "--verify" else "pack")
        self.assertEqual(report["evidence"], "static-only")
        with zipfile.ZipFile(archive) as z:
            index = []
            for name in z.namelist():
                data = z.read(name)
                index.append(dict(path=name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
        self.assertCountEqual(report["files"], index)
        return raw

    def test_blank_default_and_templates(self):
        for language in ("lua", "luau"):
            for template in (None, "blank", "hud"):
                with self.subTest(language=language, template=template):
                    dest = self.root / f"{language} {template or 'default'}"
                    options = ("--template", template, *PROFILE) if template else ()
                    self.init(dest.name, language, *options)
                    entry = "main." + language
                    self.assertEqual(sorted(f.name for f in dest.iterdir()), [entry, "manifest.json"])
                    manifest = json.loads((dest / "manifest.json").read_bytes())
                    self.assertEqual(manifest["id"], "org.example.demo")
                    self.assertEqual(manifest["name"], "Demo")
                    self.assertEqual(manifest["author"], "Team")
                    self.assertEqual(manifest["entry"], entry)
                    self.assertEqual(manifest["permissions"], ["graphics.draw"] if template == "hud" else [])
                    self.assertTrue((dest / entry).is_file())
                    report = json.loads(self.cli("inspect", dest, *PROFILE))
                    self.assertEqual(report["errors"], [])
                    self.assertEqual(report["permissions"]["missing"], [])

    def test_metadata_stays_in_manifest(self):
        for template in ("blank", "hud"):
            original = self.root / (template + " one")
            changed = self.root / (template + " two")
            self.init(original, "luau", "--template", template)
            author, name = 'Team "Café"', "Crew ]] %s 'test'"
            self.cli("init", changed, "--language", "luau", "--template", template,
                     "--id", "org.example.other", "--name", name, "--author", author)
            manifest = json.loads((changed / "manifest.json").read_bytes())
            self.assertEqual((manifest["name"], manifest["author"]), (name, author))
            self.assertEqual((changed / "main.luau").read_bytes(), (original / "main.luau").read_bytes())

    def test_init_arguments_and_invalid_metadata(self):
        for options in ((), ("--language", "js"), ("--language", "lua", "--template", "other"),
                        ("--language", "luau", "--profile", "absent-v1")):
            with self.subTest(options=options):
                self.cli("init", self.project, *DETAILS, *options, status=2)
                self.assertFalse(self.project.exists())
        for key, value in (("--id", "invalid"), ("--author", "  "), ("--name", "two\nlines")):
            details = list(DETAILS)
            details[details.index(key) + 1] = value
            with self.subTest(key=key):
                self.cli("init", self.project, *details, "--language", "lua", status=1)
                self.assertFalse(self.project.exists())

    def test_init_preserves_existing_destinations(self):
        self.project.mkdir()
        self.cli("init", self.project, *DETAILS, "--language", "lua", status=1)
        self.assertEqual(list(self.project.iterdir()), [])
        marker = self.project / "main.lua"
        marker.write_bytes(b"keep")
        for path in (self.project, marker):
            self.cli("init", path, *DETAILS, "--language", "luau", status=1)
            self.assertEqual(list(self.project.iterdir()), [marker])
            self.assertEqual(marker.read_bytes(), b"keep")

    def test_init_pack_verify_and_stored_bytes(self):
        self.init(self.project, "luau", "--template", "hud", *PROFILE)
        nested = self.project / "scripts" / "ui"
        nested.mkdir(parents=True)
        helper = nested / "palette.luau"
        helper.write_bytes(b"\xef\xbb\xbf--\xc3\xa9\r\nreturn {}\r\n")
        files = {f.relative_to(self.project).as_posix(): f.read_bytes()
                 for f in self.project.rglob("*") if f.is_file()}
        first = self.pack(self.project.name, "--out", self.archive, *PROFILE)
        with zipfile.ZipFile(self.archive) as z:
            self.assertCountEqual(z.namelist(), files)
            for info in z.infolist():
                self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                self.assertEqual(z.read(info), files[info.filename])
        for path in files:
            os.utime(self.project / path, (1_000_000_000, 1_000_000_000))
        second = self.pack(self.project, "--out", self.root / "second.zip", *PROFILE)
        self.assertEqual(first, second)
        self.assertEqual(self.pack(self.project, "--verify", self.archive, *PROFILE), first)
        self.assertEqual(files, {f.relative_to(self.project).as_posix(): f.read_bytes()
                                 for f in self.project.rglob("*") if f.is_file()})

    def test_unprofiled_pack_preserves_binary_assets_and_manifest(self):
        self.init(self.project, "lua")
        manifest = self.project / "manifest.json"
        data = json.loads(manifest.read_bytes())
        raw = json.dumps(data, indent=4).replace("\n", "\r\n").encode("utf-8") + b"\r\n"
        manifest.write_bytes(raw)
        assets = self.project / "assets"
        assets.mkdir()
        # The static package checker inventories files without decoding asset formats.
        binary = b"\x00\xff\r\n\x1a\x00"
        (assets / "sample.ttf").write_bytes(binary)
        self.pack(self.project, "--out", self.archive)
        with zipfile.ZipFile(self.archive) as z:
            self.assertCountEqual(z.namelist(), ["manifest.json", "main.lua", "assets/sample.ttf"])
            self.assertEqual(z.read("manifest.json"), raw)
            self.assertEqual(z.read("assets/sample.ttf"), binary)
        self.pack(self.project, "--verify", self.archive)
        self.cli("pack", self.project, "--verify", self.archive, *PROFILE, status=1)

    def test_pack_requires_one_action_and_a_directory(self):
        self.init(self.project, "lua")
        for options in ((), ("--out", self.archive, "--verify", self.archive),
                        ("--profile", "absent-v1", "--out", self.archive)):
            self.cli("pack", self.project, *options, status=2)
            self.assertFalse(self.archive.exists())
        self.cli("pack", self.project / "manifest.json", "--out", self.archive, status=1)
        self.cli("pack", self.project, "--verify", self.archive, status=1)
        self.assertFalse(self.archive.exists())

    def test_pack_profiles_and_preflight(self):
        self.init(self.project, "lua")
        main = self.project / "main.lua"
        main.write_text('local L = require("@leonida/sdk")\nL.Input.stick("left")\n', encoding="utf-8")
        self.cli("pack", self.project, "--out", self.archive, *PROFILE, status=1)
        self.assertFalse(self.archive.exists())
        path = self.project / "manifest.json"
        manifest = json.loads(path.read_bytes())
        manifest["permissions"] = ["input.read"]
        path.write_text(json.dumps(manifest), encoding="utf-8")
        self.cli("pack", self.project, "--out", self.archive, "--profile", "controls-v1", status=1)
        self.assertFalse(self.archive.exists())
        saved = self.pack(self.project, "--out", self.archive, *PROFILE)
        self.cli("pack", self.project, "--verify", self.archive, "--profile", "controls-v1", status=1)
        self.assertEqual(self.archive.read_bytes(), saved)

    def test_invalid_archive_destinations(self):
        self.init(self.project, "lua")
        for dest in (self.project / "inside.zip", self.root / "wrong.txt"):
            self.cli("pack", self.project, "--out", dest, status=1)
            self.assertFalse(dest.exists())
        self.archive.write_bytes(b"keep this file")
        self.cli("pack", self.project, "--out", self.archive, status=1)
        self.assertEqual(self.archive.read_bytes(), b"keep this file")

    def test_pack_does_not_follow_links(self):
        self.init(self.project, "lua")
        link = self.root / "link.zip"
        try:
            link.symlink_to(self.archive)
        except OSError:
            self.skipTest("symlinks unavailable")
        self.cli("pack", self.project, "--out", link, status=1)
        self.assertTrue(link.is_symlink())
        self.assertFalse(self.archive.exists())
        self.pack(self.project, "--out", self.archive)
        self.cli("pack", self.project, "--verify", link, status=1)
        self.assertTrue(link.is_symlink())
        (self.project / "scripts").mkdir()
        (self.project / "scripts" / "extra.lua").symlink_to(self.project / "main.lua")
        rejected = self.root / "linked.zip"
        self.cli("pack", self.project, "--out", rejected, status=1)
        self.assertFalse(rejected.exists())

    def test_verify_detects_source_and_archive_changes_without_extracting(self):
        self.init(self.project, "lua")
        entry = self.project / "main.lua"
        entry.write_bytes(b"return 1\r\n")
        saved = self.pack(self.project, "--out", self.archive)
        self.pack(self.project, "--verify", self.archive)
        entry.write_bytes(b"return 2\r\n")
        self.cli("pack", self.project, "--verify", self.archive, status=1)
        self.assertEqual(entry.read_bytes(), b"return 2\r\n")
        self.assertEqual(self.archive.read_bytes(), saved)
        entry.write_bytes(b"return 1\r\n")
        with zipfile.ZipFile(self.archive, "a") as z:
            z.writestr("extra.lua", "return 2")
        changed = self.archive.read_bytes()
        self.cli("pack", self.project, "--verify", self.archive, status=1)
        self.assertEqual(self.archive.read_bytes(), changed)
        self.assertFalse((self.root / "extra.lua").exists())
        self.assertFalse((self.project / "extra.lua").exists())
        self.archive.write_bytes(b"not an archive")
        self.cli("pack", self.project, "--verify", self.archive, status=1)
        self.assertEqual(self.archive.read_bytes(), b"not an archive")
