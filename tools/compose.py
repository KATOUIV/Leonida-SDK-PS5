"""Preview the shared HUD from saved Canvas v2 and later profile traces. No scripts run."""
import argparse
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

from registry import read_registry, unique
from render import texture_table
from simulate import blip_kinds, texture_inventory
from texture_assets import read_textures, LIMITS as TEXTURES
from render import Canvas, check, render, MAX_TRACE, LIMITS, number, record
from sdk import SYMBOLS_PROFILES, PATH_PROFILES, LAYOUT_PROFILES, TEXTURES_PROFILES, host_profile

STATIC = blip_kinds()
DATA = read_registry()
PROFILES = {name: host_profile(DATA, name) for name in ("canvas-v2", *LAYOUT_PROFILES)}
PROFILE = PROFILES["canvas-v2"]
LIMIT = PROFILE["limits"]["drawCommands"]
ACTIVE = PROFILE["limits"]["activeScripts"]
NAME = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_. -]*\.(lua|luau)", re.ASCII | re.I)
VIEW = dict(x=0, y=0, width=1920, height=1080)


def validate_trace(name, trace):
    match = NAME.fullmatch(name)
    check(match and len(name) <= 63, "expected an ASCII .lua or .luau filename up to 63 bytes")
    check(isinstance(trace, dict) and isinstance(trace.get("profile"), str)
          and trace["profile"] in PROFILES, "record the trace with --profile and one of " + ", ".join(PROFILES))
    target = PROFILES[trace["profile"]]
    check(trace.get("language") == match[1].lower(), "filename extension and trace language disagree")
    check(trace.get("supported") == target["operations"], "incompatible Canvas operation list")
    check(isinstance(trace.get("events"), list) and all(isinstance(e, dict) and e.get("kind") != "fault"
          for e in trace["events"]), "invalid events or script fault in trace")


def visible_alpha(c):
    paint = c["tint"] if c.get("op") == "image" else c["color"]
    return math.floor(paint["a"] * c["opacity"] + .5)


def panel(name, trace, index):
    # Validate the selected frame with the same renderer, even for an omitted panel.
    render(trace, index)
    f = trace["frames"][index]
    check(f["width"]*9 == f["height"]*16, "expected a 16:9 frame")
    check(len(f["commands"]) <= LIMIT, "a single panel exceeds the profile limit")
    commands = []
    for c in sorted(f["commands"], key=lambda op: (op["layer"], op["order"])):
        vector = c["op"] in ("polygon", "polyline") and trace["profile"] in PATH_PROFILES
        image = c["op"] == "image" and trace["profile"] in TEXTURES_PROFILES
        symbol = c["op"] in ("blip","button") and trace["profile"] in SYMBOLS_PROFILES
        check(symbol or vector or image or c["op"] in ("text","rect"), "unsupported Canvas operation for this profile")
        t = c["transform"]
        # Canvas v4 and its extensions apply clipping before export. Only visible geometry remains.
        check(t["a"] > 0 and t["b"] == 0 and c["clip"] == VIEW,
              "expected unrotated Canvas output with clipping already applied")
        if symbol and c["op"] == "blip":
            check(STATIC[int(c["name"][5:])-1] == "1", "expected a static blip")
        if vector:
            check(len(c["points"]) <= 10 and not c.get("closed")
                  and (c["op"] == "polygon" or 0 < c["width"]*t["a"] <= 256)
                  and all(abs(p[k]*t["a"]+t["t"+k]) <= 16384 for p in c["points"] for k in ("x","y")),
                  "unsupported Canvas path")
        elif image:
            limits = PROFILES[trace["profile"]]["limits"]
            src, dst = c["source"], c["bounds"]
            check(src["x"] == src["y"] == 0 and max(src["width"], src["height"]) <= limits["textureEdge"]
                  and src["width"] * src["height"] <= limits["texturePixels"]
                  and all(c["tint"][k] == 255 for k in "rgb")
                  and 0 < dst["width"] * t["a"] <= 3840 and 0 < dst["height"] * t["a"] <= 2160,
                  "unsupported Canvas image")
        elif c["op"] == "text":
            check(len(c["text"].encode("utf-8")) <= PROFILE["limits"]["textBytes"]
                  and "\n" not in c["text"] and c["style"]["align"] == "left"
                  and not {"font","maxWidth"}.intersection(c["style"])
                  and 4 <= c["style"]["size"] * t["a"] <= 256
                  and len(c["lines"]) <= 1, "unsupported Canvas text")
        alpha = visible_alpha(c)
        if alpha:
            key = "tint" if image else "color"
            commands.append({**c, "opacity":1, key:dict(c[key], a=alpha)})
    return len(f["commands"]), commands


