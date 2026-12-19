"""Optional test of the trusted, checked-in samples with a locally installed Lua or Luau CLI."""
import argparse
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def source(luau):
    functions=[]
    for name in ["waypoint","settings"] + (["speedometer"] if luau else []):
        ext = "luau" if name == "speedometer" else "lua"
        text = (ROOT / "examples" / name / ("main."+ext)).read_text(encoding="utf-8")
        functions.append(f"local function {name}(require, host)\n"
                         "host.Color = {rgba = function() return {} end}\n"+text+"\nend")
    speed = (ROOT/"tests/behaviour_luau.inc").read_text(encoding="utf-8") if luau else ""
    template = (ROOT/"tests/behaviour.lua").read_text(encoding="utf-8")
    return template.replace("-- EXAMPLE_FUNCTIONS","\n".join(functions)).replace("-- SPEED_PROBE",speed)

if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("language",choices=["lua","luau"])
    cli.add_argument("--interpreter",help="Path to a trusted local interpreter")
    args=cli.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/("examples."+args.language)
        path.write_text(source(args.language=="luau"),encoding="utf-8")
        subprocess.run([args.interpreter or args.language,str(path)],check=True)
