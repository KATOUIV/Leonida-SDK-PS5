"""Create mod sources and reproducible review archives. Never execute package code."""

import hashlib
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import zipfile

from manifest import ROOT, SDK_VERSION, SEGMENT, SOURCE_LIMIT, validate


SDK_NOTICE = """-- Leonida SDK Community License 1.0 | Copyright (c) 2026 LeonidaSDK rights holders.
-- Keep this notice. Anyone may use and share included SDK code free of charge as part of this mod.
-- No paid mods, commercial use or separate SDK redistribution. Keep .grant files private.
-- The mod author's own rights and mandatory rights under applicable law remain unchanged."""


TEMPLATES = {"blank": (), "hud": ("graphics.draw",), "symbols": ("graphics.draw",)}
SYMBOL_FILES = {"scripts/symbols.lua", "scripts/symbols.luau"}


def _preflight(directory, inspect, **options):
    report = inspect(directory, **options)
    if report["errors"]:
        raise ValueError("\n".join(report["errors"]))
    return report


def _starter_source(path):
    info = path.lstat()
    if (not stat.S_ISDIR(path.parent.lstat().st_mode) or not stat.S_ISREG(info.st_mode)
            or info.st_size > SOURCE_LIMIT):
        raise ValueError("expected a regular starter source within the file size limit")
    return _read_member(path, info)


def create(destination, *, identifier, name, author, language, template, capabilities, inspect, profile=None):
    """Only populate a new directory. No user-provided strings go into Lua."""
    if language not in ("lua", "luau") or template not in TEMPLATES:
        raise ValueError("unknown source language or template")
    entry = "main." + language
    manifest = dict(id=identifier, name=name, author=author, version="0.1.0", sdk=SDK_VERSION,
                    entry=entry, permissions=list(TEMPLATES[template]))
    problems = validate(manifest, capabilities)
    if problems:
        raise ValueError("\n".join(problems))
    files = {"manifest.json": (json.dumps(manifest, ensure_ascii=False, indent=2)+"\n").encode(),
             entry: _starter_source(ROOT/"templates"/(template+".lua"))}
    if template == "symbols" and profile == "symbols-v1":
        legend = _starter_source(ROOT/"samples/legend/main.luau")
        files[entry] = legend if language == "luau" else legend.replace(b": {L.PadButton}", b"")
    elif template == "symbols":
        files["scripts/symbols." + language] = _starter_source(ROOT/"components/symbols.lua")
    write_new_directory(destination, files, inspect=inspect)
    return dict(directory=str(destination), template=template, files=sorted(files), **manifest)


def write_new_directory(destination, files, *, inspect=None):
    """Stage and publish a complete source package or editor directory without merging."""
    if any(not isinstance(key, str) or not (SEGMENT.fullmatch(key) or key in SYMBOL_FILES)
           for key in files):
        raise ValueError("invalid generated file path")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("destination already exists")

    # Stage on the destination volume. Even missing parent folders can wait
    # until all files and their imports have passed static inspection.
    parent = next((p for p in destination.parents if p.is_dir()), None)
    if parent is None:
        raise ValueError("destination has no existing parent directory")
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        staged = Path(tmp)/"source"
        staged.mkdir()
        if SYMBOL_FILES.intersection(files):
            (staged/"scripts").mkdir()
        for key, content in files.items():
            with (staged/key).open("xb") as stream:
                stream.write(content)
        if inspect is not None:
            _preflight(staged, inspect)

        destination.parent.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            # Windows rename already fails when any destination exists.
            staged.rename(destination)
            return
        # POSIX rename can replace an existing empty directory. Exclusively
        # reserve the name first and replace only that empty placeholder.
        destination.mkdir()
        try:
            staged.rename(destination)
        except OSError:
            destination.rmdir()
            raise


def _read_member(path, expected):
    """Read only the regular file that was inventoried within the size limits."""
    flags = os.O_RDONLY | getattr(os,"O_BINARY",0) | getattr(os,"O_NOFOLLOW",0) | getattr(os,"O_NONBLOCK",0)
    with os.fdopen(os.open(path,flags),"rb") as stream:
        actual = os.fstat(stream.fileno())
        if (not stat.S_ISREG(actual.st_mode) or not os.path.samestat(expected,actual)
                or actual.st_size != expected.st_size or actual.st_mtime_ns != expected.st_mtime_ns):
            raise ValueError(f"{path.name} changed during packaging")
        content = stream.read(expected.st_size+1)
        if len(content) != expected.st_size or os.fstat(stream.fileno()).st_mtime_ns != expected.st_mtime_ns:
            raise ValueError(f"{path.name} changed during packaging")
    return content


def copy_sources(directory, destination, inspect):
    """Yield the exact inventoried bytes copied to a fresh workspace for reinspection."""
    members = {}
    _preflight(directory,inspect,members=members)
    for name, info in sorted(members.items()):
        raw = _read_member(directory/name,info)
        copy = destination/name
        copy.parent.mkdir(parents=True,exist_ok=True)
        with copy.open("xb") as stream:
            stream.write(raw)
        yield name, raw


def _snapshot(directory, inspect):
    archive = io.BytesIO()
    index = []
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(archive,"w",allowZip64=False) as output:
        for name, raw in copy_sources(directory, Path(tmp), inspect):
            item = zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o644) << 16
            output.writestr(item,raw,compress_type=zipfile.ZIP_STORED)
            index.append(dict(path=name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        report = _preflight(Path(tmp),inspect)
    return archive.getvalue(),index,report


def pack(directory, target, *, verify, inspect):
    if not stat.S_ISDIR(directory.lstat().st_mode):
        raise ValueError("expected a package directory")
    if target.suffix != ".zip" or target.resolve().is_relative_to(directory.resolve()):
        raise ValueError("choose a .zip file outside the package")
    if not verify and (target.exists() or target.is_symlink()):
        raise ValueError("archive destination already exists")
    content,index,report = _snapshot(directory,inspect)
    if verify:
        # Compare bytes directly. No input archive is parsed or extracted.
        info = target.lstat()
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("expected a regular .zip file")
        if info.st_size != len(content) or _read_member(target,info) != content:
            raise ValueError("archive does not match the current package")
    else:
        # Exclusive creation also works on volumes without hard links.
        with target.open("xb") as stream:
            try:
                stream.write(content)
                stream.flush()
            except OSError:
                stream.close()
                target.unlink(missing_ok=True)
                raise
    return dict(format="source-zip", action="verify" if verify else "pack", archive=str(target),
                package=report["package"], permissions=report["permissions"]["declared"],
                files=index, bytes=len(content), sha256=hashlib.sha256(content).hexdigest(),
                warnings=report["warnings"], evidence="static-only")
