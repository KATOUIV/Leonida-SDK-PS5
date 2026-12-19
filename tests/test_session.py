"""Static preflight and synthetic arbitration checks. No interpreter is launched."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import session

DIAL=("Dial.luau","controls-v1",ROOT/"examples/dial")
FIXTURE=ROOT/"fixtures/session.json"


class SessionChecks(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        mock=patch("simulate._invoke",side_effect=AssertionError("interpreter ran in a static check"))
        self.invoke=mock.start()
        self.addCleanup(mock.stop)

    def simulate(self, mods, fixture=FIXTURE, **kw):
        return session.session(mods,fixture,{"luau":sys.executable},trusted=True,**kw)

    def test_explicit_review_required(self):
        for flag in (1,"yes",None,False):
            with self.assertRaisesRegex(ValueError,"trusted"):
                session.session([DIAL],FIXTURE,{},trusted=flag)

    def test_all_packages_before_any_interpreter(self):
        for item,reason in (
            (("dial.luau",*DIAL[1:]),"duplicate"),
            (("../Dial.luau",*DIAL[1:]),"invalid"),
            (("B.lua",*DIAL[1:]),"language"),
            (("B.luau","hud-v1",DIAL[2]),"shared HUD"),
            (("B.luau","canvas-v2",DIAL[2]),"preflight"),
            (("B.lua","canvas-v2",ROOT/"examples/coordinates"),"--lua")):
            with self.subTest(item=item),self.assertRaisesRegex(ValueError,reason):
                self.simulate([DIAL,item])
        for mods in ([],[DIAL]*17):
            with self.assertRaisesRegex(ValueError,"1 to 16"):
                self.simulate(mods)
        with self.assertRaisesRegex(ValueError,"frame"):
            self.simulate([DIAL],frame=16)

    def test_scenario_restrictions(self):
        f=self.root/"fixture.json"
        for field in ({"focusTaken":True},{"input":True},{"input":{"available":1}}):
            obj=json.loads(FIXTURE.read_text())
            obj["steps"][1]["snapshot"]=field
            f.write_text(json.dumps(obj))
            with self.assertRaises(ValueError):
                self.simulate([DIAL],f)
        obj=json.loads(FIXTURE.read_text())
        obj["store"]={"score":5}
        f.write_text(json.dumps(obj))
        with self.assertRaisesRegex(ValueError,"private storage"):
            self.simulate([DIAL],f)
        f.write_text('{"steps":[{"op":"start"},{"op":"stop"}]}')
        with self.assertRaisesRegex(ValueError,"tick"):
            self.simulate([DIAL],f)

    def test_new_destination_outside_sources(self):
        for dest in [self.root,DIAL[2]/"forbidden",self.root/"absent"/"new"]:
            with contextlib.redirect_stderr(io.StringIO()):
                result=session.main(["--mod",DIAL[0],DIAL[1],str(DIAL[2]),"--fixture",str(FIXTURE),
                                     "--out",str(dest),"--trusted","--luau",sys.executable])
                self.assertEqual(result,1)

    def test_route_is_per_tick_even_when_timestamps_match(self):
        def trace(states):
            return dict(routing=[dict(before=bool(a),after=bool(b),connected=True,accepted=0,denied=0)
                                 for a,b in states])
        plans,rows=session.arbitrate(dict(Z=trace([(0,0),(0,0),(0,1)]),A=trace([(0,1),(1,0),(0,0)])),
                                     [{"time":42}]*3)
        self.assertEqual(plans,dict(A="000",Z="120"))
        self.assertEqual([r["route"] for r in rows],[None,"A",None])
        self.assertEqual([r["reserved"] for r in rows],["A",None,"Z"])

    def test_omitted_lists_leave_room_for_later_panels(self):
        def frame(n,opacity=1,held=False):
            return dict(commands=[dict(color=dict(a=255),opacity=opacity)]*n,reservedBeforeHud=held)
        traces={"A":dict(frames=[frame(70),frame(70,.0001)]),
                "B":dict(frames=[frame(3,held=True),frame(3,held=True)]),
                "C":dict(frames=[frame(2),frame(2)])}
        self.assertEqual(session.hud_drops(traces,2),dict(A="00",B="10",C="00"))

    def test_invalid_plans_and_partial_traces(self):
        for rows in ([],[{}],[dict(before=False,after=True,masked=True,busy=False,connected=True,
                                  accepted=1,denied=0)]):
            with self.assertRaises(ValueError):
                session.validate_rows("a.lua",dict(routing=rows),[{"snapshot":{}}],"0")

    def test_validate_positive_reads(self):
        def verify(buttons, flag="0", connected=True, **changes):
            row = dict(before=False, after=False, busy=flag=="1", masked=flag=="2", connected=connected,
                       accepted=0, denied=0, generation=1, sequence=1, buttons=buttons)
            row.update(changes)
            ticks = [dict(snapshot=dict(input=dict(available=connected)))]
            session.validate_rows("sample.lua", dict(routing=[row]), ticks, flag)
        reads = {"cross":{"pressed":True,"repeatPressed":True,"held":True}}
        verify(reads)
        verify(reads, "1")
        verify({}, "2")
        verify({}, connected=False)
        for kwargs in (dict(flag="2"),dict(connected=False),dict(generation=0),dict(sequence=0),
                       dict(generation=True),dict(sequence=1.5)):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                verify(reads, **kwargs)
        for bad in (None, [], {"X":{"held":True}}, {"cross":{}}, {"cross":{"held":1}},
                    {"r1":{"press":True}}, {"r1":{"held":False}}, {"r1":{"released":True,"held":True}}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                verify(bad)

    def test_requests_are_matched_by_generation_and_sequence(self):
        samples = [dict(tick=i,time=50) for i in range(3)]
        routing = [dict(generation=g,sequence=s,buttons=dict(square=dict(pressed=True)))
                   for g,s in ((1,1),(1,2),(2,1))]
        events = [dict(kind="request", generation=2, sequence=1, data=dict(operation="Blip.place"))]
        hits = session.shared_buttons({"B.lua":dict(routing=routing,events=events),
                                       "A.lua":dict(routing=routing,events=[])}, samples)
        self.assertEqual([s["readers"]["B.lua"]["requests"] for s in samples], [[],[],["Blip.place"]])
        self.assertEqual([s["tick"] for s in hits], [0,1,2])
        self.assertEqual(hits[-1]["files"], ["A.lua","B.lua"])

    def test_strict_input_independent_of_draw_checks(self):
        report = dict(panels={}, frames=[dict(panels=[],overlaps=[])], peakRequested=0,limit=72,
                      previewFrame=0, inputConflicts=[dict(tick=1,time=500,button="circle",
                                                          edge="up",files=["A.lua","B.lua"])])
        with patch("session.session", return_value=("<svg/>",report,{})):
            for flag, code in [("--strict-input",3),("--strict",0)]:
                dest = self.root/flag
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    result = session.main(["--mod",DIAL[0],DIAL[1],str(DIAL[2]),"--fixture",str(FIXTURE),
                                           "--out",str(dest),"--trusted",flag])
                self.assertEqual(result,code)
                self.assertIn("circle up",output.getvalue())
                self.assertEqual(json.loads((dest/"report.json").read_text()), report)
                self.assertTrue((dest/"preview.svg").exists())
