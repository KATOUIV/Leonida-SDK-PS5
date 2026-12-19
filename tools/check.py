"""Run the offline contract workflow without executing mod code or changing outputs."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def main():
    packages = sorted(str(p.parent.relative_to(ROOT)) for p in (ROOT/"examples").glob("*/manifest.json"))
    for args in [
        ["tools/registry.py"],
        ["tools/build.py","--check"],
        ["tools/sdk.py","check",*packages],
        ["-m","unittest","discover","-s","tests","-q"]
    ]:
        print("+ python3", *args, flush=True)
        status = subprocess.run([sys.executable, "-B", *args], cwd=ROOT, check=False)
        if status.returncode:
            return status.returncode
    print("Offline contract checks passed. No mod code ran.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
