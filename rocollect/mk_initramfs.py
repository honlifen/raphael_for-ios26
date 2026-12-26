#!/usr/bin/env python3
"""Build a minimal newc cpio initramfs: only /init, /dev, /proc, /sys, /tmp."""
import os, stat, time, gzip, sys

def newc_entry(name, data, mode, ino):
    nameb = name.encode() + b'\0'
    hdr = (b'070701' + b'%08x' % ino + b'%08x' % mode +
           b'%08x' % 0 + b'%08x' % 0 + b'%08x' % 1 + b'%08x' % 0 +
           b'%08x' % len(data) + b'%08x' % 0 + b'%08x' % 0 +
           b'%08x' % 0 + b'%08x' % 0 + b'%08x' % (len(nameb)) + b'%08x' % 0)
    pad = lambda b: b + b'\0' * ((4 - len(b) % 4) % 4)
    return pad(hdr + nameb) + pad(data)

def main():
    root = os.path.dirname(os.path.abspath(__file__))
    init = os.path.join(root, 'out', 'init')
    out = os.path.join(root, 'out', 'initramfs.cpio.gz')
    ents = []
    for i, n in enumerate(['.', 'dev', 'proc', 'sys', 'tmp', 'config']):
        ents.append(newc_entry(n, b'', stat.S_IFDIR | 0o755, 1 + i))
    data = open(init, 'rb').read()
    ents.append(newc_entry('init', data, stat.S_IFREG | 0o755, 20))
    ents.append(newc_entry('TRAILER!!!', b'', 0, 21))
    raw = b''.join(ents)
    with open(os.path.join(root, 'out', 'initramfs.cpio'), 'wb') as f: f.write(raw)
    import gzip as _gz
    with _gz.GzipFile(out, 'wb', mtime=0) as f: f.write(raw)
    print('initramfs raw', len(raw), 'gz', os.path.getsize(out))

if __name__ == '__main__': main()
