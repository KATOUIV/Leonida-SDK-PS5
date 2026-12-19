"""Compile one PNG into a portable Canvas drawing module. No Lua is executed."""

import argparse
import json
import math
import os
from pathlib import Path
import stat
import sys

import png_data
from manifest import SEGMENT


def _runs(width, height, rgba, budget, vertical):
    """Match equal runs across adjacent lines. Completed rectangles never split."""
    pixels = memoryview(rgba).cast("I")
    outer, inner, stride, step = (width, height, 1, width) if vertical else (height, width, width, 1)
    result = []
    previous = {}
    for line in range(outer):
        current = {}
        pos = line * stride
        start = 0
        while start < inner:
            colour = pixels[pos]
            end = start + 1
            pos += step
            while end < inner and pixels[pos] == colour:
                pos += step
                end += 1
            key = (start, end, colour)
            if key in previous:
                rect = previous[key]
                rect[2 if vertical else 3] += 1
                current[key] = rect
            elif rgba[4*(line*stride + start*step)+3]:
                if len(result) >= budget:
                    return None
                coords = [line, start, 1, end-start] if vertical else [start, line, end-start, 1]
                rect = coords + list(colour.to_bytes(4, sys.byteorder))
                result.append(rect)
                current[key] = rect
            start = end
        previous = current
    return result


def _merge(width, height, pixels, budget):
    across = _runs(width, height, pixels, budget, False)
    if across is not None and len(across) < 2:
        return across
    down = _runs(width, height, pixels, budget if across is None else len(across)-1, True)
    return down if down is not None else across


# For explicit reductions assume sRGB and average in linear light. Weight the
# colour by coverage and alpha so hidden RGB cannot bleed into a visible edge.
_LINEAR = tuple(v/12.92 if v <= 0.04045 else ((v+0.055)/1.055)**2.4
                for v in (i/255 for i in range(256)))


def _srgb(value):
    channel = 12.92*value if value <= 0.0031308 else 1.055*value**(1/2.4)-0.055
    return min(255, int(channel*255 + 0.5))


