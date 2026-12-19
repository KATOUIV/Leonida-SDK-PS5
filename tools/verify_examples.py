"""Run reviewed in-tree examples and check their traces with two trusted interpreters."""
import argparse
import json
import math
import sys
import tempfile
from pathlib import Path
from registry import ROOT, read_registry
from render import render
from map_preview import render_map
from compose import compose, timeline
from simulate import run
from truce_check import verify_truce
from hourglass_check import verify_hourglass
from sdk import (hud_profile, story_profile, canvas_profile, canvas_v2_profile, canvas_v3_profile,
                 settings_profile, map_profile, motion_profile, canvas_v4_profile, status_profile,
                 MOTION_PROFILES, CANVAS_PROFILES, LAYOUT_PROFILES, STATUS_PROFILES,
                 CONTROLS_PROFILES, controls_profile, ANALOG_PROFILES, analog_profile, canvas_v5_profile,
                 PATH_PROFILES, RIDER_PROFILES, ROTATION_PROFILES, canvas_v6_profile, rider_profile,
                 clock_profile, pursuit_profile, notices_profile, textures_profile, symbols_profile, CLOCK_PROFILES, NOTICES_PROFILES)


def expect(ok, explanation):
    if not ok:
        raise ValueError(explanation)


def verify_base_menu(trace):
    """Check the starter's real simulated draw stream and controller sequence."""
    expect(trace["profile"]=="symbols-v1" and trace["language"]=="luau","wrong Base Menu target")
    frames=[f["commands"] for f in trace["frames"]]
    labels=[[c["text"] for c in frame if c["op"]=="text"] for frame in frames]
    expect(len(frames)==37 and max(map(len,frames))<=72,"Base Menu draw budget")
    expect(labels[1]==labels[2]==["Base Menu","+"],"shortcut or initial hint")
    expect(labels[3][-2:]==["https://goodfeelings.cc","1 / 11"] and "LeonidaSDK" in labels[3],"initial page")
    glyphs={c["name"] for c in frames[3] if c["op"]=="button"}
    expect({"cross","circle","dpadUp","dpadDown","dpadLeft","dpadRight"}<=glyphs,"missing controller glyphs")
    expect("OFF" in labels[5] and len(frames[5])<len(frames[4]) and frames[4]==frames[6],"gradient restore")
    def text(i,value):
        return next(c for c in frames[i] if c.get("text")==value)
    def bar(i):
        return next(c["rect"]["y"] for c in frames[i] if c["op"]=="rect" and c["rect"]["height"]==53)
    expect(bar(3)<bar(7)<bar(8),"highlight should slide between rows")
    expect(frames[3][0]["transform"]["a"]==0.8 and "80%" in labels[9],"default scale")
    def optical_center(i,name):
        item=text(i,name)
        return item["position"]["y"]+item["style"]["lineHeight"]/2+2
    for i, label, value in ((12,"Accent color","Blue"),(14,"Panel opacity","75%"),(17,"Scroll speed","Fast")):
        center=bar(i)+53/2
        expect(optical_center(3,label)==optical_center(i,label)==optical_center(i,value)==center,
               "selected label and value should share the resting row center")
    expect("Right" in labels[10] and frames[10][0]["transform"]["tx"]>frames[9][0]["transform"]["tx"],"right alignment")
    expect("24" in labels[11],"horizontal inset")
    for i,name in ((3,"Red"),(12,"Blue"),(13,"Emerald"),(14,"75%"),(17,"Fast"),(18,"OFF")):
        cell=text(i,name)
        expect(cell["style"]["align"]=="center" and abs(cell["position"]["x"]+cell["metrics"]["width"]/2-445)<0.01,
               "switch value drifted out of its column")
    expect("OFF" in labels[15] and "OFF" not in labels[16] and len(frames[19])<len(frames[18]),"toggles")
    expect("Move through the list" in labels[20] and "9 / 11" in labels[21],"help and back")
    def offset(i):
        return text(i,"Accent color")["position"]["y"]
    expect(offset(21)>offset(22)>offset(23) and "Close menu" in labels[23],"animated scrolling")
    expect("1 / 11" in labels[24] and "Defaults restored" in labels[25] and "4 / 11" in labels[31],"wrap, reset and hold")
    for i in range(27,30):
        expect(abs(bar(i+1)-bar(i)-53/3)<0.001,"held scroll decelerated at a row boundary")
    expect(all(not frames[i] for i in (32,34,36)) and frames[3]==frames[26]==frames[33]==frames[35],"close, timeout and reopen")


def verify_compass(trace):
    expect(trace["profile"] in ROTATION_PROFILES and trace["language"]=="lua","wrong Compass target")
    frames = [f["commands"] for f in trace["frames"]]
    names = ["CENTERED","UP","UP RIGHT","RIGHT","DOWN RIGHT","DOWN","DOWN LEFT","LEFT","UP LEFT",
             "CENTERED","NO INPUT","DOWN",None,"LEFT",None,"CENTERED","UP RIGHT"]
    percents = [0,100,80,60,63,40,99,90,60,0,None,80,None,30,None,0,60]
    expect(len(frames)==len(names),"wrong Compass frame count")
    for i,commands in enumerate(frames):
        pct = percents[i]
        expect(len(commands)==(0 if not names[i] else 43 if pct else 36),f"Compass frame {i} cost")
        _, report = compose([("Compass.lua",trace,i)])
        expect(report["used"]==len(commands),"dropped Compass commands")
        if not names[i]:
            continue
        texts = [c["text"] for c in commands if c["op"]=="text"]
        expect(texts==["COMPASS","LEFT STICK","U","R","D","L",names[i],
                       "--" if pct is None else str(pct)+"%"],f"Compass frame {i} labels")
        if pct:
            angle = {11:math.pi,13:1.5*math.pi,16:math.atan2(4,3)}.get(i,(i-1)*math.pi/4)
            for idx, length in ((25,85),(27,-65)):
                point=commands[idx]["points"][0]
                expect(abs(point["x"]-248-length*math.sin(angle))<0.0001 and
                       abs(point["y"]-805+length*math.cos(angle))<0.0001,f"Compass frame {i} needle")
            expect(commands[29]["op"]==("rect" if i==1 else "polygon"),"Compass tail transformation")


