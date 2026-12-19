"""Check a Lua 5.4 or Luau package with a trusted local compiler or analyzer."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import authoring
import lua_contract
import sdk
import source_project
import types_gen

LOCATION = re.compile(r"^(.+?):(\d+)\.(\d+)-(\d+)\.(\d+): (\w+): (.*)$")
DISABLE = re.compile(r"--!\s*(?:nocheck|nonstrict)\b")


def diagnostics(text, root, known):
    """Normalize absolute dependencies and relative entry names from GNU format."""
    entries = []
    for line in text.splitlines():
        match = LOCATION.match(line)
        if not match:
            if not line.strip():
                continue
            if not entries:
                raise ValueError("unrecognized analyzer output, expected GNU diagnostics")
            entries[-1]["message"] += "\n" + line.rstrip()
            continue
        path, row, col, end_row, end_col, kind, message = match.groups()
        try:
            name = (root/path).resolve().relative_to(root).as_posix()
        except ValueError:
            raise ValueError("unexpected analyzer input outside the temporary workspace") from None
        if name not in known:
            raise ValueError("unexpected analyzer file " + name)
        entries.append(dict(file=name, line=int(row), column=int(col),
                            endLine=int(end_row), endColumn=int(end_col), kind=kind,
                            message=message.rstrip()))
    # Some analyzer versions report a module once for each referring entry.
    unique = {tuple(d.values()):d for d in entries}
    return [unique[key] for key in sorted(unique)]


def analyze(exe, root, files):
    command = [exe, "--formatter=gnu", "--mode=strict", *files]
    run = subprocess.run(command, cwd=root, stdin=subprocess.DEVNULL, capture_output=True,
                         encoding="utf-8", errors="replace", timeout=30)
    if run.returncode not in (0,1):
        raise ValueError(f"analyzer exited with status {run.returncode}")
    issues = diagnostics(run.stderr+"\n"+run.stdout, root, set(files) | {"types/sdk.luau"})
    failed = any(row["kind"].endswith("Error") for row in issues)
    if bool(run.returncode) != failed:
        raise ValueError("analyzer status and diagnostics disagree")
    return issues


def snapshot(root, package, data, target, language):
    """Inspect both the original and the copied package before adding generated files."""
    def inspect(path, **options):
        return sdk.inspect_package(path, data, target, **options)

    if not package.is_dir() or package.is_symlink():
        raise ValueError("expected a package directory, no symlinks")
    for name, raw in source_project.copy_sources(package, root, inspect):
        if name == "manifest.json" or name.startswith("assets/"):
            continue
        if not name.endswith("."+language):
            raise ValueError(f"selected checker requires a package with main.{language}")
        if language != "luau":
            continue
        text = raw.decode("utf-8-sig")
        # A quoted example of a directive inside a program is ordinary text.
        masked = sdk.mask(text, {}) if "--!" in text else ""
        disabled = DISABLE.search(text, 0, len(masked)-len(masked.lstrip()))
        if disabled:
            row = text.count("\n", 0, disabled.start())+1
            raise ValueError(f"{name}:{row}: remove nonstrict or nocheck directives for strict analysis")
    report = inspect(root)
    if report["errors"] or report["warnings"]:
        raise ValueError("\n".join(report["errors"]+report["warnings"]))
    return report


def prepare(root, package, data, target):
    report = snapshot(root, package, data, target, "luau")
    declared = report["permissions"]["declared"]
    ref = authoring.select(sdk.profile_reference(data,target), target, declared, [], sdk.explain)
    (root/"types").mkdir()
    (root/"types/sdk.luau").write_text(types_gen.luau(ref, analyzer=True)+"\n", encoding="utf-8")
    config = {"languageMode":"strict", "aliases":{"leonida":"./types"}}
    (root/".luaurc").write_text(json.dumps(config), encoding="utf-8")
    return report, len(ref["operations"])


def executable(command, package, name):
    binary = shutil.which(command)
    if not binary:
        raise ValueError(f"cannot find the specified {name} executable")
    exe = Path(binary).resolve()
    if exe.is_relative_to(package.resolve()):
        raise ValueError("the checker must be installed outside the package")
    return str(exe)


def compile_lua(exe, root, source):
    # Lua truncates long file names in its diagnostics. Use one fixed, short name
    # for the compiler and retain the original path in the public report.
    (root/"check.lua").write_bytes(source)
    proc = subprocess.run([exe, "-p", "check.lua"], cwd=root, stdin=subprocess.DEVNULL,
                          capture_output=True, encoding="utf-8", errors="replace", timeout=10)
    if proc.returncode == 0:
        return None
    match = re.search(r"check\.lua:(\d+):\s*(.+)", proc.stderr+"\n"+proc.stdout)
    if proc.returncode != 1 or not match:
        raise ValueError("unexpected Lua compiler result, expected luac -p diagnostics")
    return dict(line=int(match[1]), column=None, kind="SyntaxError", message=match[2])


def check_lua(package, profile, luac):
    data = sdk.read_registry()
    target = sdk.host_profile(data, profile)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        report = snapshot(root, package, data, target, "lua")
        exe = executable(luac, package, "luac 5.4")
        version = subprocess.run([exe,"-v"], cwd=root, stdin=subprocess.DEVNULL, capture_output=True,
                                 encoding="utf-8", errors="replace", timeout=10)
        match = re.search(r"\bLua 5\.4(?:\.\d+)?\b", version.stdout+"\n"+version.stderr)
        if not match or version.returncode:
            raise ValueError("expected a Lua 5.4 compiler, check luac -v")
        valid = b"local id <const> = 1\n"
        invalid = compile_lua(exe, root, valid+b"id = 2\n")
        if not invalid or invalid["line"] != 2 or compile_lua(exe, root, valid):
            raise ValueError("compiler failed the Lua 5.4 syntax probe")
        declared = report["permissions"]["declared"]
        ref = authoring.select(sdk.profile_reference(data,target), target, declared, [], sdk.explain)
        issues = []
        for item in report["files"]:
            name = item["path"]
            raw = (root/name).read_bytes()
            error = compile_lua(exe, root, raw)
            if error:
                issues.append(dict(file=name, **error))
            else:
                source = raw.decode("utf-8-sig").replace("\r\n","\n").replace("\r","\n")
                issues.extend(lua_contract.check(source,ref,file=name))
        return dict(profile=profile, evidence="static-only", mode="lua54-contract", compiler=match[0],
                    operations=len(ref["operations"]), declared=declared, files=report["files"],
                    diagnostics=issues, ok=not issues)


def check(package, profile, analyzer):
    data = sdk.read_registry()
    target = sdk.host_profile(data, profile)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        report, count = prepare(root, package, data, target)
        exe = executable(analyzer, package, "luau-analyze")
        # A silently ignored alias or disabled typechecking must never yield a green check.
        probe = root/"probe.luau"
        probe.write_text('local L = require("@leonida/sdk")\nlocal _: number = L.SDK.version()\n', encoding="utf-8")
        evidence = analyze(exe, root, [probe.name])
        if (len(evidence) != 1 or evidence[0]["kind"] != "TypeError" or evidence[0]["line"] != 2
                or not all(word in evidence[0]["message"] for word in ("string","number"))):
            raise ValueError("analyzer did not resolve the typed SDK import, check alias support")
        probe.unlink()
        issues = analyze(exe, root, [f["path"] for f in report["files"]])
        return dict(profile=profile, evidence="static-only", mode="strict", operations=count,
                    declared=report["permissions"]["declared"], files=report["files"],
                    diagnostics=issues, ok=not any(i["kind"].endswith("Error") for i in issues))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("package", type=Path)
    parser.add_argument("--profile", choices=sdk.PROFILE_LABELS, required=True)
    checker = parser.add_mutually_exclusive_group(required=True)
    checker.add_argument("--analyzer", help="trusted local luau-analyze program for main.luau")
    checker.add_argument("--luac", help="trusted local luac 5.4 compiler for main.lua")
    options = parser.parse_args()
    try:
        if options.luac is not None:
            result = check_lua(options.package, options.profile, options.luac)
        else:
            result = check(options.package, options.profile, options.analyzer)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        result = dict(ok=False, profile=options.profile, evidence="static-only", errors=[str(exc)])
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return int(not result["ok"])


if __name__ == "__main__":
    raise SystemExit(main())