def _coverage(size, target):
    """Exact overlap lengths in units of 1/target of a source pixel."""
    spans = []
    for i in range(target):
        left, right = i*size, (i+1)*size
        spans.append([(j, min(right, (j+1)*target) - max(left, j*target))
                      for j in range(left//target, (right-1)//target+1)])
    return spans


def _reduce(width, height, pixels, w, h):
    columns = _coverage(width, w)
    area = width*height
    result = bytearray()
    for rows in _coverage(height, h):
        for cols in columns:
            r = g = b = 0.0
            alpha = 0
            for y, wy in rows:
                start = y*width
                for x, wx in cols:
                    pos = (start+x)*4
                    weight = pixels[pos+3]*wx*wy
                    if weight:
                        alpha += weight
                        r += _LINEAR[pixels[pos]] * weight
                        g += _LINEAR[pixels[pos+1]] * weight
                        b += _LINEAR[pixels[pos+2]] * weight
            a = (alpha + area//2)//area
            if a:
                result.extend((_srgb(r/alpha), _srgb(g/alpha), _srgb(b/alpha), a))
            else:
                result.extend(b"\0\0\0\0")
    return bytes(result)


def _fit(width, height, pixels, budget):
    longest = max(width, height)

    def dimensions(side):
        return tuple(max(1, (n*side + longest//2)//longest) for n in (width, height))

    # Bound the cost of trying multiple sizes on a 2048-square source. Each
    # trial uses the same base to avoid blurring repeatedly downscaled pixels.
    side = min(longest, int(256 * math.sqrt(longest / min(width, height))))
    bw, bh = dimensions(side)
    if side != longest:
        pixels = _reduce(width, height, pixels, bw, bh)
    while side:
        if side < longest:
            w, h = dimensions(side)
            candidate = pixels if side == max(bw, bh) else _reduce(bw, bh, pixels, w, h)
            rectangles = _merge(w, h, candidate, budget)
            if rectangles:
                return w, h, rectangles
        # Try every short side near the budget. A grid with at most budget
        # cells is guaranteed to fit even when none of its colours coincide.
        smaller = side - max(1, side//5)
        while smaller+1 < side and math.prod(dimensions(smaller+1)) <= budget:
            smaller += 1
        side = smaller
    raise ValueError("the image would be invisible at this budget")


def _module(width, height, w, h, rectangles):
    rows = "\n".join("    {" + ",".join(map(str, rect)) + "}," for rect in rectangles)
    return f'''-- Canvas HUD. Values are x, y, width, height, red, green, blue and alpha.
local L = require("@leonida/sdk")
local rects = {{
{rows}
}}
local M = {{width={width}, height={height}, commands=#rects}}

function M.draw(x, y, width, height)
    if type(x) ~= "number" or type(y) ~= "number" or type(width) ~= "number" or type(height) ~= "number"
        or not (width > 0 and width <= 3840 and height > 0 and height <= 2160
            and x >= -16384 and x + width <= 16384 and y >= -16384 and y + height <= 16384) then
        return false, "INVALID_ARGUMENT"
    end
    local usage, problem = L.Graphics.usage()
    if not usage then return false, problem and problem.code or "DENIED" end
    if usage.commands + #rects > 72 or usage.points + 4 * #rects > 4096 then
        return false, "LIMIT"
    end
    local sx, sy = width / {w}, height / {h}
    for _, v in ipairs(rects) do
        local _, err = L.Draw.rect(
            {{x=x+sx*v[1], y=y+sy*v[2], width=sx*v[3], height=sy*v[4]}},
            {{r=v[5], g=v[6], b=v[7], a=v[8]}})
        if err then return false, err.code end
    end
    return true, "OK"
end

return M
'''


def compile_png(data: bytes, *, budget=60, fit=False) -> tuple[str, dict]:
    """Return portable source and a report. Only fit=True permits resampling."""
    if type(budget) is not int or not 1 <= budget <= 72:
        raise ValueError("budget must be an integer from 1 to 72")
    if type(fit) is not bool:
        raise ValueError("fit must be a boolean")
    width, height, rgba = png_data.decode(data)
    w, h = width, height
    rectangles = _merge(width, height, rgba, budget)
    if rectangles is None:
        if not fit:
            raise ValueError(f"exact PNG drawing exceeds {budget} commands. Use --fit to allow resampling")
        w, h, rectangles = _fit(width, height, rgba, budget)
    if not rectangles:
        raise ValueError("PNG is fully transparent")
    source = _module(width, height, w, h, rectangles)
    report = dict(width=width, height=height, gridWidth=w, gridHeight=h, budget=budget,
                  commands=len(rectangles), points=len(rectangles)*4, bytes=len(source.encode("ascii")),
                  quality="exact" if (w, h) == (width, height) else "resampled")
    return source, report


def _read(path):
    info = path.lstat()
    if path.suffix.lower() != ".png" or not stat.S_ISREG(info.st_mode):
        raise ValueError("expected a regular .png input file")
    if info.st_size > png_data.MAX_FILE_BYTES:
        raise ValueError("PNG file exceeds 4 MiB")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        current = os.fstat(stream.fileno())
        if not stat.S_ISREG(current.st_mode) or not os.path.samestat(info, current):
            raise ValueError("PNG changed during inspection")
        return stream.read(png_data.MAX_FILE_BYTES + 1)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("png", type=Path)
    cli.add_argument("--out", type=Path, required=True, help="new .lua or .luau module")
    cli.add_argument("--budget", type=int, default=60, help="maximum number of rectangles, 1 to 72")
    cli.add_argument("--fit", action="store_true", help="allow proportional area resampling to fit the budget")
    args = cli.parse_args(argv)
    try:
        path = args.out
        if path.suffix not in (".lua", ".luau") or not SEGMENT.fullmatch(path.name):
            raise ValueError("choose a portable .lua or .luau output name")
        if path.exists() or path.is_symlink() or path.parent.is_symlink():
            raise ValueError("choose a new output file in a regular directory")
        source, report = compile_png(_read(args.png), budget=args.budget, fit=args.fit)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            try:
                stream.write(source.encode("ascii"))
                stream.flush()
            except OSError:
                stream.close()
                path.unlink(missing_ok=True)
                raise
        report["language"] = path.suffix[1:]
        print(json.dumps(report, indent=2))
        return 0
    except (OSError, ValueError) as exc:
        print(f"PNG compilation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
