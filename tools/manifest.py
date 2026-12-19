"""Offline preflight for proposed Leonida SDK story-mode packages. Python 3.10+."""

import argparse
import json
import re
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas/manifest.schema.json").read_text(encoding="utf-8"))
PROPS, DEFS = SCHEMA["properties"], SCHEMA["$defs"]
PROFILE = json.loads((ROOT / "spec/profile.json").read_text(encoding="utf-8"))
SDK_VERSION = PROFILE["version"]
LIMIT = PROFILE["limits"]["package"]
MANIFEST_LIMIT = LIMIT["manifestBytes"]
SOURCE_LIMIT = LIMIT["sourceFileBytes"]
ASSETS = {".png": LIMIT["assetFileBytes"], ".ttf": PROFILE["limits"]["draw"]["fontFileBytes"]}
SEGMENT = re.compile(r"[A-Za-z0-9_-](?:[A-Za-z0-9._-]{0,62}[A-Za-z0-9_-])?")


def compatible(minimum: str, host: str) -> bool:
    """Compare release triples numerically, including very long decimal components."""
    if not all(re.fullmatch(DEFS["version"]["pattern"], v) for v in (minimum, host)):
        return False
    want, have = minimum.split("."), host.split(".")
    if want[0] != have[0]:
        return False
    if want[0] == "0" and want[1] != have[1]:
        return False
    return [(len(s), s) for s in have] >= [(len(s), s) for s in want]


def validate(manifest: dict, capabilities: set[str]) -> list[str]:
    """Check a decoded manifest against this SDK and a caller-supplied capability registry."""
    if not isinstance(manifest, dict):
        return ["manifest must be a JSON object"]
    errors = [f"{k}: required" for k in SCHEMA["required"] if k not in manifest]
    for key, value in manifest.items():
        if key not in PROPS:
            errors.append(f"{key!r}: unknown field")
        elif key == "permissions":
            spec = PROPS[key]
            if not isinstance(value, list) or len(value) > spec["maxItems"]:
                errors.append(f"permissions: expected an array of up to {spec['maxItems']} entries")
                continue
            seen = set()
            for i, cap in enumerate(value):
                if not isinstance(cap, str) or not re.fullmatch(spec["items"]["pattern"], cap):
                    errors.append(f"permissions[{i}]: expected a lowercase dotted capability")
                    continue
                if cap in seen:
                    errors.append(f"permissions[{i}]: duplicate capability {cap}")
                elif cap not in capabilities:
                    errors.append(f"permissions[{i}]: unknown capability {cap}")
                seen.add(cap)
        elif not isinstance(value, str):
            errors.append(f"{key}: expected a string")
        elif key == "entry":
            if value not in PROPS[key]["enum"]:
                errors.append("entry: expected main.lua or main.luau")
        elif key == "noticeAnchor":
            if value not in PROPS[key]["enum"]:
                errors.append("noticeAnchor: expected one of " + ", ".join(PROPS[key]["enum"]))
            permissions = manifest.get("permissions")
            if isinstance(permissions, list) and not all(p in permissions for p in ("hud.notify", "graphics.draw")):
                errors.append("noticeAnchor requires hud.notify and graphics.draw")
        elif key == "id":
            if len(value) > PROPS[key]["maxLength"] or not re.fullmatch(PROPS[key]["pattern"], value):
                errors.append("id: expected a lowercase reverse-DNS name such as org.example.clock")
        elif key in ("version", "sdk"):
            if not re.fullmatch(DEFS["version"]["pattern"], value):
                errors.append(f"{key}: expected a release triple such as 0.1.0")
            elif key == "sdk" and not compatible(value, SDK_VERSION):
                errors.append(f"sdk: minimum {value} is incompatible with {SDK_VERSION}")
        else:
            limit = PROPS[key].get("maxLength", DEFS["label"]["maxLength"])
            if (not value.strip() or len(value) > limit or re.search(DEFS["text"]["not"]["pattern"], value)
                    or re.search(r"[\ud800-\udfff]", value)):
                errors.append(f"{key}: expected 1–{limit} characters of nonblank, single-line text")
    return errors


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _reject_constant(token):
    raise ValueError(f"invalid JSON number {token}")


def _manifest(path: Path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("expected a regular file, no symlinks")
    with path.open("rb") as stream:
        raw = stream.read(MANIFEST_LIMIT + 1)
    if len(raw) > MANIFEST_LIMIT:
        raise ValueError("exceeds 16 KiB")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_reject_constant)


