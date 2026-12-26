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


run("sha256sum", "-c", src / "base.sha256", cwd=base)
fb.parent.mkdir(parents=True)
shutil.copyfile(base / fb, fb)
run("patch", "--batch", "--fuzz=0", "-p1", "-i", src / "cpu.patch")
for target, unit in [("gpu", "sweet_gpu.o"), ("baseline", "SweetFramebuffer.cpo"),
                     ("probe", "SweetFramebuffer.cpo")]:
    path, = (audit / "xnu-final-build").rglob(unit + ".json")
    job = json.loads(path.read_text().strip().rstrip(","))
    args = job["arguments"].copy()
    if target == "probe":
        args[args.index(str(base / fb))] = str(fb.resolve())
        args[1:1] = ["-iquote", str(base / fb.parent)]
    obj = Path(target + ".o").resolve()
    args[args.index("-o") + 1] = str(obj)
    with open(target + ".log", "w") as log:
        if subprocess.call(args, cwd=job["directory"], stderr=log):
            raise RuntimeError("check " + log.name)
    if b"Mach-O arm64" not in subprocess.check_output(["llvm-readobj", "--file-headers", obj]):
        raise ValueError("target")
    syms = subprocess.check_output(["llvm-nm", obj])
    for sym in ("sweet_gpu_last_fence", "sweet_gpu_fence_done"):
        if target != "baseline" and ((" T _" if target == "gpu" else " U _") + sym + "\n").encode() not in syms:
            raise ValueError(sym)


def warnings(name):
    return sorted(x.split("warning:")[-1] for x in Path(name + ".log").read_text().splitlines()
                  if "warning:" in x)


if warnings("baseline") != warnings("probe"):
    raise ValueError("compiler warnings changed")
print("ARM64 objects verified. Framebuffer warnings per variant", len(warnings("probe")))
s = fb.read_text()
probe = s[s.index("// v101e: aggregate"):s.index("// End v101e probe")]
rows = s[s.index("void\nAppleCLCD::copyRow("):s.index("/*\n * One full-frame BGRA layer")]
Path("real.inc").write_text(probe + "\n" + rows)
run("clang++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-I.", "-I" + str(base / fb.parent),
    src / "replay.cpp", "-o", "replay")
with open("samples.txt", "w") as out:
    run("./replay", stdout=out)
with open("analysis.json", "w") as report:
    run("python3", "-B", src / "analyze.py", "samples.txt", stdout=report)
run("python3", "-B", "-m", "unittest", "discover", "-s", src)
