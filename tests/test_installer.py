"""Offline installer interoperability. Only the installer runs, never the Lua input."""
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from export_plugin import assemble, receipt
from registry import read_registry
from sdk import host_profile


class Installer(unittest.TestCase):
    def test_self_contained(self):
        page = (ROOT / "api/install.html").read_text(encoding="utf-8")
        editor = (ROOT / "api/explorer.html").read_text(encoding="utf-8")
        common = (ROOT / "tools/plugin-files.js").read_text(encoding="utf-8")
        for text in (page, editor):
            self.assertIn(common, text)
            self.assertIn("default-src 'none'", text)
            self.assertNotIn("<script src=", text)
        self.assertIn("Share mod", editor)
        self.assertIn('id="approve" disabled', page)
        self.assertNotIn("innerHTML", page)
        self.assertNotIn("eval(", page)

    @unittest.skipUnless(shutil.which("node"), "requires Node for browser logic")
    def test_personal_zip(self):
        page = (ROOT / "api/install.html").read_text(encoding="utf-8")
        # Run the trusted offline parser and ZIP writer without the browser UI.
        js = page.split("<script>", 1)[1].split("const $=id=>", 1)[0]
        data = read_registry()
        target = host_profile(data, "symbols-v1")
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            expected = {}
            for example in ("examples/base-menu", "examples/settings", "examples/hourglass",
                            "examples/stopwatch", "samples/atlas-game", "samples/legend"):
                package = ROOT / example
                manifest = json.loads((package / "manifest.json").read_text(encoding="utf-8"))
                permissions = sorted(manifest["permissions"])
                name = package.name + Path(manifest["entry"]).suffix
                raw = assemble(package, manifest, data, target, permissions)
                (folder / name).write_bytes(raw)
                expected[name] = raw, receipt(raw, permissions, target["operations"])
            script = folder / "test.cjs"
            script.write_text(js + r"""
const assert=require('node:assert/strict'),fs=require('node:fs');
if(!globalThis.crypto)globalThis.crypto=require('node:crypto').webcrypto;
(async()=>{
 for(const file of process.argv.slice(2)){
  const raw=fs.readFileSync(file),plan=inspectMod(file,raw);
  const zip=await PluginFiles.gameFiles(plan,rules.order,rules.advance);
  fs.writeFileSync(file+'.zip',new Uint8Array(await zip.arrayBuffer()));
 }
 const name='legend.luau', valid=fs.readFileSync(name);
 for(const other of ['../foo.luau','a.lua','a.luau.grant','con.luau','a.zip','a'.repeat(52)+'.luau'])
  assert.throws(()=>inspectMod(other,valid));
 for(const bad of [Buffer.alloc(0),Buffer.alloc(rules.limit+1),Buffer.from('local L = require("@leonida/sdk")'),
   Buffer.concat([valid,Buffer.from([0])]),valid.subarray(0,-30),
   Buffer.from(valid.toString().replace('["grants"]={"graphics.draw"}','["grants"]={"player.health"}')),
   Buffer.from(valid.toString().replaceAll('graphics.draw','unknown.access')),
   Buffer.from(valid.toString().replace('["hostProfile"]="symbols-v1"','["hostProfile"]="other"'))])
  assert.throws(()=>inspectMod(name,bad));
})().catch(err=>{console.error(err);process.exitCode=1});
""", encoding="utf-8")
            subprocess.run(["node", str(script), *expected], cwd=work, check=True, timeout=30)
            for name, (raw, approval) in expected.items():
                with zipfile.ZipFile(io.BytesIO((folder / (name + ".zip")).read_bytes())) as files:
                    self.assertEqual(files.namelist(), [name, name + ".grant"])
                    self.assertEqual(files.read(name), raw)
                    self.assertEqual(files.read(name + ".grant"), approval)
