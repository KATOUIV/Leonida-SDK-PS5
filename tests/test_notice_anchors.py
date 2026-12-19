"""Manifest checks for the six positions supported by Notices v1."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import manifest


class NoticeAnchors(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/beacon/manifest.json").read_text())
        self.caps = set(self.data["permissions"])

    def test_positions(self):
        self.assertFalse(manifest.validate(self.data, self.caps))
        for row in ("top", "bottom"):
            for column in ("left", "center", "right"):
                data = dict(self.data, noticeAnchor=f"{row}-{column}")
                self.assertEqual(manifest.validate(data, self.caps), [])

    def test_invalid_positions(self):
        for value in (True, None, 2, ["top-right"], "top", "center-left", "", "Top-right"):
            data = dict(self.data, noticeAnchor=value)
            self.assertTrue(any("noticeAnchor" in e for e in manifest.validate(data, self.caps)))

    def test_both_permissions_needed(self):
        for key in ("hud.notify", "graphics.draw"):
            data = dict(self.data, noticeAnchor="bottom-left", permissions=sorted(self.caps - {key}))
            self.assertIn("noticeAnchor requires hud.notify and graphics.draw", manifest.validate(data, self.caps))
