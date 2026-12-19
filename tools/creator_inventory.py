"""Generate a closed list of author-facing identifiers for Notices v1."""
from motion_data import motion_directory
import native_guides
from directory import adapters
from sdk import host_profile, profile_reference


def inventory(data):
    target = host_profile(data, "notices-v1")
    ref = profile_reference(data, target)
    catalog, original = motion_directory(data)
    names = native_guides.validate_motion(data, target, original)
    declared = sorted(target["operations"])
    draft_only = sorted(set(data["operations"]) - set(declared))
    kinds = ref["types"]["AssetKind"]["values"]
    record = dict(profile=target["name"], evidence="profile-declarations-only",
                  liveVerified=target["liveVerified"], operations=declared,
                  outsideProfile=draft_only, limits=target["limits"],
                  outsideCatalog=sorted(set(data['types']['AssetKind']['values']) - set(kinds)),
                  content={kind: [asset for asset in catalog if asset["kind"] == kind]
                           for kind in kinds},
                  directories={"sprites":"spec/blips.json", "natives":"spec/native-directory.json",
                               "symbols":"components/symbols.lua", "png":"tools/png_module.py"},
                  sourceAdapters=adapters(data,target),
                  mapSymbols=ref["types"]["BlipIcon"]["values"],
                  buttonNames=ref["types"]["PadButton"]["values"],
                  discovery={name: names[name]["operation"] for name in sorted(names)})
    lines = ["# Creator inventory · Notices v1", "",
             "Experimental profile. These are declarations for authors. Verify permissions, support and results at runtime. "
             "Only individual examples have been tested in a game. No host release is implied.", "",
             "[Machine-readable inventory](creator.json) · [All profiles](compatibility.md) · "
             "[Loops](../docs/guides/loops.md) · [Studio](../examples/studio/main.luau)", "",
             f"## Operations ({len(declared)} of {len(data['operations'])} draft names)", "",
             "| Module | In this profile | Outside this profile |", "|---|---|---|"]
    def listing(items):
        return ", ".join("`" + item + "`" for item in items) or "—"
    for module in sorted({op.split(".")[0] for op in data["operations"]}):
        def members(items):
            return listing(op.split(".")[1] for op in items if op.startswith(module + "."))
        lines.append(f"| {module} | {members(declared)} | {members(draft_only)} |")
    lines += ["", "## Drawing and controls", "",
              "Use `Input.label` for text and the [symbols starter](../docs/guides/symbols.md) for all 15 buttons and 15 UI icons. "
              "Import small PNGs with [png_module.py](../tools/png_module.py). "
              "Compose icons from Draw primitives and budget them with other commands. "
              "Use [Textures v1](../docs/guides/textures.md) for PNG files. See [Atlas](../samples/atlas/main.lua).", "",
              "**Buttons**  " + listing(record["buttonNames"]), "",
              "**Blip symbols**  " + listing(record["mapSymbols"]), "",
              "These are portable style choices for map markers. A host may reuse one symbol for multiple styles. "
              "Choose a specific sprite with the [1,609 blip IDs](../spec/blips.json).", "",
              "## Source adapters", "",
              f"[Search 6,829 native entries](../docs/guides/directory.md) or generate one of {len(record['sourceAdapters'])} typed functions. "
              "The host still enforces the underlying operation and grants.", "",
              "## Content IDs", "",
              "Outside this catalog · " + listing(record["outsideCatalog"]), "",
              "Do not invent IDs for weapons, attachments, "
              "vehicles or sounds. The animation entries support observation of selected presets.", ""]
    for kind, assets in record["content"].items():
        lines.append(f"- {kind} ({len(assets)})")
        for item in assets:
            lines.append(f"  - `{item['id']}` · {item['label']}")
    lines += ["", f"## Discovery names ({len(names)})", "",
              "`Native.describe` and `Native.aliases` return metadata. Use the typed operation to act. "
              "The [migration guide](migration.md) covers additional names from source code.", ""]
    for name, operation in record["discovery"].items():
        lines.append(f"- `{name}` → `{operation}`")
    return "\n".join(lines), record
