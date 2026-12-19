"""Synthetic PNGs and recorded Draw.image commands. No package is executed."""

import base64
import contextlib
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import png_data
import render

NS = {"s": "http://www.w3.org/2000/svg"}
PIXELS = bytes((255, 0, 0, 255, 0, 255, 128, 128))
PATH = "assets/ui/atlas.png"


def atlas():
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 1, 8, 6, 0, 0, 0))
            + chunk(b"tEXt", b"Comment\0Not part of the preview")
            + chunk(b"IDAT", zlib.compress(b"\0" + PIXELS)) + chunk(b"IEND", b""))


def image(path=PATH, **changes):
    command = dict(op="image", texture=path, tint=dict(r=255, g=255, b=255, a=255),
                   source=dict(x=1, y=0, width=1, height=1),
                   bounds=dict(x=10, y=20, width=40, height=24),
                   clip=dict(x=0, y=0, width=1920, height=1080),
                   transform=dict(a=1, b=0, c=0, d=1, tx=8, ty=-4), layer=0, opacity=1)
    return dict(command, **changes)


def trace(*items):
    commands = [dict(item, order=i) for i, item in enumerate(items, 1)]
    return dict(frames=[dict(width=1920, height=1080, commands=commands)])


@unittest.skipUnless(os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW"), "requires no-follow opens")
class RenderPngTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.assets = self.root / "assets"
        self.file = self.root / PATH
        self.file.parent.mkdir(parents=True)
        self.file.write_bytes(atlas())

    def test_single_clean_image_multiple_crops_and_tints(self):
        tint = dict(r=0, g=128, b=255, a=51)
        other = self.assets / "alias.png"
        other.write_bytes(render.rgba_png(2, 1, PIXELS))
        first = image(tint=tint, opacity=0.5)
        second = image(tint=dict(tint, a=255), source=dict(x=0, y=0, width=2, height=1))
        with patch.object(png_data, "decode", wraps=png_data.decode) as decoder:
            svg = render.render(trace(first, second, image("assets/alias.png")), assets=self.assets)
            self.assertEqual(decoder.call_count, 2)
        self.assertNotIn("atlas.png", svg)
        self.assertNotIn(str(self.root), svg)
        self.assertNotIn("Image placeholder", svg)
        tree = ET.fromstring(svg)
        textures = tree.findall("s:defs/s:image", NS)
        self.assertEqual(len(textures), 1)
        texture = textures[0]
        self.assertEqual(texture.get("image-rendering"), "pixelated")
        prefix, payload = texture.get("href").split(",", 1)
        self.assertEqual(prefix, "data:image/png;base64")
        clean = base64.b64decode(payload, validate=True)
        self.assertNotIn(b"tEXt", clean)
        self.assertEqual(png_data.decode(clean), (2, 1, PIXELS))
        outer = tree.find("s:g", NS)
        self.assertEqual(outer.get("opacity"), "0.5")
        self.assertEqual(outer.get("clip-path"), "url(#clip0)")
        self.assertEqual(outer.find("s:g", NS).get("transform"), "matrix(1 0 0 1 8 -4)")
        crops = tree.findall("s:g/s:g/s:svg", NS)
        self.assertEqual([c.get("viewBox") for c in crops], ["1 0 1 1", "0 0 2 1", "1 0 1 1"])
        self.assertEqual([crops[0].get(k) for k in ("x", "y", "width", "height")], ["10", "20", "40", "24"])
        self.assertEqual(crops[0].get("preserveAspectRatio"), "none")
        self.assertEqual(crops[0].get("overflow"), "hidden")
        uses = [c.find("s:use", NS) for c in crops]
        self.assertEqual([u.get("href") for u in uses], ["#" + texture.get("id")]*3)
        self.assertEqual([u.get("opacity") for u in uses], ["0.2", "1", "1"])
        self.assertEqual([u.get("filter") for u in uses], ["url(#tint0)", "url(#tint0)", None])
        filters = tree.findall("s:defs/s:filter", NS)
        self.assertEqual(len(filters), 1)
        self.assertEqual(filters[0].get("color-interpolation-filters"), "sRGB")
        transfer = filters[0].find("s:feComponentTransfer", NS)
        for channel, value in zip("RGB", (0, 128, 255)):
            fn = transfer.find("s:feFunc" + channel, NS)
            self.assertEqual(fn.get("type"), "linear")
            self.assertAlmostEqual(float(fn.get("slope")), value/255)

    def test_cli_explicit_directory_and_default_placeholder(self):
        data, output = self.root / "trace.json", self.root / "result.svg"
        data.write_text(json.dumps(trace(image())), encoding="utf-8")
        args = [str(data), "--out", str(output)]
        self.assertEqual(render.main(args+["--assets", str(self.assets)]), 0)
        self.assertIn("data:image/png;base64,", output.read_text(encoding="utf-8"))
        self.file.unlink()
        self.assertEqual(render.main(args), 0)
        previous = output.read_text(encoding="utf-8")
        self.assertIn("Image placeholder", previous)
        self.assertNotIn("href", previous)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(render.main(args+["--assets", str(self.assets)]), 1)
        self.assertEqual(output.read_text(encoding="utf-8"), previous)

    def test_no_external_paths_or_symlinks(self):
        for path in ("assets/../other.png", "assets//atlas.png", "/tmp/file.png", "assets/a\\b.png",
                     "file:///tmp/x.png", "https://example.invalid/x.png", "assets/%2e%2e/test.png"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                render.render(trace(image(path)), assets=self.assets)
        (self.root / "alias").symlink_to(self.assets, target_is_directory=True)
        (self.assets / "linked").symlink_to(self.file.parent, target_is_directory=True)
        (self.assets / "link.png").symlink_to(self.file)
        (self.assets / "dir.png").mkdir()
        os.mkfifo(self.assets / "pipe.png")
        with patch.object(png_data, "decode", side_effect=AssertionError("unexpected file read")):
            for root, path in ((self.root / "alias", PATH), (self.assets, "assets/linked/atlas.png"),
                               (self.assets, "assets/link.png"), (self.assets, "assets/dir.png"),
                               (self.assets, "assets/pipe.png")):
                with self.subTest(path=path), self.assertRaises((ValueError, OSError)):
                    render.render(trace(image(path)), assets=root)

    def test_invalid_png_crop_and_budgets(self):
        with self.assertRaisesRegex(ValueError, "crop"):
            render.render(trace(image(source=dict(x=1, y=0, width=2, height=1))), assets=self.assets)
        self.file.write_bytes(atlas()[:-1])
        with self.assertRaises(ValueError):
            render.render(trace(image()), assets=self.assets)
        self.file.write_bytes(atlas())
        (self.assets / "second.png").write_bytes(atlas())
        two = trace(image(), image("assets/second.png"))
        with patch.object(png_data, "MAX_FILE_BYTES", len(atlas())-1), self.assertRaisesRegex(ValueError, "budget"):
            render.render(two, assets=self.assets)
        for limits, key, value in ((render.BUDGETS["package"], "assetBytes", len(atlas())),
                                   (render.LIMITS, "textureBytes", len(PIXELS)),
                                   (render.LIMITS, "textures", 1)):
            with self.subTest(key=key), patch.dict(limits, {key: value}):
                render.render(trace(image(), image()), assets=self.assets)
                with self.assertRaisesRegex(ValueError, "exceeded"):
                    render.render(two, assets=self.assets)
