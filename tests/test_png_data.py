"""Synthetic PNG fixtures. No image library, file access or mod execution."""
from pathlib import Path
import random
from struct import pack
import sys
import unittest
from unittest.mock import patch
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import png_data


SIG = b"\x89PNG\r\n\x1a\n"


def chunk(tag, data=b""):
    return pack(">I", len(data)) + tag + data + pack(">I", zlib.crc32(tag+data))


def header(width=1, height=1, depth=8, mode=6, compression=0, filtering=0, interlace=0):
    return chunk(b"IHDR", pack(">IIBBBBB", width, height, depth, mode, compression, filtering, interlace))


END = chunk(b"IEND")
PIXEL = bytes((0, 23, 71, 251, 128))
DATA = chunk(b"IDAT", zlib.compress(PIXEL))
ONE = SIG + header() + DATA + END


def png(raw, *, extra=b"", **options):
    return SIG + header(**options) + extra + chunk(b"IDAT", zlib.compress(raw)) + END


def filtered(kind, row, last, step):
    result = bytearray([kind])
    for i, current in enumerate(row):
        left = row[i-step] if i >= step else 0
        up = last[i]
        corner = last[i-step] if i >= step else 0
        guess = left + up - corner
        paeth = min((left, up, corner), key=lambda x: abs(x-guess))
        predictor = (0, left, up, (left+up)//2, paeth)[kind]
        result.append((current - predictor) % 256)
    return bytes(result)


def scanline(samples, depth):
    if depth < 8:
        # Nonzero padding tests that unused bits never become pixels.
        bits = "".join(format(x, f"0{depth}b") for x in samples)
        bits += "1" * (-len(bits) % 8)
        return int(bits, 2).to_bytes(len(bits)//8, "big")
    return pack(">" + ("H" if depth == 16 else "B") * len(samples), *samples)


# The Adam7 tile describes each pixel's pass number independently of the
# decoder's start coordinates and strides.
TILE = ("16462646", "77777777", "56565656", "77777777",
        "36463646", "77777777", "56565656", "77777777")


def fixture(mode, depth, width, height, interlaced):
    rng = random.Random(4901)
    maximum = (1 << depth) - 1
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[mode]
    palette = [bytes((i, 255-i, i//3, 0 if i == 0 else 127 if i == 1 else 255))
               for i in range(maximum+1)] if mode == 3 else None
    extra = b""
    if palette:
        extra = chunk(b"PLTE", b"".join(colour[:3] for colour in palette)) + chunk(b"tRNS", b"\x00\x7f")
    pixels = []
    expected = bytearray()
    for _ in range(width*height):
        pixel = tuple(rng.randrange(maximum+1) for _ in range(channels))
        pixels.append(pixel)
        values = [(v*255 + maximum//2)//maximum for v in pixel]
        if mode == 3:
            expected.extend(palette[pixel[0]])
        else:
            expected.extend(values[:1]*3 if mode in (0, 4) else values[:3])
            expected.append(values[-1] if mode in (4, 6) else 255)

    raw = bytearray()
    for number in range(1, 8 if interlaced else 2):
        previous = None
        for y in range(height):
            samples = [v for x in range(width) if not interlaced or int(TILE[y%8][x%8]) == number
                       for v in pixels[y*width+x]]
            if not samples:
                continue
            row = scanline(samples, depth)
            raw.extend(filtered((number+y) % 5, row, previous or bytes(len(row)), (depth*channels+7)//8))
            previous = row
    image = png(raw, width=width, height=height, depth=depth, mode=mode,
                interlace=int(interlaced), extra=extra)
    return image, bytes(expected)


class PngData(unittest.TestCase):
    def invalid(self, *images):
        for image in images:
            with self.subTest(header=image[:36] if isinstance(image, bytes) else type(image)):
                with self.assertRaisesRegex(ValueError, "PNG"):
                    png_data.decode(image)

    def test_all_standard_depths_and_adam7(self):
        for mode, depths in ((0, (1, 2, 4, 8, 16)), (2, (8, 16)), (3, (1, 2, 4, 8)),
                             (4, (8, 16)), (6, (8, 16))):
            for depth in depths:
                for interlace in (False, True):
                    with self.subTest(mode=mode, depth=depth, interlace=interlace):
                        source, expected = fixture(mode, depth, 19, 17, interlace)
                        result = png_data.decode(source)
                        self.assertEqual(result, (19, 17, expected))
                        self.assertIs(type(result[2]), bytes)

    def test_adam7_skips_empty_passes(self):
        for width, height in ((1, 1), (1, 13), (11, 1), (2, 3), (3, 2), (5, 6)):
            for mode, depth in ((3, 1), (0, 4), (6, 8)):
                with self.subTest(size=(width, height), mode=mode):
                    source, expected = fixture(mode, depth, width, height, True)
                    self.assertEqual(png_data.decode(source), (width, height, expected))

    def test_straight_alpha_and_transparent_colour_keys(self):
        self.assertEqual(png_data.decode(ONE), (1, 1, PIXEL[1:]))
        self.assertEqual(png_data.decode(png(b"\x00\x01\x02\x03\x00"))[2], b"\x01\x02\x03\x00")
        gray = png(b"\x00\x1b", width=4, depth=2, mode=0, extra=chunk(b"tRNS", pack(">H", 1)))
        self.assertEqual(png_data.decode(gray)[2], bytes.fromhex("000000ff 55555500 aaaaaaff ffffffff"))
        rgb = png(b"\x00\x01\x02\x03\x01\x02\x04", width=2, mode=2,
                  extra=chunk(b"PLTE", b"\x00\x11\x22") + chunk(b"tRNS", pack(">3H", 1, 2, 3)))
        self.assertEqual(png_data.decode(rgb)[2], bytes.fromhex("01020300 010204ff"))
        # Distinct 16-bit values round to the same 8-bit output. The original
        # low byte must still determine which one is transparent.
        for mode, channels in ((0, 1), (2, 3)):
            key = pack(">H", 0x8080) * channels
            other = pack(">H", 0x8081) * channels
            image = png(b"\0"+key+other, width=2, mode=mode, depth=16, extra=chunk(b"tRNS", key))
            self.assertEqual(png_data.decode(image)[2], bytes.fromhex("80808000 808080ff"))

    def test_split_idat_and_ignored_ancillary_chunks(self):
        packed = zlib.compress(PIXEL)
        parts = b"".join(chunk(b"IDAT", bytes([b])) for b in packed)
        image = (SIG + header() + chunk(b"gAMA", pack(">I", 45455)) + chunk(b"vpAg", b"hello")
                 + chunk(b"IDAT") + parts + chunk(b"IDAT") + chunk(b"tEXt", b"Title\0Sample") + END)
        self.assertEqual(png_data.decode(image), (1, 1, PIXEL[1:]))

    def test_multiple_zlib_input_blocks_and_long_rows(self):
        image, expected = fixture(2, 16, 2048, 4, False)
        self.assertGreater(len(image), 32768)
        self.assertEqual(png_data.decode(image), (2048, 4, expected))

    def test_file_size_and_rgba_limits(self):
        image = SIG + header() + DATA + chunk(b"vpAg", bytes(4*1024*1024-len(ONE)-12)) + END
        self.assertEqual(png_data.decode(image)[2], PIXEL[1:])
        self.invalid(image+b"x")
        compressor = zlib.compressobj()
        packed = b"".join(compressor.compress(bytes(8193)) for _ in range(2048)) + compressor.flush()
        source = SIG + header(2048, 2048) + chunk(b"IDAT", packed) + END
        w, h, rgba = png_data.decode(source)
        self.assertEqual((w, h, len(rgba)), (2048, 2048, 16*1024*1024))
        self.assertEqual(rgba.count(0), len(rgba))

    def test_invalid_headers_and_chunk_envelopes(self):
        self.invalid(None, b"", b"not a PNG", SIG, SIG+END, SIG+DATA+END, SIG+header()+END,
                     SIG+chunk(b"IHDR", bytes(12))+DATA+END, ONE+b"x", ONE+END, ONE[:-12],
                     SIG+header()+DATA+chunk(b"IEND", b"x"), SIG+pack(">I", 0xffffffff)+b"IDAT"+END)
        for size in range(len(ONE)):
            self.invalid(ONE[:size])
        for options in (dict(width=0), dict(height=0), dict(width=2049), dict(height=2049),
                        dict(width=0xffffffff), dict(mode=5), dict(mode=2, depth=4), dict(depth=0),
                        dict(mode=3, depth=16), dict(compression=1), dict(filtering=1), dict(interlace=2)):
            self.invalid(SIG+header(**options)+DATA+END)

    def test_crc_and_chunk_order(self):
        def bad_crc(block):
            return block[:-1] + bytes([block[-1] ^ 1])
        self.invalid(SIG+bad_crc(header())+DATA+END, SIG+header()+bad_crc(DATA)+END,
                     SIG+header()+DATA+bad_crc(END), SIG+header()+bad_crc(chunk(b"tEXt"))+DATA+END,
                     SIG+header()+header()+DATA+END, SIG+header()+DATA+chunk(b"PLTE", b"\0"*3)+END,
                     SIG+header()+DATA+chunk(b"tEXt")+chunk(b"IDAT")+END,
                     SIG+header()+DATA+chunk(b"pHYs", bytes(9))+END,
                     SIG+header()+chunk(b"PLTE", bytes(3))+chunk(b"gAMA", bytes(4))+DATA+END)
        for tag in (b"acTL", b"fcTL", b"fdAT", b"ABCD", b"ABcd", b"ab1D", b"\xffBCD"):
            self.invalid(SIG+header()+chunk(tag)+DATA+END)

    def test_palette_and_transparency_errors(self):
        table = chunk(b"PLTE", bytes(6))
        key = chunk(b"tRNS", b"\0")
        for extra in (b"", table+table, key+table, table+key+key, chunk(b"PLTE"),
                      chunk(b"PLTE", bytes(4)), chunk(b"PLTE", bytes(771)),
                      table+chunk(b"tRNS", bytes(3)), table+chunk(b"hIST", bytes(2)),
                      table+chunk(b"bKGD", b"\x02")):
            self.invalid(png(b"\0\0", mode=3, extra=extra))
        self.invalid(png(b"\0\x02", mode=3, extra=table),
                     png(b"\0\0", mode=3, depth=1, extra=chunk(b"PLTE", bytes(9))),
                     png(b"\0\0", mode=0, extra=table), png(PIXEL, extra=key),
                     png(b"\0\0\0", mode=4, extra=key), png(b"\0\0", mode=0, extra=key),
                     png(b"\0\0", mode=0, depth=2, extra=chunk(b"tRNS", pack(">H", 4))),
                     png(b"\0\0\0\0", mode=2, extra=chunk(b"tRNS", pack(">3H", 0, 256, 0))),
                     png(b"\0\0\0\0", mode=2, extra=chunk(b"tRNS", bytes(6))+table),
                     SIG+header(mode=0)+chunk(b"IDAT", zlib.compress(b"\0\0"))+chunk(b"tRNS", bytes(2))+END)

    def test_filter_and_zlib_errors(self):
        packed = zlib.compress(PIXEL)
        self.invalid(png(b"\x05"+PIXEL[1:]), png(b"\xff"+PIXEL[1:]), png(b""), png(PIXEL[:-1]), png(PIXEL+b"x"))
        for raw in (b"", b"garbage", packed[:-1], packed+b"x", packed+packed,
                    packed[:-1]+bytes([packed[-1]^1])):
            self.invalid(SIG+header()+chunk(b"IDAT", raw)+END)

    def test_oversized_stream_never_flushes_or_inflates_beyond_one_extra_byte(self):
        packed = zlib.compress(bytes(1024*1024))
        actual = zlib.decompressobj()
        limits = []

        class Guard:
            def __getattr__(self, key):
                if key == "flush":
                    raise AssertionError("unbounded flush")
                return getattr(actual, key)

            def decompress(self, block, max_length=0):
                limits.append(max_length)
                return actual.decompress(block, max_length)

        with patch.object(zlib, "decompressobj", return_value=Guard()):
            with self.assertRaisesRegex(ValueError, "excess"):
                png_data.decode(SIG+header()+chunk(b"IDAT", packed)+END)
        self.assertEqual(limits, [5, 1])
