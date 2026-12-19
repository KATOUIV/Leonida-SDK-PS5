"""Synthetic SVG traces for game-only symbols. No host assets or scripts required."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import render

NS = {"s": "http://www.w3.org/2000/svg"}
VIEW = dict(width=1920, height=1080)
WHITE = dict(r=255, g=255, b=255, a=255)
SQUARE = dict(x=20, y=12, width=32, height=32)
IDENTITY = dict(a=1, b=0, c=0, d=1, tx=0, ty=0)


def symbol(op="button", name="cross", **changes):
    item = dict(op=op, name=name, color=WHITE, rect=SQUARE, layer=0, opacity=1,
                transform=IDENTITY, clip=dict(VIEW, x=0, y=0))
    return {**item, **changes}


def preview(*items):
    commands = [dict(item, order=i) for i, item in enumerate(items, 1)]
    return render.render(dict(frames=[dict(VIEW, commands=commands)]))


class GameArtPreview(unittest.TestCase):
    def test_button_icons_with_stacking_scale_and_combined_alpha(self):
        button = symbol(name="dpadRight", layer=1, opacity=.5,
                        transform=dict(IDENTITY, a=2, d=2, tx=4, ty=-7))
        blip = symbol("blip", "blip.0001", color=dict(WHITE, a=51))
        with patch.object(render, "read_texture", side_effect=AssertionError("unexpected file read")):
            svg = preview(button, blip, button)
        self.assertNotIn("href", svg)
        root = ET.fromstring(svg)
        self.assertEqual([e.text for e in root.findall(".//s:text", NS)], ["blip.0001"])
        ids = [e.get("id") for e in root.iter() if "id" in e.attrib]
        self.assertEqual(len(ids), len(set(ids)))
        first, second, _ = root.findall("s:g", NS)
        self.assertEqual(first.find("s:g", NS).get("opacity"), "0.2")
        self.assertEqual(second.get("opacity"), "0.5")
        group = second.find("s:g", NS)
        self.assertEqual(group.get("transform"), "matrix(2 0 0 2 4 -7)")
        tile=group.find("s:g", NS)
        self.assertEqual(tile.get("data-button"), "dpadRight")
        self.assertEqual(tile.get("transform"), "translate(20 12) scale(1)")
        self.assertEqual(tile.find("s:g", NS).get("transform"), "rotate(90 16 16)")
        self.assertEqual(len(tile.findall(".//s:path",NS)),3)

    def test_names_and_sizes(self):
        for name in ("cross", "circle", "square", "triangle", "dpadUp", "dpadRight", "dpadDown",
                     "dpadLeft", "l1", "r1", "l2", "r2", "l3", "r3", "touchpad"):
            root=ET.fromstring(preview(symbol(name=name)))
            glyph=root.find(".//s:g[@data-button='"+name+"']",NS)
            self.assertIsNotNone(glyph)
            self.assertEqual(glyph.find("s:title",NS).text,name)
            self.assertTrue(any(c.tag.endswith(("circle","rect","path")) for c in glyph.iter()))
            if name in ("cross","circle","square","triangle","touchpad") or name.startswith("dpad"):
                self.assertIsNone(glyph.find(".//s:text",NS))
        for name, size in (("blip.0001", 8), ("blip.1609", 256)):
            self.assertIn(f">{name}</text>", preview(symbol("blip", name, rect=dict(SQUARE, width=size, height=size))))
        for op, invalid in (("button", ["Cross", "blip.0001", "options", [], "<image>"]),
                            ("blip", ["cross", "blip.0000", "blip.1610", "blip.010", "blip.00１2",
                                      "blip.+001", "blip.0011\n", "blipx1234", 1])):
            for name in invalid:
                with self.subTest(op=op, name=name), self.assertRaises(ValueError):
                    preview(symbol(op, name))

    def test_invalid_geometry_and_color(self):
        bad = [symbol(rect=dict(SQUARE, width=33)), symbol(rect=dict(SQUARE, x=17000)),
               symbol(radius=0), symbol(color=dict(WHITE, r=0)), symbol(color=dict(WHITE, a=True)),
               symbol(transform=dict(IDENTITY, a=0, b=1, c=-1, d=0)),
               symbol(transform=dict(IDENTITY, a=-1, d=-1))]
        for width, scale in ((7, 2), (257, .5), (8, .5), (256, 2)):
            bad.append(symbol(rect=dict(SQUARE, width=width, height=width),
                              transform=dict(IDENTITY, a=scale, d=scale)))
        for item in bad:
            with self.subTest(item=item), self.assertRaises(ValueError):
                preview(item)

    def test_clip_omits_whole_symbol_and_charges_geometry(self):
        transform = dict(IDENTITY, a=2, d=2, tx=4, ty=-7)
        clip = dict(x=44, y=17, width=64, height=64)
        visible = symbol(transform=transform, clip=clip)
        partial = dict(visible, clip=dict(clip, width=63))
        outside = symbol("blip", "blip.0004", rect=dict(SQUARE, y=1070))
        canvas = render.Canvas(VIEW)
        with patch.dict(render.LIMITS, geometryPoints=12):
            for item in (visible, partial, outside):
                canvas.command(item)
            self.assertEqual([e.text for e in canvas.svg.iter("title")], ["cross"])
            self.assertEqual((canvas.points, canvas.glyphs), (12, 0))
            with self.assertRaisesRegex(ValueError, "geometry budget"):
                canvas.command(partial)
