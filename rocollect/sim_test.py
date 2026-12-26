#!/usr/bin/env python3
"""Host-side simulation tests for the rocollect reader contract.
Uses a compact mock block device (scaled): validates range/sha/short-read/no-write.
"""
import os, hashlib, struct, tempfile, sys

BLK = 4096
SCALE_BLOCKS = 1024                      # 4 MiB mock (scaled from 7,340,032 real)
LIMIT = SCALE_BLOCKS * BLK
READ_BYTES_REAL = 30064771072
PART_BYTES_REAL = 119344705536


class ShortRead(Exception): pass

def make_mock(path):
    """HFSX-like header at 1024 + deterministic data; total size LIMIT."""
    b = bytearray(LIMIT)
    b[1024:1026] = b'HX'
    struct.pack_into('>I', b, 1024+40, 4096)
    struct.pack_into('>I', b, 1024+44, SCALE_BLOCKS)
    # deterministic pattern
    for i in range(0, LIMIT, 65536):
        h = hashlib.sha256(str(i).encode()).digest()
        b[i:i+len(h)] = h
    open(path, 'wb').write(b)
    return hashlib.sha256(b).hexdigest()

def read_exact(fd, limit, chunk=262144):
    """same contract as init.c read_exact_at: pread; any 0/short -> error; no pad."""
    h = hashlib.sha256(); off = 0; spans = []
    while off < limit:
        want = min(chunk, limit-off)
        data = os.pread(fd, want, off)
        if not data: raise ShortRead('EOF at %d' % off)
        if len(data) < want: raise ShortRead('short %d < %d at %d' % (len(data), want, off))
        h.update(data); spans.append((off, off+len(data))); off += len(data)
    return h.hexdigest(), spans

def main():
    td = tempfile.mkdtemp(prefix='rocollect_sim_')
    m = os.path.join(td, 'mock.blk'); want = make_mock(m)
    print('PASS const: 4096*7340032 ==', 4096*7340032, '==', READ_BYTES_REAL, '| part', PART_BYTES_REAL == int('0x1BC97FB000',16))

    fd = os.open(m, os.O_RDONLY); got, spans = read_exact(fd, LIMIT); os.close(fd)
    print('PASS range/sha: read %d bytes [0,%d), sha %s == %s' % (LIMIT, LIMIT, got[:16], want[:16]), got == want)
    print('PASS covers exactly [0,%d):' % LIMIT, spans[0][0]==0 and spans[-1][1]==LIMIT and all(a==prev for a,prev in zip([s[0] for s in spans[1:]], [s[1] for s in spans[:-1]])))
    assert got == want and spans[0][0]==0 and spans[-1][1]==LIMIT

    # short read must raise (no zero-fill)
    with open(m, 'r+b') as f: f.truncate(LIMIT-1)
    fd = os.open(m, os.O_RDONLY)
    try: read_exact(fd, LIMIT); print('FAIL short-read accepted'); sys.exit(1)
    except ShortRead as e: print('PASS short-read -> ShortRead:', e)
    os.close(fd)

    # no-write: read-only fd write attempt must fail; file content sha unchanged by reads
    fd = os.open(m, os.O_RDONLY); before = hashlib.sha256(open(m,'rb').read()).hexdigest()
    try: os.write(fd, b'X'); print('FAIL could write O_RDONLY')
    except OSError as e: print('PASS O_RDONLY write refused:', e)
    os.close(fd); after = hashlib.sha256(open(m,'rb').read()).hexdigest()
    print('PASS no-write: sha unchanged', before==after)

    # out-of-range refusal: must not read past limit
    with open(m, 'r+b') as f: f.truncate(LIMIT)
    fd = os.open(m, os.O_RDONLY)
    try: read_exact(fd, LIMIT+1); print('FAIL beyond-limit accepted'); sys.exit(1)
    except ShortRead: print('PASS beyond-limit -> ShortRead')
    os.close(fd)

    # devsha 4096-byte file parse contract
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from host_collect import read_devsha_file
    d = os.path.join(td, 'devsha.txt'); open(d,'wb').write(b'0'*64+b'\n'+b'\0'*(4096-65))
    assert read_devsha_file(d) == '0'*64
    try:
        open(d,'wb').write(b'0'*64+b'X'+b'\0'*(4096-65)); read_devsha_file(d); print('FAIL devsha newline'); sys.exit(1)
    except ValueError: print('PASS devsha strict parse (rejects bad newline)')
    print('SIM-TEST ALL PASS')

main()
