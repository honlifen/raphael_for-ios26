#!/usr/bin/env python3
"""V101-STABLE userdata.simg builder.

Layout (all offsets in 4096-byte LOGICAL BLOCKS unless stated):
    blocks [0x000000, 0x700000)  = root-v31j HFS root volume, copied verbatim (28 GiB)
    blocks [0x700000, 0x800000)  = DONT_CARE gap (4 GiB, outside the HFS)
    blocks [0x800000, 0x800000+N)= RAW SWBLOB1 (final stable layer)
    blocks [.., +0x1000)         = trailing DONT_CARE padding (guards "last chunk dropped")

sweet-blob=0x800000 is a BLOCK NUMBER (kernel: sweet_ufs_part_read(blk4k,...)),
so the blob lives at byte offset 0x800000 * 4096 = 0x800000000 = 32 GiB.
It is NEVER written at 8 MiB / block 0x800 / block 2048 / inside the HFS.
"""
import hashlib, os, pickle, shutil, struct, subprocess, sys
from pathlib import Path

BLK = 4096
ROOT_BLOCKS   = 0x700000          # root-v31j covers 28 GiB
BLOB_BLOCK    = 0x800000          # sweet-blob block number (boot arg)
PAD_BLOCKS    = 0x1000            # trailing DONT_CARE (16 MiB)
ROOT_SRC      = '/sdcard/Music/raphael26/build/root-v31j.simg'
UNION_PKL     = '/root/rap-build/gpu-audit/union_final_entries.pkl'
M2V           = '/root/rap-build/gpu-audit'
OUT_DIR       = Path('/sdcard/Music/raphael26/release/V101-STABLE')
OVERLAY       = Path('/root/rap-build/gpu-audit/v101_overlay')
BLOB_BIN      = Path('/root/rap-build/gpu-audit/v101_stable.bin')
OUT_IMG       = OUT_DIR / 'userdata.simg'

# entries removed from the verified v96 union: diagnostic/experimental residue only
REMOVE = {
    '/usr/local/lib/libhot_wall18.dylib',        # v18 icon-diag dylib (unreferenced)
    '/usr/local/lib/libhot_wall19.dylib',        # v19 icon-diag dylib (unreferenced)
    '/private/var/local/wall-v17.log',           # diag log
    '/private/var/local/wall-v18.log',           # diag log
    '/private/var/local/wall-v19.log',           # diag log
    '/private/var/local/wallpaper-cache-invalidate',  # one-shot cache flag (fresh root needs none)
}

def fnv1a64(b):
    h = 0xcbf29ce484222325
    for x in b:
        h ^= x
        h = (h * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return h

def main():
    es = pickle.load(open(UNION_PKL, 'rb'))
    for p in REMOVE:
        if p not in es:
            raise SystemExit('expected entry missing: %s' % p)
        del es[p]
    print('entries after cleanup:', len(es))

    if OVERLAY.exists():
        shutil.rmtree(OVERLAY)
    for path, (typ, mode, data) in es.items():
        p = OVERLAY / path.lstrip('/')
        if typ == 1:
            p.mkdir(parents=True, exist_ok=True)
        elif typ == 2:
            p.parent.mkdir(parents=True, exist_ok=True)
            if p.exists() or p.is_symlink():
                p.unlink()
            os.symlink(data.decode(), p)
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            os.chmod(p, mode)
    # every directory 0755 (kernel chmods EXISTING dirs to the blob mode -> 0700 would brick the system)
    for d in [OVERLAY] + [x for x in OVERLAY.rglob('*') if x.is_dir()]:
        os.chmod(d, 0o755)
    subprocess.check_call([sys.executable, M2V + '/mkswblob.py', str(OVERLAY), str(BLOB_BIN), '--prefix', ''])

    blob = BLOB_BIN.read_bytes()
    assert blob[:8] == b'SWBLOB1\0'
    version, hdr_size = struct.unpack_from('<II', blob, 8)
    total, count = struct.unpack_from('<QI', blob, 16)
    payload_hash = struct.unpack_from('<Q', blob, 32)[0]
    assert version == 1 and hdr_size == 80 and total == len(blob) and total % BLK == 0
    assert payload_hash == fnv1a64(blob[BLK:]), 'payload hash mismatch'
    nblk = len(blob) // BLK
    print('SWBLOB ok: total=%d entries=%d hash=%016x blocks=%d' % (total, count, payload_hash, nblk))

    # --- read root-v31j chunk stream verbatim ---
    src = open(ROOT_SRC, 'rb')
    hdr = src.read(28)
    magic, maj, minv, fhs, chs, bs, tb, tc, ck = struct.unpack('<IHHHHIIII', hdr)
    assert magic == 0xED26FF3A and bs == BLK and tb == ROOT_BLOCKS, (hex(magic), bs, hex(tb))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = open(OUT_IMG, 'wb')
    out.write(hdr)
    blk = 0
    for i in range(tc):
        h = src.read(12)
        typ, res, sz, ts = struct.unpack('<HHII', h)
        assert typ in (0xCAC1, 0xCAC2, 0xCAC3), hex(typ)
        out.write(h)
        if typ == 0xCAC1:
            out.write(src.read(sz * BLK))
        elif typ == 0xCAC2:
            out.write(src.read(4))
        blk += sz
    assert blk == ROOT_BLOCKS, hex(blk)
    nchunks = tc
    # gap
    gap = BLOB_BLOCK - ROOT_BLOCKS
    out.write(struct.pack('<HHII', 0xCAC3, 0, gap, 12)); nchunks += 1
    # blob
    out.write(struct.pack('<HHII', 0xCAC1, 0, nblk, 12 + nblk * BLK))
    out.write(blob); nchunks += 1
    # trailing padding
    out.write(struct.pack('<HHII', 0xCAC3, 0, PAD_BLOCKS, 12)); nchunks += 1
    total_blocks = BLOB_BLOCK + nblk + PAD_BLOCKS
    out.seek(16); out.write(struct.pack('<I', total_blocks))
    out.seek(20); out.write(struct.pack('<I', nchunks))
    out.close(); src.close()
    print('userdata.simg written: %d bytes, total_blocks=0x%x, chunks=%d' % (OUT_IMG.stat().st_size, total_blocks, nchunks))

    # manifest for the release
    man = {'blob': {'total_size': total, 'entry_count': count, 'payload_hash': '%016x' % payload_hash,
                    'block': BLOB_BLOCK, 'byte_offset': BLOB_BLOCK * BLK, 'blocks': nblk},
           'entries': []}
    for path, (typ, mode, data) in sorted(es.items()):
        man['entries'].append({'path': path, 'type': {0: 'file', 1: 'dir', 2: 'symlink'}[typ],
                               'mode': '0%o' % mode, 'size': len(data) if typ == 0 else 0,
                               'sha256': hashlib.sha256(data).hexdigest() if typ == 0 else None,
                               'target': data.decode() if typ == 2 else None})
    (OUT_DIR / 'FILE-MANIFEST.json').write_text(__import__('json').dumps(man, indent=1))
    print('FILE-MANIFEST.json entries:', len(man['entries']))

main()
