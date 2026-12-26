import gzip
from pathlib import Path
import struct
import unittest
from live_map import check, FD, SPLASH, ranges
from verify_aloha import validate


class MemoryChecks(unittest.TestCase):
    def test_ranges(self):
        self.assertEqual(list(ranges([1, 0, 0, 4096])), [(1 << 32, 4096)])
        with self.assertRaises(ValueError):
            list(ranges([0, 1]))

    def test_boundaries(self):
        addr, size = FD
        regions = [("cont_splash_region@9c000000", SPLASH), ("after", (addr+size, 256))]
        check([FD], regions)
        for mem, reserved in [([], regions), ([FD], []), ([FD], regions+[("bad",(addr-64,65))])]:
            with self.assertRaises(ValueError):
                check(mem,reserved)


class FirmwareChecks(unittest.TestCase):
    def test_payload(self):
        shim = Path("build/BootShim.bin").read_bytes()
        dtb = Path("build/aloha.dtb").read_bytes()
        fd = bytearray(0x300000)
        fd[40:44] = b"_FVH"
        payload = gzip.compress(shim + fd) + dtb
        image = bytearray(4096 + (len(payload)+4095)//4096*4096)
        struct.pack_into("<8s9I",image,0,b"ANDROID!",len(payload),0,0,0,0,0,0,4096,0)
        image[4096:4096+len(payload)] = payload
        self.assertFalse(validate(image,fd,shim)["boot_verified"])
        for index in (0,36,4096+len(payload)-1):
            image[index] ^= 1
            with self.assertRaises(ValueError):
                validate(image,fd,shim)
            image[index] ^= 1
        with self.assertRaises(ValueError):
            validate(image + bytes(4096), fd, shim)
        struct.pack_into("<I", image, 16, 6)
        with self.assertRaises(ValueError):
            validate(image, fd, shim)
        image.extend(b"dummy\n".ljust(4096, b"\0"))
        self.assertEqual(validate(image, fd, shim)["ramdisk_bytes"], 6)
        for index in (-4096, -1, 16):
            image[index] ^= 1
            with self.assertRaises(ValueError):
                validate(image, fd, shim)
            image[index] ^= 1
        fd[100] ^= 1
        with self.assertRaises(ValueError):
            validate(image,fd,shim)
