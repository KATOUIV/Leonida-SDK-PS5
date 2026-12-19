"""Replay reviewed Lua and Luau packages with one controller and one shared HUD. No sandbox."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import time

import compose
from registry import load
from render import check
from sdk import check_package
import simulate

BUTTONS = tuple(compose.DATA["types"]["PadButton"]["values"])
READS = ("pressed", "repeatPressed", "released", "held")


def prepare(mods, fixture_path, interpreters):
    """Check every package and freeze the sources before running any interpreter."""
    check(1 <= len(mods) <= compose.ACTIVE, "expected 1 to 16 mods")
    packages = {}
    declared = set()
    for name, profile, folder in mods:
        match = compose.NAME.fullmatch(name)
        check(match and len(name) <= 63, "invalid .lua or .luau catalog name")
        check(name.lower() not in {n.lower() for n in packages}, "duplicate catalog name")
        check(profile in compose.PROFILES, f"{name}: choose a shared HUD profile")
        target = compose.PROFILES[profile]
        package = Path(folder)
        errors = check_package(package, compose.DATA, target)
        check(not errors, f"{name}: preflight failed " + "\n".join(errors))
        if package.name == "manifest.json":
            package = package.parent
        manifest = load(package/"manifest.json")
        lang = Path(manifest["entry"]).suffix[1:]
        check(match[1].lower() == lang, f"{name}: entry language differs from catalog name")
        exe = interpreters.get(lang)
        check(exe and shutil.which(str(exe)), f"{name}: supply a trusted --{lang} interpreter")
        packages[name] = (package, manifest, target, exe)
        declared.update(manifest["permissions"])
    fixture = simulate.load_fixture(Path(fixture_path), sorted(declared))
    check(not fixture.get("store"), "each session instance starts with empty private storage")
    ticks = [s for s in fixture["steps"] if s["op"] == "tick"]
    check(ticks and any(s["op"] == "draw" for s in fixture["steps"]), "expected a tick and a draw")
    for step in ticks:
        snap = step["snapshot"]
        check("focusTaken" not in snap, "focusTaken is determined by the session")
        check(isinstance(snap.get("input", {}), dict), "expected an input object")
        check(type(snap.get("input", {}).get("available", True)) is bool, "expected boolean input.available")
    frozen = {}
    for name, (package, manifest, target, exe) in sorted(packages.items()):
        bank = {}
        source = simulate.bootstrap(package, manifest, compose.DATA, fixture, target, session=True, textures=bank)
        frozen[name] = (source, manifest, target, exe, bank)
    return fixture, frozen


def arbitrate(traces, ticks):
    """0 free, 1 reserved earlier this tick, 2 routed to another instance."""
    names = sorted(traces)
    plans = {n: [] for n in names}
    samples = []
    for i, step in enumerate(ticks):
        rows = {n: traces[n]["routing"][i] for n in names}
        owner = next((n for n in names if rows[n]["before"]), None)
        reserved = None
        for n in names:
            if owner:
                flag = "0" if owner == n else "2"
            else:
                flag = "1" if reserved else "0"
            plans[n].append(flag)
            if flag == "0" and rows[n]["after"]:
                reserved = n
        samples.append(dict(tick=i, time=step["time"], connected=rows[names[0]]["connected"],
                            route=owner, reserved=reserved,
                            accepted={n:r["accepted"] for n,r in rows.items() if r["accepted"]},
                            denied={n:r["denied"] for n,r in rows.items() if r["denied"]}))
    return {n:"".join(v) for n,v in plans.items()}, samples


def hud_drops(traces, count):
    """Release a reservation if its nonempty list was rejected as a whole."""
    drops = {n: [] for n in sorted(traces)}
    for i in range(count):
        budget = compose.HudBudget()
        for n in drops:
            frame = traces[n]["frames"][i]
            visible = [c for c in frame["commands"] if compose.visible_alpha(c)]
            reason = budget.admit(traces[n], visible)
            check(type(frame.get("reservedBeforeHud")) is bool, "missing HUD reservation state")
            drops[n].append("1" if reason and frame["reservedBeforeHud"] else "0")
    return {n:"".join(v) for n,v in drops.items()}


def validate_rows(name, trace, ticks, plan):
    rows = trace.get("routing")
    check(isinstance(rows, list) and len(rows) == len(ticks), f"{name}: incomplete input trace")
    for row, step, flag in zip(rows, ticks, plan):
        check(isinstance(row, dict) and all(type(row.get(k)) is bool for k in ("before","after"))
              and all(type(row.get(k)) is int and row[k] >= 0 for k in ("accepted","denied"))
              and row.get("connected") is step["snapshot"].get("input", {}).get("available", True)
              and row.get("busy") is (flag == "1") and row.get("masked") is (flag == "2"),
              f"{name}: invalid input trace")
        buttons = row.get("buttons")
        check(type(row.get("generation")) is int and row["generation"] > 0
              and type(row.get("sequence")) is int and row["sequence"] >= 0
              and isinstance(buttons, dict) and buttons.keys() <= set(BUTTONS)
              and (not buttons or (row["connected"] and not row["masked"] and row["sequence"] > 0)),
              f"{name}: invalid button sample")
        for methods in buttons.values():
            check(isinstance(methods, dict) and methods and methods.keys() <= set(READS)
                  and all(result is True for result in methods.values())
                  and ("released" not in methods or len(methods) == 1),
                  f"{name}: invalid button reads")


def shared_buttons(traces, samples):
    """Annotate only the settled replay. A tick may have no draw or share its timestamp."""
    for sample in samples:
        sample["readers"] = {}
    for name, trace in sorted(traces.items()):
        requests = {}
        for event in trace["events"]:
            if event["kind"] == "request":
                key = event["generation"], event["sequence"]
                requests.setdefault(key, set()).add(event["data"]["operation"])
        for row, sample in zip(trace["routing"], samples):
            buttons = row["buttons"]
            if not buttons:
                continue
            seen = {}
            for method in READS:
                keys = [b for b in BUTTONS if method in buttons.get(b, ())]
                if keys:
                    seen[method] = keys
            # Requests are simultaneous observations, never proof of causation.
            seen["requests"] = sorted(requests.get((row["generation"], row["sequence"]), ()))
            sample["readers"][name] = seen
    result = []
    for sample in samples:
        for button in BUTTONS:
            for edge, methods in (("down", ("pressed", "repeatPressed")), ("up", ("released",))):
                files = [name for name, seen in sample["readers"].items()
                         if any(button in seen.get(method, ()) for method in methods)]
                if len(files) > 1:
                    result.append(dict(tick=sample["tick"], time=sample["time"],
                                       button=button, edge=edge, files=files))
    return result


def session(mods, fixture_path, interpreters, *, trusted=False, timeout=5.0, frame=None):
    if trusted is not True:
        raise ValueError("execution needs --trusted after reviewing every package, dependency and interpreter")
    check(0 < timeout <= 30, "timeout must be positive and at most 30 seconds")
    fixture, frozen = prepare(mods, fixture_path, interpreters)
    ticks = [s for s in fixture["steps"] if s["op"] == "tick"]
    count = sum(s["op"] == "draw" for s in fixture["steps"])
    check(frame is None or type(frame) is int and 0 <= frame < count, "invalid preview frame")
    plans = {n:("0"*len(ticks),"0"*count) for n in frozen}
    banks = {n: bank for n, (_, _, target, _, bank) in frozen.items() if target["name"] in compose.TEXTURES_PROFILES}
    previous, traces, sizes = {}, {}, {}
    runs = 0
    deadline = time.monotonic() + 60
    # Reading input can change future focus requests. Replay changed routes until
    # every interpreter ran with exactly the decisions its peers produced.
    for attempt in range(1, 33):
        for name, (source, manifest, target, exe, bank) in frozen.items():
            if plans[name] == previous.get(name):
                continue
            remaining = deadline - time.monotonic()
            check(remaining > 0, "session exceeded 60 seconds")
            flags, drops = plans[name]
            script = source + f'preview("{flags}","{drops}")\n'
            trace = simulate.execute(script, manifest, fixture, target, exe, min(timeout,remaining),trusted=trusted)
            if name in banks:
                trace["textureInventory"] = simulate.texture_inventory(bank)
            validate_rows(name, trace, ticks, flags)
            check(len(trace["frames"]) == count, f"{name}: incomplete draws")
            sizes[name] = len(json.dumps(trace, ensure_ascii=False, separators=(",",":")).encode())
            check(sum(sizes.values()) <= compose.MAX_TRACE, "combined traces exceed 32 MiB")
            traces[name] = trace
            runs += 1
        routes, samples = arbitrate(traces, ticks)
        releases = hud_drops(traces, count)
        updated = {n:(routes[n],releases[n]) for n in frozen}
        if updated == plans:
            break
        previous, plans = plans, updated
    else:
        raise ValueError("input routing did not stabilize after 32 passes, shorten the scenario")

    for name, trace in traces.items():
        check(trace.get("reservedAtStop") is False, f"{name}: focus leaked at stop")
        check(trace["state"] == "stopped" and len(trace["frames"]) == count, f"{name}: incomplete lifecycle")
        check(not any(e.get("kind") in ("fault","cleanupError") for e in trace["events"]),
              f"{name}: script or cleanup fault, inspect the package separately")
        for row, sample in zip(trace["routing"], samples):
            check(row["before"] == (sample["route"] == name) and row["after"] == (sample["reserved"] == name),
                  f"{name}: inconsistent focus ownership")
    inputs = [(n,t,None) for n,t in traces.items()]
    svg, report = compose.timeline(inputs, textures=banks)
    if frame is not None:
        svg, _ = compose.compose([(n,t,frame) for n,t in traces.items()], textures=banks)
        report["previewFrame"] = frame
    report.update(environment="simulator", passes=attempt, interpreterRuns=runs, inputSamples=samples)
    report["inputConflicts"] = shared_buttons(traces, samples)
    tick, last = -1, None
    frames = iter(report["frames"])
    for step in fixture["steps"]:
        if step["op"] == "tick":
            tick += 1
            last = tick
        elif step["op"] in ("suspend","resume","reload"):
            last = None
        elif step["op"] == "draw":
            draw = next(frames)
            draw["inputTick"] = last
            released = [n for n in frozen if releases[n][draw["frame"]] == "1"]
            check(len(released) <= 1, "more than one focus owner")
            draw["focusReleased"] = released[0] if released else None
            if released:
                check(any(p["file"] == released[0] and p["status"] == "skipped" for p in draw["panels"]),
                      "focus release disagrees with HUD admission")
    return svg, report, traces


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--mod", nargs=3, action="append", required=True, metavar=("NAME","PROFILE","PACKAGE"))
    cli.add_argument("--fixture", type=Path, required=True)
    cli.add_argument("--lua", help="trusted Lua 5.4 interpreter")
    cli.add_argument("--luau", help="trusted Luau interpreter")
    cli.add_argument("--trusted", action="store_true", help="reviewed all sources and allow repeated execution")
    cli.add_argument("--frame",type=int,help="preview a zero-based draw instead of the busiest one")
    cli.add_argument("--out",type=Path,required=True,help="new output directory outside every package")
    cli.add_argument("--strict",action="store_true",help="exit 3 for HUD overlaps, refusals or skipped panels")
    cli.add_argument("--strict-input",action="store_true",
                     help="exit 3 when multiple mods read the same press, repeat or release")
    args = cli.parse_args(argv)
    try:
        dest = args.out.resolve()
        check(not args.out.is_symlink() and not dest.exists() and dest.parent.is_dir(),
              "choose a new output directory under an existing folder")
        for _, _, path in args.mod:
            root = Path(path)
            if root.name == "manifest.json":
                root = root.parent
            check(not dest.is_relative_to(root.resolve()), "output must be outside every package")
        svg,report,traces = session(args.mod,args.fixture,dict(lua=args.lua,luau=args.luau),
                                    trusted=args.trusted,frame=args.frame)
        dest.mkdir()
        (dest/"preview.svg").write_text(svg,encoding="utf-8")
        for i,(name,trace) in enumerate(traces.items(),1):
            file = f"trace-{i:02}.json"
            report["panels"][name]["trace"] = file
            (dest/file).write_text(json.dumps(trace,ensure_ascii=False,allow_nan=False,separators=(",",":")),encoding="utf-8")
        (dest/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        print(f"{len(traces)} mods, {len(report['frames'])} frames, peak HUD "
              f"{report['peakRequested']}/{report['limit']}, preview frame {report['previewFrame']}")
        if report.get("resources", {}).get("sharedTextureLimitsChecked") is False:
            print("Shared texture limits are not simulated. Image bounds use placeholders.")
        conflicts = report["inputConflicts"]
        if conflicts:
            print(f"{len(conflicts)} shared button events. Review inputConflicts in report.json.")
            for hit in conflicts[:5]:
                print(f"Tick {hit['tick']} ({hit['time']} ms), {hit['button']} {hit['edge']}  "
                      + ", ".join(hit["files"]))
        if args.strict_input and conflicts:
            return 3
        if args.strict and any(compose.issues(f) for f in report["frames"]):
            return 3
        return 0
    except (OSError,ValueError,RecursionError,OverflowError,KeyError,TypeError) as exc:
        print(f"Session failed: {exc}",file=sys.stderr)
        return 1


if __name__=="__main__":
    raise SystemExit(main())