def _tree(root: Path, entry: str, sizes: dict | None = None, members: dict | None = None) -> list[str]:
    errors, names = [], set()
    count = source_size = asset_size = 0
    source_count = largest_source = manifest_size = 0
    complete = True
    found = False
    pending = [root]
    while pending:
        directory = pending.pop()
        try:
            children = sorted(directory.iterdir(), key=lambda p: p.name)
        except OSError as exc:
            complete = False
            errors.append(f"{directory}: {exc}")
            continue
        for child in children:
            relative = child.relative_to(root)
            path = relative.as_posix()
            if len(path) > LIMIT["pathBytes"] or len(relative.parts) > LIMIT["segments"] or not SEGMENT.fullmatch(child.name):
                complete = False
                errors.append(f"{path!r}: invalid path or component length")
                continue
            if path.lower() in names:
                complete = False
                errors.append(f"{path}: collides with another path when case is ignored")
                continue
            names.add(path.lower())
            try:
                info = child.lstat()
                area = relative.parts[0]
                if stat.S_ISDIR(info.st_mode):
                    if area in ("assets", "scripts"):
                        pending.append(child)
                    else:
                        complete = False
                        errors.append(f"{path}: unexpected directory")
                    continue
                if not stat.S_ISREG(info.st_mode):
                    complete = False
                    errors.append(f"{path}: links and special files are forbidden")
                    continue
                count += 1
                if count > LIMIT["files"]:
                    return errors + ["package exceeds 256 files"]
                if members is not None:
                    members[path] = info
                if path == "manifest.json":
                    manifest_size = info.st_size
                    continue
                if path == entry or (area == "scripts" and child.suffix == Path(entry).suffix):
                    found |= path == entry
                    source_size += info.st_size
                    source_count += 1
                    largest_source = max(largest_source, info.st_size)
                    if info.st_size > SOURCE_LIMIT:
                        errors.append(f"{path}: source exceeds 128 KiB")
                        continue
                    src = child.read_bytes().decode("utf-8")
                    if "\0" in src or src.lstrip("\ufeff").startswith("\x1b"):
                        errors.append(f"{path}: expected text source without NUL or bytecode")
                elif area == "assets" and child.suffix in ASSETS:
                    asset_size += info.st_size
                    if not 0 < info.st_size <= ASSETS[child.suffix]:
                        errors.append(f"{path}: expected 1–{ASSETS[child.suffix]} bytes")
                else:
                    complete = False
                    errors.append(f"{path}: unexpected file or extension for {entry}")
            except (OSError, UnicodeError) as exc:
                complete = False
                errors.append(f"{path}: {exc}")
    if not found:
        errors.append(f"{entry}: missing entry file")
    # Preserve byte counts even on size errors, never report a partial traversal as a total.
    if sizes is not None and found and complete:
        sizes.update(manifestBytes=manifest_size, sourceFiles=source_count,
                     sourceBytes=source_size, largestSourceBytes=largest_source, assetBytes=asset_size,
                     sourceFileLimitBytes=SOURCE_LIMIT, sourceLimitBytes=LIMIT["sourceBytes"],
                     sourceFileOverBytes=max(0, largest_source - SOURCE_LIMIT),
                     sourceOverBytes=max(0, source_size - LIMIT["sourceBytes"]),
                     sourceRemainingBytes=max(0, LIMIT["sourceBytes"] - source_size))
    if source_size > LIMIT["sourceBytes"]:
        errors.append("total source exceeds 1 MiB")
    if asset_size > LIMIT["assetBytes"]:
        errors.append("total assets exceed 32 MiB")
    return errors


def validate_package(path: Path, capabilities: set[str], *, sizes: dict | None = None,
                     members: dict | None = None) -> list[str]:
    """Validate an unpacked directory or its manifest.json, without executing any scripts."""
    if sizes is not None:
        sizes.clear()
    if members is not None:
        members.clear()
    root = Path(path)
    try:
        if root.name == "manifest.json" and not stat.S_ISDIR(root.lstat().st_mode):
            root = root.parent
        if not stat.S_ISDIR(root.lstat().st_mode):
            return ["expected a package directory, no symlinks"]
        doc = _manifest(root / "manifest.json")
    except (OSError, ValueError, RecursionError) as exc:
        return [f"manifest.json: {exc}"]
    errors = validate(doc, capabilities)
    if not errors:
        errors = _tree(root, doc["entry"], sizes, members)
    if errors and members is not None:
        members.clear()
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path, help="directory or manifest.json")
    parser.add_argument("--manifest-only", action="store_true", help="check standalone JSON files")
    args = parser.parse_args()
    capabilities = set()
    try:
        for module in sorted((ROOT / "spec/modules").glob("*.json")):
            capabilities.update(json.loads(module.read_text(encoding="utf-8"))["capabilities"])
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(f"cannot load SDK capabilities: {exc}")
    failed = False
    for path in args.paths:
        if args.manifest_only:
            try:
                errors = validate(_manifest(path), capabilities)
            except (OSError, ValueError, RecursionError) as exc:
                errors = [str(exc)]
        else:
            errors = validate_package(path, capabilities)
        if errors:
            failed = True
            for error in errors:
                print(f"{path}: {error}", file=sys.stderr)
        else:
            print(f"{path}: OK")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
