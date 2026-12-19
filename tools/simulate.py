"""Preview a reviewed Leonida SDK package with a local interpreter. No sandbox."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import threading

from registry import ROOT, load, read_registry, unique
from motion_data import motion_directory
from native_guides import validate_motion
from sdk import (CLOCK_PROFILES, PURSUIT_PROFILES, ROTATION_PROFILES, PATH_PROFILES, CANVAS_PROFILES, LAYOUT_PROFILES, MOTION_PROFILES, PROFILE_LABELS, STATUS_PROFILES,
                 check_package, host_profile, profile_reference, NOTICES_PROFILES, NOTICE_OPERATIONS, TEXTURES_PROFILES, SYMBOLS_PROFILES)
from texture_assets import read_textures

FIXTURE_LIMIT = 1024 * 1024
OUTPUT_LIMIT = 8 * 1024 * 1024
STEP_LIMIT = 1024
DEFAULT_FIXTURE = ROOT / "fixtures/default.json"


def lua(value):
    """Encode plain data as a Lua 5.4 and Luau literal without evaluating strings."""
    if isinstance(value, str):
        # Both CLIs accept three decimal digits per escaped byte. JSON's \uNNNN
        # and Lua's long brackets have different semantics for control characters.
        escaped = re.sub(r'[\x00-\x1f"\\\x7f]', lambda m: "\\%03d" % ord(m[0]), value)
        return '"' + escaped + '"'
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        if abs(value) >= 2**53:
            raise ValueError("use a string for an integer outside the exact Luau range")
        return str(value)
    if isinstance(value, float) and math.isfinite(value):
        return repr(value)
    if isinstance(value, list):
        return "{" + ",".join(lua(x) for x in value) + "}"
    if isinstance(value, dict) and all(isinstance(k, str) for k in value):
        return "{" + ",".join(f"[{lua(k)}]={lua(v)}" for k, v in value.items()) + "}"
    raise ValueError("expected finite JSON data without null")


def blip_kinds():
    """Index the public directory by its zero-padded IDs, independently of file order."""
    rows = load(ROOT / "spec/blips.json")
    if not isinstance(rows, list) or len(rows) != 1609:
        raise ValueError("expected exactly 1609 blip IDs")
    flags = [""] * len(rows)
    for row in rows:
        key = row.get("id") if isinstance(row, dict) else None
        if not isinstance(key, str) or not re.fullmatch(r"blip\.[0-9]{4}", key):
            raise ValueError("invalid blip ID")
        i = int(key[5:]) - 1
        if (not 0 <= i < len(rows) or flags[i]
                or row.get("kind") not in ("static", "dynamic", "unknown")):
            raise ValueError("invalid or duplicate blip directory entry")
        flags[i] = "1" if row["kind"] == "static" else "0"
    return "".join(flags)


def configuration(data, profile=None):
    """Public call metadata used by the simulator and runtime conformance tests."""
    registry = {}
    for key, op in data["operations"].items():
        registry[key] = dict(phases=op["phases"], permissions=op["permissions"],
                             params=list(op["params"].values()))
    cfg = dict(registry=registry, types=data["types"], limits=data["profile"]["limits"])
    if profile is None or profile["name"] in SYMBOLS_PROFILES:
        cfg["blipKinds"] = blip_kinds()
    if profile:
        if profile["name"] in SYMBOLS_PROFILES:
            cfg["gameSymbols"] = True
        # The registry selects which input reads are available. Analog v1 uses
        # graphics.lua directly with the supplied stick axes (positive Y down).
        cfg["registry"] = {name:registry[name] for name in profile["operations"]}
        cfg["limits"] = dict(cfg["limits"], draw=dict(cfg["limits"]["draw"],
                             commands=profile["limits"]["drawCommands"]))
        cfg.update(restricted=True, singleLine=profile["name"] not in LAYOUT_PROFILES, hostProfile=profile["name"])
        if profile["name"] in TEXTURES_PROFILES:
            limits = profile["limits"]
            cfg["textures"] = True
            cfg["limits"]["package"] = dict(cfg["limits"]["package"], assetFileBytes=limits["textureFileBytes"])
            cfg["limits"]["draw"].update(textures=limits["assets"], textureEdge=limits["textureEdge"],
                                         textureBytes=limits["textureBytes"])
        if profile["name"] in LAYOUT_PROFILES:
            cfg["layout"] = True
        if profile["name"] in CANVAS_PROFILES:
            cfg["canvas"] = True
        if "blips" in profile["limits"]:
            cfg["limits"]["gameplay"] = dict(cfg["limits"]["gameplay"], blips=profile["limits"]["blips"],
                                            sharedBlips=profile["limits"]["sharedBlips"])
        if "Draw.clip" in profile["operations"]:
            cfg["panelClip"] = True
        if profile["name"] in CLOCK_PROFILES:
            cfg["advanceClock"] = True
        if profile["name"] in PURSUIT_PROFILES:
            cfg["pursuit"] = True
        if profile["name"] in ROTATION_PROFILES:
            cfg["rotation"] = True
        if profile["name"] in PATH_PROFILES:
            cfg["paths"] = True
        if profile["name"] in MOTION_PROFILES:
            cfg["catalog"], original = motion_directory(data)
            cfg["aliases"] = validate_motion(data, profile, original)
            ref = profile_reference(data, profile)
            cfg["types"] = ref["types"]
            if profile["name"] in NOTICES_PROFILES:
                for name in NOTICE_OPERATIONS:
                    cfg["registry"][name]["permissions"] = ref["operations"][name]["permissions"]
        if "storage" in profile["limits"]:
            cfg["limits"]["storage"] = profile["limits"]["storage"]
        if "vmBytes" in profile["limits"]:
            cfg["limits"]["script"] = dict(cfg["limits"]["script"], vmBytes=profile["limits"]["vmBytes"])
    return cfg


def chunk(name):
    """Wrap a named, checked-in runtime chunk, preserving its local scope."""
    source = (ROOT / "runtime" / name).read_text(encoding="utf-8")
    return f"(function() -- {name}\n{source}\nend)()"


def _asset_metadata(path):
    info = {"bytes": path.stat().st_size, "kind": path.suffix[1:]}
    if path.suffix == ".png":
        with path.open("rb") as stream:
            header = stream.read(26)
        if (len(header) != 26 or header[:16] != b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"
                or header[24] != 8 or header[25] not in (2, 6)):
            raise ValueError(f"{path.name}: expected an 8-bit RGB or RGBA PNG header")
        info["width"], info["height"] = struct.unpack(">II", header[16:24])
    return info


def _check_data(value, depth=0, limit=24):
    if depth > limit:
        raise ValueError(f"nesting exceeds {limit} levels")
    if isinstance(value, dict):
        for item in value.values():
            _check_data(item, depth + 1, limit)
    elif isinstance(value, list):
        for item in value:
            _check_data(item, depth + 1, limit)
    else:
        lua(value)


def _grants(values, declared):
    if not isinstance(values, list) or not all(isinstance(x, str) and x in declared for x in values):
        raise ValueError("grants must be an array drawn from manifest permissions")
    if len(set(values)) != len(values):
        raise ValueError("duplicate grant")


def load_fixture(path, declared):
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("fixture must be a regular JSON file")
    with path.open("rb") as stream:
        raw = stream.read(FIXTURE_LIMIT + 1)
    if len(raw) > FIXTURE_LIMIT:
        raise ValueError("fixture exceeds 1 MiB")
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    _check_data(obj)
    if not isinstance(obj, dict) or set(obj) - {"steps", "store", "grants"}:
        raise ValueError("fixture fields are steps, store and grants")
    _grants(obj.get("grants", declared), declared)
    store = obj.get("store", {})
    if not isinstance(store, dict) or not all(re.fullmatch(r"[a-zA-Z0-9._-]{1,64}", k) for k in store):
        raise ValueError("store must be an object with valid storage keys")
    for value in store.values():
        _check_data(value, limit=16)
        if len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()) > 65536:
            raise ValueError("initial storage value exceeds 64 KiB")
    steps = obj.get("steps")
    if not isinstance(steps, list) or not 2 <= len(steps) <= STEP_LIMIT:
        raise ValueError(f"fixture requires 2–{STEP_LIMIT} steps")
    fields = {"tick": {"snapshot"}, "draw": {"width", "height"}, "grants": {"grants"},
              "stop": {"reason"}, "start": set(), "reload": set(), "suspend": set(), "resume": set()}
    last = 0
    for i, step in enumerate(steps, 1):
        op = step.get("op") if isinstance(step, dict) else None
        if not isinstance(op, str) or op not in fields or set(step) - {"op", "time"} - fields[op]:
            raise ValueError(f"step {i}: invalid operation or fields")
        if (op == "start") != (i == 1) or (op == "stop") != (i == len(steps)):
            raise ValueError("begin with start, end with stop, use reload between runs")
        t = step.get("time", None if op in ("tick", "draw") else last)
        if type(t) is not int or t < last:
            raise ValueError(f"step {i}: expected a nondecreasing integer time in milliseconds")
        last = t
        if op == "tick":
            if not isinstance(step.setdefault("snapshot", {}), dict):
                raise ValueError(f"step {i}: snapshot must be an object")
            world = step["snapshot"].get("world", {})
            if not isinstance(world, dict):
                raise ValueError(f"step {i}: expected a world object")
            if "clockOverride" in world and type(world["clockOverride"]) is not bool:
                raise ValueError(f"step {i}: invalid world clockOverride flag")
            if "clock" in world:
                clock = world["clock"]
                if not isinstance(clock, dict) or set(clock) != {"hour", "minute", "second"}:
                    raise ValueError(f"step {i}: expected a clock with hour, minute and second")
                for key, maximum in (("hour", 23), ("minute", 59), ("second", 59)):
                    if type(clock[key]) is not int or not 0 <= clock[key] <= maximum:
                        raise ValueError(f"step {i}: invalid clock {key}")
            player = step["snapshot"].get("player")
            if "player" in step["snapshot"] and player is not False and not isinstance(player, dict):
                raise ValueError(f"step {i}: expected a player object or false")
            if isinstance(player, dict):
                if "seat" in player and (type(player["seat"]) is not int or not 0 <= player["seat"] <= 15):
                    raise ValueError(f"step {i}: invalid player seat")
                if "mission" in player and type(player["mission"]) is not bool:
                    raise ValueError(f"step {i}: invalid player mission flag")
                if "ordinaryPursuit" in player and type(player["ordinaryPursuit"]) is not bool:
                    raise ValueError(f"step {i}: invalid player ordinaryPursuit")
                for key in ("limitRevision", "pursuitId"):
                    if key in player and (type(player[key]) is not int or not 1 <= player[key] <= 2147483647):
                        raise ValueError(f"step {i}: invalid player {key}")
                if "ragdoll" in player and type(player["ragdoll"]) is not bool:
                    raise ValueError(f"step {i}: invalid player ragdoll flag")
                for key in ("health", "maxHealth", "wanted", "maxWanted"):
                    if key not in player:
                        continue
                    low = 1 if key == "maxHealth" else 0
                    high = 6 if key in ("wanted", "maxWanted") else 2147483647
                    if type(player[key]) is not int or not low <= player[key] <= high:
                        raise ValueError(f"step {i}: invalid player {key}")
                if "health" in player and "maxHealth" in player and player["health"] > player["maxHealth"]:
                    raise ValueError(f"step {i}: player health exceeds maxHealth")
            if isinstance(player, dict) and player.get("animation", False) is not False:
                a = player["animation"]
                if (not isinstance(a, dict) or set(a) != {"clip","progress","rate","looping"}
                        or type(a["clip"]) is not str or not re.fullmatch(r"[a-zA-Z0-9._-]{1,96}",a["clip"])
                        or type(a["progress"]) not in (int,float) or not 0 <= a["progress"] <= 1
                        or type(a["rate"]) not in (int,float) or not 0.25 <= a["rate"] <= 2
                        or type(a["looping"]) is not bool):
                    raise ValueError(f"step {i}: invalid player animation")
        elif op == "draw":
            if any(type(step.get(d)) is not int or not 1 <= step[d] <= 8192 for d in ("width", "height")):
                raise ValueError(f"step {i}: draw width and height must be integers in 1..8192")
        elif op == "grants":
            _grants(step.get("grants"), declared)
        elif op == "stop" and step.get("reason", "stopped") not in ("stopped", "session", "shutdown", "fault", "reload"):
            raise ValueError(f"step {i}: invalid stop reason")
    return obj


def factories(package, entry):
    """Wrap checked package sources before any runtime locals are declared."""
    language = Path(entry).suffix[1:]
    parts = ["local factories = {"]
    sources = [package / entry, *sorted((package / "scripts").rglob("*." + language))]
    for path in sources:
        if path.is_file():
            key = path.relative_to(package).as_posix()
            parts.extend([f"[{lua(key)}]=function(require)", path.read_text(encoding="utf-8-sig"), "end,"])
    parts.append("}")
    return "\n".join(parts)


def texture_inventory(textures):
    """Describe the decoded payload used by the host, without exporting pixels or file metadata."""
    return {path:dict(width=item["width"], height=item["height"],
                      rgbaSha256=hashlib.sha256(item["rgba"]).hexdigest())
            for path, item in textures.items()}


def bootstrap(package, manifest, data, fixture, profile=None, *, session=False, textures=None):
    """Build runtime source. An optional empty dict retains the same PNG snapshot on the host."""
    entry = manifest["entry"]
    language = Path(entry).suffix[1:]
    config = configuration(data, profile)
    if config.get("textures"):
        decoded = read_textures(package)
        # Keep the existing runtime metadata separate from host-only pixels and hashes.
        assets = {path:{key:item[key] for key in ("width", "height", "kind", "bytes")}
                  for path, item in decoded.items()}
        if textures is not None:
            if textures:
                raise ValueError("expected an empty texture snapshot")
            textures.update(decoded)
    else:
        assets = {f.relative_to(package).as_posix(): _asset_metadata(f)
                  for f in sorted((package / "assets").rglob("*")) if f.is_file()}
    config.update(id=manifest["id"], language=language, manifest=manifest, assets=assets,
                  store=fixture.get("store", {}), grants=fixture.get("grants", manifest["permissions"]),
                  simulated=True)
    guard = ('assert(_VERSION=="Luau","main.luau needs the Luau interpreter")' if language == "luau" else
             'assert(_VERSION=="Lua 5.4" or _VERSION=="Lua 5.5","main.lua needs Lua 5.4 or 5.5")')
    parts = [guard, factories(package, entry), "local entry=" + chunk("modules.lua")]
    parts.append("local create=" + chunk("core.lua"))
    parts.append("local installers={" + ",\n".join(chunk(f) for f in
                 ("graphics.lua", "sim_world.lua", "gameplay.lua")) + "}")
    parts.append("local simulate=" + chunk("simulator.lua"))
    if session:
        parts.append("local function preview(sessionPlan,sessionDrops)")
    parts.append("local config=" + lua(config))
    if config.get("hostProfile") in MOTION_PROFILES:
        parts.append("config.motion="+chunk("motion.lua")+"(config.catalog)")
    if config.get("hostProfile") in STATUS_PROFILES:
        parts.append("config.installStatus="+chunk("status.lua"))
    if config.get("hostProfile") in NOTICES_PROFILES:
        parts.append("config.installNotices="+chunk("notices.lua"))
        parts.append("config.noticeDraw="+chunk("notice_draw.lua"))
    if profile and "storage" in profile["limits"]:
        parts.append("config.codec=" + chunk("storage.lua"))
    parts.append("local fixture=" + lua(fixture))
    if session:
        parts.append("config.sessionPlan,config.sessionDrops=sessionPlan,sessionDrops")
    parts.append('if _VERSION=="Lua 5.5" then print("SDK_PREVIEW_LUA55") end')
    parts.append("simulate(create,installers,config,factories,fixture,entry)")
    if session:
        parts.append("end")
    return "\n".join(parts) + "\n"


def _invoke(interpreter, source, timeout):
    """Run a trusted CLI in the temporary directory and cap its combined output."""
    exe = shutil.which(str(interpreter))
    if not exe:
        raise ValueError("interpreter not found, supply the path to your local Lua or Luau CLI")
    binary = Path(exe).resolve(strict=True)
    if os.name == "nt" and binary.suffix.lower() != ".exe":
        raise ValueError("select a native interpreter executable (.exe)")
    # Avoid interpreter startup files and inherited Lua module search paths.
    env = {k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP")}
    output = bytearray()
    with subprocess.Popen([str(binary), source.name], cwd=source.parent, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0) as proc:
        def drain():
            while True:
                block = proc.stdout.read(65536)
                if not block:
                    return
                output.extend(block)
                if len(output) > OUTPUT_LIMIT:
                    proc.kill()
                    return
        reader = threading.Thread(target=drain, daemon=True)
        reader.start()
        try:
            proc.wait(timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            raise ValueError(f"interpreter exceeded the {timeout:g} s time limit") from None
        finally:
            reader.join(timeout=1)
        if reader.is_alive():
            raise ValueError("interpreter left an open output stream")
    if len(output) > OUTPUT_LIMIT:
        raise ValueError("interpreter output exceeded 8 MiB")
    text = output.decode("utf-8").replace("\r\n", "\n")
    if text.startswith("SDK_PREVIEW_LUA55\n"):
        print("Warning: Lua 5.5 preview. Check compatibility with the SDK's Lua 5.4 target.", file=sys.stderr)
        text = text.partition("\n")[2]
    if proc.returncode:
        raise ValueError(f"interpreter failed ({proc.returncode}): {text.strip()[:1024]}")
    return text


def run(package, fixture_path, interpreter, *, trusted=False, timeout=5.0, target=None):
    if trusted is not True:
        raise ValueError("execution needs --trusted after reviewing the package and interpreter")
    if not 0 < timeout <= 30:
        raise ValueError("timeout must be positive and at most 30 seconds")
    package = Path(package)
    data = read_registry()
    profile = host_profile(data, target) if target is not None else None
    problems = check_package(package, data, profile)
    if problems:
        raise ValueError("preflight failed: " + "\n".join(problems))
    if package.name == "manifest.json":
        package = package.parent
    manifest = load(package / "manifest.json")
    fixture = load_fixture(Path(fixture_path), manifest["permissions"])
    if profile and "storage" in profile["limits"]:
        if len(fixture.get("store", {})) > profile["limits"]["storage"]["keys"]:
            raise ValueError("initial storage exceeds the profile key limit")
    textures = {}
    source = bootstrap(package, manifest, data, fixture, profile, textures=textures)
    trace = execute(source, manifest, fixture, profile, interpreter, timeout, trusted=trusted)
    if target in TEXTURES_PROFILES:
        trace["textureInventory"] = texture_inventory(textures)
    return trace


def execute(source, manifest, fixture, profile, interpreter, timeout, *, trusted=False):
    """Run a previously reviewed, prepared source snapshot."""
    if trusted is not True:
        raise ValueError("execution needs --trusted after reviewing the package and interpreter")
    if not 0 < timeout <= 30:
        raise ValueError("timeout must be positive and at most 30 seconds")
    with tempfile.TemporaryDirectory(prefix="sdk-preview-") as temp:
        script = Path(temp) / ("preview" + Path(manifest["entry"]).suffix)
        script.write_text(source, encoding="utf-8")
        raw = _invoke(interpreter, script, timeout)
    try:
        result = json.loads(raw, object_pairs_hook=unique)
    except ValueError as exc:
        raise ValueError("expected one JSON trace from the runtime, use L.Debug.log instead of print") from exc
    if (not isinstance(result, dict) or result.get("id") != manifest["id"]
            or result.get("language") != script.suffix[1:]
            or not all(isinstance(result.get(k), list) for k in ("events", "frames", "supported"))
            or not isinstance(result.get("store"), dict) or not isinstance(result.get("state"), str)):
        raise ValueError("runtime returned an incomplete or mismatched trace")
    if not all(isinstance(e, dict) and isinstance(e.get("data"), dict) for e in result["events"]):
        raise ValueError("runtime returned an invalid event")
    for frame in result["frames"]:
        if (not isinstance(frame, dict) or not isinstance(frame.get("commands"), list)
                or not all(type(frame.get(k)) in (int, float) for k in ("time", "width", "height"))):
            raise ValueError("runtime returned an invalid frame")
    # Compare the scenario actually used. Do not copy fixture contents, paths,
    # package-specific initial grants or initial private storage into traces.
    steps = json.dumps(fixture["steps"],sort_keys=True,separators=(",",":")).encode()
    result["stepsSha256"] = hashlib.sha256(steps).hexdigest()
    # Inventory provenance is host-only, including during shared sessions.
    result.pop("textureInventory", None)
    if profile:
        result["profile"] = profile["name"]
    else:
        result.pop("profile", None)
    return result


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("package", type=Path)
    cli.add_argument("--interpreter", required=True, help="trusted local Lua 5.4 or Luau CLI")
    cli.add_argument("--trusted", action="store_true", help="I reviewed and trust the package and interpreter")
    cli.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    cli.add_argument("--profile",choices=PROFILE_LABELS,help="restrict the registered API and recording limits")
    cli.add_argument("--timeout", type=float, default=5.0, help="wall time in seconds, up to 30")
    cli.add_argument("--out", type=Path, help="output JSON path outside the package (default stdout)")
    args = cli.parse_args(argv)
    try:
        if args.out:
            root = args.package.parent if args.package.name == "manifest.json" else args.package
            dest = args.out.resolve()
            if dest.is_relative_to(root.resolve()) or dest == args.fixture.resolve() or dest.suffix != ".json":
                raise ValueError("choose a separate .json output file outside the package")
        trace = run(args.package, args.fixture, args.interpreter, trusted=args.trusted, timeout=args.timeout, target=args.profile)
        result = json.dumps(trace, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2) + "\n"
        if args.out:
            args.out.write_text(result, encoding="utf-8")
        else:
            sys.stdout.buffer.write(result.encode("utf-8"))
        faults = [event for event in trace["events"] if event.get("kind") == "fault"]
        for event in faults:
            detail = event["data"]
            print(f"Script fault in {detail.get('phase', 'unknown phase')}: {detail.get('message', '')}",
                  file=sys.stderr)
        if faults:
            return 3
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Preview failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