def verify_rider(trace):
    expect(trace["profile"] in RIDER_PROFILES and trace["language"]=="lua","wrong Rider target")
    frames=[f["commands"] for f in trace["frames"]]
    expect([len(f) for f in frames]==[14,15,13,16,16,14,14,13,0,15,0,0,14],"wrong Rider visibility or cost")
    expected=[("ON FOOT","OFF"),("DRIVER","OFF"),("SEAT UNKNOWN","OFF"),("PASSENGER 1","OFF"),
              ("PASSENGER 2","--"),("ON FOOT","ON"),("ON FOOT","OFF"),("SEAT UNKNOWN","--"),
              None,("DRIVER","OFF"),None,None,("ON FOOT","--")]
    for i,reading in enumerate(expected):
        labels=[c["text"] for c in frames[i] if c["op"]=="text"]
        expect(labels==(["RIDER",reading[0],"RAGDOLL "+reading[1]] if reading else []),
               f"wrong seat or ragdoll at frame {i}")
        svg,report=compose([("Rider.lua",trace,i)])
        expect(report["used"]==len(frames[i]),"missing Rider commands")
        if i in (3,4):
            expect('stroke-linecap="round"' in svg,"missing passenger icon")


def verify_gauge(trace):
    expect(trace["profile"] in PATH_PROFILES and trace["language"]=="luau","wrong Gauge target")
    frames=[f["commands"] for f in trace["frames"]]
    expect([len(f) for f in frames]==[27,29,30,30,0,28,0,28,0,28],"wrong Gauge visibility or draw cost")
    for i,speed in enumerate([0,90,180,288,None,36,None,54,None,72]):
        frame=frames[i]
        svg,report=compose([("Gauge.luau",trace,i)])
        expect(report["used"]==len(frame),"Gauge lost commands in composition")
        if speed is None:
            continue
        labels=[c["text"] for c in frame if c["op"]=="text"]
        expect(labels==["0","60","120","180","240",str(speed),"km/h","GAUGE"],"wrong Gauge reading")
        expect(frame[-4]["op"]=="polygon" and 'stroke-linecap="round"' in svg,"missing Gauge geometry")
        a=math.radians(135+270*min(speed/240,1))
        tip=frame[-4]["points"][0]
        expect(abs(tip["x"]-1684-149*math.cos(a))<.001 and
               abs(tip["y"]-859-149*math.sin(a))<.001,"wrong Gauge pointer angle")
        if speed:
            accent=dict(r=255,g=170,b=73,a=255) if speed>240 else dict(r=82,g=238,b=209,a=255)
            expect(frame[5]["color"]==accent==frame[-2]["color"],"wrong Gauge accent")


def verify_vector(trace):
    expect(trace["profile"] in ANALOG_PROFILES and trace["language"]=="luau","wrong Vector target")
    frames=[f["commands"] for f in trace["frames"]]
    expect([len(f) for f in frames]==[23,25,25,24,0,25,0,25,25,23],"wrong Vector visibility or draw cost")
    def center(i, index):
        r=frames[i][index]["rect"]
        return (r["x"]+r["width"]/2, r["y"]+r["height"]/2)
    expect(center(1,9)==(180,867) and center(1,19)==(356,867),"small drift escaped the dead zone")
    expect(center(2,9)==(156,885) and center(2,19)==(380,835),"stick direction or scaling changed")
    x,y=center(3,9)
    expect(abs((x-180)**2+(y-867)**2-2500)<0.02,"diagonal escaped the disk")
    for i,left,right in [(1,2,43),(2,35,80),(5,25,75),(7,50,25),(8,49,51)]:
        for index,pct in [(12,left),(22,right)]:
            expect(frames[i][index]["text"]==f"{pct}%","incorrect trigger percentage")
            expect(abs(frames[i][index+2]["rect"]["width"]-1.44*pct)<0.001,"wrong bar width")
    expect(frames[0]==frames[9],"neutral readings retained earlier movement")


