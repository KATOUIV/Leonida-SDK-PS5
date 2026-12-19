"""Exercise the Lua checker using public registry data, without executing mod code."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import lua_contract
import registry
import sdk


class Limits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sdk.read_registry()
        cls.target = sdk.symbols_profile(cls.data)
        cls.ref = sdk.profile_reference(cls.data, cls.target)

    def test_phase_matrix(self):
        for key,op in self.ref["operations"].items():
            args = ", ".join("arg"+str(n) for n in range(len(op["params"])))
            for phase in ("start","tick","draw","stop"):
                with self.subTest(key=key,phase=phase):
                    src = f"L.Events.on{phase.capitalize()}(function() L.{key}({args}) end)"
                    errors = lua_contract.check(src, self.ref)
                    self.assertEqual([e["kind"] for e in errors], [] if phase in op["phases"] else ["PhaseError"])

    def test_all_numeric_boundaries(self):
        source = registry.load(ROOT/"spec/argument-ranges.json")
        # Exercise every draft range plus the inherited Clock and Notices restrictions.
        self.assertTrue(source.keys().isdisjoint(self.target["ranges"]))
        source.update(self.target["ranges"])
        self.assertEqual(source, {k:v["ranges"] for k,v in self.ref["operations"].items() if v["ranges"]})
        for name, fields in source.items():
            op = self.ref["operations"][name]
            for key, (low,high) in fields.items():
                slot = list(op["params"]).index(key)
                args = ["input"]*len(op["params"])
                step = 1 if op["params"][key].startswith("integer") else 0.001
                tests = [(low,True), (low-step,False)]
                if high is not None:
                    tests.extend([(high,True), (high+step,False)])
                for n, valid in tests:
                    with self.subTest(operation=name,field=key,n=n):
                        args[slot] = str(n)
                        event = "on"+op["phases"][0].capitalize()
                        call = f"L.Events.{event}(function() L.{name}({','.join(args)}) end)"
                        issues = lua_contract.check(call,self.ref)
                        self.assertEqual([i["kind"] for i in issues], [] if valid else ["ArgumentError"])
                        if not valid:
                            self.assertIn(key,issues[0]["message"])

    def test_reject_bad_metadata(self):
        for ranges in (None, {}, {"missing": [0,1]}, {"ms": [None,5]}, {"ms":[True,12]},
                       {"ms":[0.5,1]}, {"ms":[2,1]}, {"ms":[1]}, {"fn":[0,1]}):
            with self.assertRaises(ValueError):
                registry.validate_ranges(self.ref["operations"], {"Timer.after": ranges})
        for n in (float("nan"),float("inf"),False):
            with self.assertRaises(ValueError):
                registry.validate_ranges(self.ref["operations"], {"Draw.opacity":{"value":[0,n]}})
        with self.assertRaises(ValueError):
            registry.validate_ranges(self.ref["operations"], {"Typo.now":{"ms":[0,1]}})

    def test_scope_and_timer_callbacks(self):
        src = """
        local function deferred() L.Input.available() end
        L.Timer.after(200, function(tick)
            for i = 1,3 do
                repeat
                    if i == tick.time then L.Input.available() end
                until true
            end
            L.Draw.push()
        end)
        L.Events.onDraw(function()
            local function later() L.Input.available() end
            local message = [==[L.Math.vec3(1)]==]
            L.Debug.log(message)
            L.Input.available()
        end)
        L.Input.available()
        """
        issues = lua_contract.check(src,self.ref)
        self.assertEqual([(i["operation"],i["line"]) for i in issues],
                         [("Draw.push",9), ("Input.available",15), ("Input.available",17)])
        self.assertTrue(all(i["kind"]=="PhaseError" for i in issues))

    def test_groups_and_literals(self):
        cases = {
            'L.Math.vec2(1 + pair())':"ArityError",
            'L.Math.vec2((get())())':None,
            'L.Math.vec3(...)':None,
            'L.Debug.log([=[text with ), --]=])':None,
            'L.Input.label([=[cross]=])':None,
            'L.Input.label([=[Cross]=])':"ArgumentError",
            'L.Color.rgba(0xff,255,1.0, nil)':None,
            'L.Color.rgba(0xFFFFFFFFFFFFFFFF,255,1)':"ArgumentError",
            'L.Color.rgba(.5,0,0)':"ArgumentError",
            'L.Color.rgba(1e9999,0,0)':"ArgumentError",
            'L.Math.dot({x=0, y=1}, v)':"ArgumentError",
            'L.Math.dot({x=0, ["y"]=1, z=-2}, v)':None,
            'L.Math.dot({x=0, y=true, z=2}, v)':"ArgumentError",
            'L.Math.dot({[key]=true}, v)':None,
            'L.Debug.log("\\110")':None,
        }
        for call, kind in cases.items():
            with self.subTest(call=call):
                rows = lua_contract.check(call,self.ref)
                self.assertEqual([r["kind"] for r in rows], [] if not kind else [kind])
