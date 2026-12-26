"""Replay unmodified v102 scanout logic with synthetic CTL0 register states."""
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
unit = Path(sys.argv[1]).resolve()
source = unit.read_text()
fixture = (here.parent / "v102/replay.c").read_text().split("int main(void)")[0]
writer = "static void a6_wr(unsigned reg,uint32_t val){regs[reg]=val;}"
assert fixture.count(writer) == 1
fixture = fixture.replace(writer, """
static unsigned writes, writes_while_busy, flush_mask;
static void a6_wr(unsigned reg, uint32_t val) {
    writes++;
    if (regs[CTL0_FLUSH] & 1u) writes_while_busy++;
    if (reg == CTL0_FLUSH) flush_mask = val;
    regs[reg] = val;
}""")
sections = [
    ("/* 0333: the GPU writes", "static uint32_t display_mask_radius"),
    ("static void stage_copy_one", "/*\n * Blit the mapped"),
    ("/* 0333: copy one finished", "/* ---- buffers and submissions"),
]
Path("real.inc").write_text("\n".join(source[source.index(a):source.index(b, source.index(a))]
                                     for a, b in sections))
Path("probe.c").write_text(fixture + (here / "cases.c").read_text())
subprocess.run(["clang", "-std=c11", "-Wall", "-Wextra", "-Werror",
                "probe.c", "-o", "probe"], check=True)
for case in ["copy", "idle", "busy", "stale", "cancel", "timeout"]:
    subprocess.run(["./probe", case], check=True)