def bounds(c):
    t = c["transform"]
    if "points" in c:
        r = c.get("width", 0)*t["a"]/2
        x = [p["x"]*t["a"]+t["tx"] for p in c["points"]]
        y = [p["y"]*t["a"]+t["ty"] for p in c["points"]]
        return max(0,min(x)-r), max(0,min(y)-r), min(1920,max(x)+r), min(1080,max(y)+r)
    b = c[{"button":"rect","blip":"rect","image":"bounds", "rect":"rect", "text":"position"}[c["op"]]]
    size = c["metrics"] if c["op"] == "text" else b
    x, y = b["x"]*t["a"] + t["tx"], b["y"]*t["a"] + t["ty"]
    return (max(0,x), max(0,y), min(1920,x+size["width"]*t["a"]), min(1080,y+size["height"]*t["a"]))


def intersects(a, b):
    return max(a[0], b[0]) < min(a[2], b[2]) and max(a[1], b[1]) < min(a[3], b[3])


def validate_inputs(inputs):
    check(1 <= len(inputs) <= ACTIVE, f"choose 1..{ACTIVE} active scripts")
    check(len({name.lower() for name,_,_ in inputs}) == len(inputs), "duplicate catalog filename")
    for name,trace,_ in inputs:
        validate_trace(name,trace)


def draw_stats(frame, target):
    """Only trust counters that agree with the exported list and profile."""
    h=record(frame.get("hud"),"charged culled glyphs points measurements rejectedCalls rejectedCommands",
             "firstReject")
    for key,limit in (("charged",LIMIT),("culled",LIMIT),("points",LIMITS["geometryPoints"]),
                      ("glyphs",LIMITS["glyphs"]),("measurements",LIMITS["measurements"]),
                      ("rejectedCalls",2**53-1),("rejectedCommands",2**53-1)):
        number(h[key],0,limit,integer=True)
    check(h["charged"] == len(frame["commands"])+h["culled"], "inconsistent HUD charges")
    check(bool(h["rejectedCalls"]) == ("firstReject" in h) == bool(h["rejectedCommands"])
          and h["rejectedCommands"] >= h["rejectedCalls"], "inconsistent HUD rejections")
    if "firstReject" in h:
        first=record(h["firstReject"],"operation resource charged commands points glyphs")
        check(first["operation"] in target["operations"] and first["operation"].startswith("Draw.")
              and first["resource"] in ("commands","points","glyphs"), "invalid HUD rejection")
        number(first["charged"],0,h["charged"],integer=True)
        number(first["commands"],1,h["rejectedCommands"],integer=True)
        for key in ("points","glyphs"):
            number(first[key],0,2**53-1,integer=True)
        if first["resource"]=="commands":
            check(first["charged"]+first["commands"]>LIMIT, "invalid HUD rejection cost")
    return h


class HudBudget:
    """Consume only complete visible lists. Each mod owns its own texture bank."""
    def __init__(self):
        self.free = LIMIT
        self.checked = True
        self.textures = self.pixels = self.requestedTextures = self.requestedPixels = 0

    def admit(self, trace, commands):
        unique = set()
        if trace.get("profile") in TEXTURES_PROFILES:
            if "textureInventory" not in trace:
                self.checked = False
            else:
                index = texture_table(trace["textureInventory"], decoded=False)
                for c in commands:
                    if c.get("op") != "image":
                        continue
                    asset = index.get(c["texture"])
                    check(asset and asset[:2] == (c["source"]["width"], c["source"]["height"]),
                          "image source differs from texture inventory")
                    unique.add(asset)
        count = len(unique)
        pixels = sum(w*h for w,h,_ in unique)
        self.requestedTextures += count
        self.requestedPixels += pixels
        if len(commands) > self.free:
            return "commands"
        if self.textures + count > TEXTURES["sharedTextures"]:
            return "textures"
        if self.pixels + pixels > TEXTURES["sharedTexturePixels"]:
            return "pixels"
        self.free -= len(commands)
        self.textures += count
        self.pixels += pixels
        return None


def compose(inputs, *, textures=None):
    """Inputs contain (catalog filename, loaded trace, zero-based frame number)."""
    validate_inputs(inputs)
    return compose_frame(inputs, textures=textures)


