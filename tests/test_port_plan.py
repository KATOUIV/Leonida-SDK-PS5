"""Static legacy plan tests. Inputs are inert snippets, never loaded as scripts."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import sdk
from native_scan import MAX_CALLS


class PortPlan(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.a = self.root / "private_dashboard_a.lua"
        self.b = self.root / "private_display_b.luau"
        self.a.write_text("ENTITY.GET_ENTITY_SPEED(car)\nGET_ENTITY_HEALTH(ped)\n"
                          "UNLISTED_HELPER('private_literal')\nBAD.GET_ENTITY_SPEED(car)\n")
        self.b.write_text("ui.text('hidden')\nGET_ENTITY_HEALTH(ped) GET_ENTITY_HEALTH(ped)\n"
                          "game.player.ped():heal()\nui.unlisted()\n-- GET_GAME_TIMER()\n")

    def cli(self, *args, profile="canvas-v6", fail=False):
        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            command = ["port", *map(str, args), "--profile", profile]
            if fail:
                with self.assertRaises(SystemExit) as err:
                    sdk.main(command)
                self.assertEqual(err.exception.code, 2)
                self.assertFalse(stdout.getvalue())
            else:
                self.assertEqual(sdk.main(command), 0)
                self.assertFalse(stderr.getvalue())
        for marker in (str(self.root), self.a.name, self.b.name, "UNLISTED_HELPER",
                       "private_literal", "ui.unlisted", "hidden", "BAD.GET_ENTITY_SPEED"):
            self.assertNotIn(marker, stdout.getvalue() + stderr.getvalue())
        return stderr.getvalue() if fail else json.loads(stdout.getvalue())

    def test_grouped_and_ordered(self):
        originals = [p.read_bytes() for p in (self.a, self.b)]
        plan = self.cli(self.a, self.b, "--framework", "gta6")
        self.assertEqual(plan["evidence"], "static-only")
        self.assertFalse(plan["liveVerified"])
        self.assertIsNone(plan["declared"])
        self.assertNotIn("context", plan)
        self.assertEqual(plan["counts"], dict(candidates=10, unrecognized=3, workflows=5, manualSites=0,
                         recognizedOccurrences=7, selectedWorkflows=5, selectedOccurrences=7))
        self.assertEqual(plan["files"][0]["unknownLines"], [3])
        self.assertEqual(plan["files"][0]["namespaceMismatchLines"], [4])
        self.assertEqual(plan["files"][1]["frameworkUnknownLines"], [4])
        rows = {r["name"]:r for r in plan["workflows"]}
        self.assertEqual(rows["GET_ENTITY_HEALTH"]["sites"],
                         [dict(file=1,lines=[2]), dict(file=2,lines=[2,2])])
        self.assertEqual(rows["GET_ENTITY_HEALTH"]["firstProfile"], "status-v1")
        self.assertEqual(rows["GET_ENTITY_SPEED"]["firstProfile"], "hud-v1")
        self.assertEqual(plan["firstProfileCoveringGuides"], "status-v1")
        self.assertEqual(plan["profileCoverage"]["canvas-v6"], dict(workflows=5, occurrences=7))
        self.assertEqual(plan["profileCoverage"]["story-v1"], dict(workflows=4, occurrences=4))
        self.assertEqual(set(plan["profileCoverage"]), set(sdk.PROFILE_LABELS))
        self.assertEqual(originals, [p.read_bytes() for p in (self.a, self.b)])
        self.assertEqual(self.cli(self.a, self.b)["counts"]["workflows"], 2)

    def test_pursuit_operations_require_a_profile_and_grant(self):
        self.a.write_text("PLAYER.CLEAR_PLAYER_WANTED_LEVEL(p)\nPLAYER.SET_MAX_WANTED_LEVEL(2)\n")
        self.b.write_text("game.player.clearWanted()\ngame.player.setMaxWanted(3)\n")
        args = (self.a, self.b, "--framework", "gta6", "--context")
        previous = self.cli(*args, profile="canvas-v6")
        self.assertIsNone(previous["context"])
        self.assertEqual(previous["firstProfileCoveringGuides"], "pursuit-v1")
        plan = self.cli(*args, profile="pursuit-v1")
        self.assertEqual(plan["selectedOperations"], ["Player.clearPursuit", "Player.limitWanted"])
        self.assertEqual(plan["selectedPermissions"], ["player.wanted"])
        self.assertEqual(plan["counts"]["selectedWorkflows"], 4)
        self.assertEqual(plan["profileCoverage"]["pursuit-v1"], dict(workflows=4, occurrences=4))
        context = plan["context"]
        self.assertEqual(context["operations"]["Player.limitWanted"]["ranges"], {"maximum": [0, 6]})
        self.assertIn("Lease.release", context["helpers"])
        self.assertIn("Task.result", context["helpers"])
        restricted = self.cli(*args, "--package", ROOT/"examples/pulse", profile="pursuit-v1")
        self.assertEqual(restricted["undeclared"], ["player.wanted"])
        self.assertIsNone(restricted["context"])

    def test_clock_and_pursuit_have_no_joint_profile(self):
        self.a.write_text("CLOCK.ADD_TO_CLOCK_TIME(1, 0, 0)\nPLAYER.CLEAR_PLAYER_WANTED_LEVEL(p)\n")
        self.b.write_text("game.clock.add(1, 0, 0)\ngame.player.setMaxWanted(3)\n")
        args = (self.a, self.b, "--framework", "gta6", "--context")
        clock = self.cli(*args, profile="clock-v1")
        pursuit = self.cli(*args, profile="pursuit-v1")
        for plan in (clock, pursuit):
            self.assertIsNone(plan["firstProfileCoveringGuides"])
            self.assertEqual(plan["profileCoverage"]["canvas-v6"], dict(workflows=0, occurrences=0))
            for profile in ("pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"):
                self.assertEqual(plan["profileCoverage"][profile], dict(workflows=2, occurrences=2))
        self.assertEqual(clock["selectedOperations"], ["World.advance"])
        self.assertEqual(clock["selectedPermissions"], ["world.time"])
        self.assertEqual(clock["context"]["operations"]["World.advance"]["ranges"], {"seconds": [1, 86400]})
        self.assertEqual(pursuit["selectedOperations"], ["Player.clearPursuit", "Player.limitWanted"])
        self.assertEqual(pursuit["selectedPermissions"], ["player.wanted"])

    def test_declared_permissions_filter_whole_workflows(self):
        plan = self.cli(self.a, self.b, "--framework", "gta6",
                        "--package", ROOT/"examples/pulse", "--context")
        rows = {r["name"]:r for r in plan["workflows"]}
        self.assertEqual(rows["GET_ENTITY_SPEED"]["undeclared"], ["vehicle.read"])
        self.assertEqual(rows["game.player.ped():heal"]["review"], "missing-permissions")
        self.assertEqual(plan["undeclared"], ["player.health", "vehicle.read"])
        self.assertEqual(plan["selectedPermissions"], ["graphics.draw", "player.read"])
        self.assertEqual(plan["counts"]["selectedWorkflows"], 3)
        self.assertEqual(plan["counts"]["selectedOccurrences"], 5)
        ctx = plan["context"]
        self.assertEqual(ctx["requested"], plan["selectedOperations"])
        self.assertEqual(set(ctx["permissions"]), set(plan["selectedPermissions"]))
        self.assertIn("Player.vitals", ctx["operations"])
        for op in ("Player.heal", "Vehicle.speed", "Player.vehicle"):
            self.assertNotIn(op, ctx["operations"])
        self.assertIn("target package failed preflight",
                      self.cli(self.a, "--package", self.root, fail=True))

    def test_missing_steps_and_typed_context(self):
        self.b.write_text("SET_ENTITY_HEALTH(ped, amount)\nGET_ENTITY_HEADING(ped)\nSET_TIME_SCALE(scale)")
        old = self.cli(self.b, "--context", profile="hud-v1")
        self.assertIsNone(old["context"])
        self.assertFalse(old["selectedOperations"])
        plan = self.cli(self.b, "--context", profile="story-v1")
        self.assertIsNone(plan["firstProfileCoveringGuides"])
        rows = {r["name"]:r for r in plan["workflows"]}
        self.assertIsNone(rows["GET_ENTITY_HEADING"]["firstProfile"])
        self.assertEqual(rows["GET_ENTITY_HEADING"]["review"], "missing-operations")
        self.assertEqual(rows["GET_ENTITY_HEADING"]["missing"], ["Entity.pose"])
        self.assertNotIn("permissions", rows["GET_ENTITY_HEADING"])
        ctx = plan["context"]
        self.assertEqual(ctx["operations"]["Player.heal"]["signature"], "heal() -> Task<boolean>")
        self.assertIn("UNSUPPORTED", ctx["operations"]["Player.heal"]["doc"])
        self.assertIn("Task.result", ctx["helpers"])
        self.assertIn("Lease.release", ctx["helpers"])
        self.assertNotIn("Entity.pose", ctx["operations"])

    def test_no_false_success_for_empty_or_unknown(self):
        for text in ("", "NO_GUIDE()", "-- PLAYER_PED_ID()", "local x = 'GET_GAME_TIMER()'"):
            self.a.write_text(text)
            plan = self.cli(self.a, "--context")
            self.assertIsNone(plan["context"])
            self.assertIsNone(plan["firstProfileCoveringGuides"])
            self.assertFalse(plan["selectedPermissions"])

    def test_limits_and_read_errors(self):
        alias = self.root / "other.lua"
        alias.hardlink_to(self.a)
        self.assertIn("duplicate source", self.cli(self.a, alias, fail=True))
        self.assertIn("32", self.cli(*([self.a] * 33), fail=True))
        self.a.write_text("GET_GAME_TIMER()\n" * MAX_CALLS)
        self.assertIn("too many calls", self.cli(self.a, self.b, fail=True))
        self.b.write_bytes(b"\xff")
        self.assertIn("input 2", self.cli(self.a, self.b, fail=True))
        self.b.unlink()
        self.assertIn("input 1", self.cli(self.b, fail=True))
        self.b.symlink_to(self.a)
        self.assertIn("regular", self.cli(self.b, fail=True))

    def test_literal_resets_do_not_request_new_effects(self):
        self.b.write_text("ped:setInvincible(false)\nped:setCanRagdoll(true)\n"
                          "game.world.setTimeScale(1.0)\ngame.world.setTimeScale(1)")
        plan = self.cli(self.b, "--framework", "gta6", "--context")
        self.assertEqual(plan["selectedOperations"], ["Lease.release"])
        self.assertEqual(plan["selectedPermissions"], [])
        self.assertEqual(plan["counts"]["selectedOccurrences"], 4)
        for row in plan["workflows"]:
            self.assertEqual(row["variant"], "release")
            self.assertIn("existing", row["guidance"])
        self.b.write_text("ped:setInvincible(false or x)\nped:setCanRagdoll(not enabled)\n"
                          "game.world.setTimeScale(1.01)\ngame.world.setTimeScale(1 - amount)")
        plan = self.cli(self.b, "--framework", "gta6")
        self.assertEqual(plan["selectedPermissions"], ["player.protect", "world.time"])
        self.assertNotIn("Lease.release", plan["selectedOperations"])

    def test_toggle_binding_and_control_reviews(self):
        self.a.write_text("local switchA = m.toggle(nil, 'title')\n"
                          "switchA.onEnable(run) switchA.onDisable(stop)\n"
                          "if switchA.isOn() then switchA.set(false) end\n"
                          "local key = game.Control.PRIVATE_KEY\n"
                          "local x = game.Control.PRIVATE_KEY\n"
                          "other.switchA.isOn() other.game.Control.OTHER()\n"
                          "switchA = foo\nswitchA.isOn()\n"
                          "-- switchA.isOn()\nlocal s = 'game.Control.PRIVATE_KEY'\n")
        plan = self.cli(self.a, "--framework", "gta6", "--context")
        self.assertEqual(plan["selectedOperations"], ["Events.onTick"])
        self.assertFalse(plan["selectedPermissions"])
        self.assertNotIn("Input.pressed", plan["context"]["operations"])
        self.assertEqual(plan["counts"]["manualSites"], 6)
        self.assertEqual(plan["files"][0]["frameworkReview"], [
            dict(kind="toggle.onEnable", line=2, bindingLine=1),
            dict(kind="toggle.onDisable", line=2, bindingLine=1),
            dict(kind="toggle.isOn", line=3, bindingLine=1),
            dict(kind="toggle.set", line=3, bindingLine=1),
            dict(kind="control", line=4), dict(kind="control", line=5)])
        self.b.write_text("switchA.isOn()\nlocal z = m.toggle(key)\n"
                          "local z = b\nz.set()\nlocal v = m.toggle(nil or key)\n")
        combined = self.cli(self.a, self.b, "--framework", "gta6")
        self.assertEqual(combined["files"][1]["frameworkReview"], [])
        self.assertEqual(combined["counts"]["workflows"], 2)
        self.assertEqual(combined["selectedPermissions"], ["input.read"])
        for private in ("switchA", "PRIVATE_KEY", "OTHER", "title"):
            self.assertNotIn(private, json.dumps(combined))


if __name__ == "__main__":
    unittest.main()
