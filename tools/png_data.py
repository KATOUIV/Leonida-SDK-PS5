"""Decode one static PNG to unpremultiplied RGBA8 for offline HUD compilation.

All standard PNG sample depths and Adam7 are supported. Colour profiles, gamma,
orientation and other ancillary metadata are not applied or decompressed.
"""

from struct import iter_unpack, unpack, unpack_from
import zlib


MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_DIMENSION = 2048
MAX_RGBA_BYTES = 16 * 1024 * 1024
_SIGNATURE = b"\x89PNG\r\n\x1a\n"
# Colour type -> samples per pixel and allowed bit depths.
_FORMATS = {0: (1, (1, 2, 4, 8, 16)), 2: (3, (8, 16)), 3: (1, (1, 2, 4, 8)),
            4: (2, (8, 16)), 6: (4, (8, 16))}
_ADAM7 = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
          (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))
_BEFORE_PALETTE = {b"cHRM", b"gAMA", b"iCCP", b"sBIT", b"sRGB"}
_BEFORE_DATA = _BEFORE_PALETTE | {b"PLTE", b"tRNS", b"bKGD", b"hIST", b"pHYs", b"sPLT"}
_UNIQUE = (_BEFORE_DATA - {b"sPLT"}) | {b"IHDR", b"tIME", b"eXIf"}


def _chunks(data):
    view = memoryview(data)
    pos = len(_SIGNATURE)
    while pos < len(view):
        if len(view) - pos < 12:
            raise ValueError("truncated PNG chunk")
        length, tag = unpack_from(">I4s", view, pos)
        end = pos + 8 + length
        if end + 4 > len(view):
            raise ValueError("truncated PNG chunk data")
        if not tag.isalpha() or tag[2] & 32:
            raise ValueError("invalid PNG chunk type")
        if zlib.crc32(view[pos+4:end]) != unpack_from(">I", view, end)[0]:
            raise ValueError(f"PNG CRC mismatch in {tag.decode('ascii')}")
        yield tag, view[pos+8:end]
        pos = end + 4
        if tag == b"IEND":
            if pos != len(view):
                raise ValueError("trailing data after PNG IEND")
            return
    raise ValueError("missing PNG IEND")


