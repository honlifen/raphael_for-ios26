"""Replay v101c's XNU commands with isolated source and object paths."""
import json
from pathlib import Path
import subprocess

import os

audit = Path(os.environ['RAPHAEL_AUDIT']).resolve()
out = Path('build').resolve()
out.mkdir(exist_ok=True)
for name in ('sweet_gpu.o', 'sweet_diag.o', 'SweetFramebuffer.cpo'):
    db, = (audit / 'xnu-final-build').rglob(name + '.json')
    entry = json.loads(db.read_text().strip().rstrip(','))
    args = [arg.replace(str(audit / 'xnu-final') + '/', str(Path('xnu').resolve()) + '/')
            for arg in entry['arguments']]
    args[args.index('-o') + 1] = str(out / name)
    subprocess.run(args, cwd=entry['directory'], check=True)
    print(name, 'OK')
