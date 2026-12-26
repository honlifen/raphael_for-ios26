#!/usr/bin/env python3
"""Build rocollect v2: TWRP Linux kernel + RAPHAEL board DTB + minimal initramfs.

Why v2 (2026-12-25 19:0x):
  v1 (out/rocollect.img) reused TWRP's boot v1 layout unchanged: kernel section
  = gzip(TWRP Image) + TWRP's *generic* sm8150 DTB (model "Qualcomm ... SM8150
  v2 SoC", qcom,board-id <0x0 0x0>), plus TWRP recovery_dtbo. On the phone
  `fastboot boot` of v1 returned to stock fastboot without UDC/LUN.
  oosexgang/hakios-xnu-kernel#26 documents the same symptom on raphael:
  ABL aborts with "ApplyOverlay: ufdt apply overlay failed" when it cannot merge
  the stock dtbo overlays onto the DTB inside the boot image.
  The known-good raphael entry image (v101c, header v0) carries the RAPHAEL
  board DTB (model "RAPHAEL", qcom,board-id <0x28 0x0>) appended after a gzip
  kernel stream, and booting it through ABL succeeds on this phone.

v2 therefore follows the entry image's accepted layout:
  - header v0 (page 4096), TWRP's original cmdline/os_version/addresses kept
  - kernel section = TWRP's gzip kernel stream (truncated at end of stream)
                     + RAPHAEL DTB from flash/v101c/raphael-v101c-entry.img
  - ramdisk section = out/initramfs.cpio.gz (unchanged: /init + 6 dirs)
  - no recovery_dtbo / no second stage / no tail
The init binary itself (out/init) is unchanged.
"""
import struct
import zlib
import hashlib
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
TWRP = '/sdcard/Music/raphael26/flash/base/twrp-3.7.1_12-1-raphael.img'
ENTRY = '/sdcard/Music/raphael26/flash/v101c/raphael-v101c-entry.img'
INITRAMFS = os.path.join(ROOT, 'out', 'initramfs.cpio.gz')
OUT = os.path.join(ROOT, 'out', 'rocollect_v2.img')
PAGE = 4096


def gzip_split(b, off, size):
    """Return (compressed gzip stream, trailing bytes) for the kernel section."""
    d = zlib.decompressobj(31)
    raw = d.decompress(b[off:off + size])
    if not d.eof:
        raise SystemExit('kernel gzip stream not complete')
    comp = len(b[off:off + size]) - len(d.unused_data)
    return raw, b[off:off + comp], d.unused_data


def main():
    twrp = open(TWRP, 'rb').read()
    t_ks = struct.unpack_from('<I', twrp, 8)[0]
    t_raw, t_gz, t_dtb = gzip_split(twrp, PAGE, t_ks)
    print('twrp: raw %d gz %d old_dtb %d' % (len(t_raw), len(t_gz), len(t_dtb)))

    entry = open(ENTRY, 'rb').read()
    e_ks = struct.unpack_from('<I', entry, 8)[0]
    e_raw, e_gz, e_dtb = gzip_split(entry, PAGE, e_ks)
    if e_dtb[:4] != b'\xd0\x0d\xfe\xed':
        raise SystemExit('entry trailing bytes are not an FDT')
    print('entry: raw %d gz %d raphael_dtb %d sha256 %s'
          % (len(e_raw), len(e_gz), len(e_dtb),
             hashlib.sha256(e_dtb).hexdigest()))

    ramdisk = open(INITRAMFS, 'rb').read()
    kernel = t_gz + e_dtb

    hdr = bytearray(twrp[:PAGE])  # keep TWRP cmdline, name, os_version, addrs
    struct.pack_into('<I', hdr, 8, len(kernel))
    struct.pack_into('<I', hdr, 16, len(ramdisk))
    struct.pack_into('<I', hdr, 24, 0)   # no second stage
    struct.pack_into('<I', hdr, 28, 0)
    struct.pack_into('<I', hdr, 40, 0)   # header_version = 0
    # zero the v1-only area and stale SHA1 id
    hdr[576:608] = b'\0' * 32
    hdr[1632:PAGE] = b'\0' * (PAGE - 1632)
    # id: same convention the v101c entry builder used, with ramdisk included
    hdr[576:596] = hashlib.sha1(
        kernel + ramdisk + struct.pack('<III', len(kernel), len(ramdisk), 0)
    ).digest()

    rnd = lambda n: (n + PAGE - 1) // PAGE * PAGE
    out = bytearray()
    out += hdr
    out += kernel + b'\0' * (rnd(len(kernel)) - len(kernel))
    out += ramdisk + b'\0' * (rnd(len(ramdisk)) - len(ramdisk))
    with open(OUT, 'wb') as f:
        f.write(out)
    print('wrote', OUT, len(out), 'bytes, sha256', hashlib.sha256(out).hexdigest())


if __name__ == '__main__':
    main()
