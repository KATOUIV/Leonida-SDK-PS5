"""Regenerate the public reference and editor files, or verify exact reproducibility."""
import argparse
import json
from pathlib import Path
from registry import ROOT, read_registry
from motion_data import motion_directory
import native_guides
from creator_inventory import inventory
from types_gen import luals, luau
from sdk import (PATH_PROFILES, RIDER_PROFILES, ROTATION_PROFILES, PURSUIT_PROFILES, CLOCK_PROFILES, NOTICES_PROFILES, TEXTURES_PROFILES,
                 ANALOG_PROFILES, CANVAS_PROFILES, CONTROLS_PROFILES, LAYOUT_PROFILES, MOTION_PROFILES,
                 PROFILE_LABELS, STATUS_PROFILES, canvas_profile, canvas_v2_profile, explain, host_profile,
                 hud_profile, profile_reference, story_profile)

def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2)

def operation(name, op):
    ranges = [f"- `{key}` " + (f"at least {lo}" if hi is None else f"{lo} to {hi} inclusive")
              for key,(lo,hi) in op.get("ranges",{}).items()]
    return "\n".join([
        "### "+name, "", "`L."+op["module"]+"."+op["signature"]+"`", "", op["doc"], "",
        "- Permission `"+(", ".join(op["permissions"]) or "baseline")+"`",
        "- Allowed in "+", ".join(op["phases"]), *ranges,
        "- Additional errors "+(", ".join(op["errors"]) or "none declared"), ""])

def type_text(name, t):
    parts = [f"### {name} ({t['kind']})", "", t["doc"], ""]
    if "values" in t:
        parts += [", ".join("`"+v+"`" for v in t["values"]),""]
    if "fields" in t or "params" in t:
        parts += ["- `"+key+"` → `"+value+"`" for key,value in (t.get("fields") or t.get("params") or {}).items()]+[""]
    return "\n".join(parts)

def example_sections(folder):
    """Include entry, manifest and matching package-local modules in authoring material."""
    for path in sorted(folder.rglob("*")):
        local = path.relative_to(folder)
        entry = len(local.parts) == 1 and path.name in ("main.lua", "main.luau", "manifest.json")
        module = local.parts[0] == "scripts" and path.suffix in (".lua", ".luau")
        if (entry or module) and path.is_file() and not path.is_symlink():
            yield "## " + path.relative_to(ROOT).as_posix()
            yield "```" + path.suffix[1:] + "\n" + path.read_text(encoding="utf-8").strip() + "\n```"


