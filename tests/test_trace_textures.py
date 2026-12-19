"""Static trace checks using synthetic PNGs and a stubbed interpreter boundary."""
import hashlib
import json
from pathlib import Path
from struct import pack
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import simulate


KEY = "assets/tiles/icon.png"
RGBA = b"PixelTag"
DIGEST = hashlib.sha256(RGBA).hexdigest()


def png(pixels=RGBA, width=2, note=b"private-comment"):
    def chunk(tag, data):
        return pack(">I", len(data)) + tag + data + pack(">I", zlib.crc32(tag+data))

    height = len(pixels) // (4*width)
    rows = b"".join(b"\x00"+pixels[i:i+4*width] for i in range(0, len(pixels), 4*width))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"tEXt", b"Comment\x00"+note) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


class TextureTrace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = simulate.read_registry()
        cls.target = simulate.host_profile(cls.data, "textures-v1")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.package = self.root / "private-folder"
        self.package.mkdir()
        self.icon = self.package / KEY
        self.manifest = dict(id="org.example.badge", name="Badge", author="SDK", version="0.1.0",
                             sdk="0.1.0", entry="main.lua", permissions=[])
        (self.package/"main.lua").write_text("-- inert input\n", encoding="utf-8")
        self.fixture = self.root / "private-fixture.json"
        self.steps = dict(steps=[dict(op="start"),dict(op="stop")])
        self.fixture.write_text(json.dumps(self.steps))
        # Never dispatch a real interpreter, even if a test unexpectedly gets past preflight.
        stub = patch.object(simulate, "_invoke", side_effect=AssertionError("unexpected execution"))
        self.invoke = stub.start()
        self.addCleanup(stub.stop)

    def prepare_assets(self):
        self.manifest["permissions"] = ["graphics.assets"]
        self.icon.parent.mkdir(parents=True)
        self.icon.write_bytes(png())

    def preview(self, target="textures-v1", on_snapshot=None):
        def fake_output(interpreter, source, timeout):
            if on_snapshot:
                on_snapshot(source.read_text())
            return json.dumps(dict(id=self.manifest["id"], language="lua", state="stopped",
                                   events=[], frames=[], supported=[], store={},
                                   textureInventory={"forged": "untrusted"}))

        self.invoke.side_effect = fake_output
        (self.package/"manifest.json").write_text(json.dumps(self.manifest))
        return simulate.run(self.package, self.fixture, "stub", trusted=True, target=target)

    def test_inventory_includes_all_files_and_hashes_only_decoded_pixels(self):
        self.prepare_assets()
        (self.package/"assets/other.png").write_bytes(png(note=b"different metadata"))
        (self.package/"assets/tall.png").write_bytes(png(width=1))
        (self.package/"assets/changed.png").write_bytes(png(b"PixelTah"))
        inventory = self.preview()["textureInventory"]
        wide = dict(width=2, height=1, rgbaSha256=DIGEST)
        self.assertEqual(inventory, {KEY: wide, "assets/other.png": wide,
            "assets/tall.png": dict(width=1, height=2, rgbaSha256=DIGEST),
            "assets/changed.png": dict(width=2, height=1, rgbaSha256=hashlib.sha256(b"PixelTah").hexdigest())})
        self.assertNotEqual(DIGEST, hashlib.sha256(png()).hexdigest())

    def test_bootstrap_retains_full_snapshot_only_on_host(self):
        self.prepare_assets()
        for session in (True, False):
            with self.subTest(session=session), patch.object(simulate, "read_textures", wraps=simulate.read_textures) as read:
                textures = {}
                source = simulate.bootstrap(self.package, self.manifest, self.data, self.steps, self.target,
                                            session=session, textures=textures)
                read.assert_called_once_with(self.package)
                metadata = dict(width=2,height=1,kind="png",bytes=len(png()))
                self.assertEqual(textures, {KEY:dict(metadata, rgba=RGBA)})
                self.assertEqual(simulate.texture_inventory(textures),
                                 {KEY:dict(width=2,height=1,rgbaSha256=DIGEST)})
                self.assertIn('["assets"]='+simulate.lua({KEY:metadata}), source)
                for token in ("textureInventory","rgbaSha256",DIGEST,"PixelTag",RGBA.hex(),
                              "private-comment",str(self.package)):
                    self.assertNotIn(token, source)
        with self.assertRaisesRegex(ValueError, "empty texture snapshot"):
            simulate.bootstrap(self.package, self.manifest, self.data, self.steps, self.target, textures=textures)

    def test_replacing_file_after_bootstrap_cannot_change_record(self):
        self.prepare_assets()

        def replace_file(source):
            self.assertNotIn(DIGEST, source)
            self.icon.write_bytes(png(b"new!", width=1))

        trace = self.preview(on_snapshot=replace_file)
        self.invoke.assert_called_once()
        expected = {KEY:dict(width=2,height=1,rgbaSha256=DIGEST)}
        self.assertEqual(trace.pop("textureInventory"),expected)
        for token in (str(self.package), self.fixture.name, "private-comment", "PixelTag", RGBA.hex(),
                      "forged", DIGEST, KEY):
            self.assertNotIn(token, json.dumps(trace))

    def test_empty_and_older_profiles(self):
        self.assertEqual(self.preview()["textureInventory"], {})
        self.assertEqual(simulate.texture_inventory({}), {})
        for target in ("notices-v1", "hud-v1", None):
            with self.subTest(target=target):
                self.assertNotIn("textureInventory", self.preview(target))

    def test_preflight_failure_before_execution(self):
        self.prepare_assets()
        self.icon.write_bytes(png()[:-2])
        with self.assertRaisesRegex(ValueError, "preflight failed"):
            self.preview()
        self.invoke.assert_not_called()
