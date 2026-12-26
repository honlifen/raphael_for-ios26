"""Generate only the host adapter. Use the patched XNU functions verbatim."""
from pathlib import Path
import subprocess

src = Path(__file__).resolve().parent
dev = Path('xnu/bsd/dev')
gpu = (dev / 'sweet_gpu.c').read_text()
header = (dev / 'sweet_capture.h').read_text().replace('#include <os/atomic_private.h>', '')
code = gpu[gpu.index('#define DISPLAY_STAGE_OFF\t'):gpu.index('static bool display_dim_built;')]
code += gpu[gpu.index('static void\nstage_copy_one'):gpu.index('/* 0334: drop pending staging')]
Path('build/hooks.inc').write_text(code.replace('#include "sweet_capture.h"', header))
diag = (dev / 'sweet_diag.c').read_text()
Path('build/reader.inc').write_text(diag[diag.index('static int cap_opened;'):
                                         diag.index('static const struct cdevsw sweet_cap_cdevsw')])
subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-Ibuild', '-I'+str(dev),
                '-Ixnu/iokit/Kernel/arm', str(src / 'replay.c'), '-o', 'build/replay'], check=True)
with open('build/synthetic.rfc', 'wb') as out:
    subprocess.run(['build/replay'], stdout=out, check=True)
