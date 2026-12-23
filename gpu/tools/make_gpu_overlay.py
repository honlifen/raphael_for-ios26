#!/usr/bin/env python3
"""Build the raphael GPU test SWBLOB overlay (userdata block 0x800000).

Inputs are the existing raphael build artifacts under --build-root:
  v54/overlayroot/System/Library/xpc/launchd.plist  (stable job set + wland)
  v51/overlayroot/System/Library/Extensions/HotMetal2.bundle
  v51/overlayroot/private/var/local/mtl2-{clients,primelist}
  v56/wifi/wland                                    (raphael MPSS/MSA + 3 MiB rmtfs fix)
  v48/userland/lib/libhot_sysfix.dylib              (v0.8.1 precondition injector)
  v31/{catalog.txt,extents,root.hfs}                (existing mobile global prefs)

It adds the 8-bit BGRA preference keys to the mobile and system global domains,
adds root/system com.apple.backboardd prefs, and installs inject.conf so the
kernel's exec_inject loads libhot_sysfix into backboardd before main().

Usage: make_gpu_overlay.py [--build-root DIR] [--out DIR]
"""
import argparse, os, plistlib, shutil, struct
from pathlib import Path

DEFAULT_BASE = Path('/root/rap-build')
BB_PREFS = {
    'CAEnableDeepFramebuffer': False,
    'CAEnableFramebufferCompression': False,
    'CAEnableIOSurfaceCompression': False,
}

def read_v31_mobile_global(base: Path):
    rows = []
    for line in (base / 'v31/catalog.txt').open():
        head, path = line.rstrip('\n').split('\t')
        num, kind, *_ = head.split()
        rows.append((int(num), kind, path))
    ext = {}
    with (base / 'v31/extents').open('rb') as f:
        for num, kind, path in rows:
            if kind == 'D':
                continue
            idx, block, size, digest = struct.unpack('>IIQ32s', f.read(48))
            ext[num] = (block, size)
    target = '/private/var/mobile/Library/Preferences/.GlobalPreferences.plist'
    num = next(n for n, k, p in rows if p == target)
    block, size = ext[num]
    with (base / 'v31/root.hfs').open('rb') as img:
        img.seek(block * 4096)
        return plistlib.loads(img.read(size))

def write(path: Path, data: bytes, mode: int):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    os.chmod(path, mode)

def copy_file(src: Path, dst: Path, mode=None):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not src.exists():
        raise SystemExit(f'missing input: {src}')
    shutil.copy2(src, dst)
    if mode is not None:
        os.chmod(dst, mode)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--build-root', default=str(DEFAULT_BASE))
    ap.add_argument('--out', default=None)
    args = ap.parse_args()
    base = Path(args.build_root)
    out = Path(args.out) if args.out else base / 'gpu-audit/overlayroot'
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    copy_file(base/'v54/overlayroot/System/Library/xpc/launchd.plist',
              out/'System/Library/xpc/launchd.plist', 0o644)

    shutil.copytree(base/'v51/overlayroot/System/Library/Extensions/HotMetal2.bundle',
                    out/'System/Library/Extensions/HotMetal2.bundle')
    for p in (out/'System/Library/Extensions/HotMetal2.bundle').rglob('*'):
        if p.is_file():
            os.chmod(p, 0o755 if p.name in ('HotMetal2', 'libvulkan_freedreno.dylib') else 0o644)
    copy_file(base/'v51/overlayroot/private/var/local/mtl2-clients',
              out/'private/var/local/mtl2-clients', 0o644)
    copy_file(base/'v51/overlayroot/private/var/local/mtl2-primelist',
              out/'private/var/local/mtl2-primelist', 0o644)
    (out/'private/var/local/m2v-cache').mkdir(parents=True, exist_ok=True)
    os.chmod(out/'private/var/local/m2v-cache', 0o777)
    write(out/'private/var/local/mtl2.log', b'', 0o666)

    copy_file(base/'v56/wifi/wland', out/'private/var/local/bin/wland', 0o755)

    # Merge the three CA keys into the existing mobile global preferences.
    try:
        mobile = read_v31_mobile_global(base)
    except Exception as exc:
        print(f'warning: existing mobile global prefs not available ({exc}); using defaults')
        mobile = {'AppleLocale': 'en_US', 'AppleLanguages': ['en']}
    mobile.update(BB_PREFS)
    write(out/'private/var/mobile/Library/Preferences/.GlobalPreferences.plist',
          plistlib.dumps(mobile, fmt=plistlib.FMT_BINARY), 0o666)
    write(out/'private/var/preferences/.GlobalPreferences.plist',
          plistlib.dumps(BB_PREFS, fmt=plistlib.FMT_BINARY), 0o644)
    bb = plistlib.dumps(BB_PREFS, fmt=plistlib.FMT_BINARY)
    write(out/'private/var/root/Library/Preferences/com.apple.backboardd.plist', bb, 0o644)
    write(out/'private/var/preferences/com.apple.backboardd.plist', bb, 0o644)

    copy_file(base/'v48/userland/lib/libhot_sysfix.dylib',
              out/'usr/local/lib/libhot_sysfix.dylib', 0o755)
    write(out/'private/var/local/inject.conf', (
        '/usr/local/lib/libhot_sysfix.dylib containermanagerd\n'
        '/usr/local/lib/libhot_sysfix.dylib containermanagerd_system\n'
        '/usr/local/lib/libhot_sysfix.dylib backboardd\n'
        '/usr/local/lib/libhot_sysfix.dylib SpringBoard\n'
        '/usr/local/lib/libhot_sysfix.dylib akd\n'
        '/usr/local/lib/libhot_sysfix.dylib cdpd\n'
    ).encode(), 0o644)
    print(f'overlay tree: {out}')

if __name__ == '__main__':
    main()
