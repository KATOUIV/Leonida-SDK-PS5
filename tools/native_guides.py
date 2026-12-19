"""Symbolic migration guides. Only reviewed names may reach a runtime or a report."""
from pathlib import Path
import re

from motion_data import motion_directory
from native_scan import MAX_SOURCE_BYTES, scan_source
from registry import ROOT, load

FIELDS = {"namespace", "name", "operation", "needs", "discovery", "guidance"}
# These extensions inherit the discovery names of the indicated parent.
DISCOVERY_LEVELS = ("motion-v1", "canvas-v4", "status-v1", "rider-v1")
DISCOVERY_PARENT = {"controls-v1": "status-v1", "analog-v1": "status-v1", "canvas-v5": "status-v1", "canvas-v6": "rider-v1",
                    "pursuit-v1": "rider-v1", "clock-v1": "rider-v1", "notices-v1": "rider-v1",
                    "textures-v1": "rider-v1", "symbols-v1": "rider-v1"}
DISCOVERY_PROFILES = (*DISCOVERY_LEVELS, *DISCOVERY_PARENT)
NAME = re.compile(r"_?[A-Z][A-Z0-9_]{1,95}")


FRAMEWORK = re.compile(r"(?:(?:game|m|ui|vector)(?:\.[A-Za-z][A-Za-z0-9]*){1,3}|"
                       r"(?:ped|veh):[a-z][A-Za-z0-9]*|game\.player\.ped\(\):heal)")

REVIEW_NOTES = {
    "control": "Check the actual controller layout. Choose a supported input and test conflicts.",
    "toggle.onEnable": "Apply the change on the transition to enabled. Keep handles for cleanup.",
    "toggle.onDisable": "Restore only owned changes. Also handle stop, suspension and lost permissions.",
    "toggle.isOn": "Read local state. Recheck any retained lease before showing an active effect.",
    "toggle.set": "Queue UI changes for a tick. Do not change gameplay from a draw callback.",
}


def review_notes(notes):
    return {key: REVIEW_NOTES[key] for key in sorted({note["kind"] for note in notes})}


def read_guides(data, framework=False):
    entries = load(ROOT / "spec" / ("framework-guides.json" if framework else "native-guides.json"))
    if type(entries) is not list or not entries:
        raise ValueError("expected native guides")
    result = {}
    for entry in entries:
        expected = FIELDS - {"namespace","discovery"} if framework else FIELDS
        if type(entry) is not dict or set(entry) != expected:
            raise ValueError("invalid native guide fields")
        if framework:
            entry = dict(entry, namespace="FRAMEWORK", discovery=None)
        name, space = entry["name"], entry["namespace"]
        op, needs, note = entry["operation"], entry["needs"], entry["guidance"]
        if (type(name) is not str or not (FRAMEWORK if framework else NAME).fullmatch(name) or name in result
                or type(space) is not str or not re.fullmatch("[A-Z]{2,24}", space)
                or re.search(r"0X|[A-F0-9]{8}", name)
                or type(note) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9 .,]{9,239}", note)
                or re.search(r"0[xX]|[A-Fa-f0-9]{8}", note)):
            raise ValueError("invalid or duplicate symbolic guide")
        if (type(needs) is not list or len(needs)>4
                or any(type(n) is not str or n not in data["operations"] for n in [op,*needs])
                or len(set([op,*needs])) != 1+len(needs)
                or entry["discovery"] not in (None, *DISCOVERY_LEVELS)):
            raise ValueError("invalid guide target")
        result[name] = entry
    if list(result) != sorted(result):
        raise ValueError("sort native guides by symbolic name")
    return result


def discoverable(row, target):
    level = DISCOVERY_PARENT.get(target, target)
    return level in DISCOVERY_LEVELS and row["discovery"] in DISCOVERY_LEVELS[:DISCOVERY_LEVELS.index(level)+1]


def aliases(data, profile):
    target = profile["name"]
    mapping = {}
    for row in read_guides(data).values():
        if not discoverable(row, target):
            continue
        op = data["operations"][row["operation"]]
        if (any(n not in profile["operations"] for n in [row["operation"],*row["needs"]])
                or op["permissions"] != [op["capability"]]):
            raise ValueError("discovery requires an available single-capability operation")
        name = row["name"]
        mapping[name] = dict(name=name, operation=row["operation"], capability=op["capability"],
                             since=data["profile"]["version"])
    return mapping


def validate_motion(data, profile, original):
    mapping = aliases(data, profile)
    if any(mapping.get(name) != info for name, info in original.items()):
        raise ValueError("motion aliases changed")
    if profile["name"]=="motion-v1" and mapping != original:
        raise ValueError("unexpected Motion v1 aliases")
    return mapping


def describe(row, data, profile):
    keys = [*row["needs"],row["operation"]]
    operations = data["operations"]
    missing = [key for key in keys if key not in operations]
    result = dict(name=row["name"], namespace=row["namespace"], operation=row["operation"],
                  needs=row["needs"], guidance=row["guidance"], missing=missing,
                  status="outside-profile" if missing else "in-profile",
                  discovery=discoverable(row, profile["name"]) and not missing)
    if not missing:
        result["steps"] = [dict(operation=key, signature=operations[key]["signature"],
                              phases=operations[key]["phases"], permissions=operations[key]["permissions"],
                              limits=operations[key]["doc"]) for key in keys]
        result["permissions"] = sorted({cap for key in keys for cap in operations[key]["permissions"]})
    return result