def compose_frame(inputs, *, textures=None):
    canvas = Canvas(VIEW)
    panels, overlaps, displayed = [], [], {}
    budget = HudBudget()
    textures = textures or {}
    check(textures.keys() <= {n for n,_,_ in inputs}, "unexpected texture bank")
    for name, trace, index in sorted(inputs, key=lambda row: row[0]):
        submitted, commands = panel(name, trace, index)
        bank = textures.get(name)
        if bank is not None:
            texture_table(bank, decoded=True)
            check(trace["profile"] in TEXTURES_PROFILES and texture_inventory(bank) == trace.get("textureInventory"),
                  "package PNGs differ from trace inventory")
        reason = budget.admit(trace, commands)
        status = "empty" if not commands else "skipped" if reason else "shown"
        panels.append(dict(file=name, profile=trace["profile"], frame=index,
                           submitted=submitted, requested=len(commands), status=status))
        frame=trace["frames"][index]
        if "hud" in frame:
            panels[-1]["hud"]=draw_stats(frame,PROFILES[trace["profile"]])
        if reason:
            panels[-1]["skippedBy"] = reason
        if status != "shown":
            continue
        canvas.use_textures(bank, f"panel{len(panels)}")
        # Geometry and glyph quotas belong to each mod, unlike the shared slot count.
        canvas.glyphs = canvas.points = 0
        boxes = []
        for command in commands:
            canvas.command(command, round_paths=trace["profile"] in PATH_PROFILES)
            boxes.append(bounds(command))
        for earlier, old in displayed.items():
            hits = sum(intersects(a,b) for a in boxes for b in old)
            if hits:
                overlaps.append(dict(files=[earlier,name], intersections=hits))
        displayed[name] = boxes
    ET.indent(canvas.svg, space="  ")
    svg = ET.tostring(canvas.svg, encoding="unicode") + "\n"
    versions = {p["profile"] for p in panels}
    report = dict(profile=next(iter(versions)) if len(versions)==1 else "mixed", limit=LIMIT, used=LIMIT-budget.free, remaining=budget.free,
                  panels=panels, overlaps=overlaps)
    if versions.intersection(TEXTURES_PROFILES):
        report["sharedTextureLimitsChecked"] = budget.checked
        if budget.checked:
            report.update(requestedTextures=budget.requestedTextures, usedTextures=budget.textures,
                          requestedPixels=budget.requestedPixels, usedPixels=budget.pixels)
    return svg, report


