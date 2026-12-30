import unittest
from pathlib import Path
import tempfile
from builder.release import catalog, profiles

class Catalog(unittest.TestCase):
    def test_incomplete_or_wrong_arch_rejected(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            with self.assertRaises(FileNotFoundError):
                catalog(folder, 'owner/project', 'v1.2.3')
            for profile in profiles:
                for arch in ['aarch64','x86_64']:
                    for packing in ['upx','raw']:
                        header = b'\x7fELF\x02\x01' + bytes(12)
                        (folder / f'concord-{arch}-{profile}-{packing}').write_bytes(header + (b'\xb7\x00' if arch=='aarch64' else b'\x3e\x00'))
            lines = catalog(folder, 'owner/project', 'v1.2.3').splitlines()
            self.assertEqual(len(lines), 4*len(profiles))
            self.assertIn('https://github.com/owner/project/releases/download/v1.2.3/concord-aarch64-vless-upx', '\n'.join(lines))
            (folder/'concord-x86_64-vless-upx').write_bytes(b'wrong')
            with self.assertRaises(ValueError):
                catalog(folder,'owner/project','v1.2.3')
