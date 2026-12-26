#!/usr/bin/env python3
"""Host-side receiver for the rocollect UMS block device.
Usage: host_collect.py /dev/sdX OUT [--expect-sha HEX | --devsha-file PATH] [--expect-size 30064771072]
 - strict: reads exactly 30,064,771,072 bytes; any short read/EOF aborts, never zero-pads.
 - writes OUT (create-exclusive) while hashing; afterwards prints sha and size.
 - does not write to the block device (opened O_RDONLY).
"""
import os, sys, hashlib, fcntl, stat, json

READ = 30064771072
BLKGETSIZE64 = 0x80081272


def read_devsha_file(path):
    """Read the fixed 4096-byte device-digest file from the small LUN.
    Layout: bytes[0:64] = SHA256 ascii hex, bytes[64] = '\n', bytes[65:4096] = 0.
    Strict: wrong size/newline/non-hex/non-zero tail => raise."""
    b = open(path, 'rb').read(4097)
    if len(b) != 4096: raise ValueError('devsha file size != 4096')
    hx = b[:64]
    if any(c not in b'0123456789abcdef' for c in hx): raise ValueError('devsha hex chars invalid')
    if b[64] != 0x0a: raise ValueError('devsha newline missing at 64')
    if any(b[65:]): raise ValueError('devsha tail not zero')
    return hx.decode()

def main():
    if len(sys.argv) < 3: print(__doc__); sys.exit(2)
    dev, out = sys.argv[1], sys.argv[2]
    expect = None; expsize = READ
    for i,a in enumerate(sys.argv[3:]):
        if a == '--expect-sha': expect = sys.argv[3+i+1].lower()
        if a == '--expect-size': expsize = int(sys.argv[3+i+1])
        if a == '--devsha-file': expect = read_devsha_file(sys.argv[3+i+1])
    st = os.stat(dev)
    if not stat.S_ISBLK(st.st_mode): raise SystemExit('not a block device: '+dev)
    fd = os.open(dev, os.O_RDONLY)
    sz = int.from_bytes(fcntl.ioctl(fd, BLKGETSIZE64, bytes(8)), 'little')
    print('block size', sz, 'expect', expsize, 'OK', sz == expsize)
    if sz != expsize: raise SystemExit('size mismatch')
    h = hashlib.sha256(); off = 0; f = open(out, 'xb')
    try:
        while off < READ:
            want = min(4*1024*1024, READ - off)
            buf = os.pread(fd, want, off)
            if len(buf) != want: raise SystemExit('SHORT READ at %d: %d != %d (abort, no pad)' % (off, len(buf), want))
            f.write(buf); h.update(buf); off += want
    finally:
        f.close(); os.close(fd)
    got = h.hexdigest(); print('size', os.stat(out).st_size, 'sha256', got)
    if expect and got != expect: raise SystemExit('sha mismatch vs --expect-sha')
    print(json.dumps({'out': out, 'size': os.stat(out).st_size, 'sha256': got}))

if __name__ == '__main__': main()
