"""V36 device tree: the full hardware tree (display, UFS, pram, 8 CPUs) plus the
DarwinBoot memory window for a real iOS boot.  Verify the v101c kernel before building the ADT."""
from pathlib import Path
import os, sys, struct, hashlib
sys.path.insert(0, str(Path(os.environ['HOT_TOOLS']).resolve()))
import mkadt as m, adt

assert hashlib.sha256(Path('RAP.BIN').read_bytes()).hexdigest() == \
    '6bea7b020008d8cce7fdd5527d820959342c2fc94b08d83b092f403cd953f49b'

# raphael: cont_splash_region is 0x9c000000, 36 MiB; the panel is 1080x2340.
m.FB = 0x9c000000
m.FB_SIZE = 0x2400000
m.FB_W, m.FB_H, m.FB_STRIDE = 1080, 2340, 1080 * 4

# qemu=False: real GIC, real DRAM range, 8 CPUs (4x A55 + 3x A76 + prime), sweet-ufs, pram, disp0.
boot = m.build(qemu=False, canvas_height=2436)

# The upstream wlan node is required below.
# NODISP=1 drops the display node as well: the applied display driver (0288) is not written
# for the raphael panel and loops on the DSI/MDP handshake, which blocks the boot.
import os as _os
NODISP = _os.environ.get('NODISP') == '1'
io = next(n for n in boot.children if n.name == 'arm-io')
# Match the native panel and restore touch. The status bar warning may return.
_disp = next((n for n in io.children if n.name == 'disp0'), None)
if _disp is not None:
    _disp.props = [p for p in _disp.props if p[0] not in ('canvas-width', 'canvas-height')] + [
        ('canvas-width', 0, struct.pack('<I', 1125)),
        ('canvas-height', 0, struct.pack('<I', 2436)),
    ]
io.children = [n for n in io.children
               if not (NODISP and n.name == 'disp0')]

# XNU takes its managed memory from the DarwinBoot window, not from the SWEET props.
chosen = next(n for n in boot.children if n.name == 'chosen')
chosen.props = [p for p in chosen.props if p[0] not in ('sweet-phys-base', 'sweet-mem-size')]
# raphael RAM: 0x80000000+0x3bb00000, 0xc0000000+0xc0000000, 0x180000000+0x100000000.
# The window must end below the pram (0x1fd000000) and the kernel console mirror
# (SWEET_MIRROR_PA 0x1fe000000): those pages are mapped by the kernel itself, and if
# XNU also manages them they are handed out and later trip pmap_assert_free.
# 0x100000000 + 0xfcc00000 = 0x1fcc00000, the range the community build uses.
chosen.props.append(('darwinboot-memory-size', 0, struct.pack('<Q', 0xfcc00000)))
chosen.props.append(('darwinboot-memory-floor', 0, struct.pack('<Q', 0x100000000)))
# The loader fills this table with the ranges of the window XNU must not use.
chosen.props.append(('darwinboot-memory-excluded', 0, bytes(16 * 16)))

import mkpayload
tree = mkpayload.add_ramdisk_to_adt(adt.serialize(boot), 0, 0)
tree = mkpayload.add_gpufw_to_adt(tree, os.environ['GPU_FW_DIR'])
assert adt.parse(tree)[1] == len(tree)
assert b'gpufw,a640_gmu.bin' in tree and b'gpufw,a630_sqe.fw' in tree
for needle in (b'sweet-ufs', b'pram', b'darwinboot-memory-excluded'):
    assert needle in tree, needle
assert b'wlan' in tree
assert (b'sweet,display' in tree) == (not NODISP)
Path('RAP.BIN.adt').write_bytes(tree)
print('ADT bytes', len(tree), 'nodisp', NODISP, flush=True)
