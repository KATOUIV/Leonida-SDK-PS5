"""Static checks for panel-local textures and trace-bound PNG previews."""

import base64
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import png_data
import render
from texture_assets import read_textures

PATH = "assets/icon.png"
VIEW = dict(width=1920, height=1080)
PIXELS = b"\xff\x00\x10\x80\x00\xff\x00\xff"
INFO = dict(width=2, height=1, rgbaSha256=hashlib.sha256(PIXELS).hexdigest())
IMAGE = dict(op="image", order=1, layer=0, opacity=1, texture=PATH,
             source=dict(x=0, y=0, width=1, height=1),
             bounds=dict(x=10, y=20, width=40, height=40),
             transform=dict(a=1, b=0, c=0, d=1, tx=0, ty=0),
             clip=dict(VIEW, x=0, y=0), tint=dict(r=120, g=255, b=200, a=51))


class SharedPreview(unittest.TestCase):
    def test_isolated_banks_with_identical_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / PATH
            path.parent.mkdir()
            banks = []
            for rgba in (PIXELS, PIXELS[::-1]):
                path.write_bytes(render.rgba_png(2, 1, rgba))
                banks.append(read_textures(Path(tmp)))
        # A previous file-backed bank must not act as a fallback.
        canvas = render.Canvas(VIEW, assets=123)
        with patch.object(render, "read_texture", side_effect=AssertionError("unexpected file read")):
            for i, bank in enumerate(banks):
                canvas.use_textures(bank, f"panel{i}")
                bank[PATH]["rgba"] = b"changed"
                canvas.command(IMAGE)
                canvas.command(IMAGE)
            canvas.use_textures(None, "panel2")
            canvas.command(IMAGE)
            canvas.use_textures({}, "panel3")
            with self.assertRaisesRegex(ValueError, "missing texture"):
                canvas.command(IMAGE)
        ids = [e.get("id") for e in canvas.svg.iter() if "id" in e.attrib]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(canvas.defs.findall("image")), 2)
        self.assertEqual(len(canvas.defs.findall("filter")), 2)
        for i, image in enumerate(canvas.defs.findall("image")):
            encoded = image.get("href").split(",", 1)[1]
            self.assertEqual(png_data.decode(base64.b64decode(encoded, validate=True)),
                             (2, 1, [PIXELS, PIXELS[::-1]][i]))
            self.assertTrue(image.get("id").startswith(f"panel{i}"))
            uses = canvas.svg.findall(".//use")[i*2:i*2+2]
            self.assertEqual([u.get("href") for u in uses], ["#" + image.get("id")]*2)
            tint = canvas.defs.findall("filter")[i].get("id")
            self.assertEqual([u.get("filter") for u in uses], [f"url(#{tint})"]*2)
            self.assertEqual([u.get("opacity") for u in uses], ["0.2"]*2)
        self.assertEqual([e.text for e in canvas.svg.iter("title")], ["Image placeholder"])

    def test_prefix_and_memory_budgets(self):
        canvas = render.Canvas(VIEW)
        for prefix in (None, 0, "", "2x", "p ", "p\n", 'p"/>', "p#1", "x"*100):
            with self.subTest(prefix=prefix), self.assertRaises(ValueError):
                canvas.use_textures({}, prefix)
        item = dict(width=2, height=1, rgba=PIXELS)
        full = dict(width=128, height=32, rgba=bytes(16384))
        invalid = [[], {"assets/../icon.png": item}, {PATH: item, "assets/ICON.png": item},
                   {PATH: full, "assets/extra.png": item},
                   {f"assets/{i}.png": item for i in range(5)}]
        for change in (dict(width=129, rgba=bytes(129*4)), dict(width=True), dict(height=1.0),
                       dict(kind="ttf"), dict(bytes=4194305), dict(rgba=PIXELS[:-1]),
                       dict(rgba=bytearray(PIXELS)), dict(rgba="invalid")):
            invalid.append({PATH: dict(item, **change)})
        for i, bank in enumerate(invalid):
            with self.subTest(i=i), self.assertRaises(ValueError):
                canvas.use_textures(bank, "panel0")
        canvas.use_textures({PATH: full}, "panel0")
        canvas.command(IMAGE)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            canvas.use_textures({PATH: item}, "panel0")


@unittest.skipUnless(os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW"), "requires no-follow opens")
class InventoryPreview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / PATH
        self.file.parent.mkdir()
        self.file.write_bytes(render.rgba_png(2, 1, PIXELS))
        self.trace = dict(frames=[dict(VIEW, commands=[IMAGE])])

    def test_checks_only_files_used_in_frame(self):
        old = render.render(self.trace, assets=self.file.parent)
        self.trace["textureInventory"] = {PATH: INFO, "assets/unused.png": INFO}
        self.assertEqual(render.render(self.trace, assets=self.file.parent), old)
        for w, h, rgba in ((2, 1, PIXELS[::-1]), (1, 2, PIXELS)):
            self.file.write_bytes(render.rgba_png(w, h, rgba))
            with self.subTest(w=w), self.assertRaisesRegex(ValueError, "inventory"):
                render.render(self.trace, assets=self.file.parent)
            self.assertIn("Image placeholder", render.render(self.trace))

    def test_missing_or_malformed_inventory_entries(self):
        for inventory in (None, [], {}, {"assets/other.png": INFO}, {PATH: {}},
                          {PATH: dict(INFO, height=True)}, {PATH: dict(INFO, width=2.0)},
                          {PATH: dict(INFO, rgbaSha256="a"*63)}, {PATH: dict(INFO, extra=True)}):
            with self.subTest(inventory=inventory), self.assertRaises(ValueError):
                render.render(dict(self.trace, textureInventory=inventory), assets=self.file.parent)