def timeline(inputs, *, textures=None):
    """Compare corresponding draws at identical times, without carrying forward old panels."""
    validate_inputs(inputs)
    times=None
    hashes=set()
    unknown=[]
    identities={}
    totals={}
    for name,trace,_ in inputs:
        digest=trace.get("stepsSha256")
        if digest is None:
            unknown.append(name)
        else:
            check(isinstance(digest,str) and re.fullmatch("[a-f0-9]{64}",digest), "invalid scenario digest")
            hashes.add(digest)
        package=trace.get("id")
        if package is not None:
            check(isinstance(package,str) and 1<=len(package)<=128, "invalid package ID")
            identities.setdefault(package,[]).append(name)
        totals[name]=dict(id=package,profile=trace["profile"],vmLimitBytes=PROFILES[trace["profile"]]["limits"]["vmBytes"],
                          peakCharged=0,peakRequested=0,peakAdmitted=0,peakCulled=0,peakAlphaHidden=0,
                          rejectedCalls=0,rejectedCommands=0,skippedFrames=[],localLimitFrames=[])
        frames=trace.get("frames")
        check(type(frames) is list and 1<=len(frames)<=1024, "expected 1..1024 frames per trace")
        current=[]
        for f in frames:
            check(type(f) is dict and "hud" in f, f"{name}: record with the current simulator for HUD counters")
            t=number(f.get("time"),0,2**53-1,integer=True)
            check(not current or t>=current[-1], f"{name}: frame times move backwards")
            current.append(t)
        check(times is None or times==current, f"{name}: draw times differ, use the same fixture")
        times=current
    samples=[]
    peak=-1
    for i,t in enumerate(times):
        svg,frame=compose_frame([(name,trace,i) for name,trace,_ in inputs], textures=textures)
        requested=sum(row["requested"] for row in frame["panels"])
        frame.update(frame=i,time=t,requested=requested,overBy=max(0,requested-LIMIT))
        if requested>peak:
            peak,preview,selected=requested,svg,i
        for p in frame["panels"]:
            h=p["hud"]
            s=totals[p["file"]]
            s["peakCharged"]=max(s["peakCharged"],h["charged"])
            s["peakRequested"]=max(s["peakRequested"],p["requested"])
            s["peakCulled"]=max(s["peakCulled"],h["culled"])
            s["peakAlphaHidden"]=max(s["peakAlphaHidden"],p["submitted"]-p["requested"])
            if p["status"]=="shown":
                s["peakAdmitted"]=max(s["peakAdmitted"],p["requested"])
            s["rejectedCalls"]+=h["rejectedCalls"]
            s["rejectedCommands"]+=h["rejectedCommands"]
            if p["status"]=="skipped":
                s["skippedFrames"].append(i)
            if h["rejectedCalls"]:
                s["localLimitFrames"].append(i)
        samples.append(frame)
    resources=dict(scripts=len(inputs),scriptLimit=ACTIVE,
                   sumVmLimitsBytes=sum(row["vmLimitBytes"] for row in totals.values()),vmUsedBytes=None,
                   stepsMatch=False if len(hashes)>1 else None if unknown else True,
                   missingStepsHashes=sorted(unknown),
                   repeatedIds={k:sorted(files) for k,files in identities.items() if len(files)>1})
    if "sharedTextureLimitsChecked" in samples[0]:
        resources["sharedTextureLimitsChecked"] = all(f["sharedTextureLimitsChecked"] for f in samples)
        if resources["sharedTextureLimitsChecked"]:
            for key in ("requestedTextures","usedTextures","requestedPixels","usedPixels"):
                resources["peak"+key[0].upper()+key[1:]] = max(f[key] for f in samples)
    return preview, dict(limit=LIMIT,peakRequested=peak,peakUsed=max(r["used"] for r in samples),resources=resources,
                         previewFrame=selected,panels=totals,frames=samples)


def issues(report):
    return bool(report["overlaps"]) or any(p["status"]=="skipped" or p.get("hud",{}).get("rejectedCalls")
                                            for p in report["panels"])


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--panel", nargs=3, action="append", required=True, metavar=("FILE","TRACE","FRAME"),
                     help="zero-based frame number or all for every panel on the same timeline")
    cli.add_argument("--assets", nargs=2, action="append", default=[], metavar=("FILE", "PACKAGE"),
                     help="embed validated PNGs from this specific package directory")
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--strict", action="store_true", help="return 3 for skipped panels, overlap or local display list refusals")
    tokens = list(sys.argv[1:] if argv is None else argv)
    # Protect leading hyphens in catalog names from option parsing.
    for i in range(1, len(tokens)):
        if tokens[i-1] in ("--panel","--assets"):
            tokens[i] = "file:" + tokens[i]
    args = cli.parse_args(tokens)
    try:
        check(len(args.panel) <= ACTIVE, f"at most {ACTIVE} panels")
        check(args.out.suffix.lower() == ".svg" and not args.out.is_symlink(), "choose a separate .svg file")
        budget, inputs = MAX_TRACE, []
        for name, src, index in args.panel:
            path = Path(src)
            check(path.is_file() and path.stat().st_size <= budget, "expected traces totalling at most 32 MiB")
            check(not args.out.exists() or not args.out.samefile(path), "output would overwrite a trace")
            budget -= path.stat().st_size
            trace = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
            inputs.append((name.removeprefix("file:"), trace, None if index=="all" else int(index)))
        full=any(i is None for _,_,i in inputs)
        check(not full or all(i is None for _,_,i in inputs), "use all for every panel or specify each index")
        banks={}
        for filename,package in args.assets:
            name=filename.removeprefix("file:")
            check(name not in banks and any(n==name for n,_,_ in inputs), "unknown or repeated assets panel")
            banks[name]=read_textures(Path(package))
        svg,report=(timeline if full else compose)(inputs, textures=banks)
        args.out.write_text(svg,encoding="utf-8")
        print(json.dumps(report,indent=2))
        if args.strict and any(issues(r) for r in (report["frames"] if full else [report])):
            return 3
        return 0
    except (ValueError, OSError, RecursionError, OverflowError) as exc:
        print(f"Composition failed: {exc}", file=sys.stderr)
        return 1


if __name__=="__main__":
    raise SystemExit(main())
