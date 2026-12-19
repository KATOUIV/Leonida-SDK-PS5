"""Static validation of map diagnostics. Does not execute a mod."""
import copy
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from map_preview import CAP, render_map
from registry import load, read_registry
from sdk import inspect_package


def marker(idx):
    return dict(id=idx,tracked=False,position=dict(x=1,y=5,z=0),
                style=dict(icon="flag",label="Scout",scale=1,nearbyOnly=False,
                           color=dict(r=230,g=200,b=180,a=255)))


def trace(*markers):
    return dict(frames=[dict(map=dict(blips=list(markers)))])


class MapPreview(unittest.TestCase):
    def test_literal_labels(self):
        item=marker(1)
        item["style"]["label"]="<script>&\"A\""
        svg=render_map(trace(item))
        self.assertNotIn("<script>",svg)
        root=ET.fromstring(svg)
        self.assertIn(item["style"]["label"],list(root.itertext()))

    def test_extremes(self):
        items=[marker(i+1) for i in range(CAP)]
        icons=load(ROOT/"spec/modules/gameplay.json")["types"]["BlipIcon"]["values"]
        for i,item in enumerate(items):
            item["style"]["icon"]=icons[i%len(icons)]
            item["position"]["x"]=i*5000-60000
        full=trace(*items)
        original=copy.deepcopy(full)
        root=ET.fromstring(render_map(full))
        self.assertEqual(full,original)
        self.assertGreater(int(root.attrib["height"]),720)
        self.assertEqual(len(root.findall(".//{*}path")),CAP*2)
        self.assertIn("No visible markers",render_map(trace()))
        with self.assertRaises(ValueError):
            render_map(trace(*items,marker(CAP+1)))

    def test_fixed_view_across_movement(self):
        trip=trace(marker(1))
        second=copy.deepcopy(trip["frames"][0])
        second["map"]["blips"][0]["position"]["x"]=1100
        trip["frames"].append(second)
        def poses(i):
            return [n.attrib["transform"] for n in ET.fromstring(render_map(trip,i)).findall(".//{*}g")]
        self.assertNotEqual(poses(0)[0],poses(1)[0])
        self.assertEqual(poses(0)[1],poses(1)[1])

    def test_bad_trace(self):
        for bad in (None, {}, {"frames":[{}]}, trace(marker(1),marker(1)), trace(True)):
            with self.assertRaises(ValueError):
                render_map(bad)
        for key,value in (("scale",True),("scale",float("inf")),("icon","_player"),("icon",[]),
                          ("label","bad\u0085label"),("label","x"*49),("nearbyOnly",1)):
            item=marker(2)
            item["style"][key]=value
            with self.assertRaises(ValueError):
                render_map(trace(item))
        for index in (-1,1,False):
            with self.assertRaises(ValueError):
                render_map(trace(),index)

    def test_profile_support(self):
        report=inspect_package(ROOT/"examples/fieldnotes",read_registry())
        self.assertEqual([name for name, errors in report["profiles"].items() if not errors], ["map-v1", "motion-v1", "canvas-v4", "status-v1", "controls-v1", "analog-v1", "canvas-v5", "rider-v1", "canvas-v6", "pursuit-v1", "clock-v1", "notices-v1", "textures-v1", "symbols-v1"])
