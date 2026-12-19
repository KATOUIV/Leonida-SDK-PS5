"""Verify the approved inventory and exercise ZIP creation only on a synthetic checkout."""

import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import preview_bundle as preview


class ApprovedFiles(unittest.TestCase):
    def test_check_does_not_create_zip(self):
        output = io.StringIO()
        with patch.object(preview, "_archive", side_effect=AssertionError("unexpected ZIP")), \
                contextlib.redirect_stdout(output):
            self.assertEqual(preview.main(["--check"]), 0)
        paths = preview.approved((ROOT / preview.LIST).read_bytes())
        self.assertEqual(json.loads(output.getvalue())["files"], len(paths))
        for key in ("tools/build.py", "tools/registry.py", "tools/sdk.py", "tools/preview_bundle.py",
                    "tests/test_preview_bundle.py", "tests/test_contract.py", "types/leonida.luau",
                    "api/explorer.html", "spec/modules/graphics.json", "runtime/graphics.lua"):
            self.assertIn(key, paths)
        readme = (ROOT / "README.md").read_text()
        import re
        for link in re.findall(r'(?:href|src)="([^"]+)"', readme):
            if not link.startswith("#"):
                self.assertIn(link, paths)
        self.assertEqual({name for name in paths if name.endswith((".png", ".svg"))}, set(preview.ARTWORK))
        self.assertEqual({name for name in paths if name.startswith(".")}, preview.REPOSITORY_FILES)
        for name in set(paths) - preview.REPOSITORY_FILES:
            self.assertFalse(any(part.startswith(".") or part in {"AGENTS.md", "build", "__pycache__"}
                                 for part in name.split("/")))


