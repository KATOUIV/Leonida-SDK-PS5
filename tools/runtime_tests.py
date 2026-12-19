"""Run reviewed in-tree runtime probes in a fresh interpreter per test suite."""
from pathlib import Path
import argparse
import subprocess
import tempfile
from registry import ROOT, read_registry
from simulate import lua, configuration, chunk
from sdk import host_profile, STATUS_PROFILES, NOTICES_PROFILES

def suite(test, language):
    data = read_registry()
    target = {"motion":"motion-v1", "panel":"canvas-v4", "status":"status-v1",
              "controls":"controls-v1","analog":"analog-v1","paths":"canvas-v5","rider":"rider-v1",
              "ranges":"symbols-v1","game_symbols":"symbols-v1","rotation":"canvas-v6",
              "pursuit":"pursuit-v1","pursuit_host":"pursuit-v1",
              "clock":"clock-v1","clock_host":"clock-v1",
              "notices":"notices-v1","notice_draw":"notices-v1","loops":"notices-v1"}.get(test.stem)
    cfg = configuration(data, host_profile(data, target) if target else None)
    parts = ["local base="+lua(cfg), "local create="+chunk("core.lua"),"local installers={}"]
    for file in ("graphics.lua","sim_world.lua","story.lua","gameplay.lua"):
        if (ROOT/"runtime"/file).is_file():
            parts.append("installers[#installers+1]="+chunk(file))
    if test.stem in ("storage","settings"):
        parts.append("base.codec="+chunk("storage.lua"))
    if "catalog" in cfg:
        parts.append("base.motion="+chunk("motion.lua")+"(base.catalog)")
    if target in STATUS_PROFILES:
        parts.append("base.installStatus="+chunk("status.lua"))
    if target in NOTICES_PROFILES:
        parts.append("base.installNotices="+chunk("notices.lua"))
        if test.stem == "notice_draw":
            parts.append("base.noticeDraw="+chunk("notice_draw.lua"))
    extra = ""
    if test.stem == "pursuit_host":
        extra = ","+chunk("pursuit_host.lua")
    if test.stem == "ranges":
        cases = []
        for key, op in data["operations"].items():
            for param,(lo,hi) in op["ranges"].items():
                slot = list(op["params"]).index(param)+1
                delta = 1 if op["params"][param].startswith("integer") else 0.001
                values = [(lo,True),(lo-delta,False)]
                if hi is not None:
                    values.extend([(hi,True),(hi+delta,False)])
                for value,valid in values:
                    cases.append(dict(name=key,slot=slot,value=value,valid=valid))
        extra = ","+lua(cases)
    parts.extend([
        "local function new(grants, overrides)",
        "  local config={id='org.example.test',language='"+language+"', grants=grants or {},"
        "manifest={permissions=grants or {}}, assets={}, store={}, simulated=true}",
        "  for k,v in pairs(base) do config[k]=v end",
        "  for k,v in pairs(overrides or {}) do config[k]=v end",
        "  return create(config,installers)",
        "end",
        "local test=(function()\n"+test.read_text(encoding="utf-8")+"\nend)()",
        "test(new"+extra+")"])
    return "\n".join(parts)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("language",choices=["lua","luau"])
    parser.add_argument("suites",nargs="*",help="Names under tests/runtime, without .lua")
    parser.add_argument("--interpreter",help="CLI binary for the selected language")
    args = parser.parse_args()
    tests = {p.stem:p for p in (ROOT/"tests/runtime").glob("*.lua")}
    if not tests or set(args.suites)-set(tests):
        parser.error("Choose at least one valid suite from "+", ".join(sorted(tests)))
    with tempfile.TemporaryDirectory() as temp:
        for name in args.suites or sorted(tests):
            path = Path(temp)/(name+"."+args.language)
            path.write_text(suite(tests[name],args.language),encoding="utf-8")
            result = subprocess.run([args.interpreter or args.language,str(path)],timeout=15)
            if result.returncode:
                raise SystemExit(f"{name} failed ({args.language})")
            print(f"{name} passed ({args.language})")
if __name__=="__main__":
    main()
