"""One local workflow for the reviewed SDK sources and in-tree examples."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--trusted", action="store_true", required=True,
                        help="I reviewed and trust the runtime, tests, examples and interpreters")
    parser.add_argument("--lua", required=True, help="Lua 5.4 interpreter")
    parser.add_argument("--luau", required=True, help="Luau interpreter")
    options = parser.parse_args()
    steps = [["tools/check.py"],
             ["tools/verify_projects.py","--trusted","--lua",options.lua,"--luau",options.luau]]
    for language, interpreter in (("lua",options.lua),("luau",options.luau)):
        cli = ["--interpreter",interpreter]
        steps.extend([
            ["tools/runtime_tests.py",language,*cli],
            ["tests/test_simulate.py","--trusted","--language",language,*cli],
            ["tests/probe.py",language,*cli],
        ])
    steps.append(["tools/verify_examples.py","--trusted","--lua",options.lua,"--luau",options.luau])
    steps.append(["tools/verify_sessions.py","--trusted","--lua",options.lua,"--luau",options.luau])
    for step in steps:
        print("+", *step, flush=True)
        status = subprocess.run([sys.executable,"-B",*step],cwd=ROOT,timeout=120)
        if status.returncode:
            return status.returncode
    print("Both interpreter suites and all reviewed example scenarios passed offline.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
