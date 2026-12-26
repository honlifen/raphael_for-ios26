#!/usr/bin/env python3
"""Fallback small layer: the SAME V101 SWBLOB as a 2-chunk sparse image
(DONT_CARE 0..0x800000 + RAW blob at block 0x800000). Only needed if the single
full-image flash does not take effect on the device. Not part of the two-image flow."""
import os, struct, subprocess, sys
from pathlib import Path
sys.path.insert(0, '/root/rap-build/gpu-audit')
from merge_userdata import blob_of, parse_swblob
BLOB = Path('/root/rap-build/gpu-audit/v101_stable.bin')
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else '/sdcard/Music/raphael26/release/V101-STABLE/scripts/userdata-v101-blob-small.simg')
BLK, START = 4096, 0x800000
b = BLOB.read_bytes()
assert b[:8] == b'SWBLOB1\0'
n = len(b) // BLK
with open(OUT, 'wb') as f:
    f.write(struct.pack('<IHHHHIIII', 0xED26FF3A, 1, 0, 28, 12, BLK, START + n, 2, 0))
    f.write(struct.pack('<HHII', 0xCAC3, 0, START, 12))
    f.write(struct.pack('<HHII', 0xCAC1, 0, n, 12 + len(b))); f.write(b)
s, bb = blob_of(str(OUT)); es = parse_swblob(bb)
bad = [(p, oct(m)) for t, p, m, d in es if t == 1 and m != 0o755]
print('%s %d bytes total_blocks=0x%x entries=%d bad_dirs=%s' % (OUT, OUT.stat().st_size, START + n, len(es), bad))
sys.exit(1 if bad else 0)
