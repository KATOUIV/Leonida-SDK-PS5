"""Search public IDs offline or write selected typed SDK adapters as source."""
import argparse
import json
from pathlib import Path
import sys

from manifest import SEGMENT
from source_project import SDK_NOTICE
from native_guides import read_guides, search_term
from registry import ROOT, load, read_registry
from sdk import PROFILE_LABELS, host_profile, profile_reference

# Explicit projections. Every other adapter preserves the SDK operation's result.
FIELDS = {"GET_PED_MAX_HEALTH":"maxHealth", "GET_CLOCK_HOURS":"hour", "GET_CLOCK_MINUTES":"minute", "GET_CLOCK_SECONDS":"second",
          "GET_ENTITY_HEALTH":"health", "GET_ENTITY_MAX_HEALTH":"maxHealth",
          "GET_ENTITY_ANIM_CURRENT_TIME":"progress", "GET_PLAYER_WANTED_LEVEL":"level",
          "GET_MAX_WANTED_LEVEL":"maximum"}
PRESENT = {"IS_PED_SITTING_IN_ANY_VEHICLE", "IS_PED_IN_ANY_VEHICLE", "IS_WAYPOINT_ACTIVE", "IS_ENTITY_PLAYING_ANIM",
           "IS_ENTITY_A_PED", "IS_ENTITY_A_VEHICLE"}
# A request to decrease health or enable ragdoll could otherwise do the opposite.
GUIDE_ONLY = {"SET_ENTITY_HEALTH", "SET_PED_CAN_RAGDOLL"}
MARKER_LEASES = {"DOES_BLIP_EXIST", "REMOVE_BLIP"}

def adapters(data, profile):
    ref = profile_reference(data, profile)
    result = {}
    for name, guide in read_guides(data).items():
        target = guide["operation"]
        if name in GUIDE_ONLY or not all(key in ref["operations"] for key in [target, *guide["needs"]]):
            continue
        op = ref["operations"][target]
        returns = op["returns"]
        params = op["params"]
        permissions, phases = op["permissions"], op["phases"]
        if name in MARKER_LEASES:
            if params != {"lease":"Lease","issuer":"string?"}:
                raise ValueError(f"{name} requires issuer-aware lease operations")
            params = {"lease":"Lease"}
        elif name in ("IS_CONTROL_RELEASED","IS_CONTROL_JUST_RELEASED"):
            params = {"button":"PadButton"}
        elif name=="IS_PLAYER_WANTED_LEVEL_GREATER":
            params, returns = {"level":"integer"}, "boolean?"
        elif name=="IS_PED_IN_VEHICLE":
            params = {"ped":"PedRef","vehicle":"VehicleRef"}
            # Two conversions and a comparison run inside this adapter. Acquiring
            # the input handles is a separate step reflected in workflowPermissions.
            invoked = [ref["operations"][opname] for opname in ("Ped.vehicle","Vehicle.entity","Entity.same")]
            permissions = sorted({cap for step in invoked for cap in step["permissions"]})
            phases = [phase for phase in phases if all(phase in step["phases"] for step in invoked)]
        if name in FIELDS:
            optional = returns.endswith("?")
            returns = data["types"][returns.rstrip("?")]["fields"][FIELDS[name]]
            if optional and not returns.endswith("?"):
                returns += "?"
        elif name in PRESENT:
            returns = "boolean"
        args = ", ".join(f"{key}:{value}" for key,value in params.items())
        signature = f"{name}({args}) -> {returns}, Error?"
        result[name] = dict(operation=target, signature=signature, params=params, returns=returns,
                            permissions=permissions, phases=phases, guidance=guide["guidance"],
                            needs=guide["needs"], workflowPermissions=sorted({permission
                                for key in [*guide["needs"],target]
                                for permission in ref["operations"][key]["permissions"]}))
    return result

def directory(kind, data, profile):
    if kind == "blips":
        return load(ROOT/"spec/blips.json")
    rows = load(ROOT/"spec/native-directory.json")
    guides = read_guides(data)
    enabled = adapters(data, profile)
    for row in rows:
        key = row["name"]
        guide = guides.get(key)
        if guide and guide["namespace"] != row["namespace"]:
            raise ValueError("directory namespace disagrees with guide")
        row["status"] = "adapter" if key in enabled else "guide" if guide else "reference"
        if key in enabled:
            row.update(enabled[key])
        elif guide:
            row.update(operation=guide["operation"], guidance=guide["guidance"])
    return rows