class PreviewBundle(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.root = self.tmp / "source"
        self.zip = self.tmp / "preview.zip"
        self.paths = sorted(set(preview.ARTWORK) | {"LICENSE.md", preview.LIST, "README.md", "tools/check.py", "docs/guide.md"})
        for name in self.paths:
            file = self.root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            if name in preview.ARTWORK:
                file.write_bytes((ROOT / name).read_bytes())
            else:
                file.write_bytes(b"synthetic test\n")
        self.listing = self.root / preview.LIST
        self.listing.write_bytes(("\n".join(self.paths)+"\n").encode())
        approved = patch.object(preview, "LIST_SHA256", preview.digest(self.listing.read_bytes()))
        approved.start()
        self.addCleanup(approved.stop)

    def test_only_approved_files_and_reproducible_metadata(self):
        for name in (".git/config", ".env", "build/out.py", "tools/__pycache__/x.pyc",
                     "AGENTS.md", "docs/other.md", "samples/atlas/assets/screenshot.png"):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"excluded")
        created = preview.bundle(self.root, self.zip)
        self.assertEqual(created["sha256"], hashlib.sha256(self.zip.read_bytes()).hexdigest())
        self.assertEqual(created["bytes"], self.zip.stat().st_size)
        with zipfile.ZipFile(self.zip) as archive:
            self.assertEqual(archive.namelist(), sorted("LeonidaSDK/"+p for p in [*self.paths, preview.INDEX]))
            for entry in archive.infolist():
                self.assertEqual(entry.date_time, (1980, 1, 1, 0, 0, 0))
                self.assertEqual(entry.external_attr >> 16, stat.S_IFREG | 0o644)
                self.assertEqual(entry.compress_type, zipfile.ZIP_STORED)
            checksums = []
            for name in self.paths:
                raw = archive.read("LeonidaSDK/"+name)
                self.assertEqual(raw, (self.root/name).read_bytes())
                checksums.append(f"{hashlib.sha256(raw).hexdigest()}  {name}\n")
            self.assertEqual(archive.read("LeonidaSDK/"+preview.INDEX), "".join(checksums).encode())
        os.utime(self.root/"README.md", (123456789, 123456789))
        other = self.tmp/"second.zip"
        self.assertEqual(preview.bundle(self.root, other), created)
        self.assertEqual(self.zip.read_bytes(), other.read_bytes())
        self.assertEqual(preview.bundle(self.root, self.zip, verify=True), dict(created, action="verify"))

    def test_reject_modified_zip_and_sources_without_overwriting(self):
        preview.bundle(self.root, self.zip)
        original = self.zip.read_bytes()
        with self.assertRaises(FileExistsError):
            preview.bundle(self.root, self.zip)
        self.assertEqual(self.zip.read_bytes(), original)
        for changed in (original[:-1], original+b"x", original.replace(b"synthetic", b"malformed", 1)):
            self.zip.write_bytes(changed)
            with self.assertRaises(ValueError):
                preview.bundle(self.root, self.zip, verify=True)
        self.zip.write_bytes(original)
        (self.root/"README.md").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            preview.bundle(self.root, self.zip, verify=True)
        self.assertEqual(self.zip.read_bytes(), original)

    def test_unpacked_index_checked_without_running_any_sources(self):
        index = self.root / preview.INDEX
        index.write_bytes(preview.snapshot(self.root)[preview.INDEX])
        self.assertEqual(preview.bundle(self.root)["action"], "check")
        (self.root/"docs/guide.md").write_bytes(b"edited")
        with self.assertRaisesRegex(ValueError, "checksums"):
            preview.bundle(self.root)

    def test_reject_unreviewed_paths_even_if_regular(self):
        self.listing.write_bytes(self.listing.read_bytes()+b"tools/new.py\n")
        with self.assertRaisesRegex(ValueError, "unapproved"):
            preview.bundle(self.root, self.zip)
        for name in ("../outside.py", "/root.md", "docs//bad.md", "docs\\bad.md", ".git/config.md",
                     "docs/.hidden.md", "build/output.py", "tools/__pycache__/x.py", "AGENTS.md",
                     "assets/other.png", "tools/private.key", "README.md", "Readme.md"):
            raw = ("\n".join(sorted([*self.paths, name]))+"\n").encode()
            with self.subTest(name=name), patch.object(preview, "LIST_SHA256", preview.digest(raw)), \
                    self.assertRaises(ValueError):
                preview.approved(raw)
        self.assertFalse(self.zip.exists())

    def test_bad_content_or_missing_file_leaves_no_archive(self):
        guide = self.root/"docs/guide.md"
        for content in (b"", b"\xff", b"raw\0data", b"/home" + b"/example/notes",
                        b"pass" + b"word = placeholder"):
            guide.write_bytes(content)
            with self.assertRaises(ValueError):
                preview.bundle(self.root, self.zip)
        guide.unlink()
        with self.assertRaises(FileNotFoundError):
            preview.bundle(self.root, self.zip)
        guide.write_bytes(b"ok")
        with patch.object(preview, "MAX_TOTAL", 32), self.assertRaisesRegex(ValueError, "budget"):
            preview.bundle(self.root, self.zip)
        (self.root/"samples/atlas/assets/dial.png").write_bytes(b"not original")
        with self.assertRaisesRegex(ValueError, "original approved"):
            preview.bundle(self.root, self.zip)
        self.assertFalse(self.zip.exists())

    def test_no_links_and_no_destination_inside_source(self):
        for output in (self.root/"output.zip", self.tmp/"wrong.txt"):
            with self.assertRaises(ValueError):
                preview.bundle(self.root, output)
            self.assertFalse(output.exists())
        path = self.root/"docs/guide.md"
        outside = self.tmp/"outside"
        path.parent.rename(outside)
        try:
            path.parent.symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("symlinks unavailable")
        with self.assertRaises(ValueError):
            preview.bundle(self.root, self.zip)
        path.parent.unlink()
        path.parent.mkdir()
        (outside/"assets").rename(path.parent/"assets")
        path.symlink_to(outside/"guide.md")
        with self.assertRaises(ValueError):
            preview.bundle(self.root, self.zip)
        path.unlink()
        os.link(outside/"guide.md", path)
        with self.assertRaises(ValueError):
            preview.bundle(self.root, self.zip)
        self.assertFalse(self.zip.exists())
