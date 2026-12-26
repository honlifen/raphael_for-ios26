#!/usr/bin/env python3
"""Build the rocollect boot image: TWRP kernel (same verified raphael kernel) + our minimal initramfs.
Android boot image v1, page 4096. Reuses TWRP's recovery_dtbo section unchanged (repointed).
"""
import struct, os, gzip, sys

def main():
    root = os.path.dirname(os.path.abspath(__file__))
    src = '/sdcard/Music/raphael26/build/twrp-3.7.1_12-1-raphael.img'
    b = open(src, 'rb').read()
    assert b[:8] == b'ANDROID!'
    ps = struct.unpack_from('<I', b, 36)[0]; assert ps == 4096
    ks = struct.unpack_from('<I', b, 8)[0]
    rdo = struct.unpack_from('<Q', b, 1632+4)[0]   # recovery_dtbo_offset (u64 at 1636)
    rds = struct.unpack_from('<I', b, 1632)[0]
    # parse old sections by v1 rules
    rnd = lambda n: (n + ps - 1)//ps*ps
    off = ps
    kernel = b[off:off+ks]; off += rnd(ks)
    rs_old = struct.unpack_from('<I', b, 16)[0]
    # old ramdisk at off
    # recovery_dtbo at rdo
    rdtbo = b[rdo:rdo+rds]
    # what lies at rdo+rds .. end
    tail = b[rdo+rds:]
    newrd = open(os.path.join(root, 'out', 'initramfs.cpio.gz'), 'rb').read()
    # build new: header page (copy old, set sizes & offsets), kernel, new ramdisk, then tail as-is
    hdr = bytearray(b[:ps])
    struct.pack_into('<I', hdr, 16, len(newrd))
    new_rdo = rnd(ps) + rnd(ks) + rnd(len(newrd))
    # keep recovery_dtbo same bytes; repoint offset field
    struct.pack_into('<Q', hdr, 1636, new_rdo)
    struct.pack_into('<I', hdr, 1632, rds)
    # header_size stays 1648
    out = bytearray()
    out += hdr
    out += kernel + b'\0'*(rnd(ks)-ks)
    out += newrd + b'\0'*(rnd(len(newrd))-len(newrd))
    out += rdtbo
    out += tail
    # pad total to 4096 boundary? old file total 64MiB; keep if multiple
    if len(out) % ps: out += b'\0'*(ps - len(out)%ps)
    op = os.path.join(root, 'out', 'rocollect.img')
    open(op, 'wb').write(out)
    print('wrote', op, len(out), 'ramdisk', len(newrd), 'kernel', ks, 'rdo', new_rdo, 'rds', rds)
if __name__=='__main__': main()
