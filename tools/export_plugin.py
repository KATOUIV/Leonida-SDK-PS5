"""Assemble reviewed Lua or Luau package sources locally. No mod code runs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import sys
import tempfile

from registry import ROOT, load, read_registry
from sdk import PROFILE_LABELS, host_profile, inspect_package
from simulate import chunk, configuration, factories, lua
from source_project import SDK_NOTICE, copy_sources, write_new_directory, _read_member
from texture_assets import read_textures

# The host reads a local decision alongside the script. Order is part of the
# compatibility contract. PNGs and notices use the existing drawing channel.
PERMISSIONS = (
    "player.teleport", "vehicle.repair", "player.health", "player.protect", "world.time",
    "graphics.draw", "input.read", "player.read", "vehicle.read", "world.read", "storage.read",
    "storage.write", "blip.write", "animation.read", "ped.read", "entity.read", "input.focus",
)
PROFILES = tuple(k for k in PROFILE_LABELS if k != "pursuit-v1")
NAME = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_-]{0,50}")
RESERVED = re.compile(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", re.I)


def receipt(raw, permitted, operations):
    if set(permitted) - set(PERMISSIONS) - {"hud.notify", "graphics.assets"}:
        raise ValueError("unrecognized permission")
    flags = sum(1 << i for i, key in enumerate(PERMISSIONS) if key in permitted)
    if "World.advance" in operations and "world.time" in permitted:
        flags |= 1 << 17
    mask = flags.to_bytes(4, "little")
    return mask + sha256(mask + raw).digest()


def parameter_types(cfg):
    """Only input types and their dependencies are needed for validation."""
    queue = [t for op in cfg["registry"].values() for t in op["params"]]
    result = {}
    while queue:
        key = queue.pop().rstrip("?[]")
        if key == "Task<T>":
            key = "Task"
        if key in result or key in {"boolean","integer","number","string","Json"}:
            continue
        row = cfg["types"][key]
        result[key] = {k: row[k] for k in ("kind","fields","values") if k in row}
        queue.extend(row.get("fields", {}).values())
    return result


def _assemble(package, manifest, data, profile, grants):
    cfg = configuration(data, profile)
    entry = manifest["entry"]
    story = profile["name"] != "hud-v1"
    if cfg.get("textures"):
        cfg["assets"] = read_textures(package)
        if cfg["assets"] and "graphics.assets" not in grants:
            raise ValueError("PNG files require graphics.assets")
        for image in cfg["assets"].values():
            image["rgba"] = image["rgba"].hex()
    cfg.update(types=parameter_types(cfg), grants=grants, manifest=manifest,
               id=manifest["id"], language=Path(entry).suffix[1:], version=data["profile"]["version"])
    marker = "-- LeonidaSDK Story v1" if story else "-- LeonidaSDK HUD v1"
    if "bundleBytes" in profile["limits"]:
        marker = "-- LeonidaSDK Canvas v2"
    settings = bool({"storage.read","storage.write"}.intersection(grants))
    if settings:
        marker += "\n-- Settings v1 " + manifest["id"]
    source = [marker, SDK_NOTICE, factories(package, entry), "local entry="+chunk("modules.lua"),
              "local create="+chunk("core.lua"), "local graphics="+chunk("graphics.lua"),
              "local installStory="+(chunk("story.lua") if story else "nil"),
              "local gameplay="+chunk("gameplay.lua"), "local config="+lua(cfg)]
    if "Animation.current" in cfg["registry"]:
        source.append("config.motion="+chunk("motion.lua")+"(config.catalog)")
    if "Player.vitals" in cfg["registry"]:
        source.append("config.installStatus="+chunk("status.lua"))
    if "HUD.notify" in cfg["registry"]:
        source += ["config.installNotices="+chunk("notices.lua"), "config.noticeDraw="+chunk("notice_draw.lua")]
    if settings:
        source += ["config.codec="+chunk("storage.lua"),
                   'config.persistence=assert(sdk_store,"Settings unavailable")',
                   'config.stringBytes=assert(sdk_string_size,"Settings unavailable")',
                   "sdk_store,sdk_string_size=nil,nil"]
    source.append((ROOT/"runtime/plugin.lua").read_text(encoding="utf-8"))
    return "\n".join(source).encode("utf-8")


def _script_limit(profile):
    return profile["limits"].get("bundleBytes", 128*1024)


def _require_fit(raw, limit):
    if len(raw) > limit:
        raise ValueError(f"assembled script is {len(raw)} bytes, export limit is {limit}")


def assemble(package, manifest, data, profile, grants):
    raw = _assemble(package, manifest, data, profile, grants)
    _require_fit(raw, _script_limit(profile))
    return raw


def _prepare(package, *, name, profile, allow, planning):
    """Use one inspected snapshot and assembly path for planning and export."""
    if profile not in PROFILES:
        raise ValueError("choose a supported profile, Pursuit v1 is simulation only")
    if not NAME.fullmatch(name) or RESERVED.fullmatch(name):
        raise ValueError("--name is a file stem, e.g. HelloPanel. Use 1-51 ASCII letters, digits, - or _, "
                         "without spaces, extension or reserved device names.")
    if not stat.S_ISDIR(package.lstat().st_mode):
        raise ValueError("choose a regular package directory")
    data = read_registry()
    selected = host_profile(data, profile)

    def inspect(path, **kw):
        return inspect_package(path, data, selected, **kw)

    with tempfile.TemporaryDirectory() as tmp:
        snapshot = Path(tmp)
        for _ in copy_sources(package, snapshot, inspect):
            pass
        report = inspect(snapshot)
        if report["errors"]:
            raise ValueError("\n".join(report["errors"]))
        manifest = load(snapshot/"manifest.json")
        grants = sorted(manifest["permissions"])
        if not planning and sorted(allow) != grants:
            raise ValueError("review each declared permission and use --allow exactly once for each of " +
                             (", ".join(grants) or "(none)"))
        for key, needed in (("hud.notify","graphics.draw"), ("input.focus","input.read")):
            if key in grants and needed not in grants:
                raise ValueError(f"{key} requires {needed}")
        raw = _assemble(snapshot, manifest, data, selected, grants)
    filename = name + Path(manifest["entry"]).suffix
    limit = _script_limit(selected)
    return manifest["id"], filename, raw, limit, selected, report


def plan(package, *, name, profile):
    """Report hypothetical script bytes. Never issue a permission receipt."""
    identifier, filename, raw, limit, _, report = _prepare(
        package, name=name, profile=profile, allow=(), planning=True)
    return dict(action="plan", id=identifier, profile=profile, script=filename,
                receiptRequired=profile != "hud-v1", permissions=report["permissions"],
                warnings=report["warnings"], fits=len(raw) <= limit,
                scriptBytes=len(raw), limitBytes=limit, remainingBytes=max(0, limit-len(raw)),
                overBytes=max(0, len(raw)-limit), scriptSha256=sha256(raw).hexdigest(),
                sourceBytes=report["sizes"]["sourceBytes"], assetBytes=report["sizes"]["assetBytes"],
                vmUsedBytes=None)


def export(package, target, *, name, profile, allow, verify=False):
    if target.is_symlink() or target.resolve().is_relative_to(package.resolve()):
        raise ValueError("choose an output folder outside the package")
    identifier, filename, raw, limit, selected, report = _prepare(
        package, name=name, profile=profile, allow=allow, planning=False)
    _require_fit(raw, limit)
    grants = report["permissions"]["declared"]
    files = {filename: raw}
    if profile != "hud-v1":
        files[filename+".grant"] = receipt(raw, grants, selected["operations"])
    if verify:
        if not target.is_dir() or {p.name for p in target.iterdir()} != set(files):
            raise ValueError("expected just the exported files in the verification directory")
        for key, expected in files.items():
            path = target/key
            info = path.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_size != len(expected)
                    or _read_member(path,info) != expected):
                raise ValueError(f"{key} differs from reviewed sources")
    else:
        write_new_directory(target, files)
    return dict(id=identifier, profile=profile, permissions=grants, verified=verify,
                files={k:dict(bytes=len(v),sha256=sha256(v).hexdigest()) for k,v in files.items()})


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("package", type=Path)
    cli.add_argument("--profile", choices=PROFILES, default="symbols-v1",
                     help="target used for inspection and assembly (default: symbols-v1)")
    cli.add_argument("--name", required=True, help="output filename without the extension")
    cli.add_argument("--allow", action="append", default=[], help="one reviewed permission, repeat as needed")
    dest = cli.add_mutually_exclusive_group(required=True)
    dest.add_argument("--plan", action="store_true", help="preview bytes and permissions without writing a plugin")
    dest.add_argument("--out", type=Path, help="new directory outside the package")
    dest.add_argument("--verify", type=Path, help="compare a prior export with the current sources")
    args = cli.parse_args(argv)
    if args.plan and args.allow:
        cli.error("--plan does not accept --allow. Review the requested permissions first.")
    try:
        if args.plan:
            result = plan(args.package, name=args.name, profile=args.profile)
            print(json.dumps(result, indent=2))
            return 0 if result["fits"] else 1
        print(json.dumps(export(args.package, args.out or args.verify, name=args.name, profile=args.profile,
                                allow=args.allow, verify=args.verify is not None), indent=2))
    except (ValueError, OSError, RecursionError) as err:
        print(f"Export failed: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
