"""Preview one simulator map frame on a synthetic metre grid. No game assets required."""
import math
import xml.etree.ElementTree as ET

from registry import ROOT, load
from render import check, fmt, label, main, number, paint, record, rect

CAP = load(ROOT / "spec/profile.json")["limits"]["gameplay"]["blips"]
ICONS = {
    "flag": "M-8 12V-12H9L5-6 9 0H-5V12Z",
    "pin": "M0 13Q-10 2-10-3A10 10 0 1 1 10-3Q10 2 0 13ZM-3-3A3 3 0 1 0 3-3A3 3 0 1 0-3-3Z",
    "car": "M-12 8V-1L-8-10H8L12-1V8H9V11H5V8H-5V11H-9V8ZM-8-2H8L6-7H-6Z",
    "character": "M-5-7A5 5 0 1 1 5-7A5 5 0 1 1-5-7M-10 11V7Q-10 0 0 0T10 7V11Z",
    "shop": "M-12-3L-9-10H9L12-3V0H10V11H-10V0H-12ZM-6 2V11H-1V2ZM2 2H7V7H2Z",
    "star": "M0-12L4-4L13-4L6 2L8 11L0 6L-8 11L-6 2L-13-4L-4-4Z",
    "circle": "M-10 0A10 10 0 1 1 10 0A10 10 0 1 1-10 0Z",
    "_player": "M0-14L12 12L0 7L-12 12Z",
    "_waypoint": "M0-13L13 0L0 13L-13 0ZM0-6L-6 0L0 6L6 0Z",
}
MUTED, WHITE, GREEN = "#9cbbcc", "#edf7fc", "#6cedc1"


def point(data):
    record(data, "x y z")
    return tuple(number(data[k]) for k in "xyz")


def entries(frame):
    check(type(frame) is dict and "map" in frame, "expected a simulator frame from a blip.write package")
    data = record(frame["map"], "blips", "player waypoint")
    markers = data["blips"]
    check(type(markers) is list and len(markers) <= CAP, "invalid blip count")
    for key, name, color in (("player", "Player", WHITE), ("waypoint", "Waypoint", "#c5a1ff")):
        if key in data:
            yield point(data[key]), "_"+key, name, {"fill":color}, 1, "WORLD"
    seen = set()
    for item in markers:
        record(item, "id tracked position style")
        idx = number(item["id"], 1, 2**53-1, integer=True)
        check(idx not in seen, "duplicate blip")
        seen.add(idx)
        style = record(item["style"], "label color icon scale nearbyOnly", "sprite")
        name, icon = label(style["label"]), style["icon"]
        check(1 <= len(name) <= 48 and "\n" not in name, "invalid blip label")
        check(type(icon) is str and icon in ICONS and not icon.startswith("_"), "invalid icon")
        check(type(item["tracked"]) is bool and type(style["nearbyOnly"]) is bool, "expected flags")
        kind = "TRACKED" if item["tracked"] else "FIXED"
        if "sprite" in style:
            sprite = style["sprite"]
            check(type(sprite) is str and sprite.startswith("blip.") and len(sprite) == 9
                  and sprite[5:].isascii() and sprite[5:].isdigit() and 1 <= int(sprite[5:]) <= 1609,
                  "invalid sprite ID")
            kind += " / " + sprite
        if style["nearbyOnly"]:
            kind += " / NEAR"
        yield (point(item["position"]), icon, name, paint(style["color"]),
               number(style["scale"], .5, 2), f"#{idx}   {kind}")


def render_map(trace, index=0):
    check(type(trace) is dict and type(trace.get("frames")) is list, "expected frames")
    frames = trace["frames"]
    check(type(index) is int and 0 <= index < len(frames), "no such frame")
    lines = list(entries(frames[index]))
    # Fit the whole run once so movement is visible even with a single marker.
    x0 = y0 = math.inf
    x1 = y1 = -math.inf
    for frame in frames:
        for (x,y,_), *_rest in entries(frame):
            x0, x1, y0, y1 = min(x0,x), max(x1,x), min(y0,y), max(y1,y)
    if x0 == math.inf:
        x0 = x1 = y0 = y1 = 0
    cx, cy = (x0+x1)/2, (y0+y1)/2
    unit = max((x1-x0)/640, (y1-y0)/456, .1)
    step = 10**math.floor(math.log10(78*unit))
    step *= next(k for k in (1,2,5,10) if k*step >= 78*unit)
    height = max(720, 180+84*len(lines))
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width="1200", height=str(height),
                     viewBox=f"0 0 1200 {height}", **{"font-family":"Helvetica Neue,Arial,sans-serif"})
    ET.SubElement(svg,"title").text = f"Map preview, frame {index}"
    rect(svg,(0,0,1200,height),fill="#0b1621")

    def text(x,y,value,size=14,color=MUTED,weight="500",anchor="start"):
        ET.SubElement(svg,"text",x=fmt(x),y=fmt(y),fill=color,
                      **{"font-size":str(size),"font-weight":weight,"text-anchor":anchor}).text = value

    def symbol(x,y,scale):
        node = ET.SubElement(svg,"g",transform=f"translate({fmt(x)} {fmt(y)}) scale({fmt(scale)})")
        ET.SubElement(node,"title").text = name
        ET.SubElement(node,"circle",r="18",fill="#09141f",stroke="#385069")
        ET.SubElement(node,"path",d=ICONS[icon],**{"fill-rule":"evenodd"},**color)

    text(32,38,"LEONIDA    /    SDK     +     SIMULATOR",13,GREEN,"700")
    text(32,83,"Field map",36,WHITE,"700")
    text(1168,42,f"FRAME   {index:02}   /   {len(frames)-1:02}",15,WHITE,"600","end")
    count = len(frames[index]["map"]["blips"])
    text(1168,80,f"{count} of {CAP} mod markers",18,GREEN,"600","end")
    rect(svg,(32,112,760,552),fill="#102536",rx="14")
    for axis, center, width, mid, sign in (("x",cx,350,412,1),("y",cy,248,388,-1)):
        origin = math.floor(center/step)
        for i in range(origin-6,origin+7):
            p = mid + sign*(i*step-center)/unit
            if abs(p-mid)>width:
                continue
            bounds = (p,124,1,528) if axis=="x" else (44,p,736,1)
            rect(svg,bounds,fill="#436376" if i==0 else "#1e394b")
            if axis=="x":
                text(p,648,f"{i*step:g}",12,anchor="middle")
            else:
                text(48,p-6,f"{i*step:g}",12)
    text(32,694,f"XY   /   {step:g} m per square",14)
    text(792,694,"SYNTHETIC GRID     +Y ↑",13,anchor="end")
    if not lines:
        text(412,388,"No visible markers",22,WHITE,anchor="middle")
    for i, ((x,y,z),icon,name,color,scale,kind) in enumerate(lines):
        yy = 148+84*i
        symbol(412+(x-cx)/unit,388-(y-cy)/unit,scale)
        symbol(844,yy,1)
        text(876,yy-14,kind,12,GREEN,"600")
        text(876,yy+8,name if len(name)<=20 else name[:19]+"…",18,WHITE,"600")
        text(876,yy+29,f"X {x:g}    Y {y:g}    Z {z:g}",13)
        rect(svg,(824,yy+43,344,1),fill="#22394a")
    ET.indent(svg, space="  ")
    return ET.tostring(svg, encoding="unicode")+"\n"


if __name__ == "__main__":
    raise SystemExit(main(renderer=render_map, description=__doc__))