def profile_context(data, profile):
    """Build a standalone authoring reference containing only this target's API and examples."""
    target = profile["name"]
    guides = native_guides.read_guides(data) if target in MOTION_PROFILES else {}
    data = profile_reference(data, profile)
    story = target == "story-v1" or target in CANVAS_PROFILES
    subject = "story-mode mod" if story else "story-mode overlay"
    guide = "game-symbols.md" if target == "symbols-v1" else target.removesuffix("-v1") + ".md"
    package = "Return a manifest and one entry file."
    if target in CANVAS_PROFILES:
        modules = profile["limits"]["sourceFiles"] - 1
        count = "seven" if modules == 7 else str(modules)
        package = f"Return a manifest, one entry file and up to {count} optional local modules under scripts/."
    if target in TEXTURES_PROFILES:
        package += " List user-supplied PNGs under assets/ and request graphics.assets if any are bundled."
    text_rule = ("Use the built-in typeface and up to eight lines per call." if target in LAYOUT_PROFILES
                 else "Only size is accepted in a text style.")
    blocks = [
        f"# Leonida SDK public beta {profile['sdk']} · experimental {PROFILE_LABELS[target]}",
        ("Pursuit v1 is available only in the desktop simulator. This profile cannot be exported."
         if target == "pursuit-v1" else
         "The default PS5 target is Symbols v1 for GTA VI 1.0.2.1 in story mode. "
         "Install Leonida Menu v0.7.1 with Lua4u v13 separately. Check the selected profile on your host."),
        f"Target a single reviewed {subject} in Lua 5.4 or Luau. Use only the operations below. "
        f'{package} Import with local L = require("@leonida/sdk"). '
        "Register tick and draw handlers at entry. Read input and snapshots in tick. Draw only in draw. "
        "Check L.SDK.has and handle missing values. Capture the second return value for a possible Error. "
        f"{text_rule} Avoid hidden imports, raw calls and generated assets.",
        f"Create a new source folder using sdk.py init with --profile {target} and your chosen language. "
        "The blank starter needs no permissions. The optional hud starter requests graphics.draw. "
        "Keep previews outside the package. A pack --out ZIP is a source archive for review. "
        "Use pack --verify with the same profile to compare against local sources.",
        (ROOT/"docs/guides"/guide).read_text(encoding="utf-8").strip(),
        "## Allowed operations"]
    types = {k:data["types"][k] for k in ("Error","ErrorCode")}
    for name in profile["operations"]:
        blocks.append(operation(name, data["operations"][name]))
        types.update(explain(data,name)["types"])
    blocks.append("## Types used by this profile")
    for name, spec in sorted(types.items()):
        blocks.append(type_text(name,spec))
    if target in MOTION_PROFILES:
        assets, _ = motion_directory(data)
        blocks.append("## Animation presets")
        blocks.append("\n".join(f"- {item['id']} · {item['label']}" for item in assets))
        blocks.append("## Symbolic discovery names")
        blocks.append("Use only with Native.describe and Native.aliases. Match the typed signature, permissions and lifecycle when porting.")
        blocks.append("\n".join(f"- {row['name']} → {row['operation']} · {row['guidance']}"
                               for row in guides.values() if native_guides.discoverable(row,target)))
    examples = ["coordinates", "speedometer"]
    if story:
        examples.extend(["waypoint","focus"])
    if target in CANVAS_PROFILES:
        examples.append("stopwatch")
    if target in LAYOUT_PROFILES:
        examples.append("routecard")
    if "storage" in profile["limits"]:
        examples.append("settings")
    if "blips" in profile["limits"]:
        examples.append("fieldnotes")
    if target in MOTION_PROFILES:
        examples.append("clipmeter")
    if "Draw.clip" in profile["operations"]:
        examples.append("splitboard")
    if target in STATUS_PROFILES:
        examples.append("pulse")
    if target in CONTROLS_PROFILES:
        examples.extend(["dial", "studio"])
    if target in ANALOG_PROFILES:
        examples.append("vector")
    if target in PATH_PROFILES:
        examples.append("gauge")
    if target == "symbols-v1":
        examples.append("base-menu")
        blocks.append("Use Draw.button and Draw.blip with the game's artwork. Start with sdk.py init --profile symbols-v1 --template symbols.")
        for path in ("samples/legend/main.luau", "samples/atlas-game/main.lua", "samples/atlas-game/scripts/natives.lua"):
            blocks.extend(["## " + path, (ROOT/path).read_text(encoding="utf-8")])
    elif target in PATH_PROFILES:
        blocks.extend(["## Optional controller and interface symbols",
                       "Use sdk.py init --template symbols or copy this source into scripts/symbols with the entry extension.",
                       "## components/symbols.lua", (ROOT/"components/symbols.lua").read_text(encoding="utf-8"),
                       "## templates/symbols.lua", (ROOT/"templates/symbols.lua").read_text(encoding="utf-8")])
    if target in RIDER_PROFILES:
        examples.append("rider")
    if target in ROTATION_PROFILES:
        examples.append("compass")
    if target in PURSUIT_PROFILES:
        examples.append("truce")
    if target in CLOCK_PROFILES:
        examples.append("hourglass")
    if target in NOTICES_PROFILES:
        examples.append("beacon")
    for example in examples:
        blocks.extend(example_sections(ROOT/"examples"/example))
    return "\n\n".join(b.rstrip() for b in blocks)


def hud_context(data):
    return profile_context(data, hud_profile(data))


def story_context(data):
    return profile_context(data, story_profile(data))