def _native_term(word):
    try:
        return search_term(word).casefold()
    except ValueError:
        return word.casefold()  # Keep free-form, multi-word searches.


def select(rows, terms):
    plain = [word.casefold() for word in terms]
    native = [_native_term(word) for word in terms]
    exact, partial = [], []
    for row in rows:
        fields = [str(row.get(k) or "").casefold() for k in ("id","name","namespace","label","kind","operation")]
        words = plain
        if "namespace" in row:
            words = native
            if row["name"]:
                fields.append((row["namespace"]+"."+row["name"]).casefold())
            if len(words)==1 and words[0] and words[0] in fields:
                exact.append(row)
                continue
        label = " ".join(fields)
        if all(word in label for word in words):
            partial.append(row)
    yield from exact or partial


def annotation(t):
    base = t.rstrip("?")
    if base.startswith("Task<"):
        return "L.Task<"+annotation(base[5:-1])+">"+("?" if t.endswith("?") else "")
    return ({"integer":"number","number":"number","string":"string","boolean":"boolean"}.get(base, "L."+base)
            + ("?" if t.endswith("?") else ""))

def generation(profile):
    """Provide one command template for CLI lookups and the offline explorer."""
    inline = profile["limits"]["sourceFiles"] == 1
    output = "--inline ../MyMod-natives" if inline else "--module ../MyMod/scripts/natives"
    return dict(inline=inline, template=f"python3 tools/directory.py natives --profile {profile['name']} "
                                     f"--name {{name}} {output}.{{lang}}")


def module(enabled, names, luau, *, inline=False):
    if not names or len(set(names)) != len(names) or not set(names) <= enabled.keys():
        raise ValueError("select distinct adapter names supported by this profile with --name")
    lines = [SDK_NOTICE, '-- SDK signatures and local story scope only. Review each permission and phase.',
             'local L = require("@leonida/sdk")', 'local N = {}']
    # Fixed-arity Lua functions silently discard surplus arguments. Keep a
    # never-typed tail for Luau callers and check both dialects at runtime.
    lines.extend(["", "local function extra(" + ("op: string): (nil, L.Error)" if luau else "op)"),
                  '    return nil, {code="INVALID_ARGUMENT", operation=op, retryable=false, message="Too many arguments"}',
                  "end"])
    for name in sorted(names):
        entry = enabled[name]
        args = entry["params"]
        params = ", ".join(k + (": "+annotation(v) if luau else "") for k,v in args.items())
        params += (", " if params else "") + ("...: never" if luau else "...")
        values = list(args)
        if name in MARKER_LEASES:
            values.append('"Blip"')
        elif name=="IS_CONTROL_RELEASED":
            values.append("true")
        elif name=="IS_PLAYER_WANTED_LEVEL_GREATER":
            values = []
        call = 'L.' + entry["operation"] + '(' + ", ".join(values) + ')'
        suffix = ""
        if luau:
            returns = "nil" if entry["returns"]=="void" else annotation(entry["returns"].rstrip("?"))+"?"
            suffix = f": ({returns}, L.Error?)"
        lines.extend(["", "-- "+entry["signature"], "-- "+entry["guidance"],
                      f"function N.{name}({params}){suffix}",
                      f'    if select("#", ...) > 0 then return extra("{entry["operation"]}") end'])
        if name=="IS_PED_IN_VEHICLE":
            lines.extend([
                "    local given, issue = L.Vehicle.entity(vehicle)",
                "    if not given then return nil, issue end",
                "    local current, problem = L.Ped.vehicle(ped)",
                "    if problem then return nil, problem end",
                "    if not current then return false, nil end",
                "    local occupied, err = L.Vehicle.entity(current)",
                "    if not occupied then return nil, err end",
                "    return L.Entity.same(occupied, given)",
            ])
        elif name=="IS_PLAYER_WANTED_LEVEL_GREATER":
            lines.extend([
                '    if type(level) ~= "number" or level < 0 or level > 6 or level % 1 ~= 0 then',
                '        return nil, {code="INVALID_ARGUMENT", operation="Player.pursuit", retryable=false, message="Expected an integer from 0 to 6"}',
                "    end",
                "    local state, err = "+call,
                "    if not state then return nil, err end",
                "    return state.level > level, nil",
            ])
        elif name in FIELDS or name in PRESENT:
            lines += ["    local value, err = "+call, "    if err then return nil, err end"]
            if name in PRESENT:
                lines += ["    return value ~= nil, nil"]
            else:
                lines += [f"    return value and value.{FIELDS[name]}, nil"]
        else:
            lines.append("    return "+call)
        lines.append("end")
    lines.extend(["", "return N"])
    if inline:
        # Keep the generated helpers private and leave the entry free to continue.
        body = ["    "+line if line else "" for line in lines[1:]]
        lines = [lines[0], "local N = (function()", *body, "end)()"]
    return "\n".join(lines) + "\n"

