import struct
import unittest
from ipa_layout import layout, PROFILE


class TestLayout(unittest.TestCase):
    def setUp(self):
        b = self.image = bytearray(0xa140)
        b[:7] = b'\x7fELF\x01\x01\x01'
        struct.pack_into('<HHI', b, 16, 2, 164, 1)
        struct.pack_into('<I', b, 28, 52)
        struct.pack_into('<HHH', b, 40, 52, 32, 5)
        struct.pack_into('<8I', b, 52, 0, 0, 0, 0, 212, 0, 0x7000000, 0)
        struct.pack_into('<8I', b, 84, 0, 4096, 0x7000, 0x7000, 6808,
                         8192, 0x2200000, 4096)
        for i, row in enumerate(PROFILE):
            struct.pack_into('<8I', b, 116 + i*32, 1, *row, 0x8000007, 4096)
            b[row[0]] = i + 1

    def metadata(self):
        return self.image[:212] + self.image[4096:10904]

    def test_offsets_and_padding(self):
        end, b = layout(self.image, self.metadata())
        self.assertEqual(end, 0x61c0)
        self.assertEqual((b[0], b[0x6000], b[0x6080]), (1, 2, 3))
        self.assertFalse(any(b[0x5650:0x6000]) or any(b[end:]))

    def test_reject_arm64(self):
        struct.pack_into("<H", self.image, 18, 183)
        with self.assertRaisesRegex(ValueError, "ELF header"):
            layout(self.image, self.metadata())

    def test_bad_segments(self):
        for offset, value in [(140, 7), (160, 0), (192, 65535), (132, 0xffff),
                              (120, 0xfffffffc), (44, 6)]:
            with self.subTest(offset=offset):
                old = self.image[:]
                struct.pack_into('<I', self.image, offset, value)
                with self.assertRaises(ValueError):
                    layout(self.image, self.metadata())
                self.image = old

    def test_truncated_or_wrong_metadata(self):
        for b, m in [(self.image[:-1], self.metadata()), (self.image, b''),
                     (bytes(50260), self.metadata())]:
            with self.assertRaises(ValueError):
                layout(b, m)
