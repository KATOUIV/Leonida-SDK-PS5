"""Parse the public contract without importing plug-ins or running mod code."""
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILTINS = {"boolean", "number", "integer", "string"}
KEYWORDS = set("and break do else elseif end false for function goto if in local nil not or repeat return then true until while".split())
TYPE_NAME = r"[A-Z][A-Za-z0-9]*"
MEMBER = r"[a-z][A-Za-z0-9]*"
CAP = r"[a-z][a-z0-9]*(?:\.[a-z][a-z0-9]*)+"

def check(valid, message):
    if not valid:
        raise ValueError(message)

def unique(items):
    result = {}
    for key, value in items:
        check(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result

def load(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)

def words(value, allowed, where):
    parts = value.split("|")
    check(len(parts) == len(set(parts)) and set(parts) <= set(allowed), f"{where}: unknown or repeated value {value}")
    return parts

def valid_type(raw, types, where, *, result=False, generic=False):
    check(isinstance(raw, str), f"{where}: expected type string")
    if result and raw == "void":
        return
    name = raw.removesuffix("?")
    if name.startswith("Task<") and name.endswith(">"):
        name = name[5:-1]
    elif name.endswith("[]"):
        name = name[:-2]
    choices = (set(types) - {"Task"}) | BUILTINS
    if generic:
        choices.add("T")
    check(name in choices, f"{where}: invalid type {raw}")

def signature(text, module, types):
    match = re.fullmatch(r"("+MEMBER+r")\(([^()]*)\) -> (\S+)", text)
    check(match, f"{module}: bad signature {text}")
    name, args, result = match.groups()
    check(name not in KEYWORDS, f"{module}: reserved function name {name}")
    path = module + "." + name
    params, optional = {}, False
    for part in args.split(",") if args else ():
        key, sep, value = part.strip().partition(":")
        value = value.strip()
        check(sep and re.fullmatch(MEMBER, key) and key not in KEYWORDS and key not in params,
              f"{path}: invalid or repeated parameter {key}")
        valid_type(value, types, path, generic=module == "Task")
        check(not optional or value.endswith("?"), f"{path}: required parameter follows optional")
        optional = value.endswith("?")
        params[key] = value
    valid_type(result, types, path, result=True, generic=module == "Task")
    return name, params, result

def validate_types(types):
    graph = {}
    for name, info in types.items():
        check(re.fullmatch(TYPE_NAME, name) and name != "T", f"invalid type name {name}")
        kind = info["kind"]
        check(kind in ("record","enum","handle","callback","json") and info["doc"].strip(), f"{name}: type definition")
        extras = {"record":"fields", "callback":"params", "enum":"values"}
        check(set(info) == ({"kind","doc",extras[kind]} if kind in extras else {"kind","doc"}), f"{name}: unexpected fields")
        if kind == "enum":
            values = info["values"]
            check(isinstance(values, list) and values and len(set(values)) == len(values)
                  and all(isinstance(v, str) and v for v in values), f"{name}: empty or duplicate enum")
        if kind in ("record", "callback"):
            fields = info[extras[kind]]
            check(isinstance(fields, dict) and (fields or kind == "callback"), f"{name}: missing fields")
            graph[name] = set()
            for field, t in fields.items():
                check(re.fullmatch(MEMBER, field) and field not in KEYWORDS, f"{name}: invalid field {field}")
                valid_type(t, types, name + "." + field)
                graph[name].add(t.removesuffix("?").removesuffix("[]"))
    done = set()
    def visit(name, chain):
        if name in done:
            return
        check(name not in chain, "cyclic type: " + " -> ".join(chain + [name]))
        for target in graph.get(name, ()):
            visit(target, chain + [name])
        done.add(name)
    for name in graph:
        visit(name, [])

def validate_ranges(operations, ranges):
    """Validate inclusive scalar limits. Missing maxima are represented by null."""
    check(isinstance(ranges, dict), "expected an argument range map")
    for key, fields in ranges.items():
        check(key in operations, f"unknown operation in argument ranges: {key}")
        check(isinstance(fields,dict) and fields, f"{key}: expected a nonempty argument range map")
        for field, bounds in fields.items():
            kind = operations[key]["params"].get(field,"").removesuffix("?")
            label = f"{key}.{field}: invalid argument range"
            check(kind in ("number","integer"), label)
            check(isinstance(bounds,list) and len(bounds)==2 and bounds[0] is not None, label)
            for value in bounds:
                if value is not None:
                    check((type(value) is int and abs(value)<=9007199254740991)
                          or (kind=="number" and type(value) is float and math.isfinite(value)), label)
            check(bounds[1] is None or bounds[0] <= bounds[1], label)


def read_registry(directory=ROOT / "spec"):
    profile = load(directory / "profile.json")
    check(profile["status"] == "proposed" and profile["runtime"] == "not-shipped",
          "A runtime release requires a separate reviewed profile")
    check(set(profile["implicitErrors"]) <= set(profile["errors"]), "unknown implicit error")
    for group in profile["limits"].values():
        check(all(type(v) is int and v > 0 for v in group.values()), "invalid quota")
    caps, types, modules = {}, {}, {}
    sources = {}
    for file in sorted((directory / "modules").glob("*.json")):
        domain = load(file)
        check(set(domain) == {"capabilities","types","modules"}, f"{file.name}: unknown root fields")
        for group, dest in [("capabilities",caps),("types",types),("modules",modules)]:
            for k, v in domain[group].items():
                check(k not in dest, f"duplicate {group} entry: {k}")
                dest[k] = v
                if group == "modules":
                    sources[k] = file.name
    validate_types(types)
    check(set(types["ErrorCode"]["values"]) == set(profile["errors"]), "ErrorCode drift")
    for cap, doc in caps.items():
        check(re.fullmatch(CAP, cap) and doc.strip(), f"bad capability {cap}")
    ops, docs = {}, {}
    for module, data in sorted(modules.items()):
        check(re.fullmatch(TYPE_NAME, module) and data["doc"].strip() and data["functions"], f"{module}: empty or invalid")
        check(set(data) == {"doc","functions"}, f"{module}: unexpected keys")
        docs[module] = data["doc"]
        for item in data["functions"]:
            check(isinstance(item, list) and len(item)==5 and all(isinstance(x,str) for x in item), f"{module}: invalid row")
            sig, permission, phases, doc, errors = item
            name, params, result = signature(sig, module, types)
            path = module + "." + name
            check(path not in ops and doc.strip(), f"{path}: duplicate or missing description")
            check(permission == "-" or permission in caps, f"{path}: unknown permission {permission}")
            phase_list = words(phases,profile["phases"],path)
            declared = [] if errors == "-" else words(errors,profile["errors"],path)
            if result.startswith("Task<"):
                check(not set(phase_list) & {"stop","draw"}, f"{path}: task creation in draw/stop")
            required = ([] if permission == "-" else [permission]) + profile["alsoRequires"].get(path,[])
            check(set(required) <= set(caps) and len(set(required)) == len(required), f"{path}: invalid permission list")
            ops[path] = dict(permissions=required, module=module, name=name, signature=sig, params=params, returns=result,
                             capability=None if permission=="-" else permission, phases=phase_list,
                             errors=declared, doc=doc, status=profile["status"], source=sources[module])
    check(set(profile["alsoRequires"]) <= set(ops), "unknown operation in alsoRequires")
    ranges = load(directory / "argument-ranges.json")
    validate_ranges(ops, ranges)
    for name, op in ops.items():
        op["ranges"] = ranges.get(name,{})
    return dict(profile=profile, capabilities=dict(sorted(caps.items())), types=dict(sorted(types.items())),
                modules=docs, operations=dict(sorted(ops.items())))

if __name__ == "__main__":
    data = read_registry()
    print(len(data["modules"]), "modules,", len(data["operations"]), "operations")
