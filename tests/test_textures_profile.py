"""Static profile and PNG tests. No interpreter, mod or installed asset is required."""
import json
from pathlib import Path
import re
from struct import pack
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import lua_contract
import native_guides
import sdk
import simulate
from texture_assets import read_textures
import typecheck


ADDED = ("Draw.image", "Texture.load", "Texture.release", "Texture.size")


def png(width=1, height=1, padding=0):
    """Grayscale and alpha, including nonopaque samples. Padding is an ancillary chunk."""
    def chunk(tag, data):
        return pack(">I", len(data)) + tag + data + pack(">I", zlib.crc32(tag+data))

    header = pack(">IIBBBBB", width, height, 8, 4, 0, 0, 0)
    rows = (b"\x00" + bytes([35, 91]) * width) * height
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"paDd", bytes(padding))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


class TexturesProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = sdk.read_registry()
        cls.base = sdk.notices_profile(cls.data)
        cls.target = sdk.textures_profile(cls.data)
        cls.ref = sdk.profile_reference(cls.data, cls.target)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "badge"
        self.root.mkdir()
        self.icons = self.root / "assets/icons"
        self.badge = self.icons / "badge.png"

    def package(self, language="lua", grants=("graphics.assets", "graphics.draw"), source=""):
        manifest = dict(entry="main."+language, id="org.example.badge", name="Badge", author="SDK",
                        permissions=list(grants), sdk="0.1.0", version="0.1.0")
        (self.root/"manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (self.root/manifest["entry"]).write_text(source, encoding="utf-8")
        return manifest

    def test_exact_extension_and_limits(self):
        target = self.target
        self.assertEqual(sdk.TEXTURES_PROFILES, ("textures-v1", "symbols-v1"))
        self.assertEqual(sdk.PROFILE_LABELS[target["name"]], "Textures v1")
        self.assertEqual((target["status"], target["liveVerified"]), ("experimental", False))
        self.assertEqual((len(target["operations"]), len(target["permissions"])), (117, 19))
        self.assertEqual(target["operations"], sorted(self.base["operations"] + list(ADDED)))
        self.assertEqual(target["permissions"], sorted(self.base["permissions"] + ["graphics.assets"]))
        for key in ("ranges", "alsoRequires"):
            self.assertEqual(target[key], self.base[key])
        self.assertEqual(target["limits"], dict(self.base["limits"], assets=4, textureEdge=128,
            texturePixels=4096, textureBytes=16384, textureFileBytes=4194304,
            sharedTextures=4, sharedTexturePixels=4096))
        for name in sdk.PROFILE_LABELS:
            if name not in ("textures-v1", "symbols-v1"):
                previous = sdk.host_profile(self.data, name)
                self.assertEqual(previous["limits"]["assets"], 0)
                self.assertNotIn("graphics.assets", previous["permissions"])
                self.assertTrue(set(ADDED).isdisjoint(previous["operations"]))

    def test_reject_drift(self):
        for change in (dict(operations=self.base["operations"]), dict(permissions=self.base["permissions"]),
                       dict(alsoRequires={}), dict(ranges={}), dict(liveVerified=True),
                       dict(limits=dict(self.target["limits"], assets=5)),
                       dict(limits=dict(self.target["limits"], texturePixels=4097))):
            def load(path):
                return dict(self.target, **change) if path.stem == "textures-v1" else json.loads(path.read_text())
            with self.subTest(change=change), patch.object(sdk, "load", side_effect=load), self.assertRaises(ValueError):
                sdk.textures_profile(self.data)

    def test_config_and_permissions(self):
        original = simulate.configuration(self.data, self.base)
        cfg = simulate.configuration(self.data, self.target)
        self.assertTrue(cfg["textures"] and cfg["advanceClock"] and cfg["rotation"])
        self.assertEqual(cfg["hostProfile"], "textures-v1")
        self.assertEqual(cfg["limits"]["draw"], dict(original["limits"]["draw"],
            textures=4, textureEdge=128, textureBytes=16384))
        self.assertEqual(cfg["limits"]["package"]["assetFileBytes"], 4194304)
        self.assertEqual(original["limits"]["package"]["assetFileBytes"], 8388608)
        self.assertEqual(len(cfg["aliases"]), 31)
        self.assertEqual(cfg["aliases"], original["aliases"])
        self.assertEqual(cfg["registry"]["HUD.notify"]["permissions"], ["hud.notify", "graphics.draw"])
        for name in ADDED:
            self.assertEqual(cfg["registry"][name]["permissions"],
                             ["graphics.draw" if name == "Draw.image" else "graphics.assets"])
        self.assertIn("UNSUPPORTED", self.ref["operations"]["Draw.image"]["errors"])
        self.assertNotIn("TTF", self.ref["capabilities"]["graphics.assets"])
        self.assertNotIn("textures", original)
        self.assertEqual(simulate.configuration(self.data, self.base), original)

    def test_empty_and_undeclared_assets(self):
        self.package(grants=())
        self.assertEqual(read_textures(self.root), {})
        self.assertEqual(sdk.check_package(self.root, self.data, self.target), [])
        self.icons.mkdir(parents=True)
        self.assertEqual(read_textures(self.root), {})
        self.badge.write_bytes(png())
        errors = sdk.check_package(self.root, self.data, self.target)
        self.assertEqual(errors, ["PNG assets require graphics.assets"])
        self.assertEqual(sdk.inspect_package(self.root, self.data, self.target)["errors"], errors)
        self.package(grants=("graphics.assets",))
        report = sdk.inspect_package(self.root, self.data)
        self.assertEqual([k for k, errors in report["profiles"].items() if not errors], ["textures-v1", "symbols-v1"])

    def test_nested_pixels_and_file_counts(self):
        self.package()
        self.icons.mkdir(parents=True)
        raw = png(32,32)
        for i in range(4):
            (self.icons/f"{i}.png").write_bytes(raw)
        images = read_textures(self.root)
        self.assertEqual(list(images), [f"assets/icons/{i}.png" for i in range(4)])
        self.assertEqual(images["assets/icons/0.png"], dict(kind="png", width=32, height=32,
                         bytes=len(raw), rgba=bytes([35,35,35,91])*1024))
        self.assertEqual(sdk.check_package(self.root, self.data, self.target), [])
        self.badge.write_bytes(png())
        with self.assertRaisesRegex(ValueError, "4 PNG"):
            read_textures(self.root)

    def test_edge_and_total_pixel_limits(self):
        self.package()
        self.icons.mkdir(parents=True)
        self.badge.write_bytes(png(128,32))
        self.assertEqual(sdk.check_package(self.root, self.data, self.target), [])
        (self.root/"assets/extra.png").write_bytes(png())
        with self.assertRaisesRegex(ValueError, "4096"):
            read_textures(self.root)
        (self.root/"assets/extra.png").unlink()
        for w,h in ((129,1), (1,129)):
            self.badge.write_bytes(png(w,h))
            with self.subTest(width=w), patch("png_data.decode") as decoder:
                with self.assertRaisesRegex(ValueError, "128"):
                    read_textures(self.root)
                decoder.assert_not_called()

    def test_exact_file_limit_and_corrupt_data(self):
        self.package()
        self.icons.mkdir(parents=True)
        raw = png(padding=4194304-len(png()))
        self.badge.write_bytes(raw)
        self.assertEqual(sdk.check_package(self.root, self.data, self.target), [])
        for bad in (raw+b"!", b"", png()[:-1], png()[:-1]+b"0", b"not png"):
            self.badge.write_bytes(bad)
            with self.subTest(size=len(bad)), self.assertRaises(ValueError):
                read_textures(self.root)
            self.assertTrue(sdk.check_package(self.root, self.data, self.target))

    def test_paths_and_other_formats(self):
        self.package()
        self.icons.mkdir(parents=True)
        for name in ("font.ttf", "badge.PNG", "a b.png", ".png"):
            path = self.icons/name
            path.write_bytes(png())
            with self.subTest(name=name), self.assertRaises(ValueError):
                read_textures(self.root)
            self.assertTrue(sdk.check_package(self.root, self.data, self.target))
            path.unlink()
        self.badge.symlink_to(self.root/"main.lua")
        with self.assertRaises(ValueError):
            read_textures(self.root)
        self.badge.unlink()
        self.icons.rmdir()
        self.icons.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            read_textures(self.root)

    def test_static_editor_and_metadata_only_bootstrap(self):
        self.icons.mkdir(parents=True)
        raw = png(3,2)
        self.badge.write_bytes(raw)
        for language in ("lua", "luau"):
            manifest = self.package(language, source='local L = require("@leonida/sdk")\n')
            with self.subTest(language=language), tempfile.TemporaryDirectory() as work:
                report = typecheck.snapshot(Path(work), self.root, self.data, self.target, language)
                self.assertEqual(report["errors"], [])
                self.assertEqual((Path(work)/"assets/icons/badge.png").read_bytes(), raw)
                self.assertEqual([r["path"] for r in report["files"]], [manifest["entry"]])
                code = simulate.bootstrap(self.root, manifest, self.data, {"steps":[]}, self.target)
                metadata = {"assets/icons/badge.png":dict(width=3, height=2, kind="png", bytes=len(raw))}
                self.assertIn('["assets"]='+simulate.lua(metadata), code)
                (self.root/manifest["entry"]).unlink()

    def test_documented_source_and_fixture(self):
        guide = (ROOT/"docs/guides/textures.md").read_text()
        source = re.search(r"```lua\n(.*?)\n```", guide, re.S)[1]
        manifest = self.package(source=source)
        self.icons.mkdir(parents=True)
        self.badge.write_bytes(png())
        self.assertEqual(sdk.check_package(self.root, self.data, self.target), [])
        self.assertEqual(lua_contract.check(source, self.ref), [])
        fixture = self.root.parent/"steps.json"
        fixture.write_text(re.search(r"```json\n(.*?)\n```", guide, re.S)[1])
        self.assertEqual(len(simulate.load_fixture(fixture, manifest["permissions"])["steps"]), 5)

    def test_matrix_and_authoring_material(self):
        files = build.outputs(self.data)
        text = files["llms-textures.txt"]
        self.assertIn((ROOT/"docs/guides/textures.md").read_text().strip(), text)
        self.assertEqual(re.findall(r"^### ([A-Z]\w*\.\w+)$", text, re.M), self.target["operations"])
        self.assertEqual(len(re.findall(r"^## examples/[^/]+/manifest\.json$", text, re.M)), 19)
        self.assertIn("llms-textures.txt", files["llms.txt"])
        self.assertIn("spec/textures-v1.json", files["llms.txt"])
        self.assertIn("docs/guides/textures.md", files["api/compatibility.md"])
        self.assertNotIn("### Texture.load", files["llms-notices.txt"])
        matrix = json.loads(files["api/compatibility.json"])["operations"]
        for name in ADDED:
            self.assertEqual(matrix[name]["profiles"], ["textures-v1", "symbols-v1"])
        targets = [sdk.host_profile(self.data, key) for key in sdk.PROFILE_LABELS]
        _, index = native_guides.reference(self.data, targets)
        for table in ("guides", "framework"):
            self.assertTrue(all(("textures-v1" in row["profiles"]) == ("notices-v1" in row["profiles"])
                                for row in index[table]))