def _parse(data):
    seen = set()
    compressed = bytearray()
    palette = transparency = None
    data_started = data_closed = False
    for tag, payload in _chunks(data):
        if not seen and tag != b"IHDR":
            raise ValueError("PNG must start with IHDR")
        if tag in (b"acTL", b"fcTL", b"fdAT"):
            raise ValueError("animated PNG (APNG) is unsupported")
        if tag in _UNIQUE:
            if tag in seen:
                raise ValueError(f"duplicate PNG {tag.decode('ascii')}")
            seen.add(tag)
        if data_started and tag != b"IDAT":
            data_closed = True
            if tag in _BEFORE_DATA:
                raise ValueError(f"PNG {tag.decode('ascii')} must precede IDAT")
        if tag in _BEFORE_PALETTE and palette is not None:
            raise ValueError(f"PNG {tag.decode('ascii')} must precede PLTE")

        if tag == b"IHDR":
            if len(payload) != 13:
                raise ValueError("invalid PNG IHDR length")
            width, height, depth, mode, compression, filtering, interlace = unpack(">IIBBBBB", payload)
            if not (1 <= width <= MAX_DIMENSION and 1 <= height <= MAX_DIMENSION
                    and width * height * 4 <= MAX_RGBA_BYTES):
                raise ValueError("PNG dimensions must be 1 to 2048 pixels per axis and fit 16 MiB RGBA")
            if mode not in _FORMATS or depth not in _FORMATS[mode][1]:
                raise ValueError("invalid PNG colour type or sample depth")
            if compression or filtering or interlace not in (0, 1):
                raise ValueError("invalid PNG compression, filter or interlace method")
        elif tag == b"PLTE":
            if mode in (0, 4) or transparency is not None or b"bKGD" in seen:
                raise ValueError("forbidden or misplaced PNG PLTE")
            if not 3 <= len(payload) <= 768 or len(payload) % 3 or (mode == 3 and len(payload)//3 > 1 << depth):
                raise ValueError("invalid PNG palette size")
            palette = bytes(payload)
        elif tag == b"tRNS":
            if mode == 3:
                if palette is None or not 1 <= len(payload) <= len(palette)//3:
                    raise ValueError("PNG tRNS requires a preceding palette of sufficient size")
                transparency = bytes(payload)
            else:
                if mode not in (0, 2) or len(payload) != (2 if mode == 0 else 6):
                    raise ValueError("invalid PNG tRNS colour type or length")
                transparency = unpack(">H" if mode == 0 else ">HHH", payload)
                if max(transparency) >= 1 << depth:
                    raise ValueError("PNG tRNS colour exceeds the sample depth")
        elif tag == b"IDAT":
            if data_closed:
                raise ValueError("PNG IDAT chunks must be consecutive")
            if mode == 3 and palette is None:
                raise ValueError("indexed PNG requires PLTE before IDAT")
            data_started = True
            compressed.extend(payload)
        elif tag == b"IEND":
            if payload or not compressed:
                raise ValueError("PNG requires nonempty IDAT and an empty IEND")
        elif tag == b"hIST" and (palette is None or len(payload) != 2 * (len(palette)//3)):
            raise ValueError("PNG hIST must match a preceding PLTE")
        elif tag == b"bKGD" and mode == 3:
            if palette is None or len(payload) != 1 or payload[0] >= len(palette)//3:
                raise ValueError("invalid indexed PNG background")
        elif not tag[0] & 32:
            raise ValueError(f"unsupported critical PNG chunk {tag.decode('ascii')}")

    if mode == 3:
        alpha = (transparency or b"").ljust(len(palette)//3, b"\xff")
        palette = tuple(palette[3*i:3*i+3] + bytes([a]) for i, a in enumerate(alpha))
    return width, height, depth, mode, interlace, compressed, palette, transparency


def _unfilter(kind, row, previous, step):
    if kind == 0:
        return
    if kind > 4:
        raise ValueError("invalid PNG scanline filter")
    for i, value in enumerate(row):
        left = row[i-step] if i >= step else 0
        up = previous[i]
        if kind == 1:
            predictor = left
        elif kind == 2:
            predictor = up
        elif kind == 3:
            predictor = (left + up) // 2
        else:
            corner = previous[i-step] if i >= step else 0
            # Paeth ties prefer the left neighbour and then the upper one.
            a, b = abs(up-corner), abs(left-corner)
            c = abs(left+up-2*corner)
            predictor = left if a <= b and a <= c else up if b <= c else corner
        row[i] = (value + predictor) & 255


def _rgba(row, count, depth, mode, palette, transparency):
    if depth < 8:
        mask = (1 << depth) - 1
        row = bytes((row[i//8] >> (8-depth-i%8)) & mask for i in range(0, count*depth, depth))
    if mode == 3:
        if max(row) >= len(palette):
            raise ValueError("PNG palette index out of bounds")
        return b"".join(palette[i] for i in row)

    alpha = None
    if transparency is not None:
        # Transparency compares the original sample, including the low byte.
        fmt = ">" + ("H" if depth == 16 else "B") * len(transparency)
        alpha = bytes(0 if pixel == transparency else 255 for pixel in iter_unpack(fmt, row))
    if depth == 16:
        row = bytes((sample + 128)//257 for sample, in iter_unpack(">H", row))
    elif depth < 8:
        scale = 255 // ((1 << depth) - 1)
        row = bytes(sample * scale for sample in row)
    if mode == 6:
        return row
    rgba = bytearray(count*4)
    if mode == 2:
        for i in range(3):
            rgba[i::4] = row[i::3]
    else:
        rgba[0::4] = rgba[1::4] = rgba[2::4] = row[::2] if mode == 4 else row
    rgba[3::4] = row[1::2] if mode == 4 else alpha or b"\xff" * count
    return rgba


def _decode_rows(width, height, depth, mode, interlace, compressed, palette, transparency):
    stream = zlib.decompressobj()
    source = memoryview(compressed)
    cursor = 0

    def read(size):
        # Limit both output and unconsumed_tail. Never flush a potentially
        # unbounded stream. A row is at most 16,385 bytes including its filter.
        nonlocal cursor
        result = bytearray()
        while len(result) < size and not stream.eof:
            block = stream.unconsumed_tail
            if not block:
                block = source[cursor:cursor+16384]
                cursor += len(block)
                if not block:
                    raise ValueError("truncated PNG zlib stream")
            result.extend(stream.decompress(block, size-len(result)))
        return result

    pixels = bytearray(width * height * 4)
    bits = _FORMATS[mode][0] * depth
    step = (bits + 7)//8
    for x0, y0, dx, dy in (_ADAM7 if interlace else ((0, 0, 1, 1),)):
        count = len(range(x0, width, dx))
        if not count or y0 >= height:
            continue
        stride = (count * bits + 7)//8
        previous = bytearray(stride)
        for y in range(y0, height, dy):
            encoded = read(stride + 1)
            if len(encoded) != stride + 1:
                raise ValueError("missing PNG scanline data")
            row = encoded[1:]
            _unfilter(encoded[0], row, previous, step)
            previous = row
            rgba = _rgba(row, count, depth, mode, palette, transparency)
            start = (y*width+x0)*4
            if dx == 1:
                pixels[start:start+len(rgba)] = rgba
            else:
                end = start + count*dx*4
                for channel in range(4):
                    pixels[start+channel:end:dx*4] = rgba[channel::4]
    if read(1):
        raise ValueError("excess PNG scanline data")
    if stream.unused_data or cursor != len(source):
        raise ValueError("trailing data in PNG zlib stream")
    return bytes(pixels)


def decode(data: bytes) -> tuple[int, int, bytes]:
    """Return width, height and top-down straight RGBA8, or raise ValueError."""
    if not isinstance(data, bytes):
        raise ValueError("expected PNG bytes")
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("PNG file exceeds 4 MiB")
    if not data.startswith(_SIGNATURE):
        raise ValueError("invalid PNG signature")
    parsed = _parse(data)
    try:
        return parsed[0], parsed[1], _decode_rows(*parsed)
    except zlib.error as exc:
        raise ValueError("invalid PNG zlib stream or checksum") from exc
