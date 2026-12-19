"""Prepare or verify a reproducible Leonida SDK release archive."""

import argparse
from contextlib import ExitStack
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
LIST = "tools/preview_files.txt"
# Review every path before updating this digest. Never populate a preview by walking a checkout.
LIST_SHA256 = "d825d46c4feeb50fbfcdc50135dda866e25c06c0fe9db8788f19484d8e40ec28"
DIALS = {"samples/atlas/assets/dial.png", "samples/atlas-game/assets/dial.png"}
DIAL_SHA256 = "6c50e9d7049a476dd6bb9341ea11e3f9d7d3245259872459e317fd5b46e5319c"
ARTWORK = dict.fromkeys(DIALS, DIAL_SHA256)
ARTWORK["docs/assets/leonida-sdk.png"] = "3f24e4c2cc1c1e4c0b07bd58967882a6e95711dfb4a7dd1465a208e7c233e979"
ARTWORK["docs/assets/badges/lua.svg"] = "6824f867a5dcd0252d44a02a702d3f78d3491603ca2ea81106488c998d8b53f8"
ARTWORK["docs/assets/badges/luau.svg"] = "d1b9bcb929f27699040d873342f6f3e56a0656c12d47a487624791ae231b3363"
ARTWORK["docs/assets/badges/game.svg"] = "862a520888b622ac71f1b8a55471db2038b6490a8f484b661c9bbb375b891cb8"
ARTWORK["docs/assets/badges/menu.svg"] = "4d17aa813fbd6a68a5b24e62d13d252280e7bb7b8bb178702b7bf102ea3eef58"
ARTWORK["docs/assets/badges/platform.svg"] = "e666594ddc1fd08fb35a2f956ecd23b7e613995b85b6830277655a3a08ce738b"
ARTWORK["docs/assets/badges/sdk.svg"] = "9a18f87057bdaad6f085ca37b8e7309c0ff682a7ba600835ff4ec8280d88f8c4"
ARTWORK["docs/assets/base-menu.png"] = "fe97d394c0f4d2a59fc587acb01b4b0cb225cb78e8aad9ba1e310e23afdd6cc6"
# Only these reviewed repository files can have a leading dot or a workflow extension.
REPOSITORY_FILES = frozenset({
    ".gitattributes", ".gitignore", ".github/ISSUE_TEMPLATE/bug.md",
    ".github/ISSUE_TEMPLATE/feature.md", ".github/pull_request_template.md",
    ".github/workflows/checks.yml",
})
PREFIX = "LeonidaSDK/"
INDEX = "PREVIEW-SHA256.txt"
MAX_FILE = 4 * 1024 * 1024
MAX_TOTAL = 32 * 1024 * 1024
STUDIO = ('tools/plugin-files.js', 'tools/studio-analysis.js', 'tools/studio-editor.js', 'tools/studio-workspace.js', 'tools/studio.css')
TEXT = {".md", ".txt", ".json", ".html", ".lua", ".luau", ".inc", ".py"}
# Guard against accidental local paths or credential material in an approved text file.
# These checks supplement source review. The inventory is not a signature.
PRIVATE = re.compile(
    rb"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]|[/\\](?:users|home)[/\\]|[/]private/var/"
    rb"|-----BEGIN [^-]*PRIVATE KEY-----|(?:password|api[_-]?key|access[_-]?token)['\"]?\s*[:=]",
    re.I,
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _read(root, name, limit):
    """Open only regular, single-link members, pinning directory handles where supported."""
    relative = Path(name)
    with ExitStack() as stack:
        parent = None
        pinned = os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY")
        folder = root
        for component in (root, *relative.parts[:-1]):
            if component != root:
                folder = folder / component
            info = folder.lstat()
            if (not stat.S_ISDIR(info.st_mode)
                    or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                raise ValueError(f"{name}: expected directories without links")
            if pinned:
                parent = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
                stack.callback(os.close, parent)
                if not os.path.samestat(info, os.fstat(parent)):
                    raise ValueError(f"{name}: directory changed")
        path = root / relative
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or not 0 < info.st_size <= limit):
            raise ValueError(f"{name}: expected a bounded, regular file without links")
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        fd = os.open(relative.name if pinned else path, flags, dir_fd=parent)
        with os.fdopen(fd, "rb") as stream:
            if not os.path.samestat(info, os.fstat(fd)):
                raise ValueError(f"{name}: file replaced")
            raw = stream.read(info.st_size + 1)
            final = os.fstat(fd)
            if final.st_mtime_ns != info.st_mtime_ns or final.st_nlink != 1 or len(raw) != info.st_size:
                raise ValueError(f"{name}: file changed")
        return raw


def approved(raw):
    if digest(raw) != LIST_SHA256:
        raise ValueError("unapproved preview file list")
    paths = raw.decode("ascii").splitlines()
    required = set(ARTWORK) | {"LICENSE.md", LIST, "tools/check.py", "README.md"}
    if (paths != sorted(paths) or len({p.lower() for p in paths}) != len(paths)
            or not required.issubset(paths)):
        raise ValueError("expected a complete, sorted list of distinct paths")
    for path in paths:
        if path in REPOSITORY_FILES:
            continue
        parts = path.split("/")
        if (any(not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", p) or p.endswith(".")
                or p.lower() in {"build", "agents.md", INDEX.lower()} for p in parts)
                or (path not in ARTWORK and path not in STUDIO and Path(path).suffix not in TEXT)):
            raise ValueError("unsafe preview path")
    return paths


def snapshot(root):
    """Return a bounded snapshot of the exact approved files plus their SHA-256 inventory."""
    listing = _read(root, LIST, 128 * 1024)
    files = {}
    remaining = MAX_TOTAL
    for name in approved(listing):
        data = listing if name == LIST else _read(root, name, MAX_FILE)
        remaining -= len(data)
        if remaining < 0:
            raise ValueError("preview exceeds total byte budget")
        if name in ARTWORK:
            if digest(data) != ARTWORK[name]:
                raise ValueError(f"{name}: expected the original approved artwork")
        else:
            if PRIVATE.search(data):
                raise ValueError(f"{name}: unexpected control bytes or private data")
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                raise ValueError(f"{name}: expected UTF-8 text") from None
        files[name] = data
    files[INDEX] = "".join(f"{digest(data)}  {name}\n" for name, data in files.items()).encode("ascii")
    # A clean checkout has no index. In an unpacked preview it must still describe the tree.
    if os.path.lexists(root / INDEX) and _read(root, INDEX, len(files[INDEX])) != files[INDEX]:
        raise ValueError("local sources do not match preview checksums")
    return files


def _archive(files):
    target = io.BytesIO()
    with zipfile.ZipFile(target, "w", allowZip64=False) as archive:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(PREFIX + name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(entry, data, compress_type=zipfile.ZIP_STORED)
    return target.getvalue()


def bundle(root, target=None, *, verify=False):
    files = snapshot(root)
    report = dict(files=len(files)-1, inventorySha256=digest(files[INDEX]))
    if target is None:
        return dict(report, action="check")
    if target.suffix != ".zip" or target.is_symlink() or target.resolve().is_relative_to(root.resolve()):
        raise ValueError("choose a separate .zip outside the SDK")
    raw = _archive(files)
    if verify:
        # Never parse or extract a supplied ZIP. This also rejects extra entries and trailing data.
        if _read(target.parent.resolve(), target.name, len(raw)) != raw:
            raise ValueError("preview ZIP does not match local sources")
    else:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
        with os.fdopen(os.open(target, flags, 0o600), "wb") as stream:
            try:
                stream.write(raw)
                stream.flush()
            except OSError:
                stream.close()
                target.unlink(missing_ok=True)
                raise
    return dict(report, action="verify" if verify else "create", bytes=len(raw), sha256=digest(raw))


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="validate the approved sources without building a ZIP")
    mode.add_argument("--out", type=Path, help="new .zip file outside the SDK")
    mode.add_argument("--verify", type=Path, help="compare a preview ZIP against current sources")
    args = cli.parse_args(argv)
    try:
        print(json.dumps(bundle(ROOT, args.out or args.verify, verify=args.verify is not None), sort_keys=True))
    except (OSError, ValueError) as exc:
        print(f"Preview failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
