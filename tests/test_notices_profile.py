"""Static Notices v1 checks. No plugin code is executed."""
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import authoring
import build
import lua_contract
import native_guides
import sdk
import simulate
import verify_editors

ADDED = ("HUD.notify", "HUD.prompt", "HUD.updatePrompt")
REQUIRED = ["hud.notify", "graphics.draw"]


class NoticesProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sdk.read_registry()
        cls.base = sdk.clock_profile(cls.data)
        cls.target = sdk.notices_profile(cls.data)
        cls.ref = sdk.profile_reference(cls.data, cls.target)

    def test_exact_extension(self):
        p = self.target
        self.assertEqual(len(sdk.PROFILE_LABELS), 20)
        self.assertEqual(sdk.NOTICES_PROFILES, ("notices-v1", "textures-v1", "symbols-v1"))
        self.assertEqual(sdk.PROFILE_LABELS[p["name"]], "Notices v1")
        self.assertEqual(p["status"], "experimental")
        self.assertIs(p["liveVerified"], False)
        self.assertEqual(p["operations"], sorted([*self.base["operations"], *ADDED]))
        self.assertEqual(p["permissions"], sorted(self.base["permissions"] + ["hud.notify"]))
        self.assertEqual((len(p["operations"]), len(p["permissions"])), (113, 18))
        self.assertEqual(p["limits"], self.base["limits"])
        self.assertEqual(p["alsoRequires"], {op: ["graphics.draw"] for op in ADDED})
        self.assertEqual(p["ranges"], {"World.advance": {"seconds": [1, 86400]},
                                       "HUD.notify": {"durationMs": [1000, 8000]}})
        self.assertNotIn("player.wanted", p["permissions"])
        for name in sdk.PROFILE_LABELS:
            if name not in ("notices-v1", "textures-v1", "symbols-v1"):
                previous = sdk.host_profile(self.data, name)
                self.assertTrue(set(ADDED).isdisjoint(previous["operations"]))
                self.assertNotIn("hud.notify", previous["permissions"])

    def test_reject_drift(self):
        for change in (
            dict(operations=self.base["operations"]),
            dict(operations=sorted(self.target["operations"] + ["HUD.hide"])),
            dict(permissions=self.base["permissions"]),
            dict(limits=dict(self.target["limits"], drawCommands=73)), dict(liveVerified=True),
            dict(alsoRequires={}), dict(alsoRequires={"HUD.notify": ["graphics.draw"]}),
            dict(ranges=self.base["ranges"]),
            dict(ranges={"HUD.notify": {"durationMs": [1000, 8000]}}),
            dict(ranges={**self.base["ranges"], "HUD.notify": {"durationMs": [0, 8000]}}),
            dict(ranges={**self.base["ranges"], "HUD.notify": {"durationMs": [1000, 8001]}}),
        ):
            def load(path):
                return dict(self.target, **change) if path.stem == "notices-v1" else json.loads(path.read_text())
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=load), self.assertRaises(ValueError):
                sdk.notices_profile(self.data)

    def test_configuration(self):
        base = simulate.configuration(self.data, self.base)
        cfg = simulate.configuration(self.data, self.target)
        self.assertEqual(cfg["hostProfile"], "notices-v1")
        self.assertIs(cfg["advanceClock"], True)
        self.assertFalse(cfg.get("pursuit"))
        for key in ("limits", "types", "catalog", "aliases"):
            self.assertEqual(cfg[key], base[key], key)
        self.assertEqual(len(cfg["aliases"]), 31)
        inherited = dict(cfg["registry"])
        for name in ADDED:
            self.assertEqual(inherited.pop(name)["permissions"], REQUIRED)
        self.assertEqual(inherited, base["registry"])
        draft = simulate.configuration(self.data)
        for name in ADDED:
            self.assertEqual(draft["registry"][name]["permissions"], ["hud.notify"])

    def test_reference_and_context(self):
        for name in ADDED:
            op = sdk.explain(self.ref, name)
            self.assertEqual(op["permissions"], REQUIRED)
            self.assertEqual(op["phases"], ["tick"])
            self.assertEqual(set(op["grants"]), set(REQUIRED))
            self.assertEqual(self.data["operations"][name]["permissions"], ["hud.notify"])
            for word in ("hud.notify", "graphics.draw", "control", "~", "<", ">", "shared HUD"):
                self.assertIn(word, op["doc"])
            for grant in REQUIRED:
                allowed = set(REQUIRED) - {grant}
                with self.assertRaisesRegex(ValueError, grant):
                    authoring.select(self.ref, self.target, allowed, [name], sdk.explain)
                self.assertEqual(sdk.check_source(f"L.{name}()", self.ref, allowed),
                                 [f"1: {name} requires {grant}"])
        selected = authoring.select(self.ref, self.target, REQUIRED, ADDED, sdk.explain)
        context = authoring.context(selected, self.target, ADDED)
        self.assertEqual(set(context["permissions"]), set(REQUIRED))
        self.assertTrue({"Events.onTick", "Lease.release", "Task.result"} <= set(context["helpers"]))
        self.assertEqual(context["operations"]["HUD.notify"]["ranges"], {"durationMs": [1000, 8000]})
        self.assertEqual(self.data["operations"]["HUD.notify"]["ranges"], {})

    def test_lua_contract(self):
        for arg in ("1000", "8000", "nil", "duration", "999", "8001", "1234.5", "false"):
            with self.subTest(duration=arg):
                source = f'L.Events.onTick(function() L.HUD.notify("Ready", "info", {arg}) end)'
                issues = lua_contract.check(source, self.ref)
                valid = arg in ("1000", "8000", "nil", "duration")
                self.assertEqual([row["kind"] for row in issues], [] if valid else ["ArgumentError"])
        for call in ('notify("Ok")', 'prompt("Ok")', 'updatePrompt(lease, "Ok")'):
            issues = lua_contract.check(f"L.Events.onDraw(function() L.HUD.{call} end)", self.ref)
            self.assertEqual([row["kind"] for row in issues], ["PhaseError"])

    def test_message_literals(self):
        for name in ADDED:
            prefix = "lease, " if name == "HUD.updatePrompt" else ""
            limit = 160 if name == "HUD.notify" else 96
            for value in ("", "  ", r"line\nbreak", r"\t", "\u00a0\u200b", "A\tB", "x\x7f", "x\u202e", "~g~", "<", ">", "é"*(limit+1)):
                with self.subTest(name=name, text=value):
                    source = f'-- example\nL.{name}({prefix}"{value}")'
                    errors = sdk.check_source(source, self.ref, REQUIRED)
                    self.assertEqual(len(errors), 1)
                    self.assertTrue(errors[0].startswith(f"2: {name} "))
                    self.assertEqual(sdk.check_source(source, self.data, ["hud.notify"]), [])
            for expr in ('"  " .. suffix', "message", r'"literal\\n"', '"Ready"', "'" + "é"*limit + "'"):
                self.assertEqual(sdk.check_source(f"L.{name}({prefix}{expr})", self.ref, REQUIRED), [])
        source = """-- L.HUD.notify("<")
        local ignored = [[L.HUD.prompt("~")]]
        local other = 'L.HUD.updatePrompt(lease, "")'
        other.L.HUD.notify(">")
        """
        self.assertEqual(sdk.check_source(source, self.ref, REQUIRED), [])

    def test_package_checks_and_inspection(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            entry = folder / "main.lua"
            manifest = folder / "manifest.json"
            def write(permissions, source):
                manifest.write_text(json.dumps(dict(id="org.example.notice", name="Notice", author="SDK",
                    sdk="0.1.0", version="0.1.0", entry="main.lua", permissions=permissions)))
                entry.write_text(source)
            write(["hud.notify"], "-- No calls")
            expected = ["hud.notify requires graphics.draw"]
            self.assertEqual(sdk.check_package(folder, self.data, self.target), expected)
            self.assertEqual(sdk.inspect_package(folder, self.data)["profiles"]["notices-v1"], expected)
            self.assertEqual(sdk.check_package(folder, self.data), [])
            for grant in REQUIRED:
                write([p for p in REQUIRED if p != grant], 'L.HUD.notify("Ready")')
                diagnostic = f"main.lua:1: HUD.notify requires {grant}"
                self.assertIn(diagnostic, sdk.check_package(folder, self.data, self.target))
                report = sdk.inspect_package(folder, self.data, self.target)
                self.assertIn(diagnostic, report["errors"])
                self.assertEqual(report["permissions"]["missing"], [grant])
            write(REQUIRED, 'L.HUD.prompt("Ready")')
            report = sdk.inspect_package(folder, self.data, self.target)
            self.assertEqual(report["errors"], [])
            self.assertEqual(report["permissions"]["observed"], sorted(REQUIRED))
            write(REQUIRED, 'L.HUD.prompt("~")')
            errors = sdk.check_package(folder, self.data, self.target)
            self.assertTrue(errors)
            self.assertEqual(sdk.inspect_package(folder, self.data, self.target)["errors"], errors)
            generic = sdk.inspect_package(folder, self.data)
            self.assertEqual(generic["errors"], [])
            self.assertEqual(generic["profiles"]["notices-v1"], errors)

    def test_matrix_and_migration(self):
        markdown, raw = build.compatibility(self.data)
        self.assertIn("docs/guides/notices.md", markdown)
        self.assertIn("| Clock v1 | Notices v1 |", markdown)
        matrix = json.loads(raw)["operations"]
        for name in ADDED:
            self.assertEqual(matrix[name], dict(profiles=["notices-v1", "textures-v1", "symbols-v1"], permissions=REQUIRED))
        targets = [sdk.host_profile(self.data, name) for name in sdk.PROFILE_LABELS]
        _, index = native_guides.reference(self.data, targets)
        for table, count in (("guides", 53), ("framework", 34)):
            available = {r["name"] for r in index[table] if "notices-v1" in r["profiles"]}
            self.assertEqual(available, {r["name"] for r in index[table] if "clock-v1" in r["profiles"]})
            self.assertEqual(len(available), count)

    def test_beacon(self):
        examples = verify_editors.LUA_EXAMPLES
        self.assertEqual(verify_editors.lua_profiles(examples["beacon"]), ("notices-v1", "textures-v1", "symbols-v1"))
        packages = sorted((ROOT / "examples").glob("*/manifest.json"))
        self.assertEqual(len(packages), 21)
        for manifest in packages:
            errors = sdk.check_package(manifest.parent, self.data, self.target)
            self.assertEqual(bool(errors), manifest.parent.name in ("truce", "base-menu"), errors)
        root = ROOT / "examples/beacon"
        report = sdk.inspect_package(root, self.data)
        self.assertEqual(report["package"]["entry"], "main.lua")
        self.assertEqual([k for k, errors in report["profiles"].items() if not errors], ["notices-v1", "textures-v1", "symbols-v1"])
        self.assertEqual(report["permissions"]["declared"], ["graphics.draw", "hud.notify", "input.read"])
        self.assertTrue(set(ADDED) <= {c["operation"] for c in report["calls"]})
        self.assertEqual(lua_contract.check((root / "main.lua").read_text(), self.ref), [])

    def test_generated_context(self):
        files = build.outputs(self.data)
        text = files["llms-notices.txt"]
        self.assertIn((ROOT / "docs/guides/notices.md").read_text().strip(), text)
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", text, re.M), self.target["operations"])
        self.assertEqual(len(re.findall(r"^## examples/[^/]+/manifest\.json$", text, re.M)), 19)
        self.assertIn("examples/beacon/main.lua", text)
        self.assertIn("examples/hourglass/main.lua", text)
        self.assertNotIn("examples/truce/", text)
        self.assertIn("hud.notify, graphics.draw", text)
        self.assertIn("`durationMs` 1000 to 8000 inclusive", text)
        self.assertNotIn("examples/beacon/", files["llms-clock.txt"])
        self.assertIn("llms-notices.txt", files["llms.txt"])
        self.assertIn("spec/notices-v1.json", files["llms.txt"])
        self.assertIn("Notices v1 operation allowlist", files["llms-full.txt"])
