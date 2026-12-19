"""Render one zero-based offline simulator frame as a self-contained SVG."""

import argparse
import base64
from contextlib import ExitStack
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import struct
import sys
import xml.etree.ElementTree as ET
import zlib

import png_data
from sdk import PATH_PROFILES
from registry import ROOT, load, unique
from texture_assets import LIMITS as TEXTURE_LIMITS

BUDGETS = load(ROOT / "spec/profile.json")["limits"]
LIMITS = BUDGETS["draw"]
PAD_BUTTONS = frozenset(load(ROOT / "spec/modules/graphics.json")["types"]["PadButton"]["values"])
MAX_TRACE = 32 * 1024 * 1024
BASE = set("op layer order opacity transform clip".split())
FIELDS = {
    "rect": "rect color radius", "outline": "rect color radius width",
    "gradient": "rect first last axis", "line": "a b color width",
    "polyline": "points color width closed", "polygon": "points color",
    "circle": "center radius color", "arc": "center radius startDegrees sweepDegrees color width",
    "text": "position color text style metrics lines", "image": "bounds texture source tint",
    "button": "name rect color", "blip": "name rect color",
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def record(data, required, optional=""):
    keys = set(required.split())
    check(type(data) is dict and keys <= data.keys() <= keys | set(optional.split()), "invalid record fields")
    return data


def number(value, low=-1e7, high=1e7, *, integer=False):
    valid = type(value) is int or (not integer and type(value) is float)
    check(valid and low <= value <= high, "number outside preview bounds")
    return value


def positive(value):
    check(number(value) > 0, "positive length required")
    return value


def fmt(value):
    return format(value, ".12g")


def point(data):
    record(data, "x y")
    return number(data["x"]), number(data["y"])


def box(data):
    record(data, "x y width height")
    return number(data["x"]), number(data["y"]), number(data["width"], 0), number(data["height"], 0)


def rect(parent, bounds, **attrs):
    x, y, w, h = bounds
    return ET.SubElement(parent, "rect", x=fmt(x), y=fmt(y), width=fmt(w), height=fmt(h), **attrs)


def paint(color, attr="fill"):
    record(color, "r g b a")
    r, g, b, a = (number(color[k], 0, 255, integer=True) for k in "rgba")
    return {attr: f"#{r:02x}{g:02x}{b:02x}", attr+"-opacity": fmt(a/255)}


def draw_pad_icon(group, bounds, name):
    """Original vector guides for the simulator. The game resolves its own icons."""
    x,y,size,_ = bounds
    tile = ET.SubElement(group, "g", transform=f"translate({fmt(x)} {fmt(y)}) scale({fmt(size/32)})",
                         **{"data-button": name})
    ET.SubElement(tile, "title").text = name
    light, dark = "#f4f7ff", "#192139"
    strokes = {"stroke":light,"stroke-width":"2.45","stroke-linecap":"round",
               "stroke-linejoin":"round","fill":"none"}
    if name.startswith("dpad"):
        turn = {"dpadUp":0,"dpadRight":90,"dpadDown":180,"dpadLeft":270}[name]
        arrows = ET.SubElement(tile, "g", transform=f"rotate({turn} 16 16)")
        ET.SubElement(arrows, "path", d="M10 1h12v9h9v12h-9v9H10v-9H1V10h9Z",
                      fill=dark,stroke="#8e9cba",**{"stroke-width":"1.2","stroke-linejoin":"round"})
        ET.SubElement(arrows, "path", d="M11 2h10v9l-5 5-5-5Z", fill=light)
        ET.SubElement(arrows, "path", d="M16 4l3.5 5h-7Z", fill=dark)
    elif name in ("l1","l2","l3","r1","r2","r3","touchpad"):
        if name=="touchpad":
            rect(tile,(1,5,30,22),fill=dark,stroke=light,rx="4",**{"stroke-width":"1.6"})
            for cx in range(7,28,6):
                for cy in (11,16,21):
                    ET.SubElement(tile,"circle",cx=str(cx),cy=str(cy),r="1",fill=light)
            return
        if name.endswith("3"):
            ET.SubElement(tile,"circle",cx="16",cy="16",r="14.8",fill=dark,stroke=light,**{"stroke-width":"1.6"})
        else:
            rect(tile,(1,4,30,24),fill=dark,stroke=light,rx="5" if name.endswith("1") else "10",
                 **{"stroke-width":"1.6"})
        ET.SubElement(tile,"text",x="16",y="21",fill=light,**{"font-family":"sans-serif","font-weight":"700",
            "font-size":"14","text-anchor":"middle"}).text=name.upper()
    else:
        ET.SubElement(tile,"circle",cx="16",cy="16",r="15",fill=dark,stroke=light,**{"stroke-width":"1.4"})
        if name=="circle":
            ET.SubElement(tile,"circle",cx="16",cy="16",r="8",**strokes)
        else:
            shapes={"cross":"M10 10l12 12M22 10 10 22","square":"M9 9h14v14H9Z","triangle":"M16 7 25 23H7Z"}
            ET.SubElement(tile,"path",d=shapes[name],**strokes)


def label(text):
    check(type(text) is str and len(text.encode("utf-8")) <= 2048, "invalid text length")
    check(not re.search(r"[\x00-\x09\x0b-\x1f\x7f-\x9f\ufffe\uffff]", text), "invalid text character")
    return text


def asset(path, suffix):
    check(type(path) is str and path.startswith("assets/") and path.endswith(suffix)
          and len(path) <= 160 and len(path.split("/")) <= 8
          and all(re.fullmatch(r"[A-Za-z0-9_-](?:[A-Za-z0-9._-]{0,62}[A-Za-z0-9_-])?", part)
                  for part in path.split("/")), "invalid asset name")


def rgba_png(width, height, pixels):
    """Encode only decoded RGBA pixels. Never carry input metadata into the SVG."""
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    stride = width * 4
    rows = b"".join(b"\0" + pixels[i:i+stride] for i in range(0, len(pixels), stride))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


def directory(stack, name, parent=None):
    # Pin each directory while opening its child. A path check followed by
    # opening the assembled filename would allow symlinks to race validation.
    check(os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY"),
          "PNG previews require support for directory-relative opens without symlinks")
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    stack.callback(os.close, fd)
    return fd


def read_texture(root, path, limit):
    asset(path, ".png")
    parts = path.split("/")[1:]
    with ExitStack() as stack:
        parent = root
        for part in parts[:-1]:
            parent = directory(stack, part, parent)
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        stack.callback(os.close, fd)
        info = os.fstat(fd)
        check(stat.S_ISREG(info.st_mode), "expected a regular PNG file")
        check(0 < info.st_size <= limit, "PNG file or aggregate asset budget exceeded")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(limit+1)
        check(len(data) == info.st_size, "PNG size changed during read")
        return data


def texture_table(items, *, decoded):
    """Snapshot a Textures v1 bank or its trace inventory without retaining mutable records."""
    check(type(items) is dict and len(items) <= TEXTURE_LIMITS["assets"], "invalid texture inventory size")
    remaining = TEXTURE_LIMITS["texturePixels"]
    table, seen = {}, set()
    for path, item in items.items():
        asset(path, ".png")
        check(path.lower() not in seen, "colliding texture paths")
        seen.add(path.lower())
        if decoded:
            record(item, "width height rgba", "bytes kind")
            check(item.get("kind", "png") == "png", "invalid texture kind")
            if "bytes" in item:
                number(item["bytes"], 1, TEXTURE_LIMITS["textureFileBytes"], integer=True)
        else:
            record(item, "width height rgbaSha256")
        width, height = (number(item[k], 1, TEXTURE_LIMITS["textureEdge"], integer=True)
                         for k in ("width", "height"))
        remaining -= width * height
        check(remaining >= 0, "texture pixel budget exceeded")
        if decoded:
            value = item["rgba"]
            check(type(value) is bytes and len(value) == 4*width*height, "invalid texture pixels")
        else:
            value = item["rgbaSha256"]
            check(type(value) is str and re.fullmatch("[0-9a-f]{64}", value), "invalid texture digest")
        table[path] = width, height, value
    return table


class Images:
    """Frame-local PNG definitions. Crops and tints share the same source pixels."""

    def __init__(self, defs, *, root=None, bank=None, prefix="", inventory=None):
        self.root, self.defs, self.bank = root, defs, bank
        self.prefix, self.inventory = prefix, inventory
        self.textures, self.images, self.tints = {}, {}, {}
        self.files_left = BUDGETS["package"]["assetBytes"]
        self.rgba_left = LIMITS["textureBytes"]

    def source(self, path):
        if self.bank is not None:
            check(path in self.bank, "missing texture in panel")
            return self.bank[path]
        check(self.root is not None, "no texture directory")
        if self.inventory is not None:
            check(path in self.inventory, "texture missing from trace inventory")
        raw = read_texture(self.root, path, min(self.files_left, png_data.MAX_FILE_BYTES))
        self.files_left -= len(raw)
        return png_data.decode(raw)

    def texture(self, path):
        if path not in self.textures:
            check(len(self.textures) < LIMITS["textures"], "texture count exceeded")
            width, height, pixels = self.source(path)
            check(0 < max(width, height) <= LIMITS["textureEdge"] and len(pixels) <= self.rgba_left,
                  "decoded texture budget exceeded")
            self.rgba_left -= len(pixels)
            key = width, height, hashlib.sha256(pixels).hexdigest()
            if self.inventory is not None:
                check(self.inventory[path] == key, "texture does not match trace inventory")
            if key not in self.images:
                name = f"{self.prefix}texture{len(self.images)}"
                clean = base64.b64encode(rgba_png(width, height, pixels)).decode("ascii")
                # Avoid sampling adjacent sprites while enlarging an atlas crop.
                ET.SubElement(self.defs, "image", id=name, width=str(width), height=str(height),
                              href="data:image/png;base64," + clean, **{"image-rendering": "pixelated"})
                self.images[key] = name
            self.textures[path] = self.images[key], width, height
        return self.textures[path]

    def tint(self, rgb):
        if rgb not in self.tints:
            name = f"{self.prefix}tint{len(self.tints)}"
            effect = ET.SubElement(self.defs, "filter", id=name, **{"color-interpolation-filters": "sRGB"})
            transfer = ET.SubElement(effect, "feComponentTransfer")
            for channel, value in zip("RGB", rgb):
                ET.SubElement(transfer, "feFunc" + channel, type="linear", slope=fmt(value/255))
            self.tints[rgb] = f"url(#{name})"
        return self.tints[rgb]

    def draw(self, group, path, source, bounds, color):
        name, width, height = self.texture(path)
        sx, sy, sw, sh = source
        check(sx+sw <= width and sy+sh <= height, "image crop exceeds texture")
        x, y, w, h = bounds
        crop = ET.SubElement(group, "svg", x=fmt(x), y=fmt(y), width=fmt(w), height=fmt(h),
                             viewBox=" ".join(map(fmt, source)), preserveAspectRatio="none", overflow="hidden")
        use = ET.SubElement(crop, "use", href="#" + name, opacity=fmt(color["a"]/255))
        rgb = tuple(color[k] for k in "rgb")
        if rgb != (255, 255, 255):
            use.set("filter", self.tint(rgb))


class Canvas:
    """Only fixed SVG tags and validated numbers enter attributes. Text stays literal."""

    def __init__(self, frame, assets=None, *, inventory=None):
        width = number(frame.get("width"), 1, 8192, integer=True)
        height = number(frame.get("height"), 1, 8192, integer=True)
        logical = max(1, math.floor(width * 1080 / height + 0.5))
        self.logical_width = logical
        self.svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(width),
                              height=str(height), viewBox=f"0 0 {logical} 1080")
        self.defs = ET.SubElement(self.svg, "defs")
        self.images = Images(self.defs, root=assets, inventory=inventory) if assets is not None else None
        self.prefixes = set()
        self.clips = {}
        self.glyphs = self.points = 0

    def use_textures(self, textures, prefix):
        """Switch panels without filesystem access. None explicitly selects placeholders."""
        check(type(prefix) is str and re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,47}", prefix),
              "invalid texture prefix")
        if textures is None:
            self.images = None
            return
        check(prefix not in self.prefixes, "duplicate texture prefix")
        bank = texture_table(textures, decoded=True)
        self.images = Images(self.defs, bank=bank, prefix=prefix + "-")
        self.prefixes.add(prefix)

    def clip(self, bounds):
        if bounds not in self.clips:
            name = f"clip{len(self.clips)}"
            rect(ET.SubElement(self.defs, "clipPath", id=name, clipPathUnits="userSpaceOnUse"), bounds)
            self.clips[bounds] = f"url(#{name})"
        return self.clips[bounds]

    def command(self, c, *, round_paths=False):
        op = c["op"]
        transform = record(c["transform"], "a b c d tx ty")
        values = [number(transform[k]) for k in ("a", "b", "c", "d", "tx", "ty")]
        a, b, u, v = values[:4]
        check(a == v and b == -u and 1/64 - 1e-8 <= math.hypot(a, b) <= 64 + 1e-8,
              "expected a uniform scale and rotation")
        # A clip lives in display coordinates. Apply it outside the local transform.
        clip = box(c["clip"])
        outer = ET.SubElement(self.svg, "g", {"clip-path": self.clip(clip),
                                              "opacity": fmt(number(c["opacity"], 0, 1))})
        group = ET.SubElement(outer, "g", transform="matrix(" + " ".join(map(fmt, values)) + ")")
        if op in ("rect", "outline", "gradient"):
            self.points += 4
            x, y, w, h = bounds = box(c["rect"])
            if op == "gradient":
                check(c["axis"] in ("horizontal", "vertical"), "invalid gradient")
                horizontal = c["axis"] == "horizontal"
                name = f"gradient{c['order']}"
                grad = ET.SubElement(self.defs, "linearGradient", id=name, x1="0", y1="0",
                                     x2="1" if horizontal else "0", y2="0" if horizontal else "1")
                for i, key in enumerate(("first", "last")):
                    color = paint(c[key], "stop")
                    ET.SubElement(grad, "stop", offset=str(i), **{"stop-color": color["stop"],
                                                                    "stop-opacity": color["stop-opacity"]})
                rect(group, bounds, fill=f"url(#{name})")
            else:
                radius = number(c["radius"], 0, min(w, h)/2)
                if op == "rect":
                    rect(group, bounds, rx=fmt(radius), **paint(c["color"]))
                else:
                    width = positive(c["width"])
                    check(width <= min(w, h)/2, "border exceeds bounds")
                    rect(group, (x+width/2, y+width/2, w-width, h-width), fill="none",
                         rx=fmt(max(0, radius-width/2)), **{"stroke-width": fmt(width)},
                         **paint(c["color"], "stroke"))
        elif op == "line":
            self.points += 2
            x, y = point(c["a"])
            u, v = point(c["b"])
            ET.SubElement(group, "line", x1=fmt(x), y1=fmt(y), x2=fmt(u), y2=fmt(v),
                          **self.stroke(c))
        elif op in ("polygon", "polyline"):
            closed = c.get("closed", True)
            vertices = c["points"]
            check(type(closed) is bool and type(vertices) is list
                  and (3 if closed else 2) <= len(vertices) <= 256, "invalid vertex list")
            self.points += len(vertices)
            coords = " ".join(f"{fmt(x)},{fmt(y)}" for x, y in map(point, vertices))
            style = paint(c["color"]) if op == "polygon" else self.stroke(c)
            if round_paths and op == "polyline":
                style.update({"stroke-linecap":"round", "stroke-linejoin":"round"})
            ET.SubElement(group, "polygon" if closed else "polyline", points=coords, **style)
        elif op in ("circle", "arc"):
            self.points += 1
            x, y = point(c["center"])
            radius = positive(c["radius"])
            if op == "circle":
                ET.SubElement(group, "circle", cx=fmt(x), cy=fmt(y), r=fmt(radius), **paint(c["color"]))
            else:
                stroke = self.stroke(c)
                check(c["width"] <= 2*radius, "stroke exceeds arc diameter")
                start = number(c["startDegrees"])
                sweep = number(c["sweepDegrees"], -360, 360)
                if abs(sweep) == 360:
                    ET.SubElement(group, "circle", cx=fmt(x), cy=fmt(y), r=fmt(radius), **stroke)
                elif sweep:
                    def at(angle):
                        angle = math.radians(angle)
                        return f"{fmt(x+radius*math.cos(angle))} {fmt(y+radius*math.sin(angle))}"
                    flags = f"{int(abs(sweep) > 180)} {int(sweep > 0)}"
                    d = f"M {at(start)} A {fmt(radius)} {fmt(radius)} 0 {flags} {at(start+sweep)}"
                    ET.SubElement(group, "path", d=d, **stroke)
        elif op in ("button", "blip"):
            self.points += 4
            self.symbol(group, c, values, clip)
        elif op == "text":
            self.text(group, c)
        elif op == "image":
            self.points += 4
            asset(c["texture"], ".png")
            color = paint(c["tint"], "stroke")
            x, y, w, h = source = box(c["source"])
            check(x >= 0 and y >= 0 and w > 0 and h > 0 and x+w <= LIMITS["textureEdge"]
                  and y+h <= LIMITS["textureEdge"] and all(n % 1 == 0 for n in (x, y, w, h)),
                  "invalid image crop")
            x, y, w, h = bounds = box(c["bounds"])
            if self.images is not None:
                self.images.draw(group, c["texture"], source, bounds, c["tint"])
            else:
                ET.SubElement(group, "title").text = "Image placeholder"
                rect(group, bounds, fill="#64748b", **{"fill-opacity": "0.35"}, **color)
                ET.SubElement(group, "path", d=f"M {fmt(x)} {fmt(y)} l {fmt(w)} {fmt(h)} "
                              f"M {fmt(x+w)} {fmt(y)} l {fmt(-w)} {fmt(h)}", fill="none", **color)
        check(self.points <= LIMITS["geometryPoints"], "geometry budget exceeded")

    def symbol(self, group, c, transform, clip):
        """Use a text label in the reserved square. Desktop previews have no game artwork."""
        name = c["name"]
        if c["op"] == "button":
            check(type(name) is str and name in PAD_BUTTONS, "invalid button name")
        else:
            check(type(name) is str and re.fullmatch(r"blip\.[0-9]{4}", name)
                  and 1 <= int(name[5:]) <= 1609, "invalid blip ID")
        color = paint(c["color"])
        check(color["fill"] == "#ffffff", "expected white symbol color")
        x, y, w, h = bounds = box(c["rect"])
        scale, b, _, _, tx, ty = transform
        check(scale > 0 and abs(b) <= 1e-10, "rotated symbols are unsupported")
        check(w == h and 8 <= w <= 256 and 8 <= w*scale <= 256, "invalid symbol size")
        left, top, size = x*scale+tx, y*scale+ty, w*scale
        check(max(abs(left), abs(top)) <= 16384, "symbol outside canvas range")
        cx, cy, cw, ch = clip
        if (left < max(cx, 0) or top < max(cy, 0) or left+size > min(cx+cw, self.logical_width)
                or top+size > min(cy+ch, 1080)):
            return
        # A combined panel can fold its opacity into the alpha channel.
        group.set("opacity", color["fill-opacity"])
        if c["op"] == "button":
            draw_pad_icon(group, bounds, name)
            return
        ET.SubElement(group, "title").text = f"blip placeholder: {name}"
        rect(group, bounds, fill="#243044")
        font = min(w*0.4, w*1.4/len(name))
        ET.SubElement(group, "text", x=fmt(x+w/2), y=fmt(y+h/2+font*0.33), fill=color["fill"],
                      **{"font-size": fmt(font), "font-family": "monospace", "text-anchor": "middle"}).text = name

    @staticmethod
    def stroke(c):
        return {"fill": "none", "stroke-width": fmt(positive(c["width"])),
                "stroke-linejoin": "bevel", **paint(c["color"], "stroke")}

    def text(self, group, c):
        label(c["text"])
        x, y = point(c["position"])
        style = record(c["style"], "size align lineHeight overflow maxLines", "maxWidth font")
        size = number(style["size"], 4, 256)
        step = number(style["lineHeight"], size, 4*size)
        if "maxWidth" in style:
            positive(style["maxWidth"])
        if "font" in style:
            asset(style["font"], ".ttf")
        check(style["align"] in ("left", "right", "center") and style["overflow"] in ("wrap", "clip", "ellipsis"),
              "invalid text style")
        metrics = record(c["metrics"], "width height lines glyphs baseline truncated")
        baseline = number(metrics["baseline"], 0, step)
        number(metrics["width"], 0)
        number(metrics["height"], 0)
        check(type(metrics["truncated"]) is bool, "invalid truncation flag")
        lines = c["lines"]
        # In a Lua trace an empty nested array can encode as an empty object.
        if lines == {}:
            lines = []
        limit = number(style["maxLines"], 1, 32, integer=True)
        check(type(lines) is list and len(lines) == number(metrics["lines"], 0, limit, integer=True),
              "invalid line count")
        total = 0
        color = paint(c["color"])
        for line in lines:
            record(line, "x y width glyphs text")
            text = label(line["text"])
            left, top = x+number(line["x"]), y+number(line["y"])
            width = number(line["width"], 0)
            count = number(line["glyphs"], 0, 2048, integer=True)
            check(bool(text) == bool(count) and count <= len(text), "invalid line text")
            total += count
            if count == 0:
                continue
            advance = size*0.6*count
            target = group
            if width < advance - 1e-8:
                target = ET.SubElement(group, "g", {"clip-path": self.clip((left, top, width, step))})
            # Line offsets already include the alignment. Recover the anchor
            # so SVG viewers without textLength keep the same right edge or center.
            # A clipped run keeps its original start so the crop removes the tail.
            align = "left" if width < advance - 1e-8 else style["align"]
            anchor, fraction = {"left": ("start", 0), "center": ("middle", .5), "right": ("end", 1)}[align]
            ET.SubElement(target, "text", x=fmt(left+width*fraction), y=fmt(top+baseline), textLength=fmt(advance),
                          **{"text-anchor": anchor},
                          lengthAdjust="spacingAndGlyphs", **{"font-family": "system-ui, sans-serif",
                          "font-size": fmt(size), "font-weight": "500", "xml:space": "preserve"}, **color).text = text
        self.glyphs += total
        check(number(metrics["glyphs"], 0, LIMITS["glyphs"], integer=True) == total
              and self.glyphs <= LIMITS["glyphs"], "invalid glyph budget")