def canvas_context(data):
    return profile_context(data, canvas_profile(data))


def canvas_v2_context(data):
    return profile_context(data, canvas_v2_profile(data))


def compatibility(data):
    targets = [host_profile(data, key) for key in PROFILE_LABELS]
    approved = {p["name"]:set(p["operations"]) for p in targets}
    rows = ["# Operation compatibility", "",
            "The full desktop simulator registers all listed names. A check mark means that a profile declares the name. "
            "Symbols v1 is the default PS5 export profile. Pursuit v1 is simulation only. "
            "Actual grants, implementation limits and hardware verification are separate. "
            "Use SDK.supports at runtime and check SDK.has before using a permission.", "",
            "[HUD limits](../docs/guides/hud.md) · [Story limits](../docs/guides/story.md) · "
            "[Canvas v1 limits](../docs/guides/canvas.md) · [Canvas v2 limits](../docs/guides/canvas-v2.md) · "
            "[Canvas v3 limits](../docs/guides/canvas-v3.md) · [Settings v1 limits](../docs/guides/settings.md) · "
            "[Map v1 limits](../docs/guides/map.md) · [Motion v1 limits](../docs/guides/motion.md) · "
            "[Canvas v4 limits](../docs/guides/canvas-v4.md) · [Status v1 limits](../docs/guides/status.md) · "
            "[Controls v1 limits](../docs/guides/controls.md) · [Analog v1 limits](../docs/guides/analog.md) · "
            "[Canvas v5 limits](../docs/guides/canvas-v5.md) · [Rider v1 limits](../docs/guides/rider.md) · [Canvas v6 limits](../docs/guides/canvas-v6.md) · "
            "[Pursuit v1 limits](../docs/guides/pursuit.md) · [Clock v1 limits](../docs/guides/clock.md) · "
            "[Notices v1 limits](../docs/guides/notices.md) · [Textures v1 limits](../docs/guides/textures.md) · "
            "[Symbols v1 limits](../docs/guides/game-symbols.md) · "
            "[Machine-readable table](compatibility.json)", "",
            "| Operation | " + " | ".join(PROFILE_LABELS.values()) + " | Required grants |",
            "|---|" + ":---:|" * len(targets) + "---|"]
    result = {"version":data["profile"]["version"], "evidence":"profile-declarations-only", "operations":{}}
    for name, op in sorted(data["operations"].items()):
        membership = [p for p, names in approved.items() if name in names]
        # This table describes development targets. Their extra grants do not
        # change the full simulator registry or its editor declarations.
        grants = {tuple(op["permissions"] + p.get("alsoRequires", {}).get(name, []))
                  for p in targets if p["name"] in membership}
        if len(grants) > 1:
            raise ValueError(f"{name} needs per-profile permission columns")
        permissions = list(next(iter(grants), op["permissions"]))
        result["operations"][name] = {"profiles":membership, "permissions":permissions}
        marks = ["✓" if target in membership else "–" for target in approved]
        required = ", ".join(permissions) or "Baseline"
        rows.append(f"| [{name}](modules/{op['module']}.md) | {' | '.join(marks)} | {required} |")
    return "\n".join(rows), dump(result)


def studio_export(data):
    """Reuse the desktop assembler. Only the project-specific values vary in the browser."""
    import tempfile
    from export_plugin import assemble, PERMISSIONS
    from simulate import lua
    profile = host_profile(data, "symbols-v1")
    templates = {}
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        entry = "main.lua"
        (folder/entry).write_text("%%PROJECT_SOURCE%%", encoding="utf-8")
        for settings in (False, True):
            grants = ["storage.read"] if settings else ["graphics.draw"]
            manifest = dict(id="studio.mod.placeholder", name="Template", author="SDK",
                            version="1.0.0", sdk=data["profile"]["version"], entry=entry, permissions=grants)
            script = assemble(folder, manifest, data, profile, grants).decode("utf-8")
            replacements = [
                ('["manifest"]='+lua(manifest), '["manifest"]=%%PROJECT_MANIFEST%%'),
                ('["grants"]='+lua(grants), '["grants"]=%%PROJECT_GRANTS%%'),
                ('["language"]="lua"', '["language"]=%%PROJECT_LANG%%'),
                ('["main.lua"]=function(require)', '[%%PROJECT_ENTRY%%]=function(require)'),
            ]
            for literal, slot in replacements:
                if script.count(literal) != 1:
                    raise ValueError("unexpected project slot "+slot)
                script = script.replace(literal, slot)
            if script.count(manifest["id"]) != 1+int(settings):
                raise ValueError("unexpected project identifier")
            templates["settings" if settings else "standard"] = script.replace(manifest["id"], "%%PROJECT_ID%%")
    return dict(templates=templates, permissions=PERMISSIONS, allowed=profile["permissions"])


