"""Run from an empty host scratch directory with a trusted XNU compile database."""
import json
import os
from pathlib import Path
import shutil
import subprocess

src = Path(__file__).resolve().parent
audit = Path(os.environ["RAPHAEL_AUDIT"]).resolve()
base = audit / "xnu-final"
fb = Path("iokit/Kernel/arm/SweetFramebuffer.cpp")


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


gpu = Path("bsd/dev/sweet_gpu.c")
for unit in (fb, gpu):
    unit.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(base / unit, unit)
run("git", "apply", src.parent / "v102/0338-raphael-gpu-stage-dcache.patch")
run("patch", "--batch", "--fuzz=0", "-p1", "-i", src.parent / "v101e/cpu.patch")
run("git", "apply", src.parent / "v102/0403-raphael-gpuflip.patch")
run("git", "apply", src.parent / "v103/0404-raphael-scan-probe.patch")
run("sha256sum", "-c", src / "base.sha256")
patch = src / "0405-raphael-band.patch"
run("git", "apply", "--check", patch)
for variant in ("baseline", "v104"):
    if variant == "v104":
        run("patch", "--batch", "--fuzz=0", "-p1", "-i", patch)
    for unit, name in [(fb, "SweetFramebuffer.cpo"), (gpu, "sweet_gpu.o")]:
        path, = (audit / "xnu-final-build").rglob(name + ".json")
        job = json.loads(path.read_text().strip().rstrip(","))
        args = job["arguments"].copy()
        args[args.index(str(base / unit))] = str(unit.resolve())
        args[1:1] = ["-iquote", str(base / unit.parent)]
        obj = Path(variant + name).resolve()
        args[args.index("-o") + 1] = str(obj)
        log = Path(variant + name + ".log")
        with log.open("w") as out:
            run(*args, cwd=job["directory"], stderr=out)
        assert b"Mach-O arm64" in subprocess.check_output(["llvm-readobj", "--file-headers", obj])
        if variant == "v104":
            syms = subprocess.check_output(["llvm-nm", obj]).decode()
            for sym in ("sweet_gpu_probe", "sweet_gpu_stage_flush", "sweet_gpu_stage_cancel"):
                assert (" T _" if unit == gpu else " U _") + sym + "\n" in syms
            def warnings(file):
                return sorted(l.split("warning:")[-1] for l in file.read_text().splitlines()
                              if "warning:" in l)
            assert warnings(log) == warnings(Path("baseline" + name + ".log"))
            print(unit, "ARM64 symbols and warnings OK")

c = gpu.read_text()
def section(start, end):
    return c[c.index(start):c.index(end, c.index(start))]
Path("real.inc").write_text(
    section("/* 0333: the GPU writes", "static uint32_t display_mask_radius") +
    section("/* R103: one explicit", "/*\n * Blit the mapped") +
    section("/* 0333: copy one finished", "/* ---- buffers and submissions"))
run("clang", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I.", src.parent / "v103/replay.c", "-o", "replay")
run("./replay")
replay = (src.parent / "v103/replay.c").read_text().rstrip()
assert replay.endswith("}")
Path("bands.c").write_text("#define main baseline_main\n" + replay[:-1] +
                           "    return 0;\n}\n#undef main\n" + (src / "band_test.c").read_text())
run("clang", "-Wall", "-Wextra", "-Werror", "-I.", "bands.c", "-o", "bands")
run("./bands")
