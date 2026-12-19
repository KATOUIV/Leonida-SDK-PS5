"""Build editor declarations and machine-readable references from one filtered API."""

from source_project import write_new_directory
from types_gen import luals, luau


def _support(operations, requested):
    """Include lifecycle and resource helpers for a small reference excerpt."""
    names = set(requested)
    support = {"SDK.has", "SDK.supports"}
    for key in requested:
        op = operations[key]
        if op["returns"].startswith("Task<") or key.startswith("Task."):
            support.update(("Task.status", "Task.result", "Task.cancel"))
        if "Lease" in op["returns"] or "Lease" in op["params"].values():
            support.update(("Lease.active", "Lease.release"))
    for key in names | (support & operations.keys()):
        if key in ("SDK.has", "SDK.supports") and key not in names:
            continue
        for phase in operations[key]["phases"]:
            support.add("Events.on" + phase.capitalize())
    return names | (support & operations.keys())


def select(reference, profile, declared, requested, explain):
    """Filter before computing the transitive type closure. Always keep the second return."""
    allowed = set(profile["permissions"] if declared is None else declared)
    candidates = {key: op for key, op in reference["operations"].items()
                  if allowed.issuperset(op["permissions"])}
    for key in requested:
        op = reference["operations"].get(key)
        if op is None:
            raise ValueError(f"{key} is unavailable on {profile['name']}")
        missing = sorted(set(op["permissions"]) - allowed)
        if missing:
            raise ValueError(f"{key} needs undeclared permission(s) " + ", ".join(missing))
    keys = _support(candidates, requested) if requested else set(candidates)
    operations = {key: candidates[key] for key in sorted(keys)}
    modules = {op["module"] for op in operations.values()}
    types = {"Error", "ErrorCode"}
    for key in operations:
        types.update(explain(reference, key)["types"])
    return dict(reference, operations=operations,
                modules={k:v for k,v in reference["modules"].items() if k in modules},
                types={k:v for k,v in reference["types"].items() if k in types})


def declarations(data, profile, declared, destination):
    # Even without --package, generated files must never go into a mod.
    resolved = destination.resolve()
    if any((parent/"manifest.json").is_file() and any((parent/f).is_file()
           for f in ("main.lua","main.luau")) for parent in resolved.parents):
        raise ValueError("choose a new editor directory outside the package")
    label = profile["name"] + " / experimental / " + (
        "profile permissions" if declared is None else "manifest permissions")
    files = {"leonida.d.lua": (luals(data, label)+"\n").encode("utf-8"),
             "leonida.luau": (luau(data, label)+"\n").encode("utf-8")}
    write_new_directory(destination, files)
    return dict(directory=str(destination), files=sorted(files), modules=len(data["modules"]),
                operations=len(data["operations"]), types=len(data["types"]))


def context(data, profile, requested):
    """Provide only contract data. No package source, author, paths or manifest text."""
    contract = data["profile"]
    operations = data["operations"]
    phases, permissions, errors = set(), set(), set(contract["implicitErrors"])
    for op in operations.values():
        phases.update(op["phases"])
        permissions.update(op["permissions"])
        errors.update(op["errors"])
    result = {
        "format": "leonida-context-v1",
        "sdk": contract["version"], "runtime": contract["runtime"],
        "status": profile["status"], "liveVerified": profile["liveVerified"],
        "mode": contract["mode"], "languages": contract["languages"], "import": contract["import"],
        "rules": [
            'Use local L = require("@leonida/sdk") and dot calls. Register handlers during startup.',
            "Check operation support and current grants separately. Declarations never grant permission.",
            "Check the second return for Error before interpreting nil, false or zero.",
            "Use the listed phases. Draw callbacks cannot change gameplay or store settings.",
            "Keep task handles across ticks, consume each terminal result once and release owned leases.",
        ],
        "limits": profile["limits"],
        "sourceLimits": {k:v for k,v in contract["limits"]["package"].items() if not k.startswith("asset")},
        "requested": sorted(set(requested)),
        "helpers": sorted(operations.keys() - set(requested)) if requested else [],
        "phases": {k:v for k,v in contract["phases"].items() if k in phases},
        "permissions": {k:data["capabilities"][k] for k in sorted(permissions)},
        "implicitErrors": contract["implicitErrors"],
        "errors": {k:contract["errors"][k] for k in sorted(errors)},
        "operations": {k:{field:op[field] for field in
                       ("signature","params","ranges","returns","doc","permissions","phases","errors")}
                       for k,op in operations.items()},
        "types": data["types"],
    }
    return result