def studio_snippets(enabled, library):
    """Share the exact generated Lua and Luau helper bodies across compatible targets."""
    from directory import module
    ids = {}
    for name in enabled:
        ids[name] = {}
        for language in ("lua","luau"):
            text = module(enabled, [name], language=="luau", inline=True)
            head, body = text.split("\n\n    -- "+name+"(", 1)
            body, tail = body.rsplit("\n\n    return N\n", 1)
            header = library["headers"].setdefault(language, head)
            if header != head or tail != "end)()\n":
                raise ValueError("unexpected generated snippet layout")
            fragment = "\n\n    -- "+name+"("+body
            if fragment not in library["parts"]:
                library["parts"].append(fragment)
            ids[name][language] = library["parts"].index(fragment)
    return ids


def explorer_index(data):
    """Store only profile changes, including permissions and profile-specific types."""
    from directory import adapters, generation
    library = dict(headers={}, parts=[])
    targets = {}
    for key,label in PROFILE_LABELS.items():
        profile = host_profile(data,key)
        ref = profile_reference(data,profile)
        delta = {}
        for group in ("operations","types"):
            delta[group] = {name:value for name,value in ref[group].items()
                            if data[group].get(name)!=value}
        targets[key] = dict(label=label, names=profile["operations"], limits=profile["limits"],
                            overrides=delta, adapters=adapters(data,profile), generation=dict(inline=generation(profile)["inline"]))
        targets[key]["snippets"] = studio_snippets(targets[key]["adapters"], library)
    # Embed only reviewed example paths so file URLs need no fetch or server.
    from preview_bundle import LIST, approved, _read
    examples = {}
    for path in approved(_read(ROOT, LIST, 128 * 1024)):
        if not path.startswith("examples/") or path == "examples/README.md":
            continue
        _, project, name = path.split("/", 2)
        if name == "manifest.json" or name.endswith((".lua", ".luau")):
            examples.setdefault(project, {})[name] = _read(ROOT, path, 128 * 1024).decode("utf-8")
    import base64
    menu_preview = base64.b64encode(_read(ROOT, "docs/assets/base-menu.png", 512 * 1024)).decode("ascii")
    return dict(profiles=targets,examples=examples,export=studio_export(data),snippets=library,menuPreview=menu_preview,
                research=json.loads((ROOT/"spec/studio-natives.json").read_text(encoding="utf-8")),
                blips=json.loads((ROOT/"spec/blips.json").read_text(encoding="utf-8")),
                natives=json.loads((ROOT/"spec/native-directory.json").read_text(encoding="utf-8")))


