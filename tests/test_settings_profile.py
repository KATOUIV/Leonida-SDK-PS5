"""Settings v1 declarations, package metadata and fixture limits. Static checks only."""
from pathlib import Path
import json
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import build
import compose
import sdk
import simulate
from registry import read_registry


class SettingsProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=read_registry()
        cls.base=sdk.canvas_v3_profile(cls.data)
        cls.settings=sdk.settings_profile(cls.data)

    def test_subset(self):
        self.assertEqual(len(self.settings["operations"]),72)
        self.assertEqual(set(self.settings["operations"])-set(self.base["operations"]),
                         {"Storage.keys","Storage.get","Storage.set","Storage.remove"})
        self.assertEqual(set(self.settings["permissions"])-set(self.base["permissions"]),
                         {"storage.read","storage.write"})
        self.assertFalse(self.settings["liveVerified"])
        self.assertEqual(self.settings["limits"],dict(self.base["limits"],storage=dict(
            totalBytes=1048576,valueBytes=65536,keyBytes=64,maxDepth=16,keys=1024,
            encodedValueBytes=131072,encodedTotalBytes=2097152)))
        self.assertEqual(sdk.check_package(ROOT/"examples/settings",self.data,self.settings),[])
        self.assertTrue(sdk.check_package(ROOT/"examples/settings",self.data,self.base))
        cfg=simulate.configuration(self.data,self.settings)
        self.assertTrue(cfg["canvas"] and cfg["layout"] and not cfg["singleLine"])
        self.assertEqual(cfg["limits"]["storage"],self.settings["limits"]["storage"])
        self.assertNotIn("keys", self.data["profile"]["limits"]["storage"])

    def test_declaration_drift(self):
        for change in (dict(operations=self.base["operations"]), dict(limits=self.base["limits"]),
                       dict(liveVerified=True)):
            def load(path):
                return dict(self.settings,**change) if path.stem=="settings-v1" else json.loads(path.read_text())
            with patch.object(sdk,"load",side_effect=load), self.assertRaises(ValueError):
                sdk.settings_profile(self.data)

    def test_reference(self):
        files=build.outputs(self.data)
        ctx=files["llms-settings.txt"]
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$",ctx,re.M),self.settings["operations"])
        self.assertIn("examples/settings/main.lua",ctx)
        self.assertIn("examples/routecard/main.lua",ctx)
        self.assertIn("llms-settings.txt",files["llms.txt"])
        self.assertNotIn("examples/settings/main.lua",files["llms-canvas-v3.txt"])

    def test_oversized_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            fixture=Path(d)/"settings.json"
            fixture.write_text(json.dumps(dict(store={str(i):False for i in range(1025)},
                steps=[dict(op="start"),dict(op="stop")])))
            with patch.object(simulate,"_invoke") as invoke:
                with self.assertRaisesRegex(ValueError,"key limit"):
                    simulate.run(ROOT/"examples/settings",fixture,"unused",trusted=True,target="settings-v1")
                invoke.assert_not_called()

    def test_combine(self):
        blank=dict(language="lua",frames=[dict(width=1920,height=1080,commands=[])],events=[])
        _,report=compose.compose([("a.lua",dict(blank,profile="canvas-v3",supported=self.base["operations"]),0),
            ("b.lua",dict(blank,profile="settings-v1",supported=self.settings["operations"]),0)])
        self.assertEqual((report["profile"],report["remaining"]),("mixed",72))