def _framework_variant(row, variant):
    if variant == "unbound-toggle":
        return dict(row, operation="Events.onTick", needs=[],
                    guidance="Keep a local boolean. This toggle has no key. Apply pending UI changes on tick and restore owned effects when disabled.")
    if variant == "release":
        effect = row["operation"]
        return dict(row, operation="Lease.release", needs=[],
                    guidance=f"Check for a reset. Release only your existing {effect} lease. Never acquire a new effect just to undo it.")
    return row


def search_term(query):
    """Match a bare name or qualified zero-argument spelling, never a call with data."""
    text = query.strip().removesuffix("()")
    if not re.fullmatch(r"[A-Za-z0-9_.:]{1,128}", text):
        raise ValueError("expected a symbolic name or search fragment")
    return text.upper().replace("::",".").replace(":",".")


def report(entries, data, profile, query=None, path=None, framework=None):
    """Emit only reviewed spellings. Unrecognized calls get a source line number."""
    result = dict(profile=profile["name"], evidence="static-only", liveVerified=False,
                  guidance="Read each typed signature and its limits. Never forward the original arguments.",
                  matches=[])
    if query is not None:
        term = search_term(query)
        exact, partial = [], []
        for row in entries.values():
            fields = (row["name"], row["namespace"]+"."+row["name"], row["operation"].upper())
            if term in fields:
                exact.append(row)
            elif any(term in field for field in fields):
                partial.append(row)
        result["matches"] = [describe(row,data,profile) for row in exact or partial]
        return result
    path = Path(path)
    if path.suffix not in (".lua",".luau") or path.is_symlink() or not path.is_file():
        raise ValueError("expected a regular .lua or .luau file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_SOURCE_BYTES+1)
    if len(raw)>MAX_SOURCE_BYTES:
        raise ValueError("source too large")
    source = raw.decode("utf-8-sig")
    calls = scan_source(source)
    grouped, unknown, mismatched = {}, [], []
    for site in calls:
        row = entries.get(site["name"])
        if row is None:
            unknown.append(site["line"])
        elif site["namespace"] not in (None,row["namespace"]):
            mismatched.append(site["line"])
        else:
            grouped.setdefault((site["name"], None), []).append(site["line"])
    if framework:
        from native_scan import scan_framework
        notes = []
        sites, skipped = scan_framework(source, set(framework), review=notes)
        entries = {**entries,**framework}
        result.update(framework="gta6", frameworkCandidates=len(sites)+len(skipped),
                      frameworkUnknownLines=skipped, frameworkReview=notes,
                      reviewGuidance=review_notes(notes))
        for site in sites:
            grouped.setdefault((site["name"], site.get("variant")), []).append(site["line"])
    permissions = set()
    for (name, variant), lines in grouped.items():
        match = describe(_framework_variant(entries[name], variant), data, profile)
        if variant:
            match["variant"] = variant
        if name == "veh:repair" and "Player.seat" in data["operations"]:
            match["guidance"] += " Check Player.seat for zero. Treat a missing seat as unconfirmed."
        permissions.update(match.get("permissions", []))
        result["matches"].append(dict(match, lines=lines))
    result.update(candidates=len(calls), unknownLines=unknown, namespaceMismatchLines=mismatched,
                  suggestedPermissions=sorted(permissions))
    return result


def reference(data, profiles):
    """Generate an offline, searchable index without publishing any host bindings."""
    entries = read_guides(data)
    _, original = motion_directory(data)
    for profile in profiles:
        if profile["name"] in DISCOVERY_PROFILES:
            validate_motion(data, profile, original)
    lines = ["# Native migration index", "",
             "Each row describes a possible rewrite in story mode. A typed operation can have different inputs, units, ownership and timing. Game verification is pending.", "",
             "Use the [migration guide](../docs/guides/migration.md) before porting. Only the discovery column refers to `Native.describe`. A dash means no experimental profile offers that feature.", "",
             "| Symbol | Typed operation | Earliest profile | Discovery from | Scope |",
             "| --- | --- | --- | --- | --- |"]
    index = []
    for name,row in entries.items():
        op = row["operation"]
        available = [p["name"] for p in profiles if set([op,*row["needs"]]) <= set(p["operations"])]
        index.append(dict(row, profiles=available))
        link = f"[{op}](modules/{op.split('.')[0]}.md)"
        lines.append(f"| `{row['namespace']}.{name}` | {link} | {available[0] if available else '—'} | "
                     f"{row['discovery'] or '—'} | {row['guidance']} |")
    lines += ["", "## Optional Luau framework spellings", "",
              "Use `migrate --framework gta6`. The following workflows require a manual rewrite. Receiver types are assumptions. None of these spellings is a runtime alias.", "",
              "| Source pattern | Suggested operation | Earliest profile | Scope |",
              "| --- | --- | --- | --- |"]
    patterns = []
    for name,row in read_guides(data,framework=True).items():
        op = row["operation"]
        available = [p["name"] for p in profiles if set([op,*row["needs"]]) <= set(p["operations"])]
        patterns.append(dict(row, profiles=available))
        link = f"[{op}](modules/{op.split('.')[0]}.md)"
        lines.append(f"| `{name}` | {link} | {available[0] if available else '—'} | {row['guidance']} |")
    return "\n".join(lines),dict(version=data["profile"]["version"], evidence="static-only",
                                  liveVerified=False, guides=index, framework=patterns)