def outputs(data):
    files = {}
    profile = data["profile"]
    banner = ("**Public beta "+profile["version"]+" · experimental API · PS5 story mode**\n\n"
              "Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. "
              "The desktop simulator covers a broader API. Pursuit v1 is simulation only.")
    files["api/catalog.json"] = dump(data)
    files["api/creator.md"], creator = inventory(data)
    files["api/creator.json"] = dump(creator)
    guide, mapping = native_guides.reference(data, [host_profile(data,p) for p in PROFILE_LABELS])
    files["api/migration.md"] = guide
    files["api/migration.json"] = dump(mapping)
    files["api/compatibility.md"], files["api/compatibility.json"] = compatibility(data)
    files["llms-hud.txt"] = hud_context(data)
    files["llms-story.txt"] = story_context(data)
    files["llms-canvas.txt"] = canvas_context(data)
    files["llms-canvas-v2.txt"] = canvas_v2_context(data)
    files["llms-canvas-v3.txt"] = profile_context(data, host_profile(data, "canvas-v3"))
    files["llms-settings.txt"] = profile_context(data, host_profile(data, "settings-v1"))
    files["llms-map.txt"] = profile_context(data, host_profile(data, "map-v1"))
    files["llms-motion.txt"] = profile_context(data, host_profile(data, "motion-v1"))
    files["llms-canvas-v4.txt"] = profile_context(data, host_profile(data, "canvas-v4"))
    files["llms-status.txt"] = profile_context(data, host_profile(data, "status-v1"))
    files["llms-controls.txt"] = profile_context(data, host_profile(data, "controls-v1"))
    files["llms-analog.txt"] = profile_context(data, host_profile(data, "analog-v1"))
    files["llms-symbols.txt"] = profile_context(data, host_profile(data, "symbols-v1"))
    files["llms-textures.txt"] = profile_context(data, host_profile(data, "textures-v1"))
    files["llms-notices.txt"] = profile_context(data, host_profile(data, "notices-v1"))
    files["llms-clock.txt"] = profile_context(data, host_profile(data, "clock-v1"))
    files["llms-pursuit.txt"] = profile_context(data, host_profile(data, "pursuit-v1"))
    files["llms-canvas-v6.txt"] = profile_context(data, host_profile(data, "canvas-v6"))
    files["llms-rider.txt"] = profile_context(data, host_profile(data, "rider-v1"))
    files["llms-canvas-v5.txt"] = profile_context(data, host_profile(data, "canvas-v5"))
    files["types/leonida.d.lua"] = luals(data)
    files["types/leonida.luau"] = luau(data)
    counts = {m:sum(o["module"]==m for o in data["operations"].values()) for m in data["modules"]}
    summary = f"{len(counts)} modules · {len(data['operations'])} operations · {len(data['types'])} types · {len(data['capabilities'])} permissions"
    index = ["# Leonida SDK reference",banner,summary,
             "[Runtime contract](../docs/design/architecture.md) · [Types](types.md) · [Browse offline](explorer.html) · [Creator inventory](creator.md) · [Profile comparison](compatibility.md)",
             "Signatures show the primary return. Capture a second value for Error. Missing optional results may be nil without an error. Every operation can return an implicit error. Task results also carry execution failures.",
             "## Modules"]
    full = ["# Leonida SDK",banner,summary]
    for f in ["ai/AUTHORING.md","docs/guides/loops.md","docs/guides/symbols.md","docs/guides/directory.md","docs/design/architecture.md","docs/design/packages.md",
              "docs/design/graphics.md","docs/design/gameplay.md","docs/design/native-surface.md",
              "docs/guides/create.md","docs/guides/inspect.md","docs/guides/simulator.md","docs/guides/runtime-graphics.md","docs/guides/runtime-gameplay.md",
              "docs/guides/hud.md","docs/guides/story.md","docs/guides/canvas.md","docs/guides/canvas-v2.md","docs/guides/canvas-v3.md","docs/guides/settings.md",
              "docs/guides/map.md","docs/guides/motion.md","docs/guides/canvas-v4.md","docs/guides/status.md","docs/guides/controls.md",
              "docs/guides/analog.md","docs/guides/canvas-v5.md","docs/guides/rider.md","docs/guides/canvas-v6.md","docs/guides/pursuit.md","docs/guides/clock.md","docs/guides/notices.md","docs/guides/textures.md","docs/guides/game-symbols.md","docs/guides/session.md"]:
        full.append((ROOT/f).read_text(encoding="utf-8").strip())
    for key, label in PROFILE_LABELS.items():
        target = host_profile(data, key)
        full.append(f"## {label} operation allowlist\n\n"+", ".join(target["operations"]))
    for module, doc in data["modules"].items():
        filename = "modules/"+module+".md"
        index.append(f"- [{module}]({filename}) · {counts[module]} functions. {doc}")
        parts = ["# "+module,banner,doc,
                 "[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)",
                 "Each call also returns an optional Error. Common errors are implicit."]
        for name, op in data["operations"].items():
            if op["module"] == module:
                parts.append(operation(name,op))
        files["api/"+filename] = "\n\n".join(x.rstrip() for x in parts)
        full += ["# "+module,doc]+parts[5:]
    sections = ["## Permissions"]+["- `"+cap+"` "+doc for cap,doc in data["capabilities"].items()]
    sections += ["## Errors","Implicit on all operations: "+", ".join(profile["implicitErrors"])]
    sections += ["- `"+k+"` "+v for k,v in profile["errors"].items()]
    sections += ["## Profile limits","```json\n"+dump(profile["limits"])+"\n```"]
    index.insert(3,"[Native migration index](migration.md) · [Read a legacy script](../docs/guides/migration.md)")
    files["api/README.md"] = "\n\n".join(index+sections)
    types = [type_text(k,v) for k,v in data["types"].items()]
    files["api/types.md"] = "\n\n".join(["# Public types",banner]+types)
    full += sections + ["# Types"] + types
    for folder in sorted((ROOT/"examples").iterdir()):
        if folder.is_dir() and not folder.is_symlink():
            full.extend(example_sections(folder))
    full.extend([(ROOT/"docs/guides/migration.md").read_text(encoding="utf-8"),guide])
    files["llms-full.txt"] = "\n\n".join(p.rstrip() for p in full)
    files["llms.txt"] = "\n\n".join(["# Leonida SDK","> "+banner,summary,
        "Read ai/AUTHORING.md first. Open [Studio](api/explorer.html) and follow [the first mod guide](docs/guides/start.md) for a single-file project. Use sdk.py context with the target profile for allowed operations, types and permissions. See [editor and AI context](docs/guides/editors.md). The full simulator API is in api/catalog.json. Check the selected profile before export.",
        "## Guide","- [Symbols and PNG](docs/guides/symbols.md)\n- [Native directory](docs/guides/directory.md)\n- [Creator inventory](api/creator.md)\n- [Machine-readable inventory](api/creator.json)\n- [Loops and timers](docs/guides/loops.md)\n- [Symbols v1 authoring context](llms-symbols.txt)\n- [Symbols v1 profile](spec/symbols-v1.json)\n- [Game glyphs](docs/guides/game-symbols.md)\n- [Textures v1 authoring context](llms-textures.txt)\n- [Textures v1 profile](spec/textures-v1.json)\n- [Notices v1 authoring context](llms-notices.txt)\n- [Notices v1 profile](spec/notices-v1.json)\n- [Clock v1 authoring context](llms-clock.txt)\n- [Clock v1 profile](spec/clock-v1.json)\n- [Pursuit v1 authoring context](llms-pursuit.txt)\n- [Pursuit v1 profile](spec/pursuit-v1.json)\n- [Canvas v6 authoring context](llms-canvas-v6.txt)\n- [Canvas v6 profile](spec/canvas-v6.json)\n- [Rider authoring context](llms-rider.txt)\n- [Rider profile](spec/rider-v1.json)\n- [Test shared input](docs/guides/session.md)\n- [Create your first mod](docs/guides/create.md)\n- [HUD authoring context](llms-hud.txt)\n- [Story authoring context](llms-story.txt)\n- [Story profile](spec/story-v1.json)\n- [Canvas authoring context](llms-canvas.txt)\n- [Canvas profile](spec/canvas-v1.json)\n- [Settings v1 authoring context](llms-settings.txt)\n- [Settings v1 profile](spec/settings-v1.json)\n- [Canvas v3 authoring context](llms-canvas-v3.txt)\n- [Canvas v3 profile](spec/canvas-v3.json)\n- [Canvas v2 authoring context](llms-canvas-v2.txt)\n- [Canvas v2 profile](spec/canvas-v2.json)\n- [Map v1 authoring context](llms-map.txt)\n- [Map v1 profile](spec/map-v1.json)\n- [Motion v1 authoring context](llms-motion.txt)\n- [Motion v1 profile](spec/motion-v1.json)\n- [Motion presets and aliases](spec/motion-catalog.json)\n- [Canvas v4 authoring context](llms-canvas-v4.txt)\n- [Canvas v4 profile](spec/canvas-v4.json)\n- [Status v1 authoring context](llms-status.txt)\n- [Status v1 profile](spec/status-v1.json)\n- [Controls v1 authoring context](llms-controls.txt)\n- [Controls v1 profile](spec/controls-v1.json)\n- [Analog v1 authoring context](llms-analog.txt)\n- [Analog v1 profile](spec/analog-v1.json)\n- [Canvas v5 authoring context](llms-canvas-v5.txt)\n- [Canvas v5 profile](spec/canvas-v5.json)\n- [Map preview](docs/guides/map-preview.md)\n- [Static package inspector](docs/guides/inspect.md)\n- [Simulator](docs/guides/simulator.md)\n- [HUD profile](spec/hud-v1.json)\n- [AI rules](ai/AUTHORING.md)\n- [Architecture](docs/design/architecture.md)\n- [Package rules](docs/design/packages.md)\n- [Manifest schema](schemas/manifest.schema.json)\n- [Type reference](api/types.md)\n- [Examples](examples/README.md)\n- [All contracts](llms-full.txt)",
        "## Migration","- [Guide](docs/guides/migration.md)\n- [Symbolic index](api/migration.md)\n- [Machine-readable index](api/migration.json)",
        "## API"]+[f"- [{m}](api/modules/{m}.md) {doc}" for m,doc in data["modules"].items()])
    template = (ROOT/"tools/explorer.html").read_text(encoding="utf-8")
    styles = (ROOT/"tools/studio.css").read_text(encoding="utf-8")
    scripts = "\n".join((ROOT/"tools"/name).read_text(encoding="utf-8") for name in
                        ("plugin-files.js","studio-analysis.js","studio-workspace.js","studio-editor.js"))
    if "</script" in scripts.lower() or "</style" in styles.lower():
        raise ValueError("unexpected HTML end tag in Studio source")
    template = template.replace("__STUDIO_STYLES__",styles).replace("__STUDIO_SCRIPTS__",scripts)
    for token,payload in (("__CATALOG__",data),("__MIGRATION__",mapping),("__DIRECTORY__",explorer_index(data))):
        template = template.replace(token,json.dumps(payload,ensure_ascii=True,separators=(",",":")).replace("<","\\u003c"))
    files["api/explorer.html"] = template
    from export_plugin import PERMISSIONS
    from source_project import SDK_NOTICE
    profile = host_profile(data, "symbols-v1")
    rules = dict(order=PERMISSIONS, allowed=profile["permissions"], limit=profile["limits"]["bundleBytes"],
                 advance="World.advance" in profile["operations"], notice=SDK_NOTICE)
    installer = (ROOT/"tools/install.html").read_text(encoding="utf-8")
    shared = (ROOT/"tools/plugin-files.js").read_text(encoding="utf-8")
    files["api/install.html"] = installer.replace("__PLUGIN_FILES__", shared).replace(
        "__RULES__", json.dumps(rules, ensure_ascii=True).replace("<", "\\u003c"))
    return {path:body.rstrip()+"\n" for path,body in files.items()}

def build(check=False):
    data = read_registry()
    files = outputs(data)
    stale = []
    for identifier, body in files.items():
        path = ROOT/identifier
        if check:
            if not path.exists() or path.read_bytes() != body.encode("utf-8"):
                stale.append(identifier)
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(body.encode("utf-8"))
    for path in (ROOT/"api/modules").glob("*.md"):
        if path.relative_to(ROOT).as_posix() not in files:
            stale.append("obsolete "+path.name)
    if stale:
        raise ValueError("Generated output mismatch: "+", ".join(stale))
    print("Verified" if check else "Built",len(files),"files for",len(data["operations"]),"operations.")

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    build(cli.parse_args().check)