def verify_studio(trace):
    expect(trace["profile"] in CONTROLS_PROFILES and trace["language"] == "luau", "wrong Studio target")
    frames = [f["commands"] for f in trace["frames"]]
    expect([len(f) for f in frames] == [
        0,9,9,23,32,32,32,32,32,31,22,22,8,22,31,31,22,8,22,22,23,8,22,31,31,31,31,31,
        0,8,22,0,8,22,0,8,22], "Studio draw budget or visibility changed")
    text = [[c["text"] for c in f if c["op"] == "text"] for f in frames]
    expect(text[1] == ["STUDIO","Aqua","80%","00:00","R1 + L3"] and text[2][-1] == "WAIT",
           "wrong default or competing shortcut")
    expect(text[3][5:10] == ["Display","01 / 03","Appearance","Apply","Reset preview"],
           "wrong main page")
    expect(text[7][1:12] == ["Amber","90%","00:01","PREVIEW","Appearance","02 / 03",
                            "Accent","Opacity","Show clock","90%","ON"], "wrong edit or clock")
    expect(frames[7][0]["rect"]["y"] == 100, "Studio overlaps the upper status strip")
    expect(text[9][1:6] == ["Amber","90%","PREVIEW","Appearance","03 / 03"] and
           text[9][-2] == "OFF" and text[11][5] == "02 / 03", "clock toggle or back changed")
    for i in (12,17,21,29,32,35):
        expect(text[i] == ["STUDIO","Amber","90%","R1 + L3"], f"Studio lost Apply at {i}")
    expect(text[15][1] == "Aqua" and text[20][1:4] == ["Aqua","80%","00:03"]
           and "03 / 03" in text[24], "cancel, reset, wrap or repeat changed")
    for i, width, alpha in ((7,180,230),(26,80,102),(27,200,255)):
        widths = [c["rect"]["width"] for c in frames[i] if c["op"] == "rect" and c["rect"]["height"] == 8]
        expect(widths == [200,width] and frames[i][0]["color"]["a"] == alpha,
               f"inconsistent opacity at {i}")
    done = [e["data"] for e in trace["events"] if e["kind"] == "completion"]
    expect(len(done) == 7 and all(e["state"] == "succeeded" and e["operation"] == "Input.focus"
                                  for e in done), "wrong Studio focus lifetime")


def verify_dial(trace):
    expect(trace["profile"] in CONTROLS_PROFILES and trace["language"]=="luau","wrong Dial target")
    frames=[f["commands"] for f in trace["frames"]]
    expect([len(f) for f in frames]==[5,5,17,17,5,17,5,17,0,5,0,5,0,17,5,17],
           "wrong Dial frame costs or visibility")
    colors={"Mint":"#63F1C4","Glacier":"#70BBFF","Orchid":"#CF96FF"}
    for i,name in enumerate(("Mint","Mint","Mint","Glacier","Glacier","Mint","Glacier",
                             "Orchid",None,"Glacier",None,"Glacier",None,"Orchid","Glacier","Glacier")):
        if not name:
            continue
        texts=[c["text"] for c in frames[i] if c["op"]=="text"]
        if len(frames[i])==5:
            expect(texts==["DIAL / "+name,"REQUESTING" if i==1 else "L1 + R1 + SQUARE"],
                   f"wrong committed swatch or pending state on frame {i}")
        else:
            expect(texts[2:4]==[name,colors[name]],f"wrong preview on frame {i}")
    expect(frames[13][-1]["rect"]["width"]==210,"Dial inactivity bar should be half full")
    completions=[e["data"] for e in trace["events"] if e["kind"]=="completion"]
    expect(len(completions)==7 and all(e["state"]=="succeeded" and e["operation"]=="Input.focus"
                                       for e in completions),"missing input lease")


def verify_pulse(trace):
    expect(trace["profile"] in STATUS_PROFILES and trace["language"] == "luau", "wrong Pulse target")
    frames = [f["commands"] for f in trace["frames"]]
    expect([len(f) for f in frames] == [19,21,19,21,19,19,0,19,0,19,18,19],
           "wrong Pulse command count or stale display after player or grant loss")
    lit = dict(r=255, g=202, b=105, a=255)
    empty = dict(r=52, g=81, b=91, a=255)
    disabled = dict(r=28, g=55, b=64, a=255)
    # A missing pair is distinct from a measured zero, including a zero maximum.
    for i, hp, maximum, loss, wanted, cap in (
            (0,120,120,0,0,6), (1,84,120,36,3,6), (2,84,120,0,3,6),
            (3,24,120,60,6,6), (4,12,120,0,1,5), (5,0,120,12,0,0),
            (7,75,100,0,2,6), (9,41,100,0,4,6), (10,None,None,0,5,6),
            (11,35,100,0,None,None)):
        frame = frames[i]
        labels = [c["text"] for c in frame if c["op"] == "text"]
        expect(labels == ["PULSE", f"-{loss} HP" if loss else "PLAYER STATUS", "HEALTH",
                          "--" if hp is None else f"{hp} / {maximum}", "WANTED",
                          "--" if wanted is None else f"{wanted} / {cap}"],
               f"Pulse frame {i} has stale damage or an incorrect reading")
        expect(frame[1]["rect"] == dict(x=80,y=425,width=396,height=224), "Pulse safe area changed")

        bars = [c["rect"] for c in frame if c["op"] == "rect" and c["rect"]["y"] == 533]
        geometry = [(108,340)]
        if hp:
            width = 340 * hp / maximum
            if loss:
                geometry.append((108 + width, 340 * loss / maximum))
            geometry.append((108,width))
        expect(len(bars) == len(geometry) and all(
            abs(b["x"] - x) < 0.001 and abs(b["width"] - w) < 0.001 and b["height"] == 16
            for b, (x,w) in zip(bars, geometry)), f"Pulse frame {i} has incorrect health geometry")

        for level, segment in enumerate(frame[-6:], 1):
            color = disabled if cap is None or level > cap else lit if level <= wanted else empty
            expect(segment["op"] == "rect" and segment["color"] == color
                   and segment["rect"] == dict(x=108 + 58*(level-1),y=605,width=50,height=16),
                   f"Pulse frame {i} has incorrect wanted segment {level}")


