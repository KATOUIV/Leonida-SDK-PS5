"""Offline author tools. Never loads or executes plugin source."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from manifest import SEGMENT, validate_package
from registry import ROOT, read_registry, load, validate_ranges
import native_guides
import port_plan
import source_project
from texture_assets import LIMITS as TEXTURE_LIMITS, read_textures
import authoring

CALL = re.compile(r"(?<![\w.:])L\s*\.\s*(\w+)\s*([.:])\s*(\w+)\s*\(")
LONG = re.compile(r"\[(=*)\[")

def mask(source, literals=None):
    """Hide common Lua strings and comments, keeping line numbers. No grammar evaluation."""
    i, n, out = 0, len(source), list(source)
    while i < n:
        start = i
        comment = source.startswith("--",i)
        if comment:
            i += 2
        long = LONG.match(source,i)
        if long:
            end = "]"+long.group(1)+"]"
            close = source.find(end,long.end())
            i = n if close < 0 else close+len(end)
        elif comment:
            i = source.find("\n",i)
            if i < 0:
                i = n
        elif source[i] in ("'", '"', "`"):
            quote = source[i]
            i += 1
            while i < n:
                if source[i] == quote:
                    i += 1
                    break
                i += 2 if source[i] == "\\" else 1
        else:
            i += 1
            continue
        for j in range(start,min(i,n)):
            if out[j] != "\n":
                out[j] = " "
        if literals is not None and not comment:
            out[start] = "\0"
            literals[start] = source[start:i]
    return "".join(out)

def direct_calls(code):
    line, previous = 1, 0
    for hit in CALL.finditer(code):
        line += code.count("\n",previous,hit.start())
        previous = hit.start()
        module,sep,method = hit.groups()
        yield line, sep, f"{module}.{method}"


def call_errors(calls, data, grants, *, profile=None, observed=None):
    errors = []
    for line, sep, name in calls:
        op = data["operations"].get(name)
        if sep == ":":
            errors.append(f"{line}: use L.{name}(...) with a dot")
        if not op:
            errors.append(f"{line}: unknown operation {name}")
        else:
            required = op["permissions"]
            if profile and name in profile.get("alsoRequires", {}):
                required = required + profile["alsoRequires"][name]
            if observed is not None:
                observed.update(required)
            for permission in required:
                if permission not in grants:
                    errors.append(f"{line}: {name} requires {permission}")
    return errors


# Keep the lexical check conservative. Only inspect a complete, quoted
# argument. Leave expressions, complex lease lookups and encoded strings to
# the runtime. In masked code a literal starts at the NUL sentinel.
NOTICE_ARGUMENT = re.compile(
    r"(?<![\w.:])L\s*\.\s*HUD\s*\.\s*"
    r"(?:(notify|prompt)\s*\(\s*|updatePrompt\s*\(\s*[A-Za-z_]\w*\s*,\s*)"
    r"(?P<message>\0)\s*(?=[,)])")
NOTICE_CONTROL = re.compile(r"[~<>\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069]")
NOTICE_BLANK = re.compile(r"[\s\u200b-\u200f\u2060\ufeff]*")


def notice_literal_errors(code, literals):
    errors = []
    line, previous = 1, 0
    for hit in NOTICE_ARGUMENT.finditer(code):
        line += code.count("\n", previous, hit.start())
        previous = hit.start()
        literal = literals.get(hit.start("message"))
        if not literal or literal[0] not in "'\"":
            continue
        name = "HUD." + (hit[1] or "updatePrompt")
        message = literal[1:-1]
        if "\\" in message:
            # Only the simple escapes common to Lua and Luau are unambiguous.
            # Ignore encoded bytes, Unicode escapes and whitespace elision.
            if re.search(r"""\\(?![abfnrtv'"\\])""", message.replace("\\\\", "")):
                continue
            message = re.sub(r"""\\([abfnrtv'"\\])""",
                             lambda m: "\0" if m[1] in "abfnrtv" else m[1], message)
        maximum = 160 if name == "HUD.notify" else 96
        if NOTICE_CONTROL.search(message) or NOTICE_BLANK.fullmatch(message) or len(message) > maximum:
            errors.append(f"{line}: {name} requires 1–{maximum} characters of nonblank text without controls or ~<>")
    return errors


def check_source(src, data, grants):
    literals = {}
    code = mask(src, literals)
    errors = call_errors(direct_calls(code), data, grants)
    if "graphics.draw" in data["operations"].get("HUD.notify", {}).get("permissions", []):
        errors.extend(notice_literal_errors(code, literals))
    return errors

PROFILE_LABELS = {"hud-v1": "HUD v1", "story-v1": "Story v1", "canvas-v1": "Canvas v1", "canvas-v2": "Canvas v2", "canvas-v3": "Canvas v3",
                  "settings-v1": "Settings v1", "map-v1": "Map v1", "motion-v1": "Motion v1", "canvas-v4": "Canvas v4",
                  "status-v1": "Status v1", "controls-v1": "Controls v1", "analog-v1": "Analog v1", "canvas-v5": "Canvas v5", "rider-v1": "Rider v1", "canvas-v6": "Canvas v6",
                  "pursuit-v1": "Pursuit v1", "clock-v1": "Clock v1", "notices-v1": "Notices v1",
                  "textures-v1": "Textures v1", "symbols-v1": "Symbols v1"}
PURSUIT_PROFILES = ("pursuit-v1",)
SYMBOLS_PROFILES = ("symbols-v1",)
SYMBOL_OPERATIONS = ("Draw.blip", "Draw.button")
TEXTURES_PROFILES = ("textures-v1", *SYMBOLS_PROFILES)
TEXTURE_OPERATIONS = ("Draw.image", "Texture.load", "Texture.release", "Texture.size")
NOTICES_PROFILES = ("notices-v1", *TEXTURES_PROFILES)
NOTICE_OPERATIONS = ("HUD.notify", "HUD.prompt", "HUD.updatePrompt")
CLOCK_PROFILES = ("clock-v1", *NOTICES_PROFILES)
ROTATION_PROFILES = ("canvas-v6", *PURSUIT_PROFILES, *CLOCK_PROFILES)
RIDER_PROFILES = ("rider-v1", *ROTATION_PROFILES)
PATH_PROFILES = ("canvas-v5", *RIDER_PROFILES)
ANALOG_PROFILES = ("analog-v1", *PATH_PROFILES)
CONTROLS_PROFILES = ("controls-v1", *ANALOG_PROFILES)
STATUS_PROFILES = ("status-v1", *CONTROLS_PROFILES)
MOTION_PROFILES = ("motion-v1", "canvas-v4", *STATUS_PROFILES)
LAYOUT_PROFILES = ("canvas-v3", "settings-v1", "map-v1", *MOTION_PROFILES)
CANVAS_PROFILES = ("canvas-v1", "canvas-v2", *LAYOUT_PROFILES)


def host_profile(data, name):
    """Load one of the checked-in development targets, validating it against the public draft."""
    if name not in PROFILE_LABELS:
        raise ValueError("unknown runtime profile")
    label = PROFILE_LABELS[name]
    profile = load(ROOT / "spec" / (name + ".json"))
    if (not isinstance(profile, dict) or profile.get("name") != name
            or profile.get("sdk") != data["profile"]["version"]
            or profile.get("status") != "experimental" or profile.get("liveVerified") is not False):
        raise ValueError(f"invalid {label} identity or status")
    operations = profile.get("operations")
    if (not isinstance(operations, list) or not operations or not all(isinstance(n, str) for n in operations)
            or operations != sorted(set(operations))):
        raise ValueError(f"invalid {label} operation ordering")
    unknown = set(operations) - data["operations"].keys()
    if unknown:
        raise ValueError(f"unknown {label} operation: {min(unknown)}")
    required = {p for op in operations for p in data["operations"][op]["permissions"]}
    if sorted(required) != profile.get("permissions"):
        raise ValueError(f"inconsistent {label} permissions")
    # Canvas and its extensions permit local modules. The entry counts as one source file.
    limits = profile.get("limits")
    source_limit = {"canvas-v1": 8, "canvas-v2": 32, "canvas-v3": 32}.get(name, 1)
    if name == "symbols-v1":
        base = textures_profile(data)
        if (operations != sorted([*base["operations"], *SYMBOL_OPERATIONS])
                or any(profile.get(key) != base[key] for key in ("permissions", "alsoRequires", "ranges", "limits"))):
            raise ValueError("Symbols v1 extends Textures v1 with controller and static blip glyphs")
        return profile
    if name == "textures-v1":
        base = notices_profile(data)
        if (operations != sorted([*base["operations"], *TEXTURE_OPERATIONS])
                or profile["permissions"] != sorted(base["permissions"] + ["graphics.assets"])
                or profile.get("alsoRequires") != base["alsoRequires"]
                or profile.get("ranges") != base["ranges"]
                or limits != dict(base["limits"], **TEXTURE_LIMITS)):
            raise ValueError("Textures v1 extends Notices v1 with bounded PNG assets and whole-image drawing")
        return profile
    if name == "notices-v1":
        base = clock_profile(data)
        ranges = profile.get("ranges")
        validate_ranges(data["operations"], ranges)
        if (operations != sorted([*base["operations"], *NOTICE_OPERATIONS])
                or profile["permissions"] != sorted(base["permissions"] + ["hud.notify"])
                or profile.get("alsoRequires") != {op:["graphics.draw"] for op in NOTICE_OPERATIONS}
                or ranges != {**base["ranges"], "HUD.notify": {"durationMs": [1000, 8000]}}
                or limits != base["limits"]):
            raise ValueError("Notices v1 extends Clock v1 with notices and prompts on the shared HUD")
        return profile
    if "alsoRequires" in profile:
        raise ValueError(f"{label} cannot change operation permissions")
    if name == "clock-v1":
        base = canvas_v6_profile(data)
        ranges = profile.get("ranges")
        validate_ranges(data["operations"], ranges)
        if (operations != sorted(base["operations"] + ["World.advance"])
                or profile["permissions"] != base["permissions"]
                or ranges != {"World.advance": {"seconds": [1, 86400]}}
                or limits != base["limits"]):
            raise ValueError("Clock v1 adds one story clock advance to Canvas v6 at the same limits and permissions")
        return profile
    if name == "pursuit-v1":
        base = canvas_v6_profile(data)
        ranges = profile.get("ranges")
        validate_ranges(data["operations"], ranges)
        if (operations != sorted(base["operations"] + ["Player.clearPursuit", "Player.limitWanted"])
                or profile["permissions"] != sorted(base["permissions"] + ["player.wanted"])
                or ranges != {"Player.limitWanted": {"maximum": [0, 6]}}
                or limits != base["limits"]):
            raise ValueError("Pursuit v1 extends Canvas v6 with clearing and limiting pursuit at the same budgets")
        return profile
    if name == "canvas-v6":
        base = rider_profile(data)
        if (operations != sorted(base["operations"] + ["Draw.rotate"])
                or limits != base["limits"] or profile["permissions"] != base["permissions"]):
            raise ValueError("Canvas v6 extends Rider v1 with rotation at the same limits and permissions")
        return profile
    if name == "rider-v1":
        base = canvas_v5_profile(data)
        if (operations != sorted(base["operations"] + ["Ped.isRagdoll", "Ped.seat", "Player.seat"])
                or limits != base["limits"] or profile["permissions"] != base["permissions"]):
            raise ValueError("Rider v1 extends Canvas v5 with local seat and ragdoll reads at the same limits")
        return profile
    if name == "canvas-v5":
        base = analog_profile(data)
        if (operations != sorted(base["operations"] + ["Draw.arc", "Draw.polygon"])
                or limits != base["limits"] or profile["permissions"] != base["permissions"]):
            raise ValueError("Canvas v5 extends Analog v1 with arcs and polygons at the same limits and permissions")
        return profile
    if name == "analog-v1":
        base = controls_profile(data)
        if (operations != sorted(base["operations"] + ["Input.stick", "Input.trigger"])
                or limits != base["limits"] or profile["permissions"] != base["permissions"]):
            raise ValueError("Analog v1 extends Controls v1 with stick and trigger reads at the same limits and permissions")
        return profile
    if name == "controls-v1":
        base = status_profile(data)
        if (operations != sorted(base["operations"] + ["Input.focus", "Input.focused"])
                or limits != base["limits"]
                or profile["permissions"] != sorted(base["permissions"] + ["input.focus"])):
            raise ValueError("Controls v1 extends Status v1 with input focus at the same limits")
        return profile
    if name == "status-v1":
        base = canvas_v4_profile(data)
        additions = ["Player.vitals", "Player.pursuit", "Ped.entity", "Ped.vitals", "Ped.vehicle", "Vehicle.driver",
                     "Entity.exists", "Entity.same", "Entity.kind", "Entity.asPed", "Entity.asVehicle"]
        if (operations != sorted(base["operations"] + additions) or limits != base["limits"]
                or profile["permissions"] != sorted(base["permissions"] + ["entity.read", "ped.read"])):
            raise ValueError("Status v1 requires the Canvas v4 budgets and exactly eleven additional local reads")
        return profile
    if name == "canvas-v4":
        base = motion_profile(data)
        additions = ["Draw.clip", "Layout.contains", "Layout.fit", "Layout.inset", "Layout.intersect", "Layout.point"]
        if (operations != sorted(base["operations"] + additions) or limits != base["limits"]
                or profile["permissions"] != base["permissions"]):
            raise ValueError("Canvas v4 extends Motion v1 with clipping and five layout helpers at the same limits and permissions")
        return profile
    if name == "motion-v1":
        base = map_profile(data)
        additions = ["Animation.current", "Catalog.browse", "Catalog.find", "Native.aliases", "Native.describe"]
        if operations != sorted(base["operations"] + additions) or limits != base["limits"]:
            raise ValueError("Motion v1 requires the Map v1 budgets and exactly five additional read operations")
        return profile
    if name == "map-v1":
        base = settings_profile(data)
        additions = ["Vehicle.entity", "Blip.place", "Blip.track", "Blip.move", "Blip.restyle"]
        expected = dict(base["limits"], blips=data["profile"]["limits"]["gameplay"]["blips"], sharedBlips=48)
        if operations != sorted(base["operations"] + additions) or limits != expected:
            raise ValueError("Map v1 requires the Settings v1 API and documented marker budgets")
        return profile
    if name == "settings-v1":
        base = canvas_v3_profile(data)
        store = dict(data["profile"]["limits"]["storage"], keys=1024,
                     encodedValueBytes=131072, encodedTotalBytes=2097152)
        additions = ["Storage.get", "Storage.keys", "Storage.set", "Storage.remove"]
        if operations != sorted(base["operations"] + additions) or limits != dict(base["limits"], storage=store):
            raise ValueError("Settings v1 requires the Canvas v3 API and documented storage budgets")
        return profile
    if name == "canvas-v3":
        base = canvas_v2_profile(data)
        expected = dict(base["limits"], textLines=8, textInputBytes=512,
                        textStyle=["size","align","maxWidth","overflow","maxLines","lineHeight"])
        additions = ["Draw.circle","Draw.polyline","Font.measure"]
        if operations != sorted(base["operations"] + additions) or limits != expected:
            raise ValueError("Canvas v3 requires its documented layout operations and budgets")
        return profile
    if (not isinstance(limits, dict) or limits.get("sourceFiles") != source_limit or limits.get("assets") != 0
            or limits.get("textLines") != 1 or limits.get("textBytes") != 79
            or limits.get("textStyle") != ["size"] or type(limits.get("drawCommands")) is not int
            or not 1 <= limits["drawCommands"] <= data["profile"]["limits"]["draw"]["commands"]):
        raise ValueError(f"unsupported {label} limits")
    if name == "canvas-v2":
        base = canvas_profile(data)
        expected = dict(base["limits"], sourceFiles=32, drawCommands=72, vmBytes=16*1024*1024,
                        bundleBytes=1024*1024, activeScripts=16)
        if operations != base["operations"] or limits != expected:
            raise ValueError("Canvas v2 must preserve the Canvas v1 API and documented v2 budgets")
    return profile


def hud_profile(data):
    return host_profile(data, "hud-v1")


def story_profile(data):
    return host_profile(data, "story-v1")


def canvas_profile(data):
    return host_profile(data, "canvas-v1")


def canvas_v2_profile(data):
    return host_profile(data, "canvas-v2")


def canvas_v3_profile(data):
    return host_profile(data, "canvas-v3")


def settings_profile(data):
    return host_profile(data, "settings-v1")


def map_profile(data):
    return host_profile(data, "map-v1")


def motion_profile(data):
    return host_profile(data, "motion-v1")


def canvas_v4_profile(data):
    return host_profile(data, "canvas-v4")


def status_profile(data):
    return host_profile(data, "status-v1")


def controls_profile(data):
    return host_profile(data, "controls-v1")


def analog_profile(data):
    return host_profile(data, "analog-v1")


def canvas_v5_profile(data):
    return host_profile(data, "canvas-v5")


def rider_profile(data):
    return host_profile(data, "rider-v1")


def canvas_v6_profile(data):
    return host_profile(data, "canvas-v6")


def pursuit_profile(data):
    return host_profile(data, "pursuit-v1")


def clock_profile(data):
    return host_profile(data, "clock-v1")


def notices_profile(data):
    return host_profile(data, "notices-v1")


def textures_profile(data):
    return host_profile(data, "textures-v1")


def symbols_profile(data):
    return host_profile(data, "symbols-v1")


def profile_reference(data, profile):
    """Narrow author-facing signatures and descriptions without modifying runtime validators."""
    limits = profile["limits"]
    descriptions = {
        "Draw.text": f"Draw a single literal UTF-8 line of up to {limits['textBytes']} bytes. Supply only size in the style.",
        "Graphics.usage": f"Inspect current draw counts. The HUD accepts {limits['drawCommands']} commands and 16 saved states.",
        "Draw.push": "Save layer and opacity. Up to 16 saved states per callback.",
        "Player.heal": "Fill current health without reviving the player. Passing a points value returns UNSUPPORTED.",
        "Vehicle.repair": "Repair only the vehicle currently driven by the local player. Pass a fresh vehicle reference.",
        "World.waypoint": "Return the current map marker or nil. Its z value is a zero placeholder and cannot establish ground height.",
    }
    if profile["name"] in ("canvas-v2", *LAYOUT_PROFILES):
        descriptions["Graphics.usage"] = (
            f"Inspect this mod's draw counts. {PROFILE_LABELS[profile['name']]} allows 72 commands per frame, shared across mods "
            "in the game and counted separately per simulated mod. Up to 16 saved states per callback.")
    if profile["name"] in CANVAS_PROFILES:
        descriptions.update({
            "Draw.push": "Save translation, uniform scale, layer and opacity. Up to 16 saved states per callback.",
            "Draw.outline": "Draw an inside border using four commands, or two if the top and bottom meet. Width defaults to 1 point, up to half the shorter side. Omit radius or pass zero.",
            "Draw.line": "Draw a horizontal or vertical line with positive width in points, default 1. Diagonal lines are unsupported.",
            "Draw.gradient": "Fill a rectangle using eight bands and eight commands. Defaults to vertical. Choose horizontal for left to right.",
        })
    if profile["name"] in LAYOUT_PROFILES:
        descriptions.update({
            "Font.measure": "Measure the same approximate line layout as Draw.text, before transforms. Up to 512 UTF-8 bytes and 64 measurements per tick or draw pass.",
            "Draw.text": "Align up to eight lines at the top anchor. Up to 512 UTF-8 bytes in total and 79 bytes per resulting line. Each nonempty line costs one command.",
            "Draw.polyline": "Join 2..256 points using one rectangle per nonzero horizontal or vertical segment. A closed path needs at least three vertices. Unsupported diagonals or zero-length edges return INVALID_ARGUMENT.",
            "Draw.circle": "Fill a circle with a positive radius using one rounded square."
        })
    if "blips" in limits:
        descriptions.update({
            "Vehicle.entity": "Convert the vehicle returned by Player.vehicle to a tracking target while the player is seated in it.",
            "Blip.place": f"Place a fixed marker. Fixed and tracked markers share a limit of {limits['blips']} per mod and {limits['sharedBlips']} across mods.",
            "Blip.track": "Submit while seated in the target vehicle. Tracking continues after exiting until the target is lost or the lease ends.",
        })
    if profile["name"] in MOTION_PROFILES:
        catalog = load(ROOT / "spec/motion-catalog.json")
        aliases = " or ".join(sorted(alias["name"] for alias in catalog["aliases"]))
        descriptions.update({
            "Animation.current": "Read the local player's active fullBody animation using Player.ped. Unknown state returns nil.",
            "Catalog.find": "Look up one exact animation preset ID. A missing preset returns nil.",
            "Catalog.browse": f"Browse {len(catalog['assets'])} logical animation presets. Filter by a case-sensitive prefix of up to 64 bytes. Reuse a cursor only for the same query and generation.",
            "Native.describe": f"Look up {aliases}. Both describe Animation.current. Unknown names return nil.",
            "Native.aliases": "List the two aliases for Animation.current in ascending order. Other operations return an empty list. Aliases provide metadata only and cannot invoke operations.",
        })
    if "Draw.clip" in profile["operations"]:
        label = PROFILE_LABELS[profile["name"]]
        descriptions.update({
            "Native.describe": f"Resolve an exact reviewed symbolic name from the {label} migration index. Returns metadata only. Unlisted names return nil.",
            "Native.aliases": f"List reviewed {label} discovery names for a typed operation in ascending order. Other operations return an empty list.",
            "Draw.push": "Save translation, uniform scale, layer, opacity and clip. Up to 16 saved states per callback.",
            "Draw.clip": (
                "Intersect the current clip with the transformed local rectangle in screen coordinates. "
                "Later transforms leave it fixed. Use nested Draw.push and Draw.pop to restore earlier clips. "
                "Crop square-cornered rectangles to the intersection. Keep rounded rectangles, circles and "
                "individual text lines only if their estimated bounds fit entirely. Discarded draws still "
                "count against the mod's command budget and do not appear in the output."
            ),
        })
    if profile["name"] in STATUS_PROFILES:
        descriptions.update({
            "Player.ped": "Read the local character reference or nil when no character is active.",
            "Player.vitals": "Read the local character's health, maximum health and alive flag or nil during transitions. No armour data.",
            "Player.pursuit": "Read pursuit level and maximum stars or nil when no character is active. No active or searching flags.",
            "Ped.entity": "Convert the local character to an entity reference with the same identity.",
            "Ped.vitals": "Read the local character's health, maximum health and alive flag. No armour data.",
            "Ped.vehicle": "Return the vehicle occupied by the local character or nil if no vehicle is confirmed.",
            "Vehicle.entity": "Convert the currently occupied vehicle to an entity reference with the same identity.",
            "Vehicle.driver": "Return the local character only when confirmed as the driver of the currently occupied vehicle. Otherwise return nil.",
            "Entity.exists": "Return true for a live reference and false once it is lost, including after leaving the vehicle.",
            "Entity.same": "Compare the identity and generation of two live references to the local character or currently occupied vehicle.",
            "Entity.kind": "Return ped for the local character or vehicle for the currently occupied vehicle.",
            "Entity.asPed": "Return the local character for a live ped reference or nil for a vehicle.",
            "Entity.asVehicle": "Return the currently occupied vehicle for a live vehicle reference or nil for the local character.",
        })
    if profile["name"] in CONTROLS_PROFILES:
        descriptions.update({
            "Input.focus": (
                "Request exclusive controller routing among SDK mods. Requires input.read and input.focus. "
                "Focus can start on the next tick at the earliest. Consume the task result and release the lease "
                "when interaction ends. Game and system controls stay active by default. On hosts with menu controls, pass {capture=true,sounds=true} to reserve D-pad, Cross and Circle while drawing the panel and enable clicks. Older hosts ignore both flags."
            ),
            "Input.focused": "Check whether this mod owns controller focus for the current tick. A pending request does not grant focus.",
        })
    if profile["name"] in ANALOG_PROFILES:
        descriptions.update({
            "Input.stick": (
                "Read left or right stick during tick. Positive X points right and positive Y points down. "
                "The radial dead zone is 0..0.95, default 0.15. Rescale the remaining range to a vector "
                "of length at most 1. Without routed input the vector is zero. Check Input.available first."
            ),
            "Input.trigger": (
                "Read l2 or r2 travel during tick, from 0 released to 1 fully pressed. "
                "Without routed input the result is zero. Check Input.available first."
            ),
        })
    if profile["name"] in RIDER_PROFILES:
        descriptions.update({
            "Player.seat": "Return the local player's confirmed seat from 0 to 15. Zero is driver. Return nil on foot or while the seat is unknown.",
            "Ped.seat": "Return the current local character's confirmed seat. Zero is driver. Return nil for no confirmed seat.",
            "Ped.isRagdoll": "Read ragdoll state for the local character. Missing samples return NOT_READY. False is an observed state.",
        })
    if profile["name"] in PATH_PROFILES:
        vector_bounds = " Transformed vector coordinates must stay within ±16384."
        stroke = vector_bounds + " Width defaults to 1 and must be in (0, 256] after scaling for vector strokes."
        descriptions.update({
            "Draw.line": "Use a rectangle for a horizontal or vertical line and a vector segment for a diagonal." + stroke,
            "Draw.polyline": (
                "Join 2..256 points with nonzero segments. Closed paths need at least three vertices. "
                "A fully axis-aligned path uses one rectangle per segment. If any segment is diagonal, "
                "the whole path uses vector commands of up to 9 segments each. Adjacent batches share an endpoint." + stroke
            ),
            "Draw.arc": (
                "Stroke an arc of positive radius. Measure angles from +X, clockwise for a positive sweep. "
                "Sweep from -360 to 360 degrees. A zero sweep draws nothing. Divide the sweep into equal segments "
                "of at most 10 degrees, up to 9 segments per command. A full circle uses 36 segments in 4 commands. "
                "Width cannot exceed twice the radius." + stroke
            ),
            "Draw.polygon": (
                "Fill a strictly convex polygon of 3..256 distinct vertices in boundary order. "
                "The closing edge is implicit. For n vertices, submit n-2 triangles in batches of "
                "up to 8 triangles per command." + vector_bounds
            ),
            "Draw.clip": descriptions["Draw.clip"] + (
                " With an explicit clip, omit the entire vector shape if any transformed vertex falls outside "
                "the clip or has less than half the stroke width of clearance. This applies to diagonal lines, "
                "paths with diagonal segments, arcs and polygons."
            ),
        })
    if profile["name"] in ROTATION_PROFILES:
        descriptions.update({
            "Draw.push": "Save translation, uniform scale, rotation, screen clip, layer and opacity. Up to 16 saved states per callback.",
            "Draw.rotate": ("Append a clockwise rotation in degrees about a local pivot, default the local origin. "
                            "Use Draw.push and Draw.pop to restore the previous transform. Draw.text returns UNSUPPORTED during rotation."),
            "Draw.rect": ("During rotation a sharp rectangle costs one polygon. Rounded corners use four segments per corner "
                          "and up to three polygon commands. Unrotated rectangles use one command."),
            "Draw.circle": "Draw a filled circle in one command. Rotation moves the center about the pivot.",
        })
        descriptions["Draw.text"] += " Restore an unrotated transform before drawing text."
        descriptions["Draw.clip"] += " Set the clip before rotation or at a multiple of 90 degrees."
        descriptions["Draw.line"] += " During rotation all lines use vector strokes."
        descriptions["Draw.polyline"] += " During rotation every path uses vector strokes."
        for op in ("Draw.gradient","Draw.outline"):
            descriptions[op] += " Rotated pieces use polygons. The whole batch must fit an explicit clip."
    if profile["name"] in PURSUIT_PROFILES:
        mission = (" The simulator requires snapshot.player.mission=false and ordinaryPursuit=true. "
                   "A mission or protected pursuit returns DENIED. Missing evidence returns NOT_READY.")
        descriptions["Player.clearPursuit"] = (
            "Request a one-time end to the current pursuit. Check the task result. "
            "Clearing leaves the current limit unchanged. A competing clear or host control can return CONFLICT."
            + mission)
        descriptions["Player.limitWanted"] = (
            "Limit new wanted stars until the lease is released. Existing stars remain. "
            "Pass an integer from 0 to 6 at or below the current maximum. "
            "A limit owned by another script or a host control returns CONFLICT." + mission)
    if profile["name"] in CLOCK_PROFILES:
        descriptions["World.advance"] = (
            "Advance the story clock once by 1 to 86400 whole seconds. Crossing midnight advances the day. "
            "A frozen clock, synchronization or another clock change can return CONFLICT. "
            "Read the task result and do not retry automatically.")
    if profile["name"] in NOTICES_PROFILES:
        for key in NOTICE_OPERATIONS:
            descriptions[key] = (data["operations"][key]["doc"] +
                " Requires hud.notify and graphics.draw. Uses the shared HUD budget. "
                "Messages must contain non-whitespace text without control characters or ~, < or >.")
    if profile["name"] in TEXTURES_PROFILES:
        descriptions["Texture.load"] = (
            "Load a static PNG by exact package path under assets/. Up to 4 files, 4 MiB each, "
            "128 pixels per axis and 4096 pixels total. Straight RGBA8 without gamma correction.")
        descriptions["Draw.image"] = (
            "Stretch the whole image into bounds. Omit source. Only white tint with optional alpha, "
            "translation, scaling and opacity are supported. Avoid rotation and partial clipping. "
            "Shared frame limit of 4 distinct images and 4096 source pixels across scripts.")
    operations = {}
    for key in profile["operations"]:
        source = data["operations"][key]
        op = dict(source, doc=descriptions.get(key, source["doc"]))
        if "Events.onStop" not in profile["operations"]:
            op["phases"] = [p for p in source["phases"] if p != "stop"]
        if key == "Draw.image" and profile["name"] in TEXTURES_PROFILES:
            op["errors"] = [*source["errors"], "UNSUPPORTED"]
        if key == "Player.heal":
            op.update(signature="heal() -> Task<boolean>", params={})
        if key in profile.get("alsoRequires", {}):
            op["permissions"] = source["permissions"] + profile["alsoRequires"][key]
        if key in profile.get("ranges", {}):
            op["ranges"] = profile["ranges"][key]
        if profile["name"] in PURSUIT_PROFILES:
            if key == "Player.clearPursuit":
                op["errors"] = [*source["errors"], "CONFLICT"]
            elif key == "Player.limitWanted":
                op["errors"] = [*source["errors"], "DENIED"]
        operations[key] = op
    types = dict(data["types"])
    types["TextStyle"] = dict(types["TextStyle"], fields={"size":types["TextStyle"]["fields"]["size"]},
                              doc="One line using the built-in typeface. Size is 4 to 256 points, default 24.")
    if profile["name"] in LAYOUT_PROFILES:
        fields = data["types"]["TextStyle"]["fields"]
        types["TextStyle"] = dict(types["TextStyle"], fields={k:fields[k] for k in limits["textStyle"]},
            doc="Built-in face. Size 4..256, default 24. Up to eight lines, left aligned by default. Default line height is 1.25 times size. Clip to whole cells, wrap or use ellipsis.")
    if "blips" in limits:
        types["EntityRef"] = dict(types["EntityRef"], doc="Tracking target obtained from Vehicle.entity.")
        types["BlipStyle"] = dict(types["BlipStyle"], doc=(
            "Use 1–48 printable ASCII characters excluding ~, < and >. Use RGB with alpha 255. "
            "Scale 0.5–2, default 1. Omit nearbyOnly or set it to false. Optional sprite selects blip.0001 through blip.1609 on a compatible host. Keep icon for previews."))
        types["BlipIcon"] = dict(types["BlipIcon"], doc=(
            "The host maps car and circle to their matching symbols and all other icons to the friendly symbol."))
    if profile["name"] in MOTION_PROFILES:
        types["AnimationLayer"] = dict(types["AnimationLayer"], values=["fullBody"],
            doc="Only the local player's fullBody layer is readable.")
        types["AssetKind"] = dict(types["AssetKind"], values=["animation"],
            doc="Motion v1 provides a catalogue of logical animation presets.")
    capabilities = {
        **data["capabilities"],
        "player.read": ("Read the local player's position and occupied vehicle."
                        if profile["name"] == "hud-v1" else
                        "Read the local character, position and occupied vehicle."),
        "vehicle.read": ("Read speed and entity identity for the currently occupied vehicle."
                         if "Vehicle.entity" in operations else "Read speed for the currently occupied vehicle."),
        "vehicle.repair": "Repair only the vehicle currently driven by the local player.",
        "world.read": "Read the story clock and current map waypoint.",
        "world.time": "Request temporary slow motion.",
        "player.health": "Restore current health without reviving the local character.",
        "animation.read": "Observe the local character's current full-body animation preset.",
    }
    if profile["name"] in CLOCK_PROFILES:
        capabilities["world.time"] = "Request temporary slow motion or a one-time advance of the story clock."
    if profile["name"] in NOTICES_PROFILES:
        capabilities["hud.notify"] = "Display attributed notices and prompts on the shared HUD. Requires graphics.draw."
    if profile["name"] in TEXTURES_PROFILES:
        capabilities["graphics.assets"] = "Load, inspect and release PNG images in this mod's assets/ directory."
    if "Font.measure" not in operations:
        capabilities["graphics.draw"] = "Read the story viewport and submit the mod's own 2D drawing list."
    if profile["name"] in STATUS_PROFILES:
        types["EntityKind"] = dict(types["EntityKind"], values=["ped", "vehicle"],
            doc="Only the local character and currently occupied vehicle are available.")
        types["EntityRef"] = dict(types["EntityRef"],
            doc="Obtain from Ped.entity or Vehicle.entity. Check Entity.exists after losing the character or leaving the vehicle.")
        types["PedRef"] = dict(types["PedRef"], doc="Generation-checked reference to the local character.")
        types["VehicleRef"] = dict(types["VehicleRef"], doc="Generation-checked reference to the currently occupied vehicle.")
        for name, keys, doc in (
            ("VitalStats", ("health", "maxHealth", "alive"), "Local health in points and alive flag. No armour data."),
            ("PursuitState", ("level", "maximum"), "Pursuit level and maximum stars. No active or searching flags."),
        ):
            fields = types[name]["fields"]
            types[name] = dict(types[name], fields={key: fields[key] for key in keys}, doc=doc)
        capabilities = {**capabilities,
            "player.read": "Read the local character, occupancy, health and pursuit level.",
            "ped.read": "Read the local character's identity, health and vehicle.",
            "vehicle.read": "Read the currently occupied vehicle's identity, speed and whether the local character is its driver.",
            "entity.read": "Read identity and kind for the local character and currently occupied vehicle.",
        }
    if profile["name"] in RIDER_PROFILES:
        capabilities = {**capabilities,
            "player.read": "Read the local character, occupancy, confirmed seat, health and pursuit level.",
            "ped.read": "Read the local character's identity, health, vehicle, confirmed seat and ragdoll state."}
    return dict(data, operations=operations, types=types, capabilities=capabilities)


def package_sources(path):
    root = path if path.is_dir() else path.parent
    manifest = load(root/"manifest.json")
    entry = root/manifest["entry"]
    sources = [entry] + sorted(p for p in (root/"scripts").rglob("*"+entry.suffix) if p.is_file())
    return root, manifest, {p.relative_to(root).as_posix():p.read_bytes() for p in sources}


def profile_errors(root, manifest, operations, profile):
    errors = []
    label = PROFILE_LABELS[profile["name"]]
    limit = profile["limits"]["sourceFiles"]
    if profile["name"] in TEXTURES_PROFILES:
        try:
            if read_textures(root) and "graphics.assets" not in manifest["permissions"]:
                errors.append("PNG assets require graphics.assets")
        except (OSError, ValueError) as exc:
            errors.append(f"{label}: {exc}")
    elif limit == 1 and any((root/sub).exists() for sub in ("assets","scripts")):
        errors.append(f"{label} accepts a single entry without assets")
    elif (root/"assets").exists():
        errors.append(f"{label} does not accept assets")
    if len(operations) > limit > 1:
        errors.append(f"{label} accepts at most {limit} source files including the entry")
    if (profile["name"] in CONTROLS_PROFILES and "input.focus" in manifest["permissions"]
            and "input.read" not in manifest["permissions"]):
        errors.append("input.focus requires input.read")
    if (profile["name"] in NOTICES_PROFILES and "hud.notify" in manifest["permissions"]
            and "graphics.draw" not in manifest["permissions"]):
        errors.append("hud.notify requires graphics.draw")
    for cap in sorted(set(manifest["permissions"])-set(profile["permissions"])):
        errors.append(f"unsupported permission for {label}: {cap}")
    for path, names in operations.items():
        for name in sorted(names-set(profile["operations"])):
            errors.append(f"{path}: unsupported on {label}: {name}")
    return errors


def check_package(path, data, profile=None):
    errors = validate_package(path,set(data["capabilities"]))
    if errors:
        return errors
    root, manifest, sources = package_sources(path)
    operations = {}
    for file, raw in sources.items():
        literals = {} if profile and profile["name"] in NOTICES_PROFILES else None
        code = mask(raw.decode("utf-8"), literals)
        calls = list(direct_calls(code))
        if literals:
            errors.extend(f"{file}:{e}" for e in notice_literal_errors(code, literals))
        operations[file] = {name for _,_,name in calls}
        for problem in call_errors(calls, data, manifest["permissions"], profile=profile):
            errors.append(f"{file}:{problem}")
    return (profile_errors(root,manifest,operations,profile) if profile else []) + errors


# The sentinel marks one string token, never its contents. The package check
# already excludes NUL bytes. Imports are analyzed without evaluating Lua.
REQUIRE = re.compile(r"(?<![\w.:])require\s*(?:(\()\s*|(?=\0))")


def imports(code, literals):
    line, previous = 1, 0
    for hit in REQUIRE.finditer(code):
        line += code.count("\n",previous,hit.start())
        previous = hit.start()
        literal = literals.get(hit.end())
        if (not literal or literal[0] not in "'\"" or "\\" in literal or len(literal)<2
                or literal[-1]!=literal[0]
                or (hit[1] and not re.compile(r"\s*\)").match(code,hit.end()+1))):
            yield line, None
        else:
            yield line, literal[1:-1]


def resolve_module(file, name):
    if name == "@leonida/sdk":
        return name
    parts = name[2:].split("/")
    if not name.startswith("./") or len(name)>512 or not all(SEGMENT.fullmatch(p) for p in parts):
        raise ValueError("use ./ paths relative to this file without parent directories")
    parent = Path(file).parent
    target = (parent.joinpath(*parts).as_posix() + Path(file).suffix)
    if not target.startswith("scripts/"):
        raise ValueError("local imports must resolve inside scripts/")
    return target


def cycles(graph):
    visited, stack = set(), []
    def visit(path):
        if path in stack:
            yield "potential circular import: " + " -> ".join(stack[stack.index(path):]+[path])
        elif path not in visited:
            visited.add(path)
            stack.append(path)
            for target in sorted(graph[path]):
                yield from visit(target)
            stack.pop()
    for path in graph:
        yield from visit(path)


def _measure_bundle(path, entry, limit):
    """Measure an explicitly supplied finished artifact without parsing its contents."""
    path = Path(path)
    suffix = Path(entry).suffix
    if path.suffix != suffix:
        return None, f"bundle must have the entry extension {suffix}"
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            return None, "expected a regular bundle file, no symlinks or special files"
        size = info.st_size
        result = dict(bytes=size, limitBytes=limit, overBytes=max(0, size-limit),
                      remainingBytes=max(0, limit-size), sha256=None, identityVerified=False)
        if size == 0:
            return result, "empty bundle"
        if size > limit:
            return result, f"bundle exceeds the {limit}-byte limit by {size-limit} bytes"
        # Open only bounded, regular files. Recheck the opened descriptor in case
        # the file changed between the directory lookup and the read.
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            opened = os.fstat(stream.fileno())
            if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(info, opened) or opened.st_size != size:
                return None, "bundle changed during inspection"
            raw = stream.read(size + 1)
            if len(raw) != size or os.fstat(stream.fileno()).st_mtime_ns != info.st_mtime_ns:
                return None, "bundle changed during inspection"
    except (OSError, ValueError):
        return None, "cannot read bundle file"
    result["sha256"] = hashlib.sha256(raw).hexdigest()
    return result, None


def inspect_package(path, data, profile=None, *, bundle=None, members=None):
    sizes = {}
    errors = validate_package(path, set(data["capabilities"]), sizes=sizes, members=members)
    report = dict(evidence="static-only", package=None, files=[], imports=[], calls=[],
                  permissions=None, profiles={}, errors=errors, warnings=[],
                  sizes=sizes or None, budgets={}, bundle=None)
    targets = [profile] if profile else [host_profile(data, key) for key in PROFILE_LABELS]
    for target in targets:
        limits = target["limits"]
        report["budgets"][target["name"]] = dict(
            sourceFileCountLimit=limits["sourceFiles"], bundleBytes=limits.get("bundleBytes"),
            vmBytes=limits.get("vmBytes", data["profile"]["limits"]["script"]["vmBytes"]),
            vmUsedBytes=None, drawCommands=limits["drawCommands"], activeScripts=limits.get("activeScripts"))
    if bundle is not None and (not profile or "bundleBytes" not in profile["limits"]):
        errors.append("--bundle requires a selected --profile with a bundleBytes limit")
    if errors:
        return report
    root, manifest, sources = package_sources(path)
    report["package"] = dict(id=manifest["id"], entry=manifest["entry"])
    declared = set(manifest["permissions"])
    observed, operations = set(), {}
    notice_errors = []
    graph = {file:set() for file in sources}
    for file, raw in sources.items():
        report["files"].append(dict(path=file, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
        literals = {}
        code = mask(raw.decode("utf-8"), literals)
        calls = list(direct_calls(code))
        operations[file] = {name for _,_,name in calls}
        errors.extend(f"{file}:{e}" for e in call_errors(calls, data, declared, profile=profile, observed=observed))
        for line, _, name in calls:
            report["calls"].append(dict(file=file, line=line, operation=name))
        if not profile or profile["name"] in NOTICES_PROFILES:
            notice_errors.extend(f"{file}:{e}" for e in notice_literal_errors(code, literals))
        for line, name in imports(code,literals):
            if name is None:
                report["warnings"].append(f"{file}:{line}: unresolved require expression")
                continue
            try:
                target = resolve_module(file,name)
            except ValueError as exc:
                errors.append(f"{file}:{line}: {exc}")
                continue
            report["imports"].append(dict(file=file,line=line,target=target))
            if target == "@leonida/sdk":
                continue
            if target not in graph:
                errors.append(f"{file}:{line}: missing module {target}")
            else:
                graph[file].add(target)
    errors.extend(cycles(graph))
    report["permissions"] = dict(declared=sorted(declared), observed=sorted(observed),
                                 missing=sorted(observed-declared), unobserved=sorted(declared-observed))
    if bundle is not None:
        report["bundle"], problem = _measure_bundle(bundle, manifest["entry"], profile["limits"]["bundleBytes"])
        if problem:
            errors.append(problem)
    for target in targets:
        diagnostics = errors + profile_errors(root, manifest, operations, target)
        if target["name"] in NOTICES_PROFILES:
            diagnostics.extend(notice_errors)
        report["profiles"][target["name"]] = diagnostics
    if profile:
        report["errors"] = report["profiles"][profile["name"]]
    return report


def explain(data,name):
    op = data["operations"][name]
    types = {}
    def expand(text):
        for token in re.findall(r"[A-Za-z][A-Za-z0-9]*", text):
            if token in data["types"] and token not in types:
                definition = types[token] = data["types"][token]
                for key in ["fields","params"]:
                    for field in definition.get(key,{}).values():
                        expand(field)
    for t in list(op["params"].values()) + [op["returns"]]:
        expand(t)
    profile = data["profile"]
    return dict(operation=name, sdk=profile["version"], runtime=profile["runtime"], **op, types=types,
                grants={k:data["capabilities"][k] for k in op["permissions"]},
                failures={k:profile["errors"][k] for k in profile["implicitErrors"]+op["errors"]})

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action",required=True)
    init = commands.add_parser("init",help="Create a new source package from a portable template")
    init.add_argument("destination",type=Path)
    init.add_argument("--id",required=True,help="unique reverse-DNS package ID")
    init.add_argument("--name",required=True)
    init.add_argument("--author",required=True)
    init.add_argument("--language",required=True,choices=["lua","luau"])
    init.add_argument("--template",choices=source_project.TEMPLATES,default="blank")
    pack = commands.add_parser("pack",help="Create or verify an offline source ZIP against a package folder")
    pack.add_argument("directory",type=Path)
    target = pack.add_mutually_exclusive_group(required=True)
    target.add_argument("--out",type=Path,metavar="FILE.zip",help="write a new ZIP outside the package")
    target.add_argument("--verify",type=Path,metavar="FILE.zip",help="compare an existing ZIP without extracting it")
    show = commands.add_parser("show",help="Print a call, related types and errors as JSON")
    show.add_argument("operation")
    find = commands.add_parser("find",help="Search the registry")
    find.add_argument("query")
    types = commands.add_parser("types", help="Generate target-specific LuaLS and Luau declarations")
    types.add_argument("--out", type=Path, required=True, help="new directory outside the package")
    context = commands.add_parser("context", help="Print profile-specific authoring context as JSON")
    context.add_argument("--operation", action="append", default=[], metavar="MODULE.NAME",
                         help="include one operation and lifecycle helpers, repeat to select more")
    for subcommand in (types, context):
        subcommand.add_argument("--profile", choices=PROFILE_LABELS, required=True)
        subcommand.add_argument("--package", type=Path, help="restrict operations to declared permissions")
    native = commands.add_parser("native", help="Search the native directory, source adapters and migration steps")
    native.add_argument("query")
    migrate = commands.add_parser("migrate", help="Report symbolic calls in one legacy source without running it")
    migrate.add_argument("path",type=Path)
    port = commands.add_parser("port", help="Plan a manual port across source files and SDK profiles")
    port.add_argument("paths", type=Path, nargs="+", help="legacy source files in order")
    port.add_argument("--package", type=Path, help="restrict selected workflows to a target package")
    port.add_argument("--context", action="store_true", help="include focused AI context for selected workflows")
    for subcommand in (migrate, port):
        subcommand.add_argument("--framework",choices=["gta6"],help="Also match common game, ui and receiver spellings")
    for subcommand in (native, migrate, port):
        subcommand.add_argument("--profile",choices=PROFILE_LABELS,required=True)
    check = commands.add_parser("check",help="Preflight packages and direct L.Module.function calls")
    check.add_argument("paths",type=Path,nargs="+")
    inspect = commands.add_parser("inspect",help="Report imports, calls, permissions and profile diagnostics as JSON")
    inspect.add_argument("path",type=Path)
    inspect.add_argument("--bundle", type=Path, metavar="FILE",
                         help="measure a finished .lua or .luau file against the selected profile")
    for subcommand in (show, find, check, inspect, init, pack):
        subcommand.add_argument("--profile", choices=PROFILE_LABELS, help="Restrict the API to this development profile")
    args = parser.parse_args(argv)
    data = read_registry()
    try:
        profile = host_profile(data, args.profile) if args.profile else None
    except (OSError,ValueError) as exc:
        parser.error(str(exc))
    if args.action in ("types","context"):
        try:
            declared = None
            if args.package is not None:
                report = inspect_package(args.package, data, profile)
                if report["errors"]:
                    raise ValueError("\n".join(report["errors"]))
                declared = report["permissions"]["declared"]
            requested = getattr(args, "operation", [])
            selection = authoring.select(profile_reference(data, profile), profile, declared, requested, explain)
            if args.action == "types":
                result = authoring.declarations(selection, profile, declared, args.out)
            else:
                result = authoring.context(selection, profile, requested)
        except (OSError, ValueError, RecursionError, RuntimeError) as exc:
            print(f"{args.action}: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(dict(profile=args.profile, evidence="static-only", declared=declared, **result),
                         indent=2, ensure_ascii=True))
        return 0
    if args.action in ("init","pack"):
        def preflight(path, **options):
            return inspect_package(path,data,profile,**options)
        try:
            if args.action=="init":
                result=source_project.create(args.destination,identifier=args.id,name=args.name,author=args.author,
                                             language=args.language,template=args.template,profile=args.profile,
                                             capabilities=set(data["capabilities"]),inspect=preflight)
            else:
                result=source_project.pack(args.directory,args.out or args.verify,
                                           verify=args.verify is not None,inspect=preflight)
        except (OSError,ValueError,RuntimeError) as exc:
            print(f"{args.action}: {exc}",file=sys.stderr)
            return 1
        print(json.dumps(dict(result,profile=args.profile),indent=2,ensure_ascii=True))
        return 0
    if args.action == "port":
        declared = None
        if args.package is not None:
            try:
                report = inspect_package(args.package, data, profile)
                if report["errors"]:
                    raise ValueError()
                declared = report["permissions"]["declared"]
            except (OSError, ValueError, RuntimeError):
                parser.error("target package failed preflight, run inspect separately")
        try:
            reference = profile_reference(data, profile)
            profiles = [host_profile(data, key) for key in PROFILE_LABELS]
            result = port_plan.plan(args.paths, data, reference, profile, profiles,
                                    framework=args.framework, declared=declared)
            if args.context:
                port_plan.add_context(result, reference, profile, explain)
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps(result, indent=2, ensure_ascii=True))
        return 0
    if args.action in ("native","migrate"):
        try:
            extra = native_guides.read_guides(data,framework=True) if getattr(args,"framework",None) else None
            result = native_guides.report(native_guides.read_guides(data), profile_reference(data,profile), profile,
                                          getattr(args,"query",None), getattr(args,"path",None), extra)
            if args.action == "native":
                # Only a direct lookup can show reference-only names. The source
                # scanner keeps unknown source lines redacted.
                from directory import directory, generation
                output = generation(profile)
                term = native_guides.search_term(args.query)
                exact, partial = [], []
                for item in directory("natives",data,profile):
                    fields = [item["id"].upper(), item.get("operation","").upper()]
                    if item["name"]:
                        fields.extend((item["name"],item["namespace"]+"."+item["name"]))
                    if term in fields:
                        exact.append(item)
                    elif any(term in field for field in fields):
                        partial.append(item)
                rows = exact or partial
                result["directory"] = dict(total=len(rows), truncated=len(rows)>50, entries=rows[:50])
                for row in result["directory"]["entries"]:
                    if row["status"]=="adapter":
                        row["placement"] = "inline" if output["inline"] else "module"
                        row["generate"] = {lang: output["template"].format(name=row["name"],lang=lang)
                                           for lang in ("lua","luau")}
        except (OSError, UnicodeError):
            parser.error("cannot read UTF-8 input")
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps(result,indent=2,ensure_ascii=True))
        return 0
    if args.action == "inspect":
        try:
            report = inspect_package(args.path,data,profile,bundle=args.bundle)
        except (OSError,ValueError,RecursionError) as exc:
            report = dict(evidence="static-only",errors=[str(exc)])
        print(json.dumps(report,indent=2,ensure_ascii=True))
        return int(bool(report["errors"]))
    if profile and args.action in ("find","show"):
        data = profile_reference(data, profile)
    if args.action == "show":
        if args.operation not in data["operations"]:
            parser.error("Operation unavailable in this profile. Try find with a partial name."
                         if profile else "Unknown operation. Try find with a partial name.")
        print(json.dumps(explain(data,args.operation),ensure_ascii=False,indent=2))
    if args.action == "find":
        for path,op in data["operations"].items():
            text = " ".join([path,op["signature"],op["doc"]]+op["permissions"])
            if args.query.casefold() in text.casefold():
                print(f"{op['module']}.{op['signature']} | {', '.join(op['permissions']) or 'baseline'} | {op['status']}")
    if args.action == "check":
        ok = True
        for folder in args.paths:
            try:
                errors = check_package(folder,data,profile)
            except (OSError,ValueError) as exc:
                errors = [str(exc)]
            if errors:
                ok = False
                for problem in errors:
                    print(f"{folder}: {problem}",file=sys.stderr)
            else:
                print(folder,"OK (static preflight only)")
        return 0 if ok else 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
