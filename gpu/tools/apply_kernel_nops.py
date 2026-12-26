#!/usr/bin/env python3
"""NOP the raphael runtime-only debug calls in a CI XNU development kernel.

Two calls are removed (the function bodies stay):
  1. AppleCLCD::vsyncFired() -> sweet_fb_dump_frame() (periodic frame dump).
  2. bsdinit_task() -> _sweet_apps_layout() (HFS app layout relocation on every boot).
The locations are found by symbol, so they survive code-size changes from 0338.
"""
import hashlib, shutil, struct, subprocess, sys
from pathlib import Path

def symbols(path):
    nm = shutil.which('llvm-nm') or shutil.which('nm')
    if not nm:
        raise SystemExit('no llvm-nm or nm in PATH')
    out = subprocess.check_output([nm, '-n', str(path)], text=True)
    syms = {}
    for row in out.splitlines():
        fields = row.split()
        if len(fields) == 3 and fields[0].startswith('ffff'):
            syms[fields[2]] = int(fields[0], 16)
    return syms

def segments(data):
    assert struct.unpack_from('<II', data, 0) == (0xfeedfacf, 0x100000c)
    pos = 32
    segs = []
    for _ in range(struct.unpack_from('<I', data, 16)[0]):
        cmd, size = struct.unpack_from('<II', data, pos)
        if cmd == 25:
            vm, _, off, length = struct.unpack_from('<4Q', data, pos + 24)
            segs.append((vm, off, length))
        pos += size
    return segs

def fileoff_for(segs, pc):
    for vm, off, length in segs:
        if vm <= pc < vm + length:
            return off + pc - vm
    raise KeyError(hex(pc))

def nop_calls(data, segs, start, end, dest):
    hits = []
    for pc in range(start, end, 4):
        loc = fileoff_for(segs, pc)
        insn = struct.unpack_from('<I', data, loc)[0]
        if (insn & 0xFC000000) != 0x94000000:
            continue
        imm = insn & 0x03FFFFFF
        if imm & 0x02000000:
            imm -= 0x04000000
        if pc + imm * 4 == dest:
            hits.append(loc)
    return hits

def main(src, dst):
    data = bytearray(Path(src).read_bytes())
    syms = symbols(src)
    segs = segments(data)
    # AppleCLCD::vsyncFired -> sweet_fb_dump_frame
    vs = syms['__ZN9AppleCLCD10vsyncFiredEP8OSObjectP18IOTimerEventSource']
    dump = syms['__ZL19sweet_fb_dump_framei']
    vs_end = min(x for x in syms.values() if x > vs)
    hits = nop_calls(data, segs, vs, vs_end, dump)
    assert len(hits) == 1, (hits, hex(vs), hex(dump))
    print('frame dump call file offset', hex(hits[0]))
    data[hits[0]:hits[0] + 4] = bytes.fromhex('1f2003d5')
    # bsdinit_task -> _sweet_apps_layout
    bsd = syms['_bsdinit_task']
    layout = syms['_sweet_apps_layout']
    bsd_end = min(x for x in syms.values() if x > bsd)
    hits = nop_calls(data, segs, bsd, bsd_end, layout)
    assert len(hits) == 1, (hits, hex(bsd), hex(layout))
    print('apps layout call file offset', hex(hits[0]))
    data[hits[0]:hits[0] + 4] = bytes.fromhex('1f2003d5')
    Path(dst).write_bytes(data)
    print('sha256', hashlib.sha256(data).hexdigest())

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