def verify_clipmeter(trace):
    expect(trace["profile"] in MOTION_PROFILES and trace["language"] == "luau", "wrong Clip Meter target")
    frames = [f["commands"] for f in trace["frames"]]
    expect([len(x) for x in frames]==[19,20,20,20,0,20,0,20,0],"clip visibility or command count changed")
    for i, percent, title, mode, rate in (
            (0,0,"Push-ups","LOOP","1x"),(1,25,"Push-ups","LOOP","1x"),
            (2,75,"Push-ups","LOOP","1x"),(3,5,"Push-ups","LOOP","1x"),
            (5,50,"Rock A","LOOP","1.5x"),(7,80,"Cheer","ONCE","1x")):
        frame=frames[i]
        expect([c["text"] for c in frame if c["op"]=="text"]==
               ["FULL BODY",rate,mode,title,f"{percent}%"], "wrong animation state")
        expect(frame[11]["rect"]["width"]==384,"clip track width changed")
        if percent:
            expect(abs(frame[12]["rect"]["width"]-384*percent/100)<0.001,"wrong clip progress")


def verify_splitboard(trace):
    expect(trace["profile"] in ("canvas-v4", *STATUS_PROFILES) and trace["language"] == "lua",
           "wrong Split Board target")
    frames = [f["commands"] for f in trace["frames"]]
    expect([len(x) for x in frames]==[20,35,33,35,35,35,0,35,35,20], "unexpected lap or input state")
    expect(frames[0]==frames[9], "reset kept old lap data")
    expect(frames[4]==frames[5]==frames[7], "pause or held chord changed the timer")
    for i, current, time, rows, best, record in (
            (1, "06", "00:12.603", ["05","04","03","02"], "03", "01:16.308"),
            (2, "06", "00:12.803", ["04","03","02"], "03", "01:16.308"),
            (3, "06", "00:12.903", ["04","03","02","01"], "03", "01:16.308"),
            (4, "06", "00:13.203", ["05","04","03","02"], "03", "01:16.308"),
            (8, "07", "00:00.100", ["06","05","04","03"], "06", "01:15.003")):
        labels=[c["text"] for c in frames[i] if c["op"]=="text"]
        expect(labels[2:4]==["LAP "+current,time] and labels[7:-3:3]==rows, "wrong visible laps")
        expect(labels[-3:-1]==["BEST  /  LAP "+best,record], "wrong lap record")
    strips=[c for c in frames[2] if c["op"]=="rect" and c["rect"]["width"]==420]
    geometry=[(c["rect"]["y"]*c["transform"]["a"]+c["transform"]["ty"],
               c["rect"]["height"]*c["transform"]["a"]) for c in strips]
    expect(geometry==[(488,18),(508,38),(548,38),(588,38),(628,20)], "row outside clip")
    _, report=compose([("SplitBoard.lua",trace,2)])
    expect(report["used"]==33, "invisible rows consumed shared slots")


def verify_scroll_budget(package, cli, trusted):
    """Exercise every integer offset of the first 40-point row at a 5 ms cadence."""
    scenario = json.loads((ROOT/"fixtures/splitboard.json").read_text(encoding="utf-8"))
    steps = scenario["steps"]
    start = next((i for i,s in enumerate(steps) if s.get("snapshot",{}).get("input",{}).get("l2")), None)
    expect(start is not None, "missing older-laps action")
    begin = steps[start]["time"]
    ticks = [s for s in steps[:start+1] if s["op"]!="draw"]
    for offset in range(41):
        time = begin+offset*5
        ticks.append(dict(op="tick", time=time, snapshot={"input":{"buttons":{}},
                     "safeArea":dict(x=60,y=45,width=1800,height=990)}))
        ticks.append(dict(op="draw", time=time, width=1920, height=1080))
    with tempfile.TemporaryDirectory() as folder:
        fixture = Path(folder)/"scroll.json"
        fixture.write_text(json.dumps(dict(scenario, steps=ticks+[dict(op="stop")])), encoding="utf-8")
        trace = run(package, fixture, cli, trusted=trusted, target="canvas-v4")
    expect(len(trace["frames"])==41 and trace["state"]=="stopped", "scroll run incomplete")
    for i, frame in enumerate(trace["frames"]):
        _, report = compose([("First.lua",trace,i),("Second.lua",trace,i)])
        expect(all(p["status"]=="shown" for p in report["panels"]), f"scroll offset {i} exceeded shared HUD")
        strips=[c for c in frame["commands"] if c["op"]=="rect" and c["rect"]["width"]==420]
        geometry=[(c["rect"]["x"]+c["transform"]["tx"], c["rect"]["y"]+c["transform"]["ty"],
                   c["rect"]["height"]) for c in strips]
        expected=[(1380,max(y,488),min(y+38,648)-max(y,488))
                  for y in range(488-i,649-i,40) if y<648 and y+38>488]
        expect(geometry==expected, f"incorrect history crop at offset {i}")


