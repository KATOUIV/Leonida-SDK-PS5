"""Static Lua 5.4 contract checks. The examples below are source text only."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lua_contract
import sdk


IMPORT = 'local L = require("@leonida/sdk")\n'


def callback(event, body):
    return f"L.Events.{event}(function()\n    {body}\nend)"


class LuaPackageCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = sdk.read_registry()
        cls.hud = sdk.profile_reference(data, sdk.host_profile(data, "hud-v1"))
        cls.rider = sdk.profile_reference(data, sdk.host_profile(data, "rider-v1"))

    def valid(self, body, reference=None):
        self.assertEqual(lua_contract.check(IMPORT + body, reference or self.hud), [], body)

    def rejected(self, body, kind, reference=None, line=2):
        source = IMPORT + body
        rows = lua_contract.check(source, reference or self.hud)
        self.assertIsInstance(rows, list)
        self.assertEqual(len(rows), 1, (body, rows))
        row = rows[0]
        self.assertIsInstance(row, dict)
        self.assertEqual(row["file"], "main.lua")
        self.assertEqual(row["kind"], kind, row)
        self.assertEqual(row["line"], line, row)
        self.assertIs(type(row["column"]), int)
        self.assertTrue(1 <= row["column"] <= len(source.splitlines()[line - 1]), row)
        self.assertIsInstance(row["message"], str)
        self.assertTrue(row["message"].strip())

    def test_required_optional_and_surplus_arguments(self):
        for call in ("L.Math.vec2()", "L.Math.vec2(2)", "L.Math.vec2(1, 2, 3)",
                     "L.SDK.version(false)", "L.Color.rgba(1, 2)", "L.Color.rgba(1, 2, 3, 4, 5)"):
            with self.subTest(call=call):
                self.rejected(call, "ArityError")
        self.valid("""
            L.SDK.version(nil)
            L.Math.vec2(1, 2, nil, nil)
            L.Color.rgba(1, 2, 3)
            L.Color.rgba(1, 2, 3, nil)
            L.Color.rgba(1, 2, 3, 255)
        """)
        self.valid(callback("onTick", 'L.Input.repeatPressed("l1", nil, 100)'))
        self.rejected(callback("onTick", "L.Input.pressed()"), "ArityError", line=3)

    def test_only_a_final_open_call_can_fill_missing_slots(self):
        self.valid("""
            local function pair() return 12, 34 end
            L.Math.vec2(pair())
            L.Math.vec3(0, pair())
            L.Math.vec2(pair(), 10)
        """)
        self.rejected("L.Math.vec3(pair(), 10)", "ArityError")
        self.rejected("L.Math.vec2((pair()))", "ArityError")

    def test_literal_types_and_dynamic_values(self):
        for call in ('L.Math.vec2("10", 2)', "L.Math.vec2(false, 2)", "L.Debug.log(42)",
                     "L.Color.rgba(1, 2, true)", "L.Math.vec2(nil, 2)"):
            with self.subTest(call=call):
                self.rejected(call, "ArgumentError")
        self.valid("""
            L.Math.vec2(-5.5, 1e2)
            L.Debug.log("12")
            L.Math.vec2(x, y or 0)
            L.Debug.log(string.format("%d,%d", x, y))
        """)

    def test_button_enums_are_case_sensitive(self):
        self.valid(callback("onTick", """
            L.Input.pressed('dpadLeft')
            L.Input.held("cross")
            L.Input.released(button)
        """))
        for button in ("'DpadLeft'", '"jump"', "false"):
            with self.subTest(button=button):
                self.rejected(callback("onTick", f"L.Input.pressed({button})"), "ArgumentError", line=3)

    def test_profile_specific_signature_and_record_fields(self):
        def draw(style):
            return callback("onDraw", f'L.Draw.text("Ready", position, ink, {style})')

        self.valid(draw("{size = 18}"))
        self.valid(draw("nil"))
        aligned = draw('{size = 18, align = "center"}')
        self.rejected(aligned, "ArgumentError", line=3)
        self.valid(aligned, self.rider)
        self.rejected(draw("{size = 18, typo = 1}"), "ArgumentError", self.rider, line=3)
        self.valid(callback("onTick", "L.Player.heal()"), self.rider)
        self.rejected(callback("onTick", "L.Player.heal(25)"), "ArityError", self.rider, line=3)

    def test_inline_handlers_and_entry_phase(self):
        self.rejected("L.Input.available()", "PhaseError")
        for event, call in (("onStart", "L.Graphics.safeArea()"), ("onTick", "L.Draw.push()"),
                            ("onDraw", 'L.Input.pressed("cross")'), ("onStop", "L.Player.position()")):
            with self.subTest(event=event):
                self.rejected(callback(event, call), "PhaseError", self.rider, line=3)
        self.valid("""
            L.Events.onStart(function() L.Debug.log("Started") end)
            L.Events.onTick(function(tick)
                if tick.delta > 0 then L.Input.held("r1") end
                L.Input.available()
            end)
            L.Events.onDraw(function(frame)
                L.Draw.text("Ready", L.Math.vec2(10, 20), ink, {size = 18})
            end)
            L.Events.onStop(function(reason) L.Lease.release(lease) end)
            L.Debug.log("Registered")
        """, self.rider)

    def test_literals_and_comments_are_inert(self):
        self.valid(r"""
            -- L.Math.vec2()
            --[=[ L.Events.onDraw(function() L.Input.available() end) ]=]
            local help = [==[ L.Input.pressed("bad") ]==]
            L.Debug.log("Example: \"L.SDK.version(3)\"")
            L.Debug.log('L.Draw.text(,), end')
            L.Math.vec2(1, -- this comma, this ) and this end are a comment
                        2)
        """)

    def test_multiple_diagnostics_in_a_named_module(self):
        source = IMPORT + """-- L.Debug.log(3)
    L.Math.vec2(0)
    L.Debug.log(true)
    L.Draw.push()
"""
        rows = lua_contract.check(source, self.hud, file="scripts/panel.lua")
        self.assertCountEqual([(r["file"], r["line"], r["kind"]) for r in rows], [
            ("scripts/panel.lua", 3, "ArityError"),
            ("scripts/panel.lua", 4, "ArgumentError"),
            ("scripts/panel.lua", 5, "PhaseError"),
        ])
