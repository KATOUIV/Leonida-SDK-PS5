"""Generate completion surfaces. These files supply types only, never implementations."""
import json

def order(types):
    emitted = set()
    def visit(name):
        if name in emitted or name not in types:
            return
        emitted.add(name)
        definition = types[name]
        for t in (definition.get("fields") or definition.get("params") or {}).values():
            yield from visit(t.removesuffix("?").removesuffix("[]"))
        yield name, definition
    for name in types:
        yield from visit(name)

def luau(data, target=None, *, analyzer=False):
    def render(t):
        if t.endswith("?"):
            return render(t[:-1])+"?"
        if t.endswith("[]"):
            return "{"+render(t[:-2])+"}"
        if t.startswith("Task<"):
            return "Task<"+render(t[5:-1])+">"
        return {"integer":"number","void":"nil"}.get(t,t)
    def params(fields):
        return ", ".join(f"{n}: {render(t)}" for n,t in fields.items())
    out = ["--!strict","-- Generated Luau type module. Proposed only. No runtime functions."]
    if target:
        out.append("-- "+target)
    for name,spec in order(data["types"]):
        kind = spec["kind"]
        if kind == "enum":
            body = " | ".join(json.dumps(s) for s in spec["values"])
        elif kind == "record":
            body = "{ "+params(spec["fields"])+" }"
        elif kind == "callback":
            body = "("+params(spec["params"])+") -> ()"
        elif kind == "json":
            body = "string | number | boolean | {Json} | {[string]: Json}"
        elif name == "Task":
            name, body = "Task<T>", '{ __kind: "Task", __result: T? }'
        else:
            body = '{ __kind: "'+name+'" }'
        out += ["-- "+spec["doc"], "export type "+name+" = "+body]
    for module in data["modules"]:
        out.append(f"export type {module}API = {{")
        for op in data["operations"].values():
            if op["module"] != module:
                continue
            result = render(op["returns"])
            if result != "nil" and not result.endswith("?"):
                result += "?"
            generic = "<T>" if module == "Task" else ""
            out += ["    -- "+op["doc"], "    -- "+", ".join(op["phases"])+" / "+(", ".join(op["permissions"]) or "baseline"),
                    "    "+op["name"]+": "+generic+"("+params(op["params"])+") -> ("+result+", Error?),"]
        out.append("}")
    # Temporary analyzer modules supply a typed return for the actual host import.
    # Editor declarations remain type-only when loaded as scratch files.
    result = "return ({} :: any) :: SDK" if analyzer else "return {}"
    out += ["export type SDK = {"]+[f"    {m}: {m}API," for m in data["modules"]]+["}",result]
    return "\n".join(out)

def luals(data, target=None):
    def render(t):
        if t.endswith("?"):
            return render(t[:-1])+"?"
        if t.endswith("[]"):
            return render(t[:-2])+"[]"
        if t.startswith("Task<"):
            return "Leonida.Task<"+render(t[5:-1])+">"
        return "Leonida."+t if t in data["types"] else t
    out = ['---@meta "@leonida/sdk"','-- Generated LuaLS declarations. Proposed only. Never package this file.']
    if target:
        out.append("-- "+target)
    for name,spec in order(data["types"]):
        kind = spec["kind"]
        out += ["", "---"+spec["doc"]]
        full = "Leonida."+name
        if kind == "enum":
            out += ["---@alias "+full+" "+"|".join(json.dumps(s) for s in spec["values"])]
        elif kind == "json":
            out += ["---@alias Leonida.Json string|number|boolean|Leonida.Json[]|table<string, Leonida.Json>"]
        elif kind == "callback":
            fields = ", ".join(k+": "+render(t) for k,t in spec["params"].items())
            out += [f"---@alias {full} fun({fields})"]
        else:
            out += ["---@class "+full+("<T>" if name=="Task" else "")]
            for field, t in spec.get("fields",{}).items():
                out.append("---@field "+field+("?" if t.endswith("?") else "")+" "+render(t.removesuffix("?")))
    out += ["","---@class Leonida.API"]+[f"---@field {m} Leonida.{m}API" for m in data["modules"]]+["local L = {}"]
    for module,doc in data["modules"].items():
        out += ["","---"+doc, f"---@class Leonida.{module}API",f"L.{module} = {{}}"]
        for op in data["operations"].values():
            if op["module"] != module:
                continue
            out += ["","---"+op["doc"],"---"+", ".join(op["phases"])+" / "+(", ".join(op["permissions"]) or "baseline")]
            if module=="Task":
                out.append("---@generic T")
            for key, t in op["params"].items():
                out.append("---@param "+key+("?" if t.endswith("?") else "")+" "+render(t.removesuffix("?")))
            value = "nil" if op["returns"]=="void" else render(op["returns"].removesuffix("?"))+"?"
            out += ["---@return "+value+" value","---@return Leonida.Error? err",
                    f"function L.{module}.{op['name']}("+", ".join(op["params"])+") end"]
    return "\n".join(out+["","return L"])
