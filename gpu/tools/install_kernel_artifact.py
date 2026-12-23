#!/usr/bin/env python3
"""Install a CI raphael-xnu artifact into the V56 build tree.

Usage: install_kernel_artifact.py ZIP [--dir /root/rap-build/v56img]
The artifact is expected to contain kernel.development.* and SHA256SUMS.
Runs gpu/tools/apply_kernel_nops.py to produce RAP.BIN and updates the
kernel SHA assertions in device.py / verify_image.py.
"""
import argparse, hashlib, io, re, subprocess, zipfile
from pathlib import Path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('zip')
    ap.add_argument('--dir', default='/root/rap-build/v56img')
    args = ap.parse_args()
    z = zipfile.ZipFile(args.zip)
    names = z.namelist()
    knames = [n for n in names if n.startswith('kernel.development.') and not n.endswith(('.link', '.unstripped'))]
    if not knames:
        raise SystemExit(f'no kernel.development.* in {names}')
    kname = knames[0]
    kernel = z.read(kname)
    sums = z.read('SHA256SUMS').decode()
    digest = hashlib.sha256(kernel).hexdigest()
    if digest not in sums:
        raise SystemExit(f'SHA256SUMS does not contain {digest}')
    out = Path(args.dir)
    out.mkdir(parents=True, exist_ok=True)
    raw = out / 'kernel.development.sweet.raw'
    raw.write_bytes(kernel)
    nop = Path(__file__).with_name('apply_kernel_nops.py')
    subprocess.run(['python3', str(nop), str(raw), str(out / 'RAP.BIN')], check=True)
    rap_sha = hashlib.sha256((out / 'RAP.BIN').read_bytes()).hexdigest()
    for name, pattern, repl in [
        ('device.py', r"== \\\n    '[0-9a-f]{64}'", "== \\\n    '" + rap_sha + "'"),
        ('verify_image.py', r"sha256\(read\('RAP.BIN'\)\)\.hexdigest\(\)=='[0-9a-f]{64}'",
         "sha256(read('RAP.BIN')).hexdigest()=='" + rap_sha + "'"),
    ]:
        p = out / name
        s = p.read_text()
        s2, n = re.subn(pattern, repl, s)
        if not n:
            raise SystemExit(f'could not update kernel SHA in {p}')
        p.write_text(s2)
    print('raw', kname, digest)
    print('RAP.BIN', rap_sha)
    print('updated device.py and verify_image.py')

if __name__ == '__main__':
    main()