def _permission_names(enabled, profile, permissions):
    """Select complete workflows without adding permissions or enabling other profiles."""
    requested = set(permissions)
    if not requested or len(requested) != len(permissions):
        raise ValueError("use distinct --with-permission values")
    unsupported = requested.difference(profile["permissions"])
    if unsupported:
        raise ValueError(f"unsupported permission for {profile['name']}: {min(unsupported)!r}")
    names = sorted(name for name, entry in enabled.items()
                   if requested.issuperset(entry["workflowPermissions"]))
    # Keep permission-free helpers, but never silently produce only those helpers.
    if not any(enabled[name]["workflowPermissions"] for name in names):
        message = "no complete adapter workflow uses the selected permissions"
        if "vehicle.read" in requested and "player.read" not in requested:
            message += ". Vehicle reads also need --with-permission player.read to obtain the vehicle handle"
        raise ValueError(message)
    return names


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("kind", choices=("blips","natives"))
    cli.add_argument("terms", nargs="*")
    cli.add_argument("--profile", choices=PROFILE_LABELS, default="notices-v1")
    cli.add_argument("--adapters", action="store_true", help="only source adapters in the profile")
    cli.add_argument("--name", action="append", default=[], help="exact name for --module or --inline, repeatable")
    cli.add_argument("--with-permission", metavar="CAP", action="append", default=[],
                     help="with --module or --inline, include every workflow covered by these permissions. "
                          "Repeat for each grant. Vehicle reads also need player.read to obtain a handle.")
    output = cli.add_mutually_exclusive_group()
    output.add_argument("--module", type=Path, help="write a new Lua or Luau module")
    output.add_argument("--inline", type=Path, help="write a new snippet for the top of a single-file entry")
    cli.add_argument("--json", action="store_true")
    args = cli.parse_args(argv)
    try:
        data = read_registry()
        profile = host_profile(data, args.profile)
        path = args.inline or args.module
        if args.kind == "blips" and (args.adapters or path or args.name or args.with_permission):
            raise ValueError("adapters are only available for natives")
        if path or args.name or args.with_permission:
            if (not path or args.terms or args.adapters or path.suffix not in (".lua",".luau")
                    or not SEGMENT.fullmatch(path.name) or path.parent.is_symlink()):
                raise ValueError("use --module or --inline with a new Lua or Luau file and no search filters")
            if bool(args.name) == bool(args.with_permission):
                raise ValueError("select either --name or --with-permission for --module or --inline")
            enabled = adapters(data, profile)
            names = args.name or _permission_names(enabled, profile, args.with_permission)
            source = module(enabled, names, path.suffix == ".luau", inline=args.inline is not None)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8") as out:
                out.write(source)
            print(json.dumps({key: enabled[key] for key in names}, indent=2))
            return 0
        matches = [r for r in select(directory(args.kind, data, profile), args.terms)
                   if not args.adapters or r["status"] == "adapter"]
        if args.json:
            print(json.dumps(matches, ensure_ascii=False, indent=2))
        else:
            for r in matches:
                if args.kind == "blips":
                    print(r["id"], r["kind"], r["label"] or "(unnamed)", "background" if r["background"] else "")
                else:
                    print(r["id"], r["namespace"], r["status"], r.get("signature") or r["name"] or "(unnamed)",
                          "=> "+r["operation"] if "operation" in r else "")
        return 0
    except (OSError, ValueError) as exc:
        print(f"directory: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
