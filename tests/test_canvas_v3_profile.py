"""Static validation of Canvas v3 and its compatibility boundary."""
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / "tools"))
import build
import compose
import sdk
import simulate
from registry import read_registry


class CanvasV3Profile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_registry()
        cls.base = sdk.canvas_v2_profile(cls.data)
        cls.target = sdk.canvas_v3_profile(cls.data)

    def test_api_and_limits(self):
        self.assertEqual(self.target["permissions"], self.base["permissions"])
        self.assertEqual(len(self.target["operations"]), 68)
        self.assertEqual(set(self.target["operations"])-set(self.base["operations"]),
                         {"Draw.polyline","Draw.circle","Font.measure"})
        self.assertEqual(self.target["limits"], dict(self.base["limits"], textLines=8, textInputBytes=512,
                         textStyle=["size","align","maxWidth","overflow","maxLines","lineHeight"]))
        cfg = simulate.configuration(self.data,self.target)
        self.assertTrue(cfg["canvas"] and cfg["layout"] and not cfg["singleLine"])
        old = simulate.configuration(self.data,self.base)
        self.assertTrue(old["singleLine"] and "layout" not in old)

    def test_reject_drift(self):
        for change in (dict(operations=self.base["operations"]),
                       dict(limits=dict(self.target["limits"],textLines=9)),
                       dict(limits=dict(self.target["limits"],drawCommands=73))):
            def load(path):
                return dict(self.target, **change) if path.stem=="canvas-v3" else json.loads(path.read_text())
            with patch.object(sdk,"load",side_effect=load), self.assertRaises(ValueError):
                sdk.canvas_v3_profile(self.data)

    def test_docs_and_package(self):
        route = ROOT/"examples/routecard"
        self.assertEqual(sdk.check_package(route,self.data,self.target),[])
        self.assertTrue(sdk.check_package(route,self.data,self.base))
        files = build.outputs(self.data)
        ref = files["llms-canvas-v3.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$",ref,re.M),self.target["operations"])
        self.assertIn("examples/routecard/main.lua",ref)
        self.assertNotIn("Only size is accepted",ref)
        self.assertNotIn("examples/routecard/main.lua",files["llms-canvas-v2.txt"])
        self.assertIn("llms-canvas-v3.txt",files["llms.txt"])
        self.assertEqual(set(sdk.profile_reference(self.data,self.target)["types"]["TextStyle"]["fields"]),
                         set(self.target["limits"]["textStyle"]))

    def test_mixed_trace_identity(self):
        def empty(profile):
            return dict(profile=profile["name"], language="lua", supported=profile["operations"],
                        frames=[dict(width=1920,height=1080,commands=[])], events=[])
        a,b = empty(self.base),empty(self.target)
        _,result=compose.compose([("a.lua",a,0),("b.lua",b,0)])
        self.assertEqual(result["profile"],"mixed")
        self.assertEqual(result["remaining"],72)
        b["supported"]=a["supported"]
        with self.assertRaises(ValueError):
            compose.compose([("b.lua",b,0)])
