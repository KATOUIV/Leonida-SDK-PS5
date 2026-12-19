"""Exercise the reviewed starters against every profile using both interpreters."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from registry import ROOT
from render import render
from sdk import PROFILE_LABELS, PATH_PROFILES
from simulate import DEFAULT_FIXTURE, run


def cli(*args):
    raw = subprocess.check_output([sys.executable, "-B", str(ROOT/"tools/sdk.py"), *args], timeout=10)
    return json.loads(raw)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def check_run(package, fixture, interpreter, target, trusted):
    trace = run(package, fixture, interpreter, trusted=trusted, target=target)
    require(trace["state"] == "stopped", "unexpected lifecycle")
    require(not any(e["kind"] in {"fault","cleanupError"} for e in trace["events"]), "starter faulted")
    return trace


def check_adapters(root, language, interpreter, trusted):
    import directory
    data = directory.read_registry()
    entries = directory.adapters(data,directory.host_profile(data,"symbols-v1"))
    package = root/("adapters-"+language)
    (package/"scripts").mkdir(parents=True)
    names = ["GET_ENTITY_TYPE", "GET_DRIVER_OF_VEHICLE", "_GET_ACTIVE_WAYPOINT_COORDS",
             "GET_PED_MAX_HEALTH", "GET_PED_INDEX_FROM_ENTITY_INDEX", "IS_PED_SITTING_IN_ANY_VEHICLE",
             "SET_PLAYER_INVINCIBLE"]
    grants = sorted({key for n in names for key in entries[n]["workflowPermissions"]})
    (package/"manifest.json").write_text(json.dumps(dict(id="org.example.adapters",name="Adapters",
         author="SDK",sdk="0.1.0",version="0.1.0",entry="main."+language,permissions=grants)))
    (package/"scripts"/("natives."+language)).write_text(directory.module(entries,names,language=="luau"))
    # Simulate a dynamically typed caller passing an old toggle argument.
    (package/("main."+language)).write_text("""local L = require("@leonida/sdk")
local N = require("./scripts/natives")
local i, previous = 0, nil
L.Events.onTick(function()
    i = i+1
    local broken, problem = N.SET_PLAYER_INVINCIBLE(false)
    assert(broken == nil and problem.code == "INVALID_ARGUMENT" and problem.operation == "Player.invincible")
    local ped = assert((L.Player.ped()))
    local entity = assert((L.Ped.entity(ped)))
    assert(N.GET_ENTITY_TYPE(entity) == "ped")
    assert(N.GET_PED_INDEX_FROM_ENTITY_INDEX(entity) == ped)
    assert(N.GET_PED_MAX_HEALTH(ped) == 150)
    assert(N.IS_PED_SITTING_IN_ANY_VEHICLE(ped) == (i <= 2))
    local waypoint, err = N._GET_ACTIVE_WAYPOINT_COORDS()
    assert(not err and ((i==1 and waypoint.x==27 and waypoint.y==40 and waypoint.z==0)
        or (i>1 and waypoint==nil)))
    if i<=2 then
        local car = assert((L.Player.vehicle()))
        local driver, issue = N.GET_DRIVER_OF_VEHICLE(car)
        assert(not issue and ((i==1 and driver==ped) or (i==2 and driver==nil)))
        previous = car
    else
        local stale, issue = N.GET_DRIVER_OF_VEHICLE(previous)
        assert(not stale and issue.code=="STALE_HANDLE")
    end
end)
L.Events.onStop(function() assert(i==3) end)
""")
    fixture = root/("adapters-"+language+".json")
    steps = [{"op":"start"}]
    for i in range(3):
        player = dict(id="a",vehicle="car" if i<2 else False,health=90,maxHealth=150)
        if i<2:
            player["seat"] = i
        steps.append(dict(op="tick",time=i*100,snapshot=dict(player=player,vehicles={"car":{"speed":0}},
                     world={"waypoint":dict(x=27,y=40,z=5) if i==0 else False})))
    steps.append({"op":"stop"})
    fixture.write_text(json.dumps(dict(grants=grants,steps=steps)))
    trace = check_run(package, fixture, interpreter, "symbols-v1", trusted)
    require(not any(e["kind"]=="request" for e in trace["events"]), "surplus arguments triggered an action")


def check_single_file(root, language, interpreter, trusted):
    import directory
    data = directory.read_registry()
    for profile in ("hud-v1","story-v1"):
        entries = directory.adapters(data, directory.host_profile(data,profile))
        package = root/(profile+"-inline-"+language)
        package.mkdir()
        (package/"manifest.json").write_text(json.dumps(dict(id="org.example.inline",name="Inline",
             author="SDK",sdk="0.1.0",version="0.1.0",entry="main."+language,permissions=[])))
        snippet = directory.module(entries, ["GET_GAME_TIMER"], language=="luau", inline=True)
        (package/("main."+language)).write_text(snippet+"""
