#!/usr/bin/env python3
"""Independent acceptance for V101-STABLE (does NOT reuse the builder's own logic)."""
import hashlib, json, os, struct, sys, zlib
from pathlib import Path

REL = Path(os.environ.get('V101_REL', '/sdcard/Music/raphael26/release/V101-STABLE'))
BOOT = REL / 'boot.img'
UD   = Path(os.environ.get('V101_UD', str(REL / 'userdata.simg')))
STRICT_SESSION = os.environ.get('V101_STRICT', '') == '1'
ROOT_SRC = '/sdcard/Music/raphael26/build/root-v31j.simg'
UNION_PKL = '/root/rap-build/gpu-audit/union_final_entries.pkl'
PARTITION_BYTES = 0x1BC97FB000          # fastboot getvar partition-size:userdata (PROGRESS 2026-12-22)
BLK = 4096
ROOT_BLOCKS = 0x700000
BLOB_BLOCK  = 0x800000
FORBIDDEN = ['libhot_icondiag', 'libhot_tuagents', 'icondump', 'mtl2-tu-debug', 'mtl2-env',
             'wallpaper-cache-invalidate', 'wall-v17.log', 'wall-v18.log', 'wall-v19.log',
             'libhot_wall18', 'libhot_wall19', 'TU_DEBUG', 'sheng-tu-debug']
INJECT_SHA = '3476a8c7ec01ae75c0c9af84ea5e032959f860203026a5f2a24f2a4eb02e498e'
WALLDIAG_SHA = '9a09b27ba2e4c2a00ee9f793c55b725d8b284885065d7784debf721376e2b421'
results = []
def rec(name, state, detail=''):
    results.append((name, state, detail))
    print('[%s] %s %s' % (state, name, detail))

