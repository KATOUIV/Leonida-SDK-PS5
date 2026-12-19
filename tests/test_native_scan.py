"""Static scanner tests. All snippets are inert text."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from native_scan import MAX_CALLS, MAX_SOURCE_BYTES, MAX_SYMBOL_LENGTH, scan_framework, scan_source


def call(line, name, namespace=None):
    return {"line": line, "name": name, "namespace": namespace}


class NativeScan(unittest.TestCase):
    def test_sites_and_order(self):
        source = """PLAYER.PLAYER_PED_ID()
ENTITY:GET_ENTITY_COORDS(p)
GET_ENTITY_SPEED(car)
PLAYER::PLAYER_PED_ID()
natives.GET_ENTITY_SPEED()
_VEHICLE._GET_VEHICLE_2D(PLAYER.PLAYER_PED_ID(), PLAYER.PLAYER_PED_ID())
"""
        self.assertEqual(scan_source(source), [
            call(1, "PLAYER_PED_ID", "PLAYER"), call(2, "GET_ENTITY_COORDS", "ENTITY"),
            call(3, "GET_ENTITY_SPEED"), call(4, "PLAYER_PED_ID", "PLAYER"),
            call(5, "GET_ENTITY_SPEED"), call(6, "_GET_VEHICLE_2D", "_VEHICLE"),
            call(6, "PLAYER_PED_ID", "PLAYER"), call(6, "PLAYER_PED_ID", "PLAYER")])

    def test_generic_and_mixed_qualifiers(self):
        for prefix in ("native", "natives", "NATIVE", "NATIVES", "NaTiVeS", "userTable", "Wrapper"):
            with self.subTest(prefix=prefix):
                self.assertEqual(scan_source(f"{prefix}.WAIT(10)"), [call(1, "WAIT")])
        self.assertEqual(scan_source("bridge.PLAYER::PLAYER_ID()"), [call(1, "PLAYER_ID", "PLAYER")])

    def test_comments_and_multiline_calls(self):
        source = ("-- GET_FAKE()\r\nPLAYER --[[ HIDDEN() ]]\r. --[==[ ]=] HIDDEN()\n ]==]\n"
                  "PLAYER_PED_ID -- another\n (\n )\n\rOTHER() -- HIDDEN()")
        self.assertEqual(scan_source(source), [call(5, "PLAYER_PED_ID", "PLAYER"), call(8, "OTHER")])
        self.assertEqual(scan_source("X('a')..Y() -- unfinished ' quote"), [call(1, "X"), call(1, "Y")])

    def test_shebang(self):
        self.assertEqual(scan_source("#!/host/FAKE()"), [])
        self.assertEqual(scan_source("#!/host/FAKE()\nREAL()"), [call(2, "REAL")])

    def test_literal_boundaries(self):
        source = r"""local a = 'X(\'Y()\')'
local b = "Z(\"X()\")"
local c = [==[ FAKE() ]=] STILL_FAKE()
 ' -- MORE() ]==]
FAKE 'ignore' ()
SKIP [[ignored]] ()
X("text", 'comment --', [=[NO()]=])
"""
        self.assertEqual(scan_source(source), [call(7, "X")])
        escaped = "'LEFT()\\\r\nRIGHT()'\n\"A()\\z   \n\tB()\"\nREAL()"
        self.assertEqual(scan_source(escaped), [call(5, "REAL")])

    def test_luau_templates(self):
        source = r"""local a = `X() \` FAKE() \{ `
local b = `{FOO({inner=`{NESTED("}")}`}, [=[}]=])} HIDDEN()`
local c = `{BAR(--[=[ } ` ]=]
  -- ` }
  "}")} FAKE()`
OK()
"""
        self.assertEqual(scan_source(source), [call(6, "OK")])
        nested = "`{" * 3000 + "NO()" + "}`" * 3000
        self.assertEqual(scan_source(nested + " YES()"), [call(1, "YES")])

    def test_declarations(self):
        src = """function PLAYER.PLAYER_ID() return GET_ID() end
local function _TICK(p) return ENTITY:GET_ENTITY_SPEED(p) end
function -- gap
  api.ENTITY:_READ(x) return _REAL(x) end
function PLAYER::NO() end
local f = function() return G() end
"""
        self.assertEqual(scan_source(src), [call(1, "GET_ID"), call(2, "GET_ENTITY_SPEED", "ENTITY"),
                                            call(4, "_REAL"), call(6, "G")])

    def test_no_values_or_partial_identifiers(self):
        source = """0x1234ABC() 0XABCDEF01() _0x123() _0XAF09() N_0XDEADBEEF()
_FEEDBEEF() DEADBEEF() X_123456789() 1234567() _123() ____()
base["GET_SPEED"]() X[2]() (GET_CAR)() fooGET_SPEED() éGET_SPEED()
GET_ENTITY_SPEED 'arg' GET_SPEED{} GET_SPEED #()
"""
        self.assertEqual(scan_source(source), [])

    def test_only_public_fields(self):
        source = """local note = 'unused'
