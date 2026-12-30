import unittest
from builder import mipsel
from builder.core import ARCHES


class MipselTests(unittest.TestCase):
    def test_only_32bit_little_endian_soft_float(self):
        spec = {"arch":"mips", "llvm-target":mipsel.TRIPLE, "max-atomic-width":32,
                "target-pointer-width":32, "cpu":"mips32r2", "features":"+mips32r2,+soft-float"}
        self.assertEqual(mipsel.target_spec(spec), {**spec, "max-atomic-width":64})
        for key, value in (("llvm-target", "mips-unknown-linux-musl"), ("target-pointer-width", 64),
                           ("features", "+mips32r2"), ("max-atomic-width", 64), ("target-endian", "big")):
            with self.assertRaises(ValueError):
                mipsel.target_spec({**spec, key:value})
        self.assertNotIn("mipsel", ARCHES)

    def test_reject_incompatible_elf(self):
        header = bytearray(52)
        header[:6] = b'\x7fELF\x01\x01'
        header[18] = 8
        header[39] = 0x70
        mipsel.verify_header(header)
        for offset, value in ((4, 2), (5, 2), (18, 3), (39, 0x90)):
            mutated = header.copy()
            mutated[offset] = value
            with self.assertRaises(ValueError):
                mipsel.verify_header(mutated)
