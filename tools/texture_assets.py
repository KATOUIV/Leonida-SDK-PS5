"""Bounded offline PNG inventory for the Textures v1 host profile."""

from pathlib import Path
import stat
from struct import unpack_from

from manifest import LIMIT, SEGMENT
import png_data
from source_project import _read_member

LIMITS = dict(assets=4, textureEdge=128, texturePixels=4096, textureBytes=16384,
              textureFileBytes=png_data.MAX_FILE_BYTES, sharedTextures=4, sharedTexturePixels=4096)


def _members(package):
    if not stat.S_ISDIR(package.lstat().st_mode):
        raise ValueError("expected a package directory without symlinks")
    root = package / "assets"
    try:
        info = root.lstat()
    except FileNotFoundError:
        return
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError("assets must be a directory without symlinks")
    pending, seen = [root], set()
    while pending:
        for path in sorted(pending.pop().iterdir()):
            relative = path.relative_to(package)
            key = relative.as_posix()
            if (not SEGMENT.fullmatch(path.name) or len(relative.parts) > LIMIT["segments"]
                    or len(key) > LIMIT["pathBytes"] or key.lower() in seen):
                raise ValueError(f"{key}: invalid or colliding texture path")
            seen.add(key.lower())
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode):
                pending.append(path)
                continue
            if not stat.S_ISREG(info.st_mode) or path.suffix != ".png":
                raise ValueError(f"{key}: only regular .png files are accepted")
            if not 0 < info.st_size <= LIMITS["textureFileBytes"]:
                raise ValueError(f"{key}: expected a nonempty PNG up to 4 MiB")
            yield key, info


def read_textures(package: Path) -> dict[str, dict]:
    """Read package PNGs as straight RGBA8, top row first. Validate grants separately."""
    textures = {}
    remaining = LIMITS["texturePixels"]
    for key, info in _members(package):
        if len(textures) >= LIMITS["assets"]:
            raise ValueError("Textures v1 accepts at most 4 PNG files")
        data = _read_member(package / key, info)
        # Reject oversized IHDR dimensions before inflating even one scanline.
        if len(data) < 24 or data[12:16] != b"IHDR":
            raise ValueError(f"{key}: expected a PNG header")
        w, h = unpack_from(">II", data, 16)
        if not (1 <= w <= LIMITS["textureEdge"] and 1 <= h <= LIMITS["textureEdge"]):
            raise ValueError(f"{key}: PNG dimensions must be 1 to 128 pixels per axis")
        if w * h > remaining:
            raise ValueError(f"{key}: PNG files exceed 4096 pixels per package")
        try:
            width, height, rgba = png_data.decode(data)
        except ValueError as exc:
            raise ValueError(f"{key}: {exc}") from exc
        remaining -= width * height
        textures[key] = dict(width=width, height=height, kind="png", bytes=len(data), rgba=rgba)
    return dict(sorted(textures.items()))
