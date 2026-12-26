import struct
import unittest
import uuid

from verify_menu import files, sections, verify_modules


class MenuChecks(unittest.TestCase):
    def test_reject_short_section(self):
        with self.assertRaises(ValueError):
            list(sections(b"\x03\x00\x00\x10"))

    def test_volume_header_and_missing_drivers(self):
        blob=bytearray(256)
        struct.pack_into("<Q4sIH",blob,32,len(blob),b"_FVH",0,72)
        struct.pack_into("<H",blob,50,-sum(struct.unpack_from("<36H",blob))&65535)
        guid=uuid.UUID("9b665204-a133-47a2-9396-9e2b370a4e25")
        blob[72:88]=guid.bytes_le
        blob[92]=24
        blob[96:]=b"\xff"*160
        self.assertEqual(list(files(blob)),[(str(guid).upper(),b"")])
        with self.assertRaises(ValueError):
            verify_modules(blob,None)
        blob[50]^=1
        with self.assertRaises(ValueError):
            list(files(blob))