def verify_beacon(trace):
    expect(trace["profile"] in NOTICES_PROFILES, "wrong Beacon target")
    owner = "org.example.beacon"
    counts = [0,6,6,14,14,14,14,14,14,6,0,0,6,0,0,6]
    expect(len(trace["frames"]) == len(counts), "Beacon frame count")
    for i, (frame, count) in enumerate(zip(trace["frames"], counts)):
        cmds = frame["commands"]
        expect(len(cmds) == frame["hud"]["charged"] == count and not frame["hud"]["rejectedCalls"]
               and all(c["layer"] == 127 for c in cmds), f"Beacon budget at {i}")
        labels = [c["text"] for c in cmds if c["op"] == "text"]
        action = "Finish this run" if 3 <= i <= 5 else "Start a practice run"
        expected = ["?", "PROMPT", owner, "R1 + R3   " + action] if count else []
        if 3 <= i <= 6:
            expected += ["i", "INFO", owner, "Practice run started"]
        if 7 <= i <= 8:
            expected += ["SUCCESS", owner, "Finished in 0.65 seconds"]
            expect(cmds[8]["op"] == "polyline" and len(cmds[8]["points"]) == 3, "missing check mark")
        expect(labels == expected, f"Beacon message or attribution at {i}")
        if count == 14:
            start, duration = (150,1200) if i < 7 else (1350,3000)
            remaining = 1 - (frame["time"] - start) / duration
            expect(math.isclose(cmds[-1]["rect"]["width"], 602*remaining), "wrong expiry bar")
    done = [e["data"] for e in trace["events"] if e["kind"] == "completion"]
    expect([d["operation"] for d in done] == ["HUD.prompt"] + ["HUD.updatePrompt","HUD.notify"]*2
           + ["HUD.prompt"]*2 and all(d["state"] == "succeeded" for d in done), "Beacon task lifecycle")
    expect(not any(e["kind"] == "warn" for e in trace["events"]), "Beacon warned")


def verify(name, trace, registry):
    expect(trace["state"] == "stopped", "unexpected lifecycle state")
    expect(sorted(registry["operations"]) == trace["supported"], "registered API differs from the draft")
    events = trace["events"]
    expect(not any(e["kind"] in {"fault","cleanupError"} for e in events), "package or cleanup faulted")
    frames = [f["commands"] for f in trace["frames"]]
    if name == "base-menu":
        verify_base_menu(trace)
    elif name == "beacon":
        verify_beacon(trace)
    elif name == "hourglass":
        expect(trace["profile"] in CLOCK_PROFILES and trace["language"] == "lua", "wrong Hourglass target")
        verify_hourglass(trace)
    elif name == "truce":
        expect(trace["profile"] == "pursuit-v1" and trace["language"] == "lua", "wrong Truce target")
        verify_truce(trace)
    elif name == "compass":
        verify_compass(trace)
    elif name == "rider":
        verify_rider(trace)
    elif name == "gauge":
        verify_gauge(trace)
    elif name == "vector":
        verify_vector(trace)
    elif name == "dial":
        verify_dial(trace)
    elif name == "studio":
        verify_studio(trace)
    elif name == "pulse":
        verify_pulse(trace)
    elif name == "splitboard":
        verify_splitboard(trace)
    elif name == "clipmeter":
        verify_clipmeter(trace)
    elif name == "speedometer":
        expect([len(f) for f in frames] == [3,3,0,0], "wrong draw count or stale display")
        for frame, text in zip(frames, ("036 km/h","090 km/h")):
            expect(frame[1]["text"] == text, "unexpected speed")
            expect(frame[0]["rect"] == dict(x=1632,y=947,width=228,height=88), "safe area changed")
    elif name == "coordinates":
        expect([len(f) for f in frames] == [2,0,2], "button edge did not toggle HUD twice")
        for frame in (frames[0], frames[2]):
            expect(frame[1]["text"] == "X 14.0   Y -8.5   Z 2.0", "incorrect coordinate display")
            expect(frame[0]["rect"] == dict(x=60,y=45,width=516,height=56), "safe area changed")
    elif name == "focus":
        expect([len(f) for f in frames] == [3,3,0,3,0], "focus display did not clear on expiry or revocation")
        expect([f[1]["text"] for f in frames if f] == ["FOCUS   4.0 s","FOCUS   2.0 s","FOCUS   4.0 s"], "wrong countdown")
        expect([f[2]["rect"]["width"] for f in frames if f] == [228,114,228], "wrong remaining time bar")
        expect(sum(e["kind"]=="completion" and e["data"]["state"]=="succeeded" for e in events)==2, "missing focus completion")
    elif name == "stopwatch":
        labels = [[c["text"] for c in f if c["op"]=="text"] for f in frames]
        expect([f[1] for f in labels]==["READY","RUNNING","PAUSED","PAUSED","RUNNING","READY"],"bad stopwatch state")
        expect([f[2]+f[3] for f in labels]==["00:00:00.00","00:01:23.45","00:01:23.60",
                "00:01:23.60","00:01:25.00","00:00:00.00"],"wrong stopwatch time")
        if registry.get("name") in CANVAS_PROFILES:
            expect(all(len(f)==24 and all(c["op"] in {"text","rect"} for c in f) for f in frames),
                   "incomplete canvas expansion")
        expect(frames[2]==frames[3],"paused panel changed")
    elif name == "routecard":
        labels = [[c["text"] for c in f if c["op"]=="text"] for f in frames]
        expect([f[1] for f in labels]==["NO PIN","START","60% CLOSER","START","50% FARTHER","AT PIN","NO PIN"],
               "wrong trip state or missing marker")
        expect([f[2] for f in labels]==["-- m","1.25 km","500 m","500 m","750 m","0 m","-- m"],
               "wrong horizontal distance")
        expect(labels[3][0]=="TRIP  /  02" and frames[0]==frames[-1], "trip reset failed")
        if registry.get("name") in LAYOUT_PROFILES:
            expect([len(f) for f in frames]==[15,16,19,16,16,21,15], "invalid path or line expansion")
            expect(labels[2][3:]==["Direct distance","to waypoint"], "wrapping failed")
            expect(all(c["op"] in {"rect","text"} for f in frames for c in f), "unknown primitive")
    elif name == "fieldnotes":
        maps = [frame["map"] for frame in trace["frames"]]
        marks = [m["blips"] for m in maps]
        expect([len(items) for items in marks] == [0,1,1,1,2,2,0,1,0], "marker cleanup failed")
        expect(all(m["waypoint"]==dict(x=360,y=180,z=3) for m in maps), "waypoint changed")
        expect(len({items[0]["id"] for items in marks[1:6]})==1, "site identity changed")
        expect(marks[1][0]["position"]["x"]==-260 and marks[2][0]["position"]["x"]==80, "move failed")
        expect(marks[2][0]["style"]["icon"]=="flag" and marks[3][0]["style"]["icon"]=="star", "style failed")
        expect(marks[4][1]["id"]==marks[5][1]["id"] and marks[5][1]["tracked"]
               and [items[1]["position"]["x"] for items in marks[4:6]]==[140,-210], "car did not move")
        expect(not any(frames) and not any(e["kind"]=="warning" for e in events), "unexpected HUD or warning")
        for i in range(len(maps)):
            render_map(trace,i)
    elif name == "waypoint":
        moves = [e["data"]["position"] for e in events if e["kind"] == "gameplay"]
        expect(moves == [dict(x=50,y=20,z=3)], "expected one simulated move")
    elif name == "settings":
        expect(trace["store"] == {"starts":9}, "reload failed to preserve the counter")
        expect([e["data"]["message"] for e in events if e["kind"]=="log"]==
               ["Counter committed 8","Counter committed 9"],"unexpected counter after commit")
    for i in range(len(frames)):
        render(trace,i)