def render(trace, frame=0, *, assets=None):
    """Return a static SVG. Only an explicit assets directory enables PNG reads."""
    check(type(trace) is dict and type(trace.get("frames")) is list, "expected simulator frames")
    check(type(frame) is int and 0 <= frame < len(trace["frames"]), "frame index outside trace")
    current = trace["frames"][frame]
    check(type(current) is dict and type(current.get("commands")) is list, "expected a frame command list")
    commands = current["commands"]
    check(len(commands) <= LIMITS["commands"], "command budget exceeded")
    orders = set()
    for c in commands:
        check(type(c) is dict and type(c.get("op")) is str and c["op"] in FIELDS, "unknown drawing operation")
        check(c.keys() == BASE | set(FIELDS[c["op"]].split()), "invalid drawing fields")
        number(c["layer"], -128, 127, integer=True)
        order = number(c["order"], 1, len(commands), integer=True)
        check(order not in orders, "duplicate submission order")
        orders.add(order)
    with ExitStack() as stack:
        root = directory(stack, Path(assets)) if assets is not None else None
        inventory = None
        if root is not None and "textureInventory" in trace:
            inventory = texture_table(trace["textureInventory"], decoded=False)
        canvas = Canvas(current, root, inventory=inventory)
        for c in sorted(commands, key=lambda command: (command["layer"], command["order"])):
            canvas.command(c, round_paths=trace.get("profile") in PATH_PROFILES)
    ET.indent(canvas.svg, space="  ")
    return ET.tostring(canvas.svg, encoding="unicode") + "\n"


