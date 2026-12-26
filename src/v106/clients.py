"""One reversible HotMetal2 rule on the verified raphael v105 baseline."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import socket
from monitor import request, json, get, LOCAL

FILE = LOCAL+'mtl2-clients'
DIGEST = 'a645aa7aad82fef4891dd5becd1981cf1812322517771bdfc3566e1b7e0d450a'


def trial(data):
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError('unexpected client list')
    return data.rstrip(b'\n') + b'\n-iconservicesagent\n'


def transfer(host, data=None):
    with socket.create_connection((host,2223), timeout=8) as conn:
        with conn.makefile('rb') as fp:
            if data is None:
                conn.sendall(f'GET {FILE}\n'.encode())
                hdr = fp.readline(64)
                if not hdr.startswith(b'OK ') or not 0 < int(hdr.split()[1]) < 2048:
                    raise ValueError('unexpected file')
                n = int(hdr.split()[1])
                buf = fp.read(n)
                if len(buf) != n:
                    raise ValueError('short read')
                return buf
            conn.sendall(f'PUT {FILE} 0644 {len(data)}\n'.encode()+data)
            if fp.readline(64) != f'OK {len(data)}\n'.encode():
                raise IOError('write not acknowledged')


def change(host, backup, undo):
    os.umask(0o077)
    d = json.loads(request(host,'DIAG')[1])
    if (not {'raptouch=1','sweet-blob=0x800000'} <= set(d['system']['boot_args'].split())
            or (d['display']['panel_w'],d['display']['panel_h']) != (1080,2340)
            or get(host,LOCAL+'.blob-stamp') != b'00866993d28c11bc:v2\n'):
        raise ValueError('wrong baseline')
    current = transfer(host)
    if not undo and not backup.exists():
        trial(current)
        with backup.open('xb') as fp:
            fp.write(current)
            fp.flush()
            os.fsync(fp.fileno())
    old = backup.read_bytes()
    new = trial(old)
    before, after = (new, old) if undo else (old, new)
    if current != before or transfer(host) != before:
        raise ValueError('unexpected starting configuration')
    transfer(host, after)
    if transfer(host) != after:
        raise IOError('readback mismatch')
    print('readback OK',len(after),sha256(after).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('host')
    parser.add_argument('backup', type=Path)
    parser.add_argument('--rollback', action='store_true')
    args = parser.parse_args()
    change(args.host, args.backup, args.rollback)
