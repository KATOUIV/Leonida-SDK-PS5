"""Exercise generated declarations in temporary projects. No mod code runs."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from registry import ROOT
from sdk import CLOCK_PROFILES, PROFILE_LABELS, PURSUIT_PROFILES
import typecheck

EXAMPLES = {"base-menu":"symbols-v1", "speedometer":"hud-v1", "focus":"story-v1", "stopwatch":"canvas-v1",
            "clipmeter":"motion-v1", "pulse":"status-v1", "dial":"controls-v1",
            "studio":"controls-v1", "vector":"analog-v1", "gauge":"canvas-v5"}
LUA_EXAMPLES = {"coordinates":"hud-v1", "waypoint":"story-v1", "routecard":"canvas-v3",
                "settings":"settings-v1", "fieldnotes":"map-v1", "splitboard":"canvas-v4",
                "rider":"rider-v1", "compass":"canvas-v6", "truce":"pursuit-v1", "hourglass":"clock-v1",
                "beacon":"notices-v1"}

CLIENT = '''--!strict
local Types = require("./leonida")
return function(L: Types.SDK)
    local version, problem = L.SDK.version()
    if problem then return problem.message end
    if version == nil then return "unknown" end
    %s
    return version
end
'''


def analyze(executable, path, *, rejected=None):
    run = subprocess.run([executable, str(path)], capture_output=True, text=True, timeout=30)
    messages = run.stdout + run.stderr
    if rejected is None:
        if run.returncode != 0:
            raise ValueError(f"{path.name} should typecheck\n{messages}")
    elif (run.returncode != 1 or "TypeError" not in messages
          or path.name not in messages or rejected not in messages):
        raise ValueError(f"Expected a type error about {rejected} in {path.name}\n{messages}")


def verify_adapters(work, options):
    import directory
    data = directory.read_registry()
    for target in PROFILE_LABELS:
        profile = directory.host_profile(data,target)
        entries = directory.adapters(data,profile)
        inline = directory.generation(profile)["inline"]
        grants = sorted({p for r in entries.values() for p in r["workflowPermissions"]})
        for lang,engine,checker in (("lua",options.luac,typecheck.check_lua),
                                    ("luau",options.analyzer,typecheck.check)):
            if not engine:
                continue
            folder = work/"adapters"/target/lang
            folder.mkdir(parents=True)
            main = folder/("main."+lang)
            (folder/"manifest.json").write_text(json.dumps(dict(id="org.example.adapters",name="Adapters",
                 author="SDK",sdk="0.1.0",version="0.1.0",entry=main.name,permissions=grants)))
            source = directory.module(entries,list(entries),lang=="luau",inline=inline)
            if inline:
                main.write_text(source+"return N\n")
            else:
                (folder/"scripts").mkdir()
                (folder/"scripts"/("natives."+lang)).write_text(source)
                main.write_text('local N = require("./scripts/natives")\nreturn N\n')
            result = checker(folder, target, engine)
            if not result["ok"] or result["diagnostics"]:
                raise ValueError(f"{target} {lang} generated adapters: {result['diagnostics']}")
        print(f"{target} adapter sources passed ({len(entries)} functions).")


def verify_packages(work, analyzer):
    examples = {entry.parent.name for entry in (ROOT/"examples").glob("*/main.luau")}
    if examples != EXAMPLES.keys():
        raise ValueError("update the Luau example profile list")
    targets = [(ROOT/"examples"/name, profile) for name,profile in EXAMPLES.items()]
    for template in ("blank","hud","symbols"):
        first = "canvas-v5" if template == "symbols" else "hud-v1"
        project = work/template
        command = [sys.executable, "-B", str(ROOT/"tools/sdk.py"), "init", str(project),
                   "--language", "luau", "--template", template, "--profile", first,
                   "--name", template, "--id", "org.example."+template, "--author", "SDK"]
        subprocess.check_output(command, timeout=15)
        targets.append((project, first))
    for project, first in targets:
        for profile in ((first,) if first=="symbols-v1" else (first, "rider-v1", "canvas-v6", *PURSUIT_PROFILES, *CLOCK_PROFILES)):
            result = typecheck.check(project, profile, analyzer)
            if not result["ok"] or result["diagnostics"]:
                raise ValueError(f"{project.name} {profile} diagnostics: {result['diagnostics']}")
    print(f"Checked {len(examples)} Luau examples and three starters in their first profile, Rider v1, Canvas v6, Pursuit v1, Clock v1, Notices v1 and Textures v1.")

    # Exercise inference across a local import, an unused file and a permission-filtered alias.
    sample = work/"blank"
    (sample/"scripts").mkdir()
    (sample/"main.luau").write_text('local get = require("./scripts/get")\nreturn get(3)\n', encoding="utf-8")
    (sample/"scripts/get.luau").write_text('return function(k: string) return #k end\n', encoding="utf-8")
    (sample/"scripts/unused.luau").write_text(
        'local API = require("@leonida/sdk")\nreturn API.Player.seat()\n', encoding="utf-8")
    issues = typecheck.check(sample, "rider-v1", analyzer)["diagnostics"]
    errors = {(d["file"],d["line"]) for d in issues if d["kind"]=="TypeError"}
    if errors != {("main.luau",2), ("scripts/unused.luau",2)}:
        raise ValueError(f"Missing package type errors: {issues}")
    print("Detected a bad cross-module argument and a disallowed call in an unused module.")


def lua_profiles(first):
    # Pursuit and Clock independently extend Canvas v6.
    if first in PURSUIT_PROFILES:
        return PURSUIT_PROFILES
    if first in CLOCK_PROFILES:
        return CLOCK_PROFILES[CLOCK_PROFILES.index(first):]
    profiles = tuple(PROFILE_LABELS)
    return profiles[profiles.index(first):]


def verify_lua(work, compiler):
    game = typecheck.check_lua(ROOT/"samples/atlas-game", "symbols-v1", compiler)
    if not game["ok"] or game["diagnostics"]:
        raise ValueError(f"Atlas Game diagnostics: {game['diagnostics']}")
    atlas = typecheck.check_lua(ROOT/"samples/atlas", "textures-v1", compiler)
    if not atlas["ok"] or atlas["diagnostics"]:
        raise ValueError(f"Atlas diagnostics: {atlas['diagnostics']}")
    examples = {entry.parent.name for entry in (ROOT/"examples").glob("*/main.lua")}
    if examples != LUA_EXAMPLES.keys():
        raise ValueError("update the Lua example profile list")
    targets = [(ROOT/"examples"/name, first) for name,first in LUA_EXAMPLES.items()]
    for template in ("blank","hud","symbols"):
        first = "canvas-v5" if template == "symbols" else "hud-v1"
        project = work/("lua-"+template)
        command = [sys.executable, "-B", str(ROOT/"tools/sdk.py"), "init", str(project),
                   "--language", "lua", "--template", template, "--profile", first,
                   "--name", template, "--id", "org.example."+template, "--author", "SDK"]
        subprocess.check_output(command, timeout=15)
        targets.append((project, first))
    runs = 0
    for project, first in targets:
        for profile in lua_profiles(first):
            result = typecheck.check_lua(project, profile, compiler)
            if not result["ok"] or result["diagnostics"]:
                raise ValueError(f"{project.name} {profile} diagnostics: {result['diagnostics']}")
            runs += 1
    print(f"Checked {len(examples)} Lua examples and three starters in {runs} project/profile combinations.")

    sample = work/"lua-blank"
    (sample/"scripts").mkdir()
    (sample/"main.lua").write_text(
        'local L = require("@leonida/sdk")\nL.Math.vec2(1)\nL.Debug.log(false)\n', encoding="utf-8")
    (sample/"scripts/unused.lua").write_text(
        'local L = require("@leonida/sdk")\nL.Events.onDraw(function() L.Timer.after(1,function() end) end)\n',
        encoding="utf-8")
    (sample/"scripts/invalid.lua").write_text(
        "local count <const> = 1\ncount = 2\n", encoding="utf-8")
    issues = typecheck.check_lua(sample, "rider-v1", compiler)["diagnostics"]
    expected = {("main.lua",2,"ArityError"), ("main.lua",3,"ArgumentError"),
                ("scripts/unused.lua",2,"PhaseError"), ("scripts/invalid.lua",2,"SyntaxError")}
    if {(i["file"],i["line"],i["kind"]) for i in issues} != expected:
        raise ValueError(f"Unexpected Lua diagnostics: {issues}")
    print("Detected Lua syntax, argument count, literal type and callback phase errors across three files.")


def verify(work, options):
    verify_adapters(work, options)
    if options.luac:
        verify_lua(work, options.luac)
    if not options.analyzer:
        return
    total = 0
    for target in (*PROFILE_LABELS, "package"):
        profile = "rider-v1" if target == "package" else target
        folder = work / target
        command = [sys.executable, "-B", str(ROOT/"tools/sdk.py"), "types", "--profile", profile,
                   "--out", str(folder)]
        if target == "package":
            command.extend(["--package", str(ROOT/"examples/rider")])
        result = json.loads(subprocess.check_output(command, timeout=15))
        if options.luac:
            subprocess.run([options.luac, "-p", str(folder/"leonida.d.lua")], check=True, timeout=15)
        analyze(options.analyzer, folder/"leonida.luau")
        if profile == "symbols-v1":
            positive = 'L.Draw.button("cross", {x=120,y=100}, 32)\n    L.Draw.blip("blip.1160", {x=160,y=100}, 32)'
            bad, reason = "L.Draw.button(false,{x=120,y=100},32)", "false"
        elif profile == "textures-v1":
            positive = 'L.Texture.load("assets/icon.png")'
            bad, reason = "L.Texture.load(false)", "boolean"
        elif profile == "notices-v1":
            positive = 'L.HUD.notify("Ready", "info", 3000)\n    L.HUD.prompt("Hold to continue")'
            bad, reason = "L.HUD.notify(false)", "boolean"
        elif profile == "clock-v1":
            positive = 'L.World.advance(3600)'
            bad, reason = "L.World.advance(false)", "boolean"
        elif profile == "pursuit-v1":
            positive = 'L.Player.limitWanted(2)\n    L.Player.clearPursuit()'
            bad, reason = "L.Player.limitWanted(false)", "boolean"
        elif profile == "canvas-v6":
            positive = 'L.Draw.rotate(45, {x=320,y=160})'
            bad, reason = "L.Draw.rotate(true)", "boolean"
        elif profile == "rider-v1":
            positive = 'local seat: number? = L.Player.seat()\n    if seat == 0 then return "driver" end'
            if target == "package":
                bad, reason = "L.Input.focus()", "Input"
            else:
                bad, reason = "L.Vehicle.spawn()", "spawn"
        else:
            positive = 'local vehicle: Types.VehicleRef? = L.Player.vehicle()\n    if not vehicle then return "on foot" end'
            bad, reason = "L.Player.seat()", "seat"
        for name, body, expected in (("valid", positive, None), ("invalid", bad, reason)):
            path = folder / (name+".luau")
            path.write_text(CLIENT % body, encoding="utf-8")
            analyze(options.analyzer, path, rejected=expected)
        print(target, result["operations"], "operations, accepted valid usage and rejected", bad)
        total += 1
    print(f"Checked {total} generated Luau modules and {2*total} clients.")
    if options.luac:
        print(f"Checked syntax of {total} LuaLS files. No Lua language server was run.")
        portable = [ROOT/"templates/blank.lua", ROOT/"templates/hud.lua",
                    ROOT/"templates/symbols.lua", ROOT/"components/symbols.lua",
                    ROOT/"examples/dial/main.luau", ROOT/"examples/stopwatch/main.luau",
                    ROOT/"examples/stopwatch/scripts/panel.luau"]
        for path in portable:
            subprocess.run([options.luac, "-p", str(path)], check=True, timeout=15)
        print("Checked shared Lua syntax in three starters and the symbol module, Dial and the two Stopwatch files.")
    verify_packages(work, options.analyzer)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--analyzer", help="trusted local luau-analyze executable")
    parser.add_argument("--luac", help="trusted local Lua 5.4 compiler supporting -v and -p")
    options = parser.parse_args()
    if not (options.analyzer or options.luac):
        parser.error("select --luac, --analyzer or both")
    try:
        with tempfile.TemporaryDirectory() as work:
            verify(Path(work).resolve(), options)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