def verify_shared(args):
    files = ("01-Pulse.luau", "02-ClipMeter.luau", "03-SplitBoard.lua", "04-Stopwatch.luau",
             "05-RouteCard.lua", "06-Speedometer.luau")
    inputs=[]
    for file in files:
        name=Path(file).stem[3:].lower()
        cli=args.luau if file.endswith(".luau") else args.lua
        trace=run(ROOT/"examples"/name,ROOT/"fixtures/shared-hud.json",cli,
                  trusted=args.trusted,target="status-v1")
        inputs.append((file,trace,None))
    svg,report=timeline(inputs)
    res=report["resources"]
    expect(res["stepsMatch"] is True and not res["repeatedIds"],"unexpected example inputs or package IDs")
    expect(res["scripts"]==6 and res["sumVmLimitsBytes"]==96*1024*1024 and res["vmUsedBytes"] is None,
           "wrong combined VM budget or invented usage")
    frames=report["frames"]
    expect([f["requested"] for f in frames]==[56,98,82,87,91,94,0,92,65,104], "shared requests changed")
    expect([f["used"] for f in frames]==[56,59,66,70,72,71,0,72,65,65], "shared HUD admission changed")
    expect(report["previewFrame"]==9 and "PULSE" in svg and "TIME TRIAL" not in svg, "wrong peak preview")
    for file,missed in zip(files,[[],[],[],[1,9],[1,2,3,4,5,7,9],[5]]):
        stats=report["panels"][file]
        expect(stats["skippedFrames"]==missed and not stats["localLimitFrames"],file+" budget changed")
    expect(all(p["status"]=="empty" and p["hud"]["charged"]==0 for p in frames[6]["panels"]),
           "suspension retained drawing charges")
    for i,speed in ((4,"090 km/h"),(7,"108 km/h")):
        view,_=compose([(name,trace,i) for name,trace,_ in inputs])
        expect(speed in view and "TIME TRIAL" in view and "TRIP  /" not in view,
               "small panel lost after larger panel was skipped")
    return {key:value for key,value in report.items() if key!="frames"}


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--trusted",action="store_true",required=True,
                        help="I reviewed these examples, tools, runtime and interpreters")
    parser.add_argument("--lua",required=True)
    parser.add_argument("--luau",required=True)
    args = parser.parse_args()
    registry = read_registry()
    report = {}
    panels = {}
    status_target = status_profile(registry)
    controls_target = controls_profile(registry)
    analog_target = analog_profile(registry)
    canvas_v5_target = canvas_v5_profile(registry)
    rider_target = rider_profile(registry)
    rotation_target = canvas_v6_profile(registry)
    extensions = {"truce": pursuit_profile(registry), "hourglass": clock_profile(registry),
                  "beacon": notices_profile(registry)}
    graphics_targets = (textures_profile(registry), symbols_profile(registry))
    canvas5_examples = []
    analog_examples = []
    controls_examples = []
    prior = []
    compared = []
    for name in ("settings","waypoint","coordinates","speedometer","focus","stopwatch",
                 "routecard","fieldnotes","clipmeter","splitboard","pulse","dial","studio","vector","gauge","rider","compass", *extensions):
        package = ROOT/"examples"/name
        cli = args.luau if (package/"main.luau").exists() else args.lua
        try:
            fixture = ROOT/"fixtures"/(name+".json")
            if name in extensions:
                target = extensions[name]
                trace = run(package, fixture, cli, trusted=args.trusted, target=target["name"])
                verify(name, trace, target)
                if name == "hourglass":
                    inherited = run(package, fixture, cli, trusted=args.trusted, target="notices-v1")
                    verify(name, inherited, extensions["beacon"])
                    for field in ("frames","events","store"):
                        expect(inherited[field] == trace[field], f"Notices v1 changed Hourglass {field}")
                if name in ("hourglass","beacon"):
                    for graphics in graphics_targets:
                        inherited = run(package, fixture, cli, trusted=args.trusted, target=graphics["name"])
                        verify(name, inherited, graphics)
                        for field in ("frames","events","store"):
                            expect(inherited[field] == trace[field], f"{graphics['name']} changed {name} {field}")
                if name == "beacon":
                    with tempfile.TemporaryDirectory() as tmp:
                        project = Path(tmp)
                        manifest = json.loads((package/"manifest.json").read_text(encoding="utf-8"))
                        manifest["entry"] = "main.luau"
                        (project/"manifest.json").write_text(json.dumps(manifest),encoding="utf-8")
                        (project/"main.luau").write_bytes((package/"main.lua").read_bytes())
                        other = run(project, fixture, args.luau, trusted=args.trusted, target="notices-v1")
                        verify(name, other, target)
                        for field in ("frames","events","store"):
                            expect(other[field] == trace[field], f"Beacon differs between languages in {field}")
                report[name] = dict(language=trace["language"], frames=len(trace["frames"]),
                                    registered=len(trace["supported"]), passed=True)
                continue
            rotation=run(package,fixture,cli,trusted=args.trusted,target="canvas-v6")
            verify(name,rotation,rotation_target)
            for target in (*extensions.values(), *graphics_targets):
                extended = run(package, fixture, cli, trusted=args.trusted, target=target["name"])
                verify(name, extended, target)
                for field in ("id", "language", "stepsSha256", "state", "frames", "events", "store"):
                    expect(extended[field] == rotation[field], f"{target['name']} changed {name} {field}")
            if name=="compass":
                report[name]=dict(language=rotation["language"],frames=len(rotation["frames"]),
                                  registered=len(rotation["supported"]),passed=True)
                continue
            rider=run(package,fixture,cli,trusted=args.trusted,target="rider-v1")
            verify(name,rider,rider_target)
            for field in ("frames","events","store"):
                expect(rotation[field]==rider[field],f"Canvas v6 changed {name} {field}")
            if name=="rider":
                report[name]=dict(language=rider["language"],frames=len(rider["frames"]),
                                  registered=len(rider["supported"]),passed=True)
                continue
            canvas5=run(package,fixture,cli,trusted=args.trusted,target="canvas-v5")
            verify(name,canvas5,canvas_v5_target)
            for field in ("frames","events","store"):
                expect(rider[field]==canvas5[field],f"Rider v1 changed {name} {field}")
            canvas5_examples.append(name)
            if name=="gauge":
                report[name]=dict(language=canvas5["language"],frames=len(canvas5["frames"]),
                                  registered=len(canvas5["supported"]),passed=True)
                continue
            analog=run(package,fixture,cli,trusted=args.trusted,target="analog-v1")
            verify(name,analog,analog_target)
            for field in ("frames","events","store"):
                expect(canvas5[field]==analog[field],f"Canvas v5 changed {name} {field}")
            analog_examples.append(name)
            if name=="vector":
                report[name]=dict(language=analog["language"],frames=len(analog["frames"]),
                                  registered=len(analog["supported"]),passed=True)
                continue
            controls=run(package,fixture,cli,trusted=args.trusted,target="controls-v1")
            verify(name,controls,controls_target)
            for field in ("frames","events","store"):
                expect(analog[field]==controls[field],f"Analog v1 changed {name} {field}")
            controls_examples.append(name)
            if name in ("dial", "studio"):
                report[name]=dict(language=controls["language"],frames=len(controls["frames"]),
                                  registered=len(controls["supported"]),passed=True)
                continue
            status = run(package, fixture, cli, trusted=args.trusted, target="status-v1")
            verify(name, status, status_target)
            for field in ("frames","events","store"):
                expect(controls[field]==status[field],f"Controls v1 changed {name} {field}")
            prior.append(name)
            if name == "pulse":
                report[name] = dict(language=status["language"], frames=len(status["frames"]),
                                    registered=len(status["supported"]), passed=True)
                continue
            panel = run(package, fixture, cli, trusted=args.trusted, target="canvas-v4")
            verify(name, panel, canvas_v4_profile(registry))
            for field in ("frames", "events", "store"):
                expect(status[field] == panel[field], f"Status v1 changed Canvas v4 {field}")
            compared.append(name)
            if name == "splitboard":
                verify_scroll_budget(package, cli, args.trusted)
                report[name] = dict(language=panel["language"], frames=len(panel["frames"]),
                                    registered=len(panel["supported"]), passed=True)
                continue
            motion = run(package, fixture, cli, trusted=args.trusted, target="motion-v1")
            verify(name, motion, motion_profile(registry))
            expect(panel["frames"]==motion["frames"], "Canvas v4 changed a Motion v1 frame")
            if name == "clipmeter":
                report[name] = dict(language=motion["language"], frames=len(motion["frames"]),
                                    registered=len(motion["supported"]), passed=True)
                continue
            trace = run(package, fixture, cli, trusted=args.trusted)
            verify(name, trace, registry)
            mapped = run(package, fixture, cli, trusted=args.trusted, target="map-v1")
            verify(name, mapped, map_profile(registry))
            expect(motion["frames"] == mapped["frames"], "Motion v1 changed a Map v1 frame")
            if name == "fieldnotes":
                report[name] = dict(language=trace["language"], frames=len(trace["frames"]),
                                    registered=len(trace["supported"]), passed=True)
                continue
            settings = run(package, fixture, cli, trusted=args.trusted, target="settings-v1")
            verify(name, settings, settings_profile(registry))
            expect([f["commands"] for f in mapped["frames"]] == [f["commands"] for f in settings["frames"]],
                   "Map v1 changed the Settings v1 layout")
            if name != "settings":
                v3 = run(package, fixture, cli, trusted=args.trusted, target="canvas-v3")
                verify(name, v3, canvas_v3_profile(registry))
                expect(settings["frames"]==v3["frames"], "Settings changed the Canvas v3 layout")
                panels[name] = v3
            if name not in ("settings","routecard"):
                canvas = run(package, fixture, cli, trusted=args.trusted, target="canvas-v1")
                verify(name, canvas, canvas_profile(registry))
                v2 = run(package, fixture, cli, trusted=args.trusted, target="canvas-v2")
                verify(name, v2, canvas_v2_profile(registry))
                panels[name] = v2
                expect(v2["frames"]==canvas["frames"], "Canvas v2 changed existing panel layouts")
                if name != "stopwatch":
                    expect(canvas["frames"]==trace["frames"], "canvas output differs from full simulator")
            if name not in ("settings","stopwatch","routecard"):
                story = run(package, fixture, cli, trusted=args.trusted, target="story-v1")
                verify(name, story, story_profile(registry))
                expect(story["frames"]==trace["frames"], "story output differs from full simulator")
            if name in ("speedometer","coordinates"):
                hud = run(package, fixture, cli, trusted=args.trusted, target="hud-v1")
                verify(name, hud, hud_profile(registry))
                expect(hud["frames"]==trace["frames"], "HUD output differs from full simulator")
        except (ValueError, KeyError, OSError, IndexError) as exc:
            print(f"{name} failed: {exc}",file=sys.stderr)
            return 1
        report[name] = dict(language=trace["language"], frames=len(trace["frames"]),
                            registered=len(trace["supported"]), passed=True)
    try:
        shared=verify_shared(args)
        pair = [("Watch.luau", panels["stopwatch"], 1), ("Speed.luau", panels["speedometer"], 0)]
        svg, summary = compose(pair)
        expect(summary["used"] == 27 and summary["remaining"] == 45 and not summary["overlaps"],
               "unexpected shared budget or overlap")
        expect("036 km/h" in svg and "RUNNING" in svg, "missing labels")
        _, combined = compose(pair + [("Position.lua", panels["coordinates"], 0),
                                     ("Focus.luau", panels["focus"], 0)])
        expect(combined["used"] == 32, "unexpected combined HUD budget")
        _, mixed = compose(pair + [("RouteCard.lua", panels["routecard"], 2)])
        expect(mixed["profile"]=="mixed" and mixed["used"]==46 and not mixed["overlaps"],
               "wrong mixed Canvas layout")
    except (ValueError, KeyError, IndexError) as exc:
        print(f"Combined preview failed: {exc}", file=sys.stderr)
        return 1
    rotation_examples = [name for name in report if name not in extensions]
    rider_examples = [name for name in rotation_examples if name != "compass"]
    extension_reports = {
        target["name"]: dict(registered=len(target["operations"]), verified=rotation_examples + [name],
                             comparedToCanvasV6=rotation_examples)
        for name, target in extensions.items()
    }
    extension_reports["notices-v1"]["verified"] = rotation_examples + ["hourglass","beacon"]
    extension_reports["notices-v1"]["comparedToClockV1"] = rotation_examples + ["hourglass"]
    for graphics in graphics_targets:
        extension_reports[graphics["name"]] = dict(registered=len(graphics["operations"]),
            verified=rotation_examples + ["hourglass","beacon"], comparedToCanvasV6=rotation_examples)
    # This starter uses game button symbols, so only verify it on Symbols v1.
    target = symbols_profile(registry)
    menu = run(ROOT/"examples/base-menu", ROOT/"fixtures/base-menu.json", args.luau,
               trusted=args.trusted, target=target["name"])
    verify("base-menu", menu, target)
    report["base-menu"] = dict(language=menu["language"], frames=len(menu["frames"]),
                               registered=len(menu["supported"]), passed=True)
    extension_reports["symbols-v1"]["verified"].append("base-menu")
    rotation_summary = dict(registered=len(rotation_target["operations"]),verified=rotation_examples,
                            comparedToRiderV1=rider_examples)
    rider_summary = dict(registered=len(rider_target["operations"]),verified=rider_examples,
                         comparedToCanvasV5=canvas5_examples)
    canvas_v5_summary = dict(registered=len(canvas_v5_target["operations"]),verified=canvas5_examples,
                             comparedToAnalogV1=analog_examples)
    analog_summary = dict(registered=len(analog_target["operations"]),verified=analog_examples,
                          comparedToControlsV1=controls_examples)
    controls_summary = dict(registered=len(controls_target["operations"]),verified=controls_examples,
                            comparedToStatusV1=prior)
    status_summary = dict(registered=len(status_target["operations"]), verified=prior,
                          comparedToCanvasV4=compared)
    print(json.dumps({"environment":"simulator", "examples":report, "status-v1":status_summary,
                      "controls-v1":controls_summary,"analog-v1":analog_summary,
                      "canvas-v5":canvas_v5_summary,"rider-v1":rider_summary,
                      "canvas-v6":rotation_summary, **extension_reports,
                      "composition":combined, "sharedHud":shared}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
