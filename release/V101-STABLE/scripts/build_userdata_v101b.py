#!/usr/bin/env python3
"""v101b candidate: same V101 SWBLOB, but with trailing RAW zero padding that pushes the
blob chunk OUT of the final fastboot session (mitigation for "last session not written")."""
import hashlib, os, struct, sys
from pathlib import Path
sys.path.insert(0, '/root/rap-build/gpu-audit')
from merge_userdata import blob_of, parse_swblob
BLK = 4096
ROOT_BLOCKS, BLOB_BLOCK = 0x700000, 0x800000
PAD_EACH = 0x20000            # 512 MiB per RAW zero chunk (< ~786 MB session limit, so no chunk splitting)
ROOT_SRC = '/sdcard/Music/raphael26/build/root-v31j.simg'
BLOB = Path('/root/rap-build/gpu-audit/v101_stable.bin')
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else '/sdcard/Music/raphael26/build/v101b-userdata.simg')
blob = BLOB.read_bytes(); nblk = len(blob) // BLK
src = open(ROOT_SRC, 'rb'); hdr = src.read(28)
magic, maj, minv, fhs, chs, bs, tb, tc, ck = struct.unpack('<IHHHHIIII', hdr)
assert magic == 0xED26FF3A and bs == BLK and tb == ROOT_BLOCKS
out = open(OUT, 'wb'); out.write(hdr); blk = 0
for i in range(tc):
    h = src.read(12); typ, res, sz, ts = struct.unpack('<HHII', h)
    out.write(h)
    if typ == 0xCAC1: out.write(src.read(sz * BLK))
    elif typ == 0xCAC2: out.write(src.read(4))
    blk += sz
assert blk == ROOT_BLOCKS
nchunks = tc
out.write(struct.pack('<HHII', 0xCAC3, 0, BLOB_BLOCK - ROOT_BLOCKS, 12)); nchunks += 1
out.write(struct.pack('<HHII', 0xCAC1, 0, nblk, 12 + nblk * BLK)); out.write(blob); nchunks += 1
zeros = b'\0' * (PAD_EACH * BLK)
for _ in range(2):
    out.write(struct.pack('<HHII', 0xCAC1, 0, PAD_EACH, 12 + PAD_EACH * BLK)); out.write(zeros); nchunks += 1
total = BLOB_BLOCK + nblk + 2 * PAD_EACH
out.seek(16); out.write(struct.pack('<I', total))
out.seek(20); out.write(struct.pack('<I', nchunks))
out.close(); src.close()
s, bb = blob_of(str(OUT)); es = parse_swblob(bb)
bad = [(p, oct(m)) for t, p, m, d in es if t == 1 and m != 0o755]
print('%s %d bytes total_blocks=0x%x chunks=%d blob_entries=%d bad_dirs=%s' % (OUT, OUT.stat().st_size, total, nchunks, len(es), bad))
