import unittest
from pathlib import Path
import tempfile
from builder.release import catalog, profiles
from builder.core import PROTOCOLS

class Catalog(unittest.TestCase):
    def test_incomplete_or_wrong_arch_rejected(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            with self.assertRaises(FileNotFoundError):
                catalog(folder, 'owner/project', 'v1.2.3')
            for profile in profiles:
                for arch, bits, machine in [('aarch64',2,183), ('x86_64',2,62), ('armv7',1,40), ('i686',1,3)]:
                    for packing in (['upx'] if bits == 1 else ['upx','raw']):
                        header = b'\x7fELF' + bytes([bits,1]) + bytes(12)
                        (folder / f'concord-{arch}-{profile}-{packing}').write_bytes(header + bytes([machine,0]))
            lines = catalog(folder, 'owner/project', 'v1.2.3').splitlines()
            self.assertEqual(len(lines), 6*len(profiles))
            self.assertIn('https://github.com/owner/project/releases/download/v1.2.3/concord-aarch64-popular-upx', '\n'.join(lines))
            (folder/'concord-x86_64-popular-upx').write_bytes(b'wrong')
            with self.assertRaises(ValueError):
                catalog(folder,'owner/project','v1.2.3')

    def test_requested_profiles(self):
        self.assertEqual(profiles, {
            'popular':'anytls,hysteria2,naive,vless,wireguard',
            'extended':'anytls,hysteria2,masque,mieru,naive,openvpn,ss,tuic,vless,wireguard',
            'full': ','.join(sorted(PROTOCOLS)),
        })
