"""Raphael v101c userland only. Offline sparse SWBLOB v2 pair. No device I/O."""
from pathlib import Path
import hashlib
import plistlib
import struct

BLOCK = 4096
OFFSET = 0x800000
LOCAL = '/private/var/local/'
PLIST = '/System/Library/xpc/launchd.plist'
QMI = LOCAL + 'bin/qmicli'
FW = LOCAL + 'fw/modem/modem_pr/'
JOBS = '/System/Library/LaunchDaemons/'
SERVICES = ['com.apple.commcenter.coretelephony.xpc', 'com.apple.commcenter.xpc']
ENTRY = struct.Struct('<HHBBHIHH')
HDR = struct.Struct('<8sIIQIIQ')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def checked(path, digest):
    data = path.read_bytes()
    require(sha(data) == digest, 'unexpected file ' + path.name)
    return data


def edit(raw):
    cfg = plistlib.loads(raw)
    jobs = cfg['LaunchDaemons']
    require(JOBS + 'org.iosonpixel.wland.plist' in jobs, 'missing wland')
    for j in jobs.values():
        require(not set(j.get('MachServices', {})).intersection(SERVICES), 'duplicate XPC')
    for name, args in [('cellulard', ['/var/local/bin/cellulard']),
                       ('cellprobe', ['/var/local/bin/qmicli', '--wait', '120'])]:
        label = 'org.iosonpixel.' + name
        key = JOBS + label + '.plist'
        require(key not in jobs and all(j.get('Label') != label for j in jobs.values()), 'duplicate job')
        job = dict(Label=label, ProgramArguments=args, RunAtLoad=True, UserName='root',
                   ProcessType='Interactive', KeepAlive=name == 'cellulard',
                   EnvironmentVariables={'PATH': '/var/local/bin:/usr/bin:/bin:/usr/sbin:/sbin'},
                   StandardErrorPath=LOCAL + name + '.log', StandardOutPath=LOCAL + name + '.log')
        if name == 'cellulard':
            job['MachServices'] = dict.fromkeys(SERVICES, True)
        jobs[key] = job
    result = plistlib.dumps(cfg, fmt=plistlib.FMT_BINARY, sort_keys=False)
    require(plistlib.loads(result) == cfg, 'plist roundtrip')
    return result


def fnv(data):
    h = 0xcbf29ce484222325
    for x in data:
        h = ((h ^ x) * 0x100000001b3) & 0xffffffffffffffff
    return h


def prefix(n):
    require(n > 0 and not n % BLOCK, 'size')
    return (struct.pack('<IHHHHIIII', 0xed26ff3a, 1, 0, 28, 12, BLOCK, OFFSET+n//BLOCK, 2, 0)
            + struct.pack('<HHII', 0xcac3, 0, OFFSET, 12)
            + struct.pack('<HHII', 0xcac1, 0, n//BLOCK, n+12))


def entry(path, data):
    require(path in (PLIST, QMI) or path.startswith(FW), 'unexpected destination')
    require(all(c not in ('', '.', '..') for c in path[1:].split('/')), 'invalid path')
    path_bytes = path.encode('ascii')
    require(0 < len(path_bytes) < 255 and (data or path == FW + 'mcfg/configs/mcfg_hw/oem_hw.txt'), 'invalid entry')
    mode = 0o755 if path == QMI else 0o644
    # v2 preserve existing owner and mode for the two installed files.
    flags = 3 if path in (QMI, PLIST) else 0
    return ENTRY.pack(len(path_bytes), mode, 0, flags, 0, len(data), 0, 0) + path_bytes + data


def pack(files):
    data = b''.join(entry(k, v) for k, v in files.items())
    data += bytes(-len(data) % BLOCK)
    n = BLOCK + len(data)
    hdr = HDR.pack(b'SWBLOB1\0', 2, 80, n, len(files), 0, fnv(data))
    return prefix(n) + hdr.ljust(BLOCK, b'\0') + data


def verify(img, files):
    n = len(img) - 52
    require(img[:52] == prefix(n) and n < 172113920, 'unsafe sparse range')
    blob = img[52:]
    require(HDR.unpack_from(blob) == (b'SWBLOB1\0', 2, 80, n, len(files), 0, fnv(blob[BLOCK:])), 'header/hash')
    require(not any(blob[HDR.size:BLOCK]), 'header padding')
    pos = BLOCK
    for path, data in files.items():
        length, mode, kind, flags, uid, size, gid, reserved = ENTRY.unpack_from(blob, pos)
        pos += 16
        require((kind, uid, gid, reserved) == (0, 0, 0, 0), 'metadata')
        require(mode == (493 if path == QMI else 420), 'mode')
        require(flags == (0 if path.startswith(FW) else 3), 'flags')
        require(blob[pos:pos+length].decode() == path, 'path')
        pos += length
        require(blob[pos:pos+size] == data, 'content')
        pos += size
    require(0 <= n-pos < BLOCK and not any(blob[pos:]), 'padding')


def inputs(root):
    base = root / 'base'
    checked(base / 'private/var/local/bin/cellulard', 'afde4c8465b9826c1ffd959fc397c0569bbba90ce7fc610b950fe6f74fd06e51')
    checked(base / 'private/var/local/fw/modem/modem.mdt', '912a5258535ba034bfb63c2893a2fc8131d5ba518568ed10884e28c614592a56')
    require((base / 'private/var/local/.blob-stamp').read_bytes() == b'002af3fad6c6b5aa:v2\n', 'wrong layer')
    original = checked(base / PLIST[1:], '7962344aab250f946fce79c22f0805f4183a80fced6b6f7dc23c51dca68200a9')
    old = checked(base / QMI[1:], 'cd78089aebf303f59063226548b4dba84a85a4b9248715ee1329d5e023337c35')
    new = checked(root / 'qmicli', 'a7fdaa032c8ebe9d831dbbbe4b3a19408ce0a4154326206a6b55b04e9c03d1ac')
    tree = root / 'extract/modem_pr'
    files = {}
    digest = hashlib.sha256()
    for p in sorted(tree.rglob('*')):
        require(not p.is_symlink(), 'symlink')
        if p.is_file():
            name = p.relative_to(tree).as_posix()
            data = p.read_bytes()
            digest.update(name.encode()+b'\0'+hashlib.sha256(data).digest())
            files[FW + name] = data
    require(len(files) == 195 and digest.hexdigest() == 'bacc505dd3d6c5849d50d598410272d3cd3004135dcc203a430e90d300391c11', 'MCFG tree')
    files[QMI] = new
    files[PLIST] = edit(original)
    return {'sim': files, 'rollback': {PLIST: original, QMI: old}}


if __name__ == '__main__':
    for name, files in inputs(Path.cwd()).items():
        out = Path(name + '.simg')
        img = pack(files)
        verify(img, files)
        out.write_bytes(img)
        require(out.read_bytes() == img, 'write mismatch')
        print(name, len(files), len(img), sha(img), 'stamp %016x:v2' % HDR.unpack_from(img, 52)[-1])