local L = require("@leonida/sdk")
L.Events.onTick(function()
    local t, issue = N.GET_GAME_TIMER()
    assert(issue == nil and t == 125)
    local rejected, err = N.GET_GAME_TIMER(false)
    assert(rejected == nil and err.code == "INVALID_ARGUMENT")
    L.Debug.log("adapter tick")
end)
""")
        fixture = root/"inline.json"
        fixture.write_text(json.dumps(dict(grants=[],steps=[dict(op="start"),dict(op="tick",time=125),dict(op="stop")])))
        trace = check_run(package, fixture, interpreter, profile, trusted)
        require(any(e["kind"]=="log" and e["data"].get("message")=="adapter tick" for e in trace["events"]), "inline adapter never ran")


def check_marker_issuer(root, language, interpreter, trusted):
    import directory
    data = directory.read_registry()
    entries = directory.adapters(data, directory.host_profile(data,"symbols-v1"))
    package = root/("markers-"+language)
    (package/"scripts").mkdir(parents=True)
    names = ["BLIP_ADD_FOR_COORDS","SET_PLAYER_INVINCIBLE","DOES_BLIP_EXIST","REMOVE_BLIP"]
    grants = ["blip.write","player.protect"]
    (package/"manifest.json").write_text(json.dumps(dict(id="org.example.markers",name="Markers",
         author="SDK",sdk="0.1.0",version="0.1.0",entry="main."+language,permissions=grants)))
    (package/"scripts"/("natives."+language)).write_text(directory.module(entries,names,language=="luau"))
    (package/("main."+language)).write_text("""local L = require("@leonida/sdk")
local N = require("./scripts/natives")
local first, second, done
L.Events.onTick(function()
    if done then return end
    if not first then
        local style = {icon="flag",label="Marker",color={r=30,g=70,b=220,a=255}}
        first = assert((N.SET_PLAYER_INVINCIBLE()))
        second = assert((N.BLIP_ADD_FOR_COORDS({x=50,y=20,z=3},style)))
        return
    end
    if L.Task.status(first)=="pending" or L.Task.status(second)=="pending" then return end
    local protect = assert((L.Task.result(first)))
    local marker = assert((L.Task.result(second)))
    local active, readError = N.DOES_BLIP_EXIST(protect)
    assert(active==nil and readError.code=="INVALID_ARGUMENT")
    local removed, writeError = N.REMOVE_BLIP(protect)
    assert(removed==nil and writeError.code=="INVALID_ARGUMENT")
    assert(L.Lease.active(protect) and N.DOES_BLIP_EXIST(marker))
    assert(N.REMOVE_BLIP(marker) and not N.DOES_BLIP_EXIST(marker))
    assert(not N.REMOVE_BLIP(marker) and L.Lease.active(protect))
    assert(L.Lease.release(protect))
    done = true
end)
L.Events.onStop(function() assert(done) end)
""")
    fixture = root/"markers.json"
    steps = [dict(op="start")]
    for time in (0,100,200,300):
        steps.append(dict(op="tick",time=time,snapshot=dict(player=dict(id="a",health=90,maxHealth=150))))
    steps.append(dict(op="stop"))
    fixture.write_text(json.dumps(dict(grants=grants,steps=steps)))
    trace = check_run(package, fixture, interpreter, "symbols-v1", trusted)
    require(sum(e["kind"]=="request" for e in trace["events"])==2, "wrong marker request count")


def check_adapter_workflows(root, language, interpreter, trusted):
    import directory
    data = directory.read_registry()
    entries = directory.adapters(data,directory.host_profile(data,"symbols-v1"))
    package = root/("workflows-"+language)
    (package/"scripts").mkdir(parents=True)
    names = ["IS_CONTROL_RELEASED","IS_CONTROL_JUST_RELEASED","IS_PED_IN_VEHICLE",
             "IS_PLAYER_WANTED_LEVEL_GREATER","_VECTOR_DISTANCE","_VECTOR_DOT","_VECTOR_NORMALIZE",
             "SET_SCRIPT_GFX_DRAW_ORDER","_BLIP_SET_STYLE"]
    grants = sorted({key for n in names for key in entries[n]["workflowPermissions"]})
    (package/"manifest.json").write_text(json.dumps(dict(id="org.example.workflows",name="Workflows",
        author="SDK",sdk="0.1.0",version="0.1.0",entry="main."+language,permissions=grants)))
    (package/"scripts"/("natives."+language)).write_text(directory.module(entries,names,language=="luau"))
    (package/("main."+language)).write_text("""local L = require("@leonida/sdk")
