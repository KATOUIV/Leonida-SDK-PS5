"""Check reviewed examples against one input sequence across two interpreter processes."""
import argparse
import json
from pathlib import Path
import tempfile

import compose
from registry import ROOT
from render import check
from session import session

DIAL = ("Dial.luau","controls-v1",ROOT/"examples/dial")
GAUGE = ("Gauge.luau","canvas-v5",ROOT/"examples/gauge")
POSITION = ("Position.lua","canvas-v2",ROOT/"examples/coordinates")
VECTOR = ("Vector.luau","analog-v1",ROOT/"examples/vector")
NOTES = ("Notes.lua","map-v1",ROOT/"examples/fieldnotes")
CLOCK = ("Hourglass.lua","clock-v1",ROOT/"examples/hourglass")
WATCH = ("Watch.luau","canvas-v2",ROOT/"examples/stopwatch")
FIXTURE = ROOT/"fixtures/session.json"
SHORTCUTS = ROOT/"fixtures/shortcuts.json"


def labels(trace, i):
    return [c["text"] for c in trace["frames"][i]["commands"] if c["op"]=="text"]


def check_shortcuts(simulate):
    mods = [DIAL, NOTES, CLOCK, WATCH]
    _, report, traces = simulate(mods, SHORTCUTS)
    samples = report["inputSamples"]
    check(len(samples) == 15 and len(report["frames"]) == 14 and report["peakRequested"] == 60
          and not any(compose.issues(f) for f in report["frames"]), "shortcut layout changed")
    check(report["inputConflicts"] == [], "reserved shortcut fired twice")
    check(samples[1]["readers"][NOTES[0]] == dict(held=["l1","l2"], pressed=["square"],
          requests=["Blip.place"]), "missing scout command on tick without draw")
    check(samples[3]["readers"][DIAL[0]]["requests"] == ["Input.focus"]
          and not samples[3]["readers"][NOTES[0]]["requests"], "Dial also edited the map")
    check(samples[5]["route"] == DIAL[0] and not samples[5]["readers"], "focus leaked a shortcut")
    check("NO INPUT" in labels(traces[WATCH[0]], 4) and "INPUT PAUSED" in labels(traces[CLOCK[0]], 4)
          and "L1 + L2 + DOWN" in labels(traces[CLOCK[0]], 7), "input hints did not follow focus")
    check(samples[9]["readers"][WATCH[0]]["pressed"] == ["dpadDown"]
          and samples[11]["readers"][CLOCK[0]]["requests"] == ["World.advance"], "wrong Down shortcut")
    check([e["time"] for e in traces[WATCH[0]]["events"] if e["kind"] == "log"
           and e["data"]["message"] == "Reset 0.00 s"] == [900], "unexpected stopwatch reset")
    check([e["time"] for e in traces[CLOCK[0]]["events"] if e["kind"] == "request"] == [1100]
          and "+1 HOUR" in labels(traces[CLOCK[0]], 11), "unexpected clock command")
    check([len(f["map"]["blips"]) for f in traces[NOTES[0]]["frames"]] == [0]+[1]*11+[0,0],
          "marker lifetime changed")
    check(all(f["map"]["waypoint"] == dict(x=410,y=120,z=4) for f in traces[NOTES[0]]["frames"]),
          "player waypoint changed")
    # A second reader without a HUD must still be detected before the next draw.
    _, duplicate, _ = simulate(mods + [("Twin.lua", *NOTES[1:])], SHORTCUTS)
    check(duplicate["inputConflicts"] == [
        dict(tick=i, time=100*i, button=button, edge="down", files=["Notes.lua","Twin.lua"])
        for i, button in ((1,"square"),(13,"circle"))], "missed simultaneous button reads")
    check([f["used"] for f in duplicate["frames"]] == [f["used"] for f in report["frames"]],
          "invisible reader consumed HUD slots")


