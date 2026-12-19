"""Reconstruct the numeric drawing data from synthetic images without running Lua."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import random
import re
from struct import pack
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import png_module
import sdk


def chunk(tag, payload):
    return pack(">I", len(payload)) + tag + payload + pack(">I", zlib.crc32(tag+payload))


def image(rows, metadata=b""):
    header = pack(">IIBBBBB", len(rows[0]), len(rows), 8, 6, 0, 0, 0)
    data = b"".join(b"\0"+b"".join(row) for row in rows)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + metadata
            + chunk(b"IDAT", zlib.compress(data)) + chunk(b"IEND", b""))


RED = bytes((255, 0, 0, 255))
BLACK = bytes((0, 0, 0, 255))
WHITE = bytes((255, 255, 255, 255))
BLUE = bytes((0, 0, 255, 0))
FAINT = bytes((255, 0, 0, 31))


class PngModule(unittest.TestCase):
    def reconstruct(self, src, report):
        w, h = report["gridWidth"], report["gridHeight"]
        self.assertIn(f"width / {w}, height / {h}", src)
        self.assertIn(f"width={report['width']}, height={report['height']}, commands=#rects", src)
        rows = re.findall(r"^    \{([0-9,]+)\},$", src, re.M)
        self.assertEqual(len(rows), report["commands"])
        self.assertLessEqual(len(rows), report["budget"])
        self.assertEqual(report["points"], 4*len(rows))
        self.assertEqual(report["bytes"], len(src.encode("ascii")))
        pixels = [[None]*w for _ in range(h)]
        for row in rows:
            x, y, width, height, r, g, b, a = map(int, row.split(","))
            self.assertTrue(width > 0 and height > 0 and a > 0)
            self.assertTrue(x+width <= w and y+height <= h)
            for py in range(y, y+height):
                for px in range(x, x+width):
                    self.assertIsNone(pixels[py][px], "overlapping rectangles")
                    pixels[py][px] = bytes((r, g, b, a))
        return pixels

    def test_exact_merge_both_directions(self):
        pattern = [[RED, BLUE, RED], [RED]*3, [RED, BLUE, RED]]
        for rows in (pattern, list(zip(*pattern)), [[WHITE]*17]*15, [[RED, FAINT, RED]]):
            expected = [[p if p[3] else None for p in row] for row in rows]
            src, report = png_module.compile_png(image(rows), budget=3)
            self.assertEqual(report["quality"], "exact")
            self.assertEqual(report["commands"], 1 if len(rows) == 15 else 3)
            self.assertEqual(self.reconstruct(src, report), expected)
            self.assertEqual(png_module.compile_png(image(rows), budget=3, fit=True), (src, report))

    def test_random_small_exact_images(self):
        randomizer = random.Random(901)
        for width, height in ((1, 25), (37, 1), (7, 9), (12, 6)):
            for _ in range(10):
                rows = [[randomizer.choice((RED, BLUE, BLACK, WHITE, FAINT)) for _ in range(width)]
                        for _ in range(height)]
                rows[0][0] = FAINT
                result = png_module.compile_png(image(rows), budget=72)
                self.assertEqual(self.reconstruct(*result), [[p if p[3] else None for p in row] for row in rows])

    def test_budget_boundaries(self):
        data = image([[bytes((i, 20, 40, 255)) for i in range(72)]])
        with self.assertRaisesRegex(ValueError, "60.*--fit"):
            png_module.compile_png(data)
        with self.assertRaisesRegex(ValueError, "71.*--fit"):
            png_module.compile_png(data, budget=71)
        src, report = png_module.compile_png(data, budget=72)
        self.assertEqual(report["commands"], 72)
        self.assertEqual(report["quality"], "exact")
        self.assertIn("usage.commands + #rects > 72", src)
        self.assertIn("usage.points + 4 * #rects > 4096", src)
        self.assertLess(src.index("L.Graphics.usage()"), src.index('return false, "LIMIT"'))
        self.assertLess(src.index('return false, "LIMIT"'), src.index("L.Draw.rect("))
        self.assertNotIn("math.floor", src)
        for budget in (True, 1.1, 0, -1, 73, None):
            with self.assertRaises(ValueError):
                png_module.compile_png(data, budget=budget)
        with self.assertRaises(ValueError):
            png_module.compile_png(data, fit="no")

    def test_fit_uses_alpha_weighted_linear_light(self):
        src, report = png_module.compile_png(image([[WHITE, BLACK]]), budget=1, fit=True)
        self.assertEqual(report["quality"], "resampled")
        self.assertEqual((report["width"], report["height"]), (2, 1))
        self.assertEqual(self.reconstruct(src, report), [[bytes((188, 188, 188, 255))]])
        # Hidden blue does not darken or discolour the thin red coverage.
        src, report = png_module.compile_png(image([[RED, BLUE, RED]]), budget=1, fit=True)
        pixels = self.reconstruct(src, report)
        self.assertEqual(set(pixels[0]), {bytes((255, 0, 0, 170))})
        src, report = png_module.compile_png(image([[FAINT, RED]]), budget=1, fit=True)
        self.assertEqual(self.reconstruct(src, report), [[bytes((255, 0, 0, 143))]])

    def test_fit_keeps_original_aspect_and_cost(self):
        width, height = 513, 157
        data = image([[bytes((i % 256, j, (i+j) % 256, 200)) for i in range(width)] for j in range(height)])
        result = png_module.compile_png(data, fit=True)
        self.assertEqual(result, png_module.compile_png(data, fit=True))
        src, report = result
        self.assertEqual(report["quality"], "resampled")
        self.assertEqual((report["width"], report["height"]), (width, height))
        self.assertEqual(report["budget"], 60)
        self.assertLessEqual(abs(report["gridWidth"] * height/width - report["gridHeight"]), 0.5)
        pixels = self.reconstruct(src, report)
        self.assertTrue(all(c[3] == 200 for row in pixels for c in row))

    def test_metadata_and_transparent_input(self):
        data = image([[WHITE]], chunk(b"tEXt", b"Title\0]] require('arbitrary_module')"))
        self.assertEqual(png_module.compile_png(data), png_module.compile_png(image([[WHITE]])))
        with self.assertRaisesRegex(ValueError, "transparent"):
            png_module.compile_png(image([[BLUE, BLUE]]))
        with self.assertRaisesRegex(ValueError, "PNG"):
            png_module.compile_png(b"broken")

    def cli(self, *args, status=0):
        with redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
            result = png_module.main(list(map(str, args)))
        self.assertEqual(result, status, (out.getvalue(), err.getvalue()))
        if status:
            self.assertTrue(err.getvalue())
            self.assertFalse(out.getvalue())
            return err.getvalue()
        self.assertFalse(err.getvalue())
        return json.loads(out.getvalue())

    def test_cli_and_static_package_inspection(self):
        registry = sdk.read_registry()
        target = sdk.canvas_v5_profile(registry)
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            path = folder / 'private "source".PNG'
            path.write_bytes(image([[WHITE, BLACK]]))
            for language in ("lua", "luau"):
                package = folder / language
                dest = package / "scripts" / ("logo." + language)
                self.cli(path, "--out", dest, "--budget", 1, status=1)
                self.assertFalse(package.exists())
                report = self.cli(path, "--out", dest, "--budget", 1, "--fit")
                self.assertEqual(report["language"], language)
                self.assertEqual(report["quality"], "resampled")
                raw = dest.read_text()
                self.assertNotIn("private", raw + json.dumps(report))
                self.assertNotIn(str(folder), raw + json.dumps(report))
                self.reconstruct(raw, report)
                self.cli(path, "--out", dest, status=1)
                self.assertEqual(dest.read_text(), raw)
                entry = "main." + language
                (package / "manifest.json").write_text(json.dumps(dict(id="org.example.preview", sdk="0.1.0",
                    entry=entry, name="Preview", version="0.1.0", author="SDK", permissions=["graphics.draw"])))
                (package / entry).write_text('local M = require("./scripts/logo")\n')
                inspection = sdk.inspect_package(package, registry, target)
                self.assertEqual(inspection["errors"], [])
                self.assertEqual(inspection["permissions"]["observed"], ["graphics.draw"])
                self.assertEqual({row["operation"] for row in inspection["calls"]}, {"Graphics.usage", "Draw.rect"})

    def test_cli_paths_limits_and_links(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            png = root / "input.png"
            png.write_bytes(image([[RED]]))
            out = root / "logo.lua"
            for value in (0, 73):
                self.cli(png, "--out", out, "--budget", value, status=1)
            for name in ("bad.txt", "foo bar.lua", "logo.LUA"):
                self.cli(png, "--out", root/name, status=1)
                self.assertFalse((root/name).exists())
            self.cli(root, "--out", out, status=1)
            large = root / "large.png"
            large.write_bytes(bytes(4*1024*1024+1))
            with patch.object(png_module.png_data, "decode", side_effect=AssertionError):
                self.cli(large, "--out", out, status=1)
            self.assertFalse(out.exists())
            link = root / "link.png"
            try:
                link.symlink_to(png)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable")
            self.cli(link, "--out", out, status=1)
            self.assertFalse(out.exists())
            out.symlink_to(root/"absent")
            self.cli(png, "--out", out, status=1)
            self.assertTrue(out.is_symlink())
            self.assertFalse((root/"absent").exists())