def main(argv=None, *, renderer=render, description=__doc__):
    cli = argparse.ArgumentParser(description=description)
    cli.add_argument("trace", type=Path)
    cli.add_argument("--frame", type=int, default=0, help="zero-based frame number (default 0)")
    cli.add_argument("--out", type=Path, help="SVG destination (default stdout)")
    if renderer is render:
        cli.add_argument("--assets", type=Path, metavar="DIR",
                         help="embed PNG textures from this package's assets directory")
    args = cli.parse_args(argv)
    try:
        check(args.trace.is_file() and args.trace.stat().st_size <= MAX_TRACE, "expected a trace up to 32 MiB")
        trace = json.loads(args.trace.read_text(encoding="utf-8"), object_pairs_hook=unique)
        svg = renderer(trace, args.frame, assets=args.assets) if renderer is render else renderer(trace, args.frame)
        if args.out:
            check(args.out.suffix.lower() == ".svg" and not args.out.is_symlink()
                  and not (args.out.exists() and args.out.samefile(args.trace)), "use a separate .svg file")
            args.out.write_text(svg, encoding="utf-8")
        else:
            sys.stdout.buffer.write(svg.encode("utf-8"))
    except (OSError, ValueError, RecursionError, OverflowError) as exc:
        print(f"Render failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