local q = PLAYER.GET_NAME(987654, '/path/to/code.lua', {value = 42})"""
        with patch("builtins.open", side_effect=AssertionError("unexpected file access")):
            result = scan_source(source)
        self.assertEqual(result, [call(2, "GET_NAME", "PLAYER")])

    def test_malformed_literals_are_rejected(self):
        for suffix in ("'x", '"open', "'trailing\\", '"\\\n', "\x27x\ny\x27", "[=[open]]",
                       "--[==[open]=]", "`open", "`{unfinished()", "`{INVALID('x"):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError) as err:
                scan_source("SEEN() " + suffix)
            self.assertEqual(str(err.exception), "unterminated literal or long comment")

    def test_invalid_source(self):
        for value in (None, b"WAIT()", "\0", "\ud800"):
            with self.subTest(value=value), self.assertRaises(ValueError) as err:
                scan_source(value)
            self.assertEqual(str(err.exception), "invalid source text")

    def test_input_and_output_caps(self):
        text = "é" * (MAX_SOURCE_BYTES // 2)
        self.assertEqual(scan_source(text), [])
        for oversized in (text + "X", "A" * (MAX_SOURCE_BYTES + 1)):
            with self.assertRaisesRegex(ValueError, "^source too large$"):
                scan_source(oversized)
        calls = "X()" * MAX_CALLS
        self.assertEqual(len(scan_source(calls)), MAX_CALLS)
        with self.assertRaisesRegex(ValueError, "^too many symbolic calls$"):
            scan_source(calls + "X()")

    def test_long_runs_and_symbol_bounds(self):
        prefix = "G" * MAX_SYMBOL_LENGTH
        self.assertEqual(scan_source(prefix + "() " + prefix + "G()"), [call(1, prefix)])
        level = "=" * 80000
        long = "[" + level + "[NO()]" + level + "]"
        source = "A" * 250000 + "() --" + long + "\n" + "T." * 50000 + "OK()"
        self.assertEqual(scan_source(source), [call(2, "OK", "T")])


class FrameworkScan(unittest.TestCase):
    known = {"game.player.ped", "game.Vehicle.spawn", "game.player.ped():heal",
             "ped:heal", "veh:health", "m.every", "ui.text", "vector.create"}

    def test_exact_names_and_order(self):
        source = """local ped = game.player.ped()
game.Vehicle.spawn(vector.create(0, 0, 0))
m.every(500, function()
    ui.text(veh:health())
    ped:heal()
end)"""
        self.assertEqual(scan_framework(source, self.known), ([
            {"line": 1, "name": "game.player.ped"},
            {"line": 2, "name": "game.Vehicle.spawn"},
            {"line": 2, "name": "vector.create"},
            {"line": 3, "name": "m.every"},
            {"line": 4, "name": "ui.text"},
            {"line": 4, "name": "veh:health"},
            {"line": 5, "name": "ped:heal"},
        ], []))
        self.assertEqual(scan_source(source), [])

    def test_empty_argument_chain(self):
        src = """game.player.ped():heal()
game -- comment
 .player.ped( --[[empty]]
 ) : heal ()
game.player.ped(1):heal()
game.player.ped("x"):heal()
game.player.ped(veh:health()):heal()
game.player.ped().heal()
game.player.ped():unknown()
"""
        lookup = "game.player.ped"
        method = lookup + "():heal"
        expected = [(1, lookup), (1, method), (3, lookup), (4, method), (5, lookup),
                    (6, lookup), (7, lookup), (7, "veh:health"), (8, lookup), (9, lookup)]
        self.assertEqual(scan_framework(src, self.known),
                         ([dict(line=line, name=name) for line, name in expected], [9]))

    def test_unknowns_reveal_only_lines(self):
        source = """game.vehicle.spawn('/private/path')
veh:secret(123) m.secret(456) ui.secret()
game.player.ped():heal()
"""
        with patch("builtins.open", side_effect=AssertionError("unexpected file access")):
            matches, unknown = scan_framework(source, {"game.player.ped():heal"})
        self.assertEqual(matches, [{"line": 3, "name": "game.player.ped():heal"}])
        self.assertEqual(unknown, [1, 2, 2, 2, 3])
        self.assertEqual(scan_framework("game.player.ped():heal()", set()), ([], [1, 1]))

    def test_root_boundary(self):
        src = """other.game.player.ped():heal() other : m.every(0) other . ui.text()
other.veh:health() other.ped:heal() bridge.vector.create() game:bad()
notgame.player.ped() Game.player.ped() VEH:health() foo::ped:heal()
ped.heal() veh.health() ui:text() vector:create() m:every()
game["player"].ped() game.player["ped"]() (ped):heal() ped[1]:heal()
return game.player.ped .. ui.text
"""
        self.assertEqual(scan_framework(src, self.known), ([], []))

    def test_skip_types_definitions_and_literals(self):
        source = """-- ui.text()
local x = [==[ veh:health() ]==]
local y = `{game.player.ped():heal()}`
function game.player.ped() return false end
function ped:heal() end
local function run(ped: typeof(game.player.ped()), veh: game.Vehicle)
    local f: typeof(m.every(ui.text())) = nil
    local actual = game.player.ped()
end
type X = typeof( game.player.ped():heal() )
export type Y = {label: string, value: typeof(vector.create())}
"""
        self.assertEqual(scan_framework(source, self.known), ([dict(line=8, name="game.player.ped")], []))

    def test_input_limits(self):
        for broken in ("game.player.ped() --[=[", "'unfinished", "\x00", "x" * (MAX_SOURCE_BYTES + 1)):
            with self.assertRaises(ValueError):
                scan_framework(broken, self.known)
        with self.assertRaisesRegex(ValueError, "^too many symbolic calls$"):
            scan_framework("ui.text() " * MAX_CALLS + "m.unknown()", self.known)
        self.assertEqual(scan_framework("game." * 30000 + "foo()", self.known), ([], [1]))