def check_input_methods(simulate):
    # One press may return true through two methods. A delayed repeat and
    # release each deserve their own observation, including after reload.
    code = """local L = require("@leonida/sdk")
L.Events.onTick(function()
    local a = L.Input.pressed("cross")
    assert(a == L.Input.pressed("cross"))
    L.Input.held("cross")
    L.Input.repeatPressed("cross", 100, 50)
    L.Input.released("cross")
end)
"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        mods = []
        for lang in ("lua","luau"):
            p = root/lang
            p.mkdir()
            entry = "main." + lang
            (p/entry).write_text(code)
            (p/"manifest.json").write_text(json.dumps(dict(id="org.example.tap-" + lang,
                name="Tap", author="SDK tests", entry=entry, version="0.1.0",
                sdk="0.1.0", permissions=["input.read"])))
            mods.append(("Tap." + lang,"canvas-v2",p))
        def tick(t, down):
            return dict(op="tick", time=t, snapshot=dict(input=dict(buttons=dict(cross=down))))
        steps = [dict(op="start"), tick(0,False), tick(0,True), tick(50,True), tick(100,True),
                 tick(100,False), dict(op="reload"), tick(100,True), tick(100,False),
                 tick(100,True), dict(op="draw", time=100, width=1280, height=720), dict(op="stop")]
        path = root/"buttons.json"
        path.write_text(json.dumps(dict(steps=steps)))
        _, report, _ = simulate(mods,path)
        hits = report["inputConflicts"]
        check([(h["tick"], h["edge"]) for h in hits] == [(1,"down"),(3,"down"),(4,"up"),(7,"down")]
              and all(h["button"] == "cross" and h["files"] == ["Tap.lua","Tap.luau"] for h in hits),
              "press, repeat or release was miscounted")
        for name,_,_ in mods:
            samples = report["inputSamples"]
            check(samples[1]["readers"][name] == dict(held=["cross"], pressed=["cross"],
                  repeatPressed=["cross"], requests=[]), "double read not collapsed")
            check(samples[3]["readers"][name] == dict(held=["cross"], repeatPressed=["cross"], requests=[]),
                  "delayed repeat reported as a press")
            check(not samples[5]["readers"], "held on reload must not trigger")


def check_anchors(simulate):
    source = ROOT / "examples/beacon"
    fixture = ROOT / "fixtures/beacon.json"
    with tempfile.TemporaryDirectory() as tmp:
        def place(i, anchor):
            folder = Path(tmp) / str(i)
            folder.mkdir()
            suffix = "lua" if i % 2 == 0 else "luau"
            entry = "main." + suffix
            data = json.loads((source / "manifest.json").read_text())
            data.update(id=f"org.example.panel{i}", entry=entry)
            if anchor:
                data["noticeAnchor"] = anchor
            (folder / "manifest.json").write_text(json.dumps(data))
            (folder / entry).write_bytes((source / "main.lua").read_bytes())
            return (f"Panel{i}." + suffix, "notices-v1", folder)

        for columns in (("left", "right"), ("center",)):
            positions = [f"{row}-{col}" for row in ("top", "bottom") for col in columns]
            mods = [place(i, pos) for i, pos in enumerate(positions, len(columns)*2)]
            _, report, traces = simulate(mods, fixture)
            check(report["peakRequested"] == 14 * len(mods) and
                  not any(compose.issues(f) for f in report["frames"]), "overlapping notice cards")
            check([(h["tick"], h["button"], h["files"]) for h in report["inputConflicts"]] ==
                  [(i, "r3", sorted(traces)) for i in (2, 5)], "shared R3 read lost")
            for (file, _, _), pos in zip(mods, positions):
                rect = traces[file]["frames"][8]["commands"][0]["rect"]
                row, col = pos.split("-")
                check(rect["x"] == {"left":80, "center":620, "right":1160}[col] and
                      (rect["y"] < 540) == (row == "top"), "wrong notice position")
        _, clash, _ = simulate([place(0, None), place(1, "bottom-center")], fixture)
        check(compose.issues(clash["frames"][8]), "missed default anchor collision")


def main():
    cli = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    cli.add_argument("--trusted",action="store_true",required=True)
    cli.add_argument("--lua",required=True)
    cli.add_argument("--luau",required=True)
    args = cli.parse_args()
    interpreters = dict(lua=args.lua,luau=args.luau)

    def simulate(mods, fixture=FIXTURE, frame=None):
        return session(mods,fixture,interpreters,trusted=args.trusted,frame=frame)

    atlas = ("Atlas.lua", "symbols-v1", ROOT/"samples/atlas-game")
    legend = ("Symbols.luau", "symbols-v1", ROOT/"samples/legend")
    extra = ("Extra.lua", *atlas[1:])
    svg, pair, _ = simulate([atlas,extra,legend],ROOT/"fixtures/atlas.json")
    stats = pair["resources"]
    check(stats["sharedTextureLimitsChecked"] and stats["peakUsedPixels"] == 4096 and
          stats["peakRequestedPixels"] == 8192 and pair["peakUsed"] == 72, "shared image limits")
    check(all(f["panels"][1].get("skippedBy") == "pixels" for f in pair["frames"]), "partial PNG panel")
    check("data:image/png;base64," in svg and "blip.1160" in svg and "cross" in svg, "combined PNG and symbols")
    check_shortcuts(simulate)
    check_anchors(simulate)
    check_input_methods(simulate)
    mods = [VECTOR,DIAL,GAUGE,POSITION]
    svg,report,traces = simulate(mods,frame=4)
    check("Glacier" in svg and "VECTOR" not in svg and "GAUGE" in svg, "wrong focus preview")
    check(report["resources"]["stepsMatch"] and report["previewFrame"]==4, "inconsistent fixture")
    frames = report["frames"]
    check([f["used"] for f in frames]==[62,62,49,49,49,37,62,60,32,32,19,0,32,48,31,61],
          "unexpected HUD costs")
    check(not any(compose.issues(f) for f in frames), "unexpected overlap or dropped panel")
    dial,vec,pos = traces["Dial.luau"], traces["Vector.luau"], traces["Position.lua"]
    check("REQUESTING" in labels(dial,1) and "VECTOR" in labels(vec,1), "opening chord was masked too early")
    check(all(not labels(vec,i) for i in (2,3,4,5,10,11,13,14)), "controller leaked to Vector")
    check("75%" in labels(vec,6) and "25%" in labels(vec,6), "stick display did not recover")
    check(all(labels(pos,i) for i in (4,5,6,8)) and not labels(pos,7), "held button generated an extra edge")
    check(all("DIAL / Glacier" in labels(dial,i) for i in (5,12,15)), "pause or disconnect committed preview")
    check(frames[11]["inputTick"] is None and not labels(dial,14), "lost controller still in use")
    check(simulate(list(reversed(mods)),frame=4)==(svg,report,traces), "command line order changed routing")

    # Run the same portable Dial source once in Lua and once in Luau.
    with tempfile.TemporaryDirectory() as tmp:
        package=Path(tmp)/"dial"
        package.mkdir()
        (package/"main.lua").write_bytes((DIAL[2]/"main.luau").read_bytes())
        manifest=json.loads((DIAL[2]/"manifest.json").read_text())
        manifest.update(id="org.example.dial-lua", entry="main.lua")
        (package/"manifest.json").write_text(json.dumps(manifest))
        for name in ("A.lua","Z.lua"):
            _,duel,both=simulate([DIAL,(name,"canvas-v5",package)],ROOT/"fixtures/dial.json")
            first,second=sorted(both)
            request=duel["inputSamples"][1]
            check(request["reserved"]==first and request["route"] is None and request["denied"]=={second:1},
                  "reservation order changed")
            check(duel["inputSamples"][2]["route"]==first, "wrong focused mod")
            check(duel["inputConflicts"][0] == dict(tick=1, time=request["time"], button="square",
                  edge="down", files=[first,second]), "opening press was hidden by focus")
            check(all(duel["inputSamples"][hit["tick"]]["route"] is None
                      for hit in duel["inputConflicts"]), "masked reader generated a warning")
            check(any(e["kind"]=="completion" and e["data"].get("code")=="CONFLICT"
                      for e in both[second]["events"]), "missing conflict result")
            check(not any(t["reservedAtStop"] for t in both.values()), "lease survived stop")

    # Duplicate read-only panels deliberately exceed the shared budget.
    pressure = [(n+".luau",*GAUGE[1:]) for n in ("A","B")]
    _,busy,views=simulate(pressure+[DIAL])
    refused = busy["frames"][2]
    check((refused["requested"],refused["used"],refused["focusReleased"])==(77,60,DIAL[0]),
          "invisible picker retained focus")
    check(busy["inputSamples"][3]["route"] is None and "DIAL / Mint" in labels(views[DIAL[0]],3),
          "focus failed to recover after omitted picker")
    _,blocked,traces=simulate(pressure+[(f"C{i}.lua",*POSITION[1:]) for i in range(4)]+[DIAL])
    check(blocked["frames"][1]["focusReleased"]==DIAL[0] and blocked["inputSamples"][2]["route"] is None,
          "invisible pending reservation was granted")
    check(any(e["kind"]=="completion" and e["data"].get("code")=="CANCELLED" for e in traces[DIAL[0]]["events"]),
          "missing cancellation")
    print("Shared session passed offline. Shortcuts, duplicate readers, both focus orders, pause, disconnect and two HUD refusals.")


if __name__=="__main__":
    main()