def fnv1a64(b):
    h = 0xcbf29ce484222325
    for x in b:
        h ^= x; h = (h * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return h

class Sparse:
    def __init__(self, path):
        self.f = open(path, 'rb')
        h = self.f.read(28)
        (self.magic, self.maj, self.minv, self.fhs, self.chs, self.bs,
         self.total_blocks, self.chunks, self.ck) = struct.unpack('<IHHHHIIII', h)
        self.chunk_list = []
        off = 28; blk = 0
        for i in range(self.chunks):
            self.f.seek(off)
            typ, res, sz, ts = struct.unpack('<HHII', self.f.read(12))
            self.chunk_list.append((typ, blk, sz, off, ts))
            off += ts
            blk += sz
        self.data_end = off
    def read_block(self, bidx):
        for typ, blk, sz, off, ts in self.chunk_list:
            if blk <= bidx < blk + sz:
                if typ == 0xCAC1:
                    self.f.seek(off + 12 + (bidx - blk) * BLK); return self.f.read(BLK)
                if typ == 0xCAC2:
                    self.f.seek(off + 12); v = self.f.read(4); return v * BLK
                return b'\0' * BLK
        raise IndexError(hex(bidx))

def main():
    # ---------- boot.img ----------
    if not BOOT.exists(): rec('boot.img exists', 'FAIL'); return report()
    b = BOOT.read_bytes()
    rec('boot.img ANDROID! magic', 'PASS' if b[:8] == b'ANDROID!' else 'FAIL')
    ksize = struct.unpack_from('<I', b, 8)[0]
    rec('boot.img kernel payload size sane', 'PASS' if 0 < ksize < len(b) else 'FAIL', 'kernel_size=%d file=%d' % (ksize, len(b)))
    payload = b[4096:4096 + ksize]
    do = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        raw = do.decompress(payload)
    except Exception as e:
        raw = b''; rec('boot.img payload gzip', 'FAIL', str(e))
    if raw:
        rec('boot.img payload gzip', 'PASS', '%d bytes' % len(raw))
        for kw in [b'sweet-blob=0x800000', b'Raphael V56 GPU XNU', b'RAP.BIN', b'rd=ufsroot0', b'GPU console (staging)']:
            rec('boot.img contains %s' % kw.decode(), 'PASS' if kw in raw else 'FAIL')
    # ---------- userdata.simg ----------
    if not UD.exists(): rec('userdata.simg exists', 'FAIL'); return report()
    sp = Sparse(UD)
    rec('userdata.simg sparse magic/block size', 'PASS' if (sp.magic == 0xED26FF3A and sp.bs == BLK) else 'FAIL',
        'magic=%08x bs=%d' % (sp.magic, sp.bs))
    legal = all(t in (0xCAC1, 0xCAC2, 0xCAC3) for t, *_ in sp.chunk_list)
    rec('all sparse chunk types legal', 'PASS' if legal else 'FAIL')
    sum_blocks = sum(sz for _, _, sz, _, _ in sp.chunk_list)
    rec('chunk block sum == total_blks', 'PASS' if sum_blocks == sp.total_blocks else 'FAIL',
        'sum=%d total=%d' % (sum_blocks, sp.total_blocks))
    rec('file size == header+chunk stream', 'PASS' if sp.data_end == UD.stat().st_size else 'FAIL',
        'end=%d size=%d' % (sp.data_end, UD.stat().st_size))
    logical_bytes = sp.total_blocks * BLK
    rec('image fits userdata partition', 'PASS' if logical_bytes <= PARTITION_BYTES else 'FAIL',
        'logical=%d (%.2f GiB) partition=%d (%.2f GiB)' % (logical_bytes, logical_bytes / 2**30, PARTITION_BYTES, PARTITION_BYTES / 2**30))
    # blob position (64-bit math, explicit units)
    blob_byte_off = BLOB_BLOCK * BLK
    rec('blob byte offset is 32 GiB (0x800000000)', 'PASS' if blob_byte_off == 0x800000000 else 'FAIL', hex(blob_byte_off))
    head = sp.read_block(BLOB_BLOCK)
    rec('logical block 0x800000 holds SWBLOB1', 'PASS' if head[:8] == b'SWBLOB1\0' else 'FAIL')
    blk8 = sp.read_block(0x800)
    rec('logical block 0x800 (8 MiB) is NOT the blob', 'PASS' if blk8[:8] != b'SWBLOB1\0' else 'FAIL')
    # HFS region untouched: compare a few blocks with root-v31j
    rs = Sparse(ROOT_SRC)
    same = True; checked = [0, 1, 2, 0x800, 0x1000, 0x12345, 0x3FFFFF, 0x6FFFF0]
    for bidx in checked:
        if sp.read_block(bidx) != rs.read_block(bidx): same = False; rec('HFS block 0x%x differs from root-v31j' % bidx, 'FAIL')
    rec('HFS root region identical to root-v31j (spot checks)', 'PASS' if same else 'FAIL', 'blocks=%s' % [hex(x) for x in checked])
    # blob range vs HFS range
    nblk = None
    for typ, blk, sz, off, ts in sp.chunk_list:
        if typ == 0xCAC1 and blk == BLOB_BLOCK: nblk = sz; blob_off = off + 12
    rec('blob RAW chunk found at block 0x800000', 'PASS' if nblk else 'FAIL')
    if not nblk: return report()
    rec('blob range does not overlap HFS', 'PASS' if BLOB_BLOCK >= ROOT_BLOCKS else 'FAIL',
        'blob=[0x%x,0x%x) hfs=[0,0x%x)' % (BLOB_BLOCK, BLOB_BLOCK + nblk, ROOT_BLOCKS))
    # ---------- SWBLOB integrity ----------
    sp.f.seek(blob_off); blob = sp.f.read(nblk * BLK)
    version, hdr_size = struct.unpack_from('<II', blob, 8)
    total, count = struct.unpack_from('<QI', blob, 16)
    phash = struct.unpack_from('<Q', blob, 32)[0]
    rec('SWBLOB magic/version/hdr_size', 'PASS' if (blob[:8] == b'SWBLOB1\0' and version == 1 and hdr_size == 80) else 'FAIL')
    rec('SWBLOB total_size == chunk size and 4096-aligned', 'PASS' if (total == len(blob) and total % BLK == 0) else 'FAIL', 'total=%d' % total)
    rec('SWBLOB payload_hash == FNV-1a64(payload)', 'PASS' if phash == fnv1a64(blob[BLK:]) else 'FAIL', '%016x' % phash)
    ents = {}; pos = BLK; dup = False; badpath = False
    for i in range(count):
        plen, mode = struct.unpack_from('<HH', blob, pos); typ = blob[pos + 4]; size = struct.unpack_from('<I', blob, pos + 8)[0]
        pos += 16
        path = blob[pos:pos + plen].decode('utf-8', 'surrogateescape'); pos += plen
        data = blob[pos:pos + size] if typ in (0, 2) else b''
        pos += size if typ in (0, 2) else 0
        if path in ents: dup = True
        if not path.startswith('/') or '..' in path.split('/'): badpath = True
        ents[path] = (typ, mode, data)
    rec('SWBLOB entry_count matches parsed entries', 'PASS' if len(ents) == count else 'FAIL', '%d/%d' % (len(ents), count))
    rec('no duplicate paths', 'PASS' if not dup else 'FAIL')
    rec('all paths absolute and traversal-free', 'PASS' if not badpath else 'FAIL')
    rec('all dir entries 0755', 'PASS' if all(m == 0o755 for p, (t, m, d) in ents.items() if t == 1) else 'FAIL',
        str([(p, oct(m)) for p, (t, m, d) in ents.items() if t == 1 and m != 0o755]))
    # ---------- compare with verified v96 union ----------
    import pickle
    union = pickle.load(open(UNION_PKL, 'rb'))
    removed = {'/usr/local/lib/libhot_wall18.dylib', '/usr/local/lib/libhot_wall19.dylib',
               '/private/var/local/wall-v17.log', '/private/var/local/wall-v18.log',
               '/private/var/local/wall-v19.log', '/private/var/local/wallpaper-cache-invalidate'}
    expect = {p: v for p, v in union.items() if p not in removed}
    missing = [p for p in expect if p not in ents]
    extra = [p for p in ents if p not in expect]
    rec('entry set == v96 union minus 6 diagnostic entries', 'PASS' if not missing and not extra else 'FAIL',
        'missing=%s extra=%s' % (missing[:5], extra[:5]))
    diff = [p for p in expect if p in ents and (ents[p][0] != expect[p][0] or ents[p][1] != expect[p][1] or ents[p][2] != expect[p][2])]
    rec('all retained entries byte-identical to verified v96', 'PASS' if not diff else 'FAIL', str(diff[:5]))
    # ---------- formal components ----------
    ic = ents.get('/private/var/local/inject.conf')
    rec('inject.conf is the formal 285B v96 file', 'PASS' if ic and hashlib.sha256(ic[2]).hexdigest() == INJECT_SHA else 'FAIL')
    wd = ents.get('/private/var/local/bin/walldiag')
    rec('walldiag == wallcacheguard v2', 'PASS' if wd and hashlib.sha256(wd[2]).hexdigest() == WALLDIAG_SHA else 'FAIL')
    hits = [p for p in ents if any(k in p for k in FORBIDDEN)]
    rec('no forbidden diagnostic components by path', 'PASS' if not hits else 'FAIL', str(hits))
    txt_hits = []
    for p, (t, m, d) in ents.items():
        if t != 0 or len(d) > 4_000_000: continue
        s = d.decode('utf8', 'ignore')
        for k in ('TU_DEBUG', 'sysmem', 'sheng-tu-debug'):
            if k in s: txt_hits.append((p, k))
    rec('no TU_DEBUG/sysmem config inside any entry', 'PASS' if not txt_hits else 'FAIL', str(txt_hits[:5]))
    # ---------- HFS has no stale stamp ----------
    stamp = False
    rs.f.seek(0)
    # scan root chunk stream for the stamp name (utf8 + utf16be)
    for typ, blk, sz, off, ts in rs.chunk_list:
        if typ != 0xCAC1: continue
        rs.f.seek(off + 12)
        data = rs.f.read(sz * BLK)
        if b'.blob-stamp' in data or '.blob-stamp'.encode('utf-16-be') in data:
            stamp = True; break
    rec('initial HFS contains no .blob-stamp (blob will apply on first boot)', 'PASS' if not stamp else 'FAIL')
    # ---------- fastboot split simulation ----------
    limit = 786_432 * 1024      # observed per-session sparse size (~786 MB)
    sessions = []; cur = []; cur_bytes = 28; cur_blocks = 0
    for typ, blk, sz, off, ts in sp.chunk_list:
        need = 12 + (sz * BLK if typ == 0xCAC1 else (4 if typ == 0xCAC2 else 0))
        if cur and cur_bytes + need > limit:
            sessions.append((cur_blocks, cur)); cur = []; cur_bytes = 28; cur_blocks = 0
        cur.append((typ, blk, sz, off, ts)); cur_bytes += need; cur_blocks += sz
    if cur: sessions.append((cur_blocks, cur))
    cov = 0; ok = True
    for nb, chs in sessions:
        if nb <= 0: ok = False
        cov += nb
    rec('fastboot resparse simulation: coverage complete', 'PASS' if (ok and cov == sp.total_blocks) else 'FAIL',
        'sessions=%d covered=%d total=%d' % (len(sessions), cov, sp.total_blocks))
    blob_session = None
    for i, (nb, chs) in enumerate(sessions):
        for typ, blk, sz, off, ts in chs:
            if typ == 0xCAC1 and blk == BLOB_BLOCK: blob_session = i
    rec('blob chunk lands in a emitted session', 'PASS' if blob_session is not None else 'FAIL',
        'session=%s of %d' % (blob_session, len(sessions)))
    rec('last session non-empty', 'PASS' if sessions and sessions[-1][0] > 0 else 'FAIL')
    last_has_blob = any(typ == 0xCAC1 and blk == BLOB_BLOCK for typ, blk, sz, off, ts in sessions[-1][1])
    if STRICT_SESSION:
        rec('blob is NOT in the final fastboot session', 'PASS' if not last_has_blob else 'FAIL',
            'blob session=%s of %d' % (blob_session, len(sessions)))
    else:
        rec('blob position within sessions (informational)', 'INFO',
            'blob in session %s of %d (0-based)' % (blob_session, len(sessions)))
    rec('device single-flash behaviour', 'UNVERIFIED', 'host-side simulation only; needs one real fastboot flash + first-boot SWEET BLOB log')
    # ---------- manifest ----------
    man = json.loads((REL / 'FILE-MANIFEST.json').read_text())
    bad = 0
    for e in man['entries']:
        p = e['path']
        if p not in ents: bad += 1; continue
        t, m, d = ents[p]
        if e['type'] == 'file' and (hashlib.sha256(d).hexdigest() != e['sha256'] or len(d) != e['size']): bad += 1
    rec('FILE-MANIFEST.json matches unpacked blob', 'PASS' if bad == 0 else 'FAIL', 'mismatches=%d' % bad)
    report()

def report():
    out = ['# VALIDATION-REPORT (V101-STABLE)', '',
           'Generated by scripts/verify_release.py (independent parser).', '',
           '| check | state | detail |', '|---|---|---|']
    for n, s, d in results:
        out.append('| %s | %s | %s |' % (n, s, d.replace('|', '/')))
    (REL / 'VALIDATION-REPORT.md').write_text('\n'.join(out) + '\n')
    fails = [r for r in results if r[1] == 'FAIL']
    print('\nTOTAL %d checks, FAIL=%d' % (len(results), len(fails)))
    sys.exit(1 if fails else 0)

main()
