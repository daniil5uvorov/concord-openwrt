import unittest
from builder.core import job, specialize

class BuildTests(unittest.TestCase):
    def test_canonical_cache_key(self):
        self.assertEqual(job("aarch64","vless,ss,vless","upx"), "aarch64/ss,vless/upx")
    def test_reject_input(self):
        for args in [("mips","ss","raw"),("x86_64","","raw"),("x86_64","ss;id","upx"),("aarch64","ss","../raw")]:
            with self.assertRaises(ValueError):
                job(*args)
    def test_outbounds_are_removed(self):
        from pathlib import Path
        repo = Path(".work/concord")
        if not repo.is_dir():
            self.skipTest("fetch pinned Concord to exercise patch")
        import subprocess
        raw = lambda path: subprocess.check_output(["git","-C",repo,"show","HEAD:"+path],text=True)
        factory, config = specialize(raw("crates/proxy/src/build.rs"),raw("crates/config/src/proxy/parse.rs"),"vless")
        self.assertIn("crate::vless::build",factory)
        self.assertNotIn("crate::ssh::build",factory)
        self.assertIn('proxy type',config)
        self.assertIn('"vless"',config.split('proxy_types: vec![')[1].split(']')[0])
        self.assertNotIn('"ssh"',config.split('proxy_types: vec![')[1].split(']')[0])

    def test_upx_receives_executable(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from builder import core
        import os
        with tempfile.TemporaryDirectory() as folder, patch.object(core,"CACHE",Path(folder)):
            raw = Path(folder)/"aarch64/ss/raw/concord"
            raw.parent.mkdir(parents=True)
            raw.write_bytes(b"fixture")
            raw.chmod(0o755)
            def tool(cmd,check):
                if cmd[:2] == ["upx","-9"]:
                    self.assertTrue(os.access(cmd[-1],os.X_OK))
            with patch.object(core.subprocess,"run",tool):
                core.build("aarch64/ss/upx")
