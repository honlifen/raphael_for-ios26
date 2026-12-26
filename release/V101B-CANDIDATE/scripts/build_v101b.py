#!/usr/bin/env python3
"""v101b candidate: V101 SWBLOB + unique marker file, and NO trailing DONT_CARE
(total_blks = 0x800000 + blob_blocks exactly)."""
import hashlib, json, os, pickle, shutil, struct, subprocess, sys, uuid, datetime
from pathlib import Path
sys.path.insert(0, '/root/rap-build/gpu-audit')
from merge_userdata import blob_of, parse_swblob
BLK = 4096
ROOT_BLOCKS = 0x700000
BLOB_BLOCK  = 0x800000
ROOT_SRC = '/sdcard/Music/raphael26/build/root-v31j.simg'
UNION_PKL = '/root/rap-build/gpu-audit/union_final_entries.pkl'
M2V = '/root/rap-build/gpu-audit'
OUT_IMG = Path(sys.argv[1] if len(sys.argv) > 1 else '/sdcard/Music/raphael26/build/v101b-userdata.simg')
OVERLAY = Path('/root/rap-build/gpu-audit/v101b_overlay')
BLOB_BIN = Path('/root/rap-build/gpu-audit/v101b_stable.bin')
MANIFEST = Path('/root/rap-build/gpu-audit/v101b-manifest.json')
REMOVE = {
    '/usr/local/lib/libhot_wall18.dylib', '/usr/local/lib/libhot_wall19.dylib',
    '/private/var/local/wall-v17.log', '/private/var/local/wall-v18.log',
    '/private/var/local/wall-v19.log', '/private/var/local/wallpaper-cache-invalidate',
}
MARKER = '/private/var/local/release-v101b.txt'

def fnv1a64(b):
    h = 0xcbf29ce484222325
    for x in b:
        h ^= x; h = (h * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return h

def main():
    es = pickle.load(open(UNION_PKL, 'rb'))
    for p in REMOVE:
        assert p in es, p
        del es[p]
    build_id = str(uuid.uuid4())
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    marker = ("V101B-STABLE\nbuild_id=%s\nbuilt_utc=%s\nsource=union_final_entries minus 6 diag entries + marker\n"
              "purpose=unique payload_hash so a stale blob cannot masquerade as a fresh deploy\n" % (build_id, now))
    es[MARKER] = (0, 0o644, marker.encode())
    print('entries', len(es), 'marker', MARKER, 'build_id', build_id)

    if OVERLAY.exists(): shutil.rmtree(OVERLAY)
    for path, (typ, mode, data) in es.items():
        p = OVERLAY / path.lstrip('/')
        if typ == 1: p.mkdir(parents=True, exist_ok=True)
        elif typ == 2:
            p.parent.mkdir(parents=True, exist_ok=True)
            if p.exists() or p.is_symlink(): p.unlink()
            os.symlink(data.decode(), p)
        else:
            p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data); os.chmod(p, mode)
    for d in [OVERLAY] + [x for x in OVERLAY.rglob('*') if x.is_dir()]:
        os.chmod(d, 0o755)
    subprocess.check_call([sys.executable, M2V + '/mkswblob.py', str(OVERLAY), str(BLOB_BIN), '--prefix', ''])

    blob = BLOB_BIN.read_bytes()
    assert blob[:8] == b'SWBLOB1\0'
    version, hdr_size = struct.unpack_from('<II', blob, 8)
    total, count = struct.unpack_from('<QI', blob, 16)
    phash = struct.unpack_from('<Q', blob, 32)[0]
    assert version == 1 and hdr_size == 80 and total == len(blob) and total % BLK == 0
    assert phash == fnv1a64(blob[BLK:])
    assert ('%016x' % phash) != 'd1641215ae33526b', 'must not reuse the old payload hash'
    nblk = len(blob) // BLK
    print('SWBLOB total=%d entries=%d hash=%016x blocks=%d' % (total, count, phash, nblk))

    src = open(ROOT_SRC, 'rb'); hdr = src.read(28)
    magic, maj, minv, fhs, chs, bs, tb, tc, ck = struct.unpack('<IHHHHIIII', hdr)
    assert magic == 0xED26FF3A and bs == BLK and tb == ROOT_BLOCKS
    out = open(OUT_IMG, 'wb'); out.write(hdr); blk = 0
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
    total_blocks = BLOB_BLOCK + nblk          # NO trailing padding
    out.seek(16); out.write(struct.pack('<I', total_blocks))
    out.seek(20); out.write(struct.pack('<I', nchunks))
    out.close(); src.close()

    s, bb = blob_of(str(OUT_IMG)); es2 = parse_swblob(bb)
    bad = [(p, oct(m)) for t, p, m, d in es2 if t == 1 and m != 0o755]
    assert not bad, bad
    man = {'image': str(OUT_IMG), 'image_sha256': hashlib.sha256(open(OUT_IMG, 'rb').read()).hexdigest(),
           'image_bytes': OUT_IMG.stat().st_size, 'total_blocks': total_blocks, 'chunks': nchunks,
           'blob': {'total_size': total, 'entry_count': count, 'payload_hash': '%016x' % phash,
                    'block': BLOB_BLOCK, 'byte_offset': BLOB_BLOCK * BLK, 'blocks': nblk,
                    'sha256': hashlib.sha256(blob).hexdigest()},
           'marker': {'path': MARKER, 'build_id': build_id, 'built_utc': now,
                      'sha256': hashlib.sha256(marker.encode()).hexdigest()},
           'entries': [{'path': p, 'type': {0: 'file', 1: 'dir', 2: 'symlink'}[t], 'mode': '0%o' % m,
                        'size': len(d) if t == 0 else 0,
                        'sha256': hashlib.sha256(d).hexdigest() if t == 0 else None,
                        'target': d.decode() if t == 2 else None}
                       for p, (t, m, d) in sorted(es.items())]}
    MANIFEST.write_text(json.dumps(man, indent=1))
    print('IMAGE %s bytes=%d total_blocks=0x%x chunks=%d sha256=%s' % (OUT_IMG, man['image_bytes'], total_blocks, nchunks, man['image_sha256']))
    print('BLOB sha256=%s payload_hash=%016x' % (man['blob']['sha256'], phash))
    print('dir-mode guard OK; marker build_id', build_id)

main()
