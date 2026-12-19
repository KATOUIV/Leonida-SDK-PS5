"""Cross-check the author directory against one exact SDK profile."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from creator_inventory import inventory
from registry import read_registry
from sdk import notices_profile
from simulate import configuration


class CreatorInventory(unittest.TestCase):
    def test_public_names_follow_runtime(self):
        data = read_registry()
        target = notices_profile(data)
        cfg = configuration(data, target)
        guide, record = inventory(data)
        self.assertFalse(record["liveVerified"])
        self.assertEqual(record["operations"], sorted(target["operations"]))
        self.assertEqual(set(record["outsideProfile"]), set(data["operations"]) - set(record["operations"]))
        self.assertEqual(record["content"], {"animation":cfg["catalog"]})
        self.assertEqual(record["discovery"], {k:v["operation"] for k,v in cfg["aliases"].items()})
        self.assertEqual(len(record["buttonNames"]), 15)
        self.assertEqual(len(record["mapSymbols"]), 7)
        self.assertIn("audio", record["outsideCatalog"])
        self.assertIn("vehicle", record["outsideCatalog"])
        for name in ("Audio.play", "Animation.play", "Vehicle.spawn", "Draw.image"):
            self.assertIn(name, record["outsideProfile"])
        for name in ("Timer.every","Timer.after","Events.off","Input.label","Animation.current"):
            self.assertIn(name, record["operations"])
        for item in cfg["catalog"]:
            self.assertIn(item["id"], guide)
