"""Static checks. No interpreter or package execution."""
from pathlib import Path
import sys
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from registry import read_registry
from sdk import check_package, hud_profile


class HudProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_registry()
        cls.profile = hud_profile(cls.data)

    def test_examples(self):
        for name in ("speedometer","coordinates"):
            with self.subTest(example=name):
                self.assertEqual(check_package(ROOT/"examples"/name,self.data,self.profile),[])

    def test_non_hud_packages_are_rejected(self):
        for name, operation in (("waypoint","Player.teleportToWaypoint"),("settings","Storage.set")):
            with self.subTest(example=name):
                errors = check_package(ROOT/"examples"/name,self.data,self.profile)
                self.assertTrue(any(operation in e for e in errors))
                self.assertTrue(any("unsupported permission" in e for e in errors))

    def test_profile_consistency(self):
        self.assertEqual(len(self.profile["operations"]),44)
        self.assertEqual(self.profile["permissions"],["graphics.draw","input.read","player.read","vehicle.read"])
        self.assertFalse(any(name.startswith(("Native.","Storage.")) for name in self.profile["operations"]))

    def test_ai_document_matches_hud_only(self):
        text = (ROOT/"llms-hud.txt").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", text, re.M), self.profile["operations"])
        for invalid in ("2048 bytes","512, 4096","Font.load","Font.measure","32 lines","Events.onStop"):
            self.assertNotIn(invalid,text)
        self.assertIn("79 bytes",text)
