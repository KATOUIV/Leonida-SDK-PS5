"""Static trace-to-SVG checks. No interpreter, assets or mod source required."""

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import render

NS = {"s": "http://www.w3.org/2000/svg"}
BOX = dict(x=1, y=2, width=48, height=32)
CLIP = dict(x=0, y=0, width=1920, height=1080)
POINT = dict(x=10, y=5)
COLOR = dict(r=16, g=128, b=240, a=51)
MATRIX = dict(a=1, b=0, c=0, d=1, tx=0, ty=0)


def command(op, **fields):
    return dict(op=op, layer=0, opacity=1, transform=MATRIX, clip=CLIP, **fields)


def trace(*commands):
    entries = [dict(c, order=i) for i, c in enumerate(commands, 1)]
    return dict(frames=[dict(width=1280, height=720, commands=entries)])


def text(value="Lua"):
    return command("text", position=POINT, color=COLOR, text=value,
                   style=dict(size=10, align="right", overflow="clip", maxLines=32, lineHeight=12),
                   metrics=dict(width=18, height=12, lines=1, glyphs=len(value), baseline=8, truncated=False),
                   lines=[dict(text=value, x=-18, y=0, width=18, glyphs=len(value))])


class RenderTest(unittest.TestCase):
    def test_logical_canvas_and_stacking(self):
        front = command("rect", rect=BOX, radius=8, color=COLOR)
        front.update(layer=1, opacity=0.5, transform=dict(a=0, b=1, c=-1, d=0, tx=100, ty=40))
        behind = command("gradient", rect=BOX, axis="horizontal", first=COLOR, last=COLOR)
        svg = ET.fromstring(render.render(trace(front, behind)))
        self.assertEqual(svg.get("width"), "1280")
        self.assertEqual(svg.get("viewBox"), "0 0 1920 1080")
        self.assertEqual(len(svg.findall(".//s:clipPath", NS)), 1)
        self.assertEqual(svg.find(".//s:linearGradient", NS).get("x2"), "1")
        self.assertEqual(svg.find(".//s:stop", NS).get("stop-color"), "#1080f0")
        low, high = svg.findall("s:g", NS)
        self.assertEqual(low.find(".//s:rect", NS).get("fill"), "url(#gradient2)")
        self.assertEqual(high.get("opacity"), "0.5")
        self.assertEqual(high.get("clip-path"), "url(#clip0)")
        self.assertEqual(high.find("s:g", NS).get("transform"), "matrix(0 1 -1 0 100 40)")
        self.assertEqual(high.find(".//s:rect", NS).get("fill-opacity"), "0.2")

    def test_geometry_and_closed_shapes(self):
        points = [POINT, dict(x=8, y=0), dict(x=4, y=10)]
        arc = command("arc", center=POINT, radius=4, startDegrees=0, sweepDegrees=-270, color=COLOR, width=1)
        frame = trace(command("outline", rect=BOX, color=COLOR, width=2, radius=3),
                      command("line", a=POINT, b=points[1], color=COLOR, width=2),
                      command("polyline", points=points, color=COLOR, closed=False, width=3),
                      command("polygon", points=points, color=COLOR),
                      arc, dict(arc, sweepDegrees=360), command("circle", center=POINT, radius=3, color=COLOR))
        svg = ET.fromstring(render.render(frame))
        self.assertIn("A 4 4 0 1 0", svg.find(".//s:path", NS).get("d"))
        self.assertEqual(len(svg.findall(".//s:circle", NS)), 2)
        self.assertEqual(svg.find(".//s:polyline", NS).get("stroke-width"), "3")
        self.assertEqual(svg.find(".//s:polygon", NS).get("fill"), "#1080f0")
        border = svg.find("s:g/s:g/s:rect", NS)
        self.assertEqual((border.get("x"), border.get("width"), border.get("rx")), ("2", "46", "2"))

    def test_preserve_text_anchor_across_value_widths(self):
        for align, anchor, fraction in (("center","middle",0.5),("right","end",1)):
            for label in ("Red","Emerald"):
                c = text(label)
                w = len(label)*6
                c["style"]["align"] = align
                c["lines"][0].update(width=w, x=-w*fraction)
                c["metrics"]["width"] = w
                t = ET.fromstring(render.render(trace(c))).find(".//s:text", NS)
                self.assertEqual((t.get("text-anchor"), t.get("x")), (anchor,"10"))

    def test_literal_text_and_image_placeholder(self):
        value = '<a title="é">&'
        image = command("image", texture="assets/badge.png", bounds=BOX, source=BOX, tint=COLOR)
        content = render.render(trace(text(value), image))
        self.assertNotIn("assets/", content)
        self.assertNotIn("href", content)
        svg = ET.fromstring(content)
        self.assertIsNone(svg.find(".//s:a", NS))
        self.assertEqual(svg.find(".//s:text", NS).text, value)
        self.assertEqual(svg.find(".//s:text", NS).get("x"), "-8")
        self.assertEqual(svg.find(".//s:title", NS).text, "Image placeholder")
        self.assertEqual(len(svg.findall(".//s:clipPath", NS)), 2)

    def test_malformed_data_rejected(self):
        shape = command("rect", rect=BOX, radius=0, color=COLOR)
        for bad in (dict(shape, op="unknown"), dict(shape, extra="value"),
                    dict(shape, transform=dict(MATRIX, a=2)), dict(shape, radius=-1),
                    dict(shape, clip=dict(CLIP, width=-1)), dict(shape, opacity=float("nan")),
                    dict(shape, color=dict(COLOR, g=True)), dict(shape, color=dict(COLOR, b=256)),
                    command("polyline", points=[POINT]*257, color=COLOR, closed=False, width=2),
                    command("image", texture="../local.png", bounds=BOX, tint=COLOR, source=BOX),
                    text("\0"), text("\uffff"), text("a" * 2049)):
            with self.subTest(operation=bad["op"]), self.assertRaises(ValueError):
                render.render(trace(bad))
        for bad in (None, {}, trace(*([shape]*513)), trace(text("a"*2048), text("b"*2048), text("a"))):
            with self.assertRaises(ValueError):
                render.render(bad)

    def test_file_round_trip_and_frame_selection(self):
        data = trace(text())
        data["frames"].append(trace()["frames"][0])
        with tempfile.TemporaryDirectory() as temp:
            path, dest = Path(temp)/"frame.json", Path(temp)/"frame.svg"
            path.write_text(json.dumps(data), encoding="utf-8")
            args = [str(path), "--out", str(dest)]
            self.assertEqual(render.main(args), 0)
            self.assertIn("Lua", dest.read_text(encoding="utf-8"))
            self.assertEqual(render.main(args+["--frame", "1"]), 0)
            self.assertNotIn("Lua", dest.read_text(encoding="utf-8"))
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(render.main(args+["--frame", "-1"]), 1)
                self.assertEqual(render.main(args+["--frame", "2"]), 1)
                self.assertEqual(render.main([str(path), "--out", str(path)]), 1)
                path.write_text('{"frames":[],"frames":[]}', encoding="utf-8")
                self.assertEqual(render.main(args), 1)


if __name__ == "__main__":
    unittest.main()
