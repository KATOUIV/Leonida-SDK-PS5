"""Static checks for profile-specific editor declarations. No mod code is run."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import sdk

FILES = ("leonida.d.lua", "leonida.luau")


class EditorProfiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sdk.read_registry()

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def cli(self, *args, success=True):
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "tools/sdk.py"), "types", *map(str, args)],
            cwd=self.root, stdin=subprocess.DEVNULL, capture_output=True,
            text=True, encoding="utf-8", timeout=15, check=False)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(proc.returncode == 0, success, (args, proc.stdout, proc.stderr))
        if success:
            return json.loads(proc.stdout)

    def check_declarations(self, profile, dest, permissions=None):
        target = sdk.host_profile(self.data, profile)
        operations = sdk.profile_reference(self.data, target)["operations"]
        args = ["--profile", profile, "--out", dest]
        if permissions is not None:
            args.extend(["--package", self.root / "sample"])
            operations = {key: op for key, op in operations.items()
                          if set(op["permissions"]) <= set(permissions)}
        report = self.cli(*args)
        self.assertEqual(report["profile"], profile)
        self.assertIs(type(report["operations"]), int)
        self.assertEqual(report["operations"], len(operations))
        self.assertIsInstance(report["files"], list)
        self.assertCountEqual(report["files"], FILES)
        self.assertCountEqual([p.name for p in dest.iterdir()], FILES)
        lua, luau = [(dest / name).read_text(encoding="utf-8") for name in FILES]

        # Verify the exported SDK tables as well as the module definitions.
        modules = {op["module"] for op in operations.values()}
        self.assertCountEqual(re.findall(r"^---@class Leonida\.(\w+)API$", lua, re.M), modules)
        self.assertCountEqual(re.findall(r"^L\.(\w+) = \{\}$", lua, re.M), modules)
        lua_fields = lua.split("---@class Leonida.API\n", 1)[-1].split("local L = {}", 1)[0]
        self.assertCountEqual(lua_fields.splitlines(), [f"---@field {m} Leonida.{m}API" for m in modules])
        blocks = re.findall(r"^export type (\w+)API = \{\n(.*?)^\}$", luau, re.M | re.S)
        self.assertCountEqual([module for module, _ in blocks], modules)
        luau_fields = luau.split("export type SDK = {\n", 1)[-1].split("}", 1)[0]
        self.assertCountEqual(luau_fields.splitlines(), [f"    {m}: {m}API," for m in modules])

        # Count every member independently so a missing comment cannot hide an extra call.
        self.assertCountEqual(re.findall(r"^function L\.(\w+\.\w+)\(", lua, re.M), operations.keys())
        members = [module + "." + name for module, body in blocks
                   for name in re.findall(r"^    (\w+):", body, re.M)]
        self.assertCountEqual(members, operations.keys())
        bodies = dict(blocks)
        for key, op in operations.items():
            access = ", ".join(op["phases"]) + " / " + (", ".join(op["permissions"]) or "baseline")
            params = ", ".join(op["params"])
            comment = f"---{op['doc']}\n---{access}\n"
            declaration = f"function L.{key}({params}) end"
            pattern = re.escape(comment) + r"(?:---@.*\n)*" + re.escape(declaration)
            self.assertIsNotNone(re.search(pattern, lua), f"LuaLS declaration mismatch for {key}")
            generic = "<T>" if op["module"] == "Task" else ""
            prefix = f"    -- {op['doc']}\n    -- {access}\n    {op['name']}: {generic}("
            self.assertIn(prefix, bodies[op["module"]], key)
        return operations

    def test_every_profile(self):
        for profile in sdk.PROFILE_LABELS:
            with self.subTest(profile=profile):
                self.check_declarations(profile, self.root / profile)

    def package(self, permissions, source="-- No calls. Completion uses declared permissions.\n"):
        folder = self.root / "sample"
        folder.mkdir(exist_ok=True)
        manifest = dict(id="org.example.editor", name="Editor", author="Team", version="0.1.0",
                        sdk="0.1.0", entry="main.lua", permissions=permissions)
        (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (folder / "main.lua").write_text(source, encoding="utf-8")
        return folder

    def test_declared_permissions_and_focus(self):
        for permissions in ([], ["input.read"], ["input.read", "input.focus"]):
            with self.subTest(permissions=permissions):
                self.package(permissions)
                ops = self.check_declarations("rider-v1", self.root / f"types {len(permissions)}", permissions)
                self.assertIn("SDK.version", ops)
                self.assertEqual("Input.stick" in ops, "input.read" in permissions)
                self.assertEqual("Input.focus" in ops, len(permissions) == 2)

    def test_notice_permissions(self):
        for permissions in ([], ["graphics.draw"], ["graphics.draw", "hud.notify"]):
            with self.subTest(permissions=permissions):
                self.package(permissions)
                ops = self.check_declarations("notices-v1", self.root / f"notice-{len(permissions)}", permissions)
                for name in ("HUD.notify", "HUD.prompt", "HUD.updatePrompt"):
                    self.assertEqual(name in ops, len(permissions) == 2)

    def test_package_must_pass_profile_inspection(self):
        cases = [
            ("notices-v1", ["hud.notify"], "-- Missing graphics.draw"),
            ("rider-v1", ["input.focus"], "-- Missing input.read"),
            ("rider-v1", [], 'require("./scripts/missing")'),
            ("rider-v1", [], "L.Player.seat()"),
            ("canvas-v5", ["player.read"], "L.Player.seat()"),
        ]
        for profile, permissions, source in cases:
            with self.subTest(profile=profile, permissions=permissions, source=source):
                folder = self.package(permissions, source)
                dest = self.root / "types"
                self.cli("--profile", profile, "--package", folder, "--out", dest, success=False)
                self.assertFalse(dest.exists())

    def test_requires_profile_and_new_directory(self):
        dest = self.root / "types"
        self.cli("--out", dest, success=False)
        self.assertFalse(dest.exists())
        dest.mkdir()
        args = ("--profile", "rider-v1", "--out", dest)
        self.cli(*args, success=False)
        self.assertEqual(list(dest.iterdir()), [])
        saved = {name: ("keep " + name).encode() for name in FILES}
        for name, contents in saved.items():
            (dest / name).write_bytes(contents)
        self.cli(*args, success=False)
        self.assertEqual({p.name: p.read_bytes() for p in dest.iterdir()}, saved)
