"""Composition tests use synthetic traces only."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import compose


def trace(n=1, x=0, scale=1, tx=0, **changes):
    transform = dict(a=scale, b=0, c=0, d=scale, tx=tx, ty=0)
    commands = [dict(op="rect", order=i+1, layer=0, opacity=1, transform=transform,
                     rect=dict(x=x, y=0, width=10, height=10), radius=0,
                     clip=compose.VIEW, color=dict(r=i, g=1, b=2, a=255)) for i in range(n)]
    return dict(dict(language="lua", profile="canvas-v2", supported=compose.PROFILE["operations"],
                     events=[], frames=[dict(width=1920, height=1080, commands=commands)]), **changes)


def sequence(*counts,x=0):
    data=trace()
    data["frames"]=[]
    for i,n in enumerate(counts):
        frame=trace(n,x=x)["frames"][0]
        frame.update(time=i*50,hud=dict(charged=n,culled=0,glyphs=0,points=n*4,
                     measurements=0,rejectedCalls=0,rejectedCommands=0))
        data["frames"].append(frame)
    return data


class CompositionTests(unittest.TestCase):
    def test_texture_panels_use_bounds_and_report_shared_limits_as_unchecked(self):
        data = sequence(1)
        data.update(profile="textures-v1",supported=compose.PROFILES["textures-v1"]["operations"])
        c = data["frames"][0]["commands"][0]
        del c["rect"],c["radius"],c["color"]
        c.update(op="image",texture="assets/icons/a.png",tint=dict(r=255,g=255,b=255,a=127),
                 bounds=dict(x=1,y=5,width=23,height=10),source=dict(x=0,y=0,width=32,height=32),
                 opacity=0.5)
        inputs = [("Badge.lua",data,0),("Other.lua",sequence(1),0)]
        self.assertEqual(compose.visible_alpha(c),64)
        self.assertEqual(compose.bounds(c),(1,5,24,15))
        svg,report = compose.compose(inputs)
        self.assertIn("Image placeholder",svg)
        self.assertEqual(report["used"],2)
        self.assertEqual(report["overlaps"][0]["intersections"],1)
        self.assertIs(report["sharedTextureLimitsChecked"],False)
        self.assertIs(compose.timeline(inputs)[1]["resources"]["sharedTextureLimitsChecked"],False)
        c["opacity"] = 0
        self.assertEqual(compose.compose(inputs)[1]["used"],1)
        c["opacity"] = 1
        for key,field,value in (("tint","g",200),("source","x",1),("source","height",129),
                                ("source","width",129),("bounds","width",3841)):
            original = c[key][field]
            c[key][field] = value
            with self.subTest(key=key,field=field), self.assertRaises(ValueError):
                compose.compose(inputs)
            c[key][field] = original
        data.update(profile="notices-v1",supported=compose.PROFILES["notices-v1"]["operations"])
        with self.assertRaises(ValueError):
            compose.compose(inputs)

    def test_texture_banks_and_atomic_refusal(self):
        import session
        def pack(side):
            data = sequence(2)
            bank = {"assets/a.png":dict(width=side,height=side,rgba=bytes(side*side*4))}
            data.update(profile="symbols-v1",supported=compose.PROFILES["symbols-v1"]["operations"],
                        textureInventory=compose.texture_inventory(bank))
            data["frames"][0]["reservedBeforeHud"] = True
            for c in data["frames"][0]["commands"]:
                del c["rect"],c["radius"],c["color"]
                c.update(op="image",texture="assets/a.png",tint=dict(r=255,g=255,b=255,a=255),
                         bounds=dict(x=1,y=5,width=23,height=10),source=dict(x=0,y=0,width=side,height=side))
            return data, bank
        a, bank = pack(32)
        b, large = pack(64)
        mods = {"A.lua":a, "B.lua":b, "C.lua":a}
        inputs = [(n,t,0) for n,t in mods.items()]
        svg, r = compose.compose(inputs,textures={"A.lua":bank,"B.lua":large,"C.lua":bank})
        self.assertEqual((r["used"],r["usedTextures"],r["usedPixels"]),(4,2,2048))
        self.assertEqual(r["panels"][1]["skippedBy"],"pixels")
        self.assertEqual(svg.count("data:image/png;base64,"),2)
        self.assertEqual(session.hud_drops(mods,1),{"A.lua":"0","B.lua":"1","C.lua":"0"})
        with self.assertRaises(ValueError):
            compose.compose(inputs,textures={"A.lua":large})
        for i in ("width","rgbaSha256"):
            item = b["textureInventory"]["assets/a.png"]
            old = item[i]
            item[i] = 32 if i=="width" else "0"*63
            with self.assertRaises(ValueError):
                compose.compose(inputs)
            item[i] = old
        d,_ = pack(16)
        many = [(f"{i}.lua",d,0) for i in range(5)]
        self.assertEqual(compose.compose(many)[1]["panels"][-1]["skippedBy"], "textures")

    def test_symbols_require_game_profile_and_static_blip(self):
        data = trace()
        c = data["frames"][0]["commands"][0]
        del c["radius"]
        c.update(op="blip",name="blip.1160",color=dict(r=255,g=255,b=255,a=255))
        inputs = [("Badge.lua",data,0)]
        with self.assertRaises(ValueError):
            compose.compose(inputs)
        data.update(profile="symbols-v1",supported=compose.PROFILES["symbols-v1"]["operations"],textureInventory={})
        self.assertIn("blip.1160",compose.compose(inputs)[0])
        c["name"] = "blip.0110"
        with self.assertRaises(ValueError):
            compose.compose(inputs)

    def test_canvas_paths(self):
        data=trace(2,scale=2,tx=2,profile="canvas-v5",supported=compose.PROFILES["canvas-v5"]["operations"])
        stroke,fill=data["frames"][0]["commands"]
        for c in (stroke,fill):
            del c["rect"],c["radius"]
            c.update(op="polygon",points=[dict(x=5,y=2),dict(x=10,y=0),dict(x=8,y=6)])
        stroke.update(op="polyline",closed=False,width=3)
        self.assertEqual(compose.bounds(stroke),(9,0,25,15))
        self.assertEqual(compose.bounds(fill),(12,0,22,12))
        inputs=[("g.lua",data,0),("a.lua",trace(),0)]
        svg,report=compose.compose(inputs)
        self.assertIn('stroke-linecap="round"',svg)
        self.assertIn('stroke-linejoin="round"',svg)
        self.assertEqual(report["overlaps"][0]["intersections"],1)
        for field,value in (("width",129),("closed",True),("points",stroke["points"]*4),
                            ("points",[dict(x=8192,y=2),dict(x=0,y=0)])):
            old=stroke[field]
            stroke[field]=value
            with self.assertRaises(ValueError):
                compose.compose(inputs)
            stroke[field]=old
        data.update(profile="canvas-v2",supported=compose.PROFILE["operations"])
        with self.assertRaises(ValueError):
            compose.compose(inputs)

    def test_timeline_resource_provenance(self):
        a,b=sequence(70,0),sequence(6,2)
        for trace_data in (a,b):
            trace_data.update(id="org.example.same",stepsSha256="a"*64)
        inputs=[("first.lua",a,None),("second.lua",b,None)]
        _,report=compose.timeline(inputs)
        resources=report["resources"]
        self.assertEqual(resources["scripts"],2)
        self.assertEqual(resources["scriptLimit"],16)
        self.assertEqual(resources["sumVmLimitsBytes"],32*1024*1024)
        self.assertIsNone(resources["vmUsedBytes"])
        self.assertTrue(resources["stepsMatch"])
        self.assertEqual(resources["repeatedIds"],{"org.example.same":["first.lua","second.lua"]})
        panel=report["panels"]["second.lua"]
        self.assertEqual((panel["peakRequested"],panel["peakAdmitted"]),(6,2))
        b["stepsSha256"]="b"*64
        self.assertIs(compose.timeline(inputs)[1]["resources"]["stepsMatch"],False)
        del b["stepsSha256"]
        resources=compose.timeline(inputs)[1]["resources"]
        self.assertIsNone(resources["stepsMatch"])
        self.assertEqual(resources["missingStepsHashes"],["second.lua"])
        b["stepsSha256"]="bad"
        with self.assertRaisesRegex(ValueError,"scenario digest"):
            compose.timeline(inputs)

    def test_timeline_hidden_costs_are_separate(self):
        data=sequence(2,1)
        f=data["frames"][0]
        f["hud"].update(charged=5,culled=3)
        f["commands"][0]["opacity"]=0.0001
        _,report=compose.timeline([("a.lua",data,None)])
        p=report["panels"]["a.lua"]
        self.assertEqual((p["peakCharged"],p["peakCulled"],p["peakAlphaHidden"],p["peakAdmitted"]),(5,3,1,1))

    def test_timeline_shared_overflow_and_recovery(self):
        svg,report=compose.timeline([("a.lua",sequence(10,51,0,50),None),
                                     ("b.lua",sequence(25,24,0,20,x=10),None),
                                     ("c.lua",sequence(1,1,0,2,x=20),None)])
        self.assertEqual([f["used"] for f in report["frames"]],[36,52,0,72])
        self.assertEqual([f["overBy"] for f in report["frames"]],[0,4,0,0])
        self.assertEqual(report["panels"]["b.lua"]["skippedFrames"],[1])
        self.assertEqual(report["panels"]["c.lua"]["skippedFrames"],[])
        self.assertEqual((report["previewFrame"],report["peakRequested"],report["peakUsed"]),(1,76,72))
        self.assertEqual(len(ET.fromstring(svg).findall("./{*}g")),52)

    def test_timeline_requires_matching_draw_times_and_usage(self):
        a=sequence(2,1)
        for b in (trace(),sequence(),sequence(2),sequence(1,1)):
            if len(b["frames"])==2:
                b["frames"][1]["time"]=30
            with self.assertRaises(ValueError):
                compose.timeline([("A.lua",a,None),("B.lua",b,None)])
        bad=sequence(1,1)
        bad["frames"][1]["commands"][0]["op"]="unknown"
        with self.assertRaises(ValueError):
            compose.timeline([("A.lua",bad,None)])
        for change in (dict(charged=True),dict(culled=1),dict(points=-1),
                       dict(rejectedCalls=1,rejectedCommands=1),dict(glyphs=4097)):
            bad=sequence(2)
            bad["frames"][0]["hud"].update(change)
            with self.assertRaises(ValueError):
                compose.timeline([("A.lua",bad,None)])

    def test_timeline_strict_checks_nonpeak_draws(self):
        data=sequence(4,1)
        h=data["frames"][1]["hud"]
        h.update(charged=71,culled=70,points=284,rejectedCalls=1,rejectedCommands=4,
                 firstReject=dict(operation="Draw.outline",resource="commands",charged=71,
                                  commands=4,points=16,glyphs=0))
        with tempfile.TemporaryDirectory() as folder:
            src,dst=Path(folder)/"in.json",Path(folder)/"test.svg"
            src.write_text(json.dumps(data))
            args=["--panel","watch.lua",str(src),"all","--out",str(dst),"--strict"]
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(compose.main(args),3)
            report=json.loads(output.getvalue())
            self.assertEqual(report["previewFrame"],0)
            self.assertTrue(dst.is_file())
            self.assertEqual(report["panels"]["watch.lua"]["localLimitFrames"],[1])
            self.assertEqual(report["panels"]["watch.lua"]["peakRequested"],4)
            self.assertEqual(report["panels"]["watch.lua"]["peakCharged"],71)
            dst.unlink()
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(compose.main(args+["--panel","other.lua",str(src),"0"]),1)
            self.assertFalse(dst.exists())

    def test_limit_and_next_fit(self):
        svg, report = compose.compose([("c.lua", trace(1, x=20), 0), ("B.lua", trace(24), 0),
                                       ("A.lua", trace(51), 0)])
        self.assertEqual([p["status"] for p in report["panels"]], ["shown", "skipped", "shown"])
        self.assertEqual((report["used"], report["remaining"], report["overlaps"]), (52, 20, []))
        self.assertEqual(len(ET.fromstring(svg).findall("./{*}g")), 52)
        self.assertEqual(compose.compose([("a.lua", trace(72), 0)])[1]["remaining"], 0)

    def test_active(self):
        mods = [(f"{i}.lua", trace(0), 0) for i in range(17)]
        self.assertEqual(compose.compose(mods[:16])[1]["used"], 0)
        for group in ([], mods, [mods[0], ("0.LUA", trace(), 0)]):
            with self.assertRaises(ValueError):
                compose.compose(group)

    def test_effective_alpha_and_order(self):
        t = trace(3)
        a,b,c = t["frames"][0]["commands"]
        a["opacity"], b["opacity"], c["layer"] = .001, .002, -1
        svg, report = compose.compose([("a.lua", t, 0), ("b.lua", trace(0), 0)])
        self.assertEqual(report["panels"][0]["requested"], 2)
        self.assertEqual(report["panels"][1]["status"], "empty")
        first, second = ET.fromstring(svg).findall("./{*}g/{*}g/{*}rect")
        self.assertEqual(first.get("fill"), "#020102")
        self.assertEqual(second.get("fill"), "#010102")

    def test_clipped_intersections(self):
        for x, other, hits in [(1, 21, 2), (1, 22, 0), (-20, -40, 0), (960, 1921, 0)]:
            _, result = compose.compose([("a.lua", trace(2, x=x, scale=2, tx=0), 0),
                                         ("b.lua", trace(x=other-2, tx=2), 0)])
            self.assertEqual(sum(pair["intersections"] for pair in result["overlaps"]), hits)

    def test_canvas_v4_uses_exported_geometry(self):
        # The runtime exports the cropped rectangle only, with no pending scissor.
        cropped = trace(profile="canvas-v4", supported=compose.PROFILES["canvas-v4"]["operations"])
        command = cropped["frames"][0]["commands"][0]
        command["rect"]["width"] = 4
        prior = trace(x=4, profile="motion-v1", supported=compose.PROFILES["motion-v1"]["operations"])
        _, report = compose.compose([("a.lua", cropped, 0), ("b.lua", prior, 0)])
        self.assertEqual(report["profile"], "mixed")
        self.assertEqual(report["overlaps"], [])
        self.assertEqual(report["used"], 2)
        command["clip"] = dict(compose.VIEW, width=4)
        with self.assertRaises(ValueError):
            compose.compose([("a.lua", cropped, 0)])
        command["clip"] = compose.VIEW
        cropped["supported"] = prior["supported"]
        with self.assertRaises(ValueError):
            compose.compose([("a.lua", cropped, 0)])

    def test_status_uses_its_own_operation_list(self):
        current = trace(profile="status-v1", supported=compose.PROFILES["status-v1"]["operations"])
        _, report = compose.compose([("pulse.lua", current, 0)])
        self.assertEqual((report["profile"], report["used"], report["remaining"]), ("status-v1", 1, 71))
        current["supported"] = compose.PROFILES["canvas-v4"]["operations"]
        with self.assertRaises(ValueError):
            compose.compose([("pulse.lua", current, 0)])

    def test_reject_invalid(self):
        for name in ("./-a.lua", ".a.lua", " a.lua", "a.luau", "0"*60+".lua", "a/2.lua", "é.lua"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                compose.compose([(name, trace(), 0)])
        rotated = trace()
        rotated["frames"][0]["commands"][0]["transform"].update(a=0,b=1,c=-1,d=0)
        narrow = trace()
        narrow["frames"][0]["width"] = 1440
        for data in (trace(73), trace(profile="canvas-v1"), trace(supported=[]), trace(profile=None),
                     trace(events=[dict(kind="fault")]), narrow, rotated):
            with self.assertRaises(ValueError):
                compose.compose([("a.lua", data, 0)])
        with self.assertRaises(ValueError):
            compose.compose([("a.lua", trace(), -1)])

    def test_strict_writes_before_failing(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/"source.json", Path(tmp)/"out.svg"
            args = ["--panel","-a.lua",str(src),"0","--panel","b.lua",str(src),"0",
                    "--out",str(dst),"--strict"]
            for n in (1, 40):
                src.write_text(json.dumps(trace(n)))
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(compose.main(args), 3)
                report = json.loads(output.getvalue())
                self.assertEqual(report["used"], 2 if n == 1 else 40)
                self.assertTrue(dst.read_text().startswith("<svg"))
                dst.unlink()
            src.write_text('{"a":1,"a":2}')
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(compose.main(args), 1)
            self.assertFalse(dst.exists())