local N = require("./scripts/natives")
local function invalid(value, issue)
    assert(value==nil and issue and issue.code=="INVALID_ARGUMENT")
end
local v, zero = {x=0,y=3,z=4}, {x=0,y=0,z=0}
assert(N._VECTOR_DISTANCE(v,zero)==5 and N._VECTOR_DOT(v,v)==25)
local unit = assert((N._VECTOR_NORMALIZE(v)))
assert(math.abs(unit.y-0.6)<0.000001 and math.abs(unit.z-0.8)<0.000001)
invalid(N._VECTOR_NORMALIZE(zero))
invalid(N._VECTOR_DISTANCE(v,zero,1))
local i, previous, pin, start, edit, changed = 0
local color = {r=10,g=30,b=240,a=255}
L.Events.onTick(function()
    i = i+1
    assert(N.IS_CONTROL_RELEASED("cross")==(i==2 or i==4 or i==5))
    assert(N.IS_CONTROL_JUST_RELEASED("cross")==(i==4))
    local _, phase = N.SET_SCRIPT_GFX_DRAW_ORDER(1)
    assert(phase and phase.code=="WRONG_PHASE")
    local wanted, issue = N.IS_PLAYER_WANTED_LEVEL_GREATER(2)
    assert(not issue)
    if i==1 then assert(wanted==nil)
    elseif i==2 then assert(wanted==false)
    else assert(wanted==true) end
    invalid(N.IS_PLAYER_WANTED_LEVEL_GREATER(-1))
    invalid(N.IS_PLAYER_WANTED_LEVEL_GREATER(0.5))
    invalid(N.IS_PLAYER_WANTED_LEVEL_GREATER(7))
    local ped = assert((L.Player.ped()))
    if i==1 then
        previous = assert((L.Player.vehicle()))
        assert(N.IS_PED_IN_VEHICLE(ped,previous))
        start = assert((L.Blip.place(v,{icon="flag",label="Original",color=color})))
    elseif i==2 then
        local present, err = N.IS_PED_IN_VEHICLE(ped,previous)
        assert(present==nil and err.code=="STALE_HANDLE")
    end
    if start and L.Task.status(start)~="pending" then
        pin = assert((L.Task.result(start)))
        start = nil
        edit = assert((N._BLIP_SET_STYLE(pin,{icon="flag",label="Taxi",sprite="blip.1160",color=color})))
    elseif edit and L.Task.status(edit)~="pending" then
        changed = assert((L.Task.result(edit)))
        edit = nil
    end
end)
L.Events.onDraw(function()
    local _, issue = N.SET_SCRIPT_GFX_DRAW_ORDER(12)
    assert(not issue)
    L.Draw.rect({x=150,y=150,width=40,height=40},color)
    invalid(N.SET_SCRIPT_GFX_DRAW_ORDER(128))
    local _, other = N.SET_SCRIPT_GFX_DRAW_ORDER(-3)
    assert(not other)
    L.Draw.rect({x=160,y=150,width=40,height=40},color)
end)
L.Events.onStop(function()
    assert(i==7 and changed and L.Lease.release(pin,"Blip"))
end)
""")
    steps = [dict(op="start")]
    for i in range(1,8):
        player = dict(id="a",vehicle="car" if i==1 else False,health=90,maxHealth=150)
        if i>1:
            player.update(wanted=2 if i==2 else 3,maxWanted=6)
        snapshot = dict(player=player,vehicles={"car":{"speed":5}},
                        input=dict(available=i!=6,buttons=dict(cross=i in (1,3,7))))
        steps.append(dict(op="tick",time=100*i,snapshot=snapshot))
        steps.append(dict(op="draw",time=100*i,width=1920,height=1080))
    steps.append(dict(op="stop"))
    fixture = root/"workflows.json"
    fixture.write_text(json.dumps(dict(grants=grants,steps=steps)))
    trace = check_run(package,fixture,interpreter,"symbols-v1",trusted)
    require(len(trace["frames"])==7 and all([c["layer"] for c in f["commands"]]==[-3,12]
            for f in trace["frames"]), "draw layer order")
    styles = [b["style"] for f in trace["frames"] for b in f["map"]["blips"]]
    require(styles and styles[0]["label"]=="Original" and styles[-1]["sprite"]=="blip.1160"
            and styles[-1]["label"]=="Taxi", "marker restyle not confirmed")


def verify(root, options):
    atlas = ROOT/"samples/atlas"
    pages = check_run(atlas, ROOT/"fixtures/atlas.json",options.lua,"textures-v1",options.trusted)
    require(len(pages["frames"]) == 11 and all(len(f["commands"]) == 24 for f in pages["frames"]),
            "changed Atlas frame budget")
    require("data:image/png;base64," in render(pages,3,assets=atlas/"assets"), "missing Atlas PNG")
    require([[item["style"]["sprite"] for item in frame["map"]["blips"]] for frame in pages["frames"]]
            == [[],[]]+[["blip.1160"]]*5+[["blip.1161"]]*2+[[],[]], "unexpected marker lifecycle")
    print("Atlas passed offline. PNG, clock, buttons, placement, restyle and cleanup.")
    atlas_game = ROOT/"samples/atlas-game"
    game = check_run(atlas_game, ROOT/"fixtures/atlas.json",options.lua,"symbols-v1",options.trusted)
    require(len(game["frames"]) == 11 and all(len(f["commands"]) == 18 for f in game["frames"]),
            "changed Atlas Game frame budget")
    require("data:image/png;base64," in render(game,3,assets=atlas_game/"assets"), "missing Atlas Game PNG")
    require([[item["style"]["sprite"] for item in frame["map"]["blips"]] for frame in game["frames"]]
            == [[],[]]+[["blip.1160"]]*5+[["blip.1161"]]*2+[[],[]], "unexpected game marker lifecycle")
    tiny = root/"tiny.json"
    tiny.write_text(json.dumps({"steps":[
        {"op":"start"},
        {"op":"tick","time":0,"snapshot":{"safeArea":{"x":35,"y":38,"width":200,"height":119}}},
        {"op":"draw","time":0,"width":1920,"height":1080},
        {"op":"tick","time":1,"snapshot":{"safeArea":{"x":35,"y":38,"width":224,"height":120}}},
        {"op":"draw","time":1,"width":1920,"height":1080},
        {"op":"grants","grants":[]},
        {"op":"draw","time":2,"width":1920,"height":1080},
        {"op":"stop"}
    ]}), encoding="utf-8")
    runs = 0
    reference = {}
    for language, interpreter in (("lua",options.lua),("luau",options.luau)):
        check_adapters(root, language, interpreter, options.trusted)
        check_single_file(root, language, interpreter, options.trusted)
        check_marker_issuer(root, language, interpreter, options.trusted)
        check_adapter_workflows(root, language, interpreter, options.trusted)
        print(f"{language} vector, input, vehicle, pursuit, marker and draw order adapters passed.")
        print(f"{language} single-file adapters and marker lease checks passed.")
        legend = root/("legend-"+language)
        cli("init",legend,"--language",language,"--template","symbols","--id","org.example.legend",
            "--name","Legend","--author","Example Studio","--profile","symbols-v1")
        trace = check_run(legend,ROOT/"fixtures/symbols.json",interpreter,"symbols-v1",options.trusted)
        pages = [frame["commands"] for frame in trace["frames"]]
        require([len(page) for page in pages] == [54,54,54,0], "unexpected game symbols budget")
        kinds = [c["op"] for c in pages[0]]
        require(kinds.count("button")==15 and kinds.count("blip")==10 and
                reference.setdefault("game",pages)==pages, "game symbols differ across dialects")
        runs += 1
        for template in ("blank","hud","symbols"):
            first = "canvas-v5" if template == "symbols" else "hud-v1"
            key = template+"-"+language
            package = root/key
            identifier = "org.example."+key
            cli("init",package,"--language",language,"--template",template,"--id",identifier,
                "--name","Starter","--author","Example Studio","--profile",first)
            # Exercise the actual user commands before starting an interpreter.
            archive = root/(key+".zip")
            receipt = cli("pack",package,"--profile",first,"--out",archive)
            check = cli("pack",package,"--profile",first,"--verify",archive)
            require(receipt["sha256"] == check["sha256"], "source archive changed")
            for target in (PATH_PROFILES if template == "symbols" else PROFILE_LABELS):
                if template == "symbols":
                    trace = check_run(package,ROOT/"fixtures/symbols.json",interpreter,target,options.trusted)
                    pages = [frame["commands"] for frame in trace["frames"]]
                    require([len(page) for page in pages] == [54,52,54,0], "unexpected symbols budget")
                    require(pages[0] == pages[2] and reference.setdefault("symbols",pages) == pages,
                            "symbol commands differ after a page change, profile change or language change")
                    runs += 1
                    continue
                trace = check_run(package,DEFAULT_FIXTURE,interpreter,target,options.trusted)
                frames = [f["commands"] for f in trace["frames"]]
                logs = [e["data"]["message"] for e in trace["events"] if e["kind"] == "log"]
                if template == "blank":
                    require(frames == [[],[],[]] and logs == ["Started "+identifier], "wrong startup log")
                else:
                    require([len(f) for f in frames] == [6,6,6], "unexpected HUD cost")
                    for i,commands in enumerate(frames):
                        require(commands[-1]["text"] == "HELLO" and "HELLO" in render(trace,i), "missing greeting")
                    require(reference.setdefault(target,frames) == frames, "language-dependent drawing")
                runs += 1
            if template == "hud":
                # Drawing the starter needs only graphics.draw, even on Notices v1.
                require(reference["notices-v1"] == reference["clock-v1"],
                        "notice support changed the plain HUD starter")
                require(reference["textures-v1"] == reference["notices-v1"],
                        "texture support changed the plain HUD starter")
                trace = check_run(package,tiny,interpreter,"analog-v1",options.trusted)
                frames = [f["commands"] for f in trace["frames"]]
                require([len(f) for f in frames] == [0,6,0], "size or grant change ignored")
                require(frames[1][1]["rect"] == dict(x=59,y=62,width=176,height=68), "safe area ignored")
    print(f"Starter checks passed offline. {runs} runs across {len(PROFILE_LABELS)} profiles, "
          "plus safe area and permission changes in both languages.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trusted",action="store_true",required=True,
                        help="I reviewed and trust the templates, runtime, tests and interpreters")
    parser.add_argument("--lua",required=True)
    parser.add_argument("--luau",required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        verify(Path(folder),args)
