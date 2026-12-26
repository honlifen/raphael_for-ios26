"""Read back only the expected SIM files and aggregate status, without identifiers."""
import argparse
import json
from pathlib import Path
import socket
import sys
from build import inputs, require, LOCAL, PLIST, QMI, FW, HDR, sha

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'v101d'))
from observe import request


def get(host, path):
    require(path in (PLIST, QMI, LOCAL+'cellulard.log', LOCAL+'cellprobe.log',
                      LOCAL+'.blob-stamp') or path.startswith(FW), 'unexpected file')
    require('..' not in path and not any(x.isspace() for x in path), 'invalid name')
    with socket.create_connection((host, 2223), timeout=10) as conn:
        conn.sendall(('GET '+path+'\n').encode())
        with conn.makefile('rb') as fp:
            header = fp.readline(80)
            if header == b'ERR 2\n':
                return None
            require(header.startswith(b'OK '), 'read failed')
            size = int(header.split()[1])
            require(0 <= size <= 8388608, 'oversized')
            data = fp.read(size)
            require(len(data) == size, 'short read')
            return data


def status(daemon, probe):
    out = {'daemon_start': b'cellulard starting' in daemon,
           'coretelephony': b'listening on com.apple.commcenter.coretelephony.xpc' in daemon,
           'commcenter': b'listening on com.apple.commcenter.xpc' in daemon,
           'samples': 0}
    decoder = json.JSONDecoder()
    text = probe.decode(errors='replace')
    for i, ch in enumerate(text):
        if ch != '{':
            continue
        try:
            rec, _ = decoder.raw_decode(text, i)
        except ValueError:
            continue
        if not isinstance(rec.get('qrtr_connected'), bool):
            continue
        fields = {k: rec.get(k) for k in ('qrtr_connected','sim_present','gw_provisioned')
                  if type(rec.get(k)) is bool}
        for key, allowed in [('sim_state', ('present','absent','error','unknown')),
                             ('app_state', ('ready','pin1_req','puk1_req','unknown')),
                             ('reg_state', ('registered','searching','denied','unknown')),
                             ('radio_mode', ('online','offline','low_power','unknown'))]:
            if rec.get(key) in allowed:
                fields[key] = rec[key]
        out['last_probe'] = fields
        out['samples'] += 1
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('host')
    parser.add_argument('--full', action='store_true')
    args = parser.parse_args()
    d = json.loads(request(args.host, 'DIAG')[1])
    require({'raptouch=1','sweet-blob=0x800000'} <= set(d['system']['boot_args'].split())
            and (d['display']['panel_w'], d['display']['panel_h']) == (1080,2340), 'unexpected target')
    img = Path('sim.simg').read_bytes()
    require(sha(img) == 'f276c4dd8d607863a2628e166f189f2796aa58e6fa186dcb36fb3a27cb0812e7', 'image mismatch')
    stamp = ('%016x:v2\n' % HDR.unpack_from(img,52)[-1]).encode()
    require(get(args.host, LOCAL+'.blob-stamp') == stamp, 'SIM layer not confirmed')
    files = inputs(Path.cwd())['sim']
    for path, data in files.items():
        if args.full or path in (QMI, PLIST) or path.endswith('.dig'):
            require(get(args.host, path) == data, 'readback mismatch ' + path)
    print('layer verified', 'full' if args.full else 'key files')
    print(status(get(args.host, LOCAL+'cellulard.log') or b'', get(args.host, LOCAL+'cellprobe.log') or b''))
