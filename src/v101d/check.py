"""Run from a separate empty directory. Use only a trusted local build database."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import shutil

src = Path(__file__).resolve().parent
audit = Path(os.environ["RAPHAEL_AUDIT"]).resolve()
rust = Path(os.environ["M2V_MEMORY"]).resolve()


def run(*args, **opts):
    subprocess.run(args, check=True, **opts)


def copy(source, digest, path, variant):
    if hashlib.sha256(source.read_bytes()).hexdigest() != digest:
        raise ValueError(f"unexpected baseline {source}")
    target = Path(variant, path)
    target.parent.mkdir(parents=True)
    shutil.copyfile(source, target)
    if variant != "baseline":
        run("patch", "--batch", "--fuzz=0", "-p1", "-i", src / (variant + ".patch"), cwd=variant)
    return target


cfile = "bsd/dev/sweet_gpu.c"
c = copy(audit / "xnu-final" / cfile,
         "8ef6ffd3e67a561c4ff6fb1ebd5c79e35f9b4fa45d7fcf51c7d67f07cf400693", cfile, "pool")
db, = (audit / "xnu-final-build").rglob("sweet_gpu.o.json")
entry = json.loads(db.read_text().strip().rstrip(","))
for variant, source in [("original", audit / "xnu-final" / cfile), ("pool", c)]:
    args = entry["arguments"].copy()
    args[1:1] = ["-iquote", str(audit / "xnu-final/bsd/dev")]
    args[args.index(str(audit / "xnu-final" / cfile))] = str(source.resolve())
    obj = Path(variant + ".o").resolve()
    args[args.index("-o") + 1] = str(obj)
    with open(variant + ".log", "w") as log:
        run(*args, cwd=entry["directory"], stderr=log)
    if b"Mach-O arm64" not in subprocess.check_output(["llvm-readobj", "--file-headers", obj]):
        raise ValueError("wrong target")
    symbols = subprocess.check_output(["llvm-nm", obj])
    for symbol in (b"_sweet_gpu_pool_alloc", b"_sweet_gpu_pool_try_alloc", b"_sweet_gpu_pool_free"):
        if b" T " + symbol + b"\n" not in symbols:
            raise ValueError(symbol)
code = c.read_text()
Path("pool.inc").write_text(code[code.index("#define GPOOL_UNIT"):code.index("/*\n * ---- v2 clients")])
run("clang", "-Wall", "-Wextra", "-Werror", "-I.", src / "pool_test.c", "-o", "pool_test")
run("./pool_test")
for variant in ("baseline", "observe", "recheck", "exact"):
    data = copy(rust, "572a3605e00cbec843a7690bf6c9e5c463e4553aba9eaaf86934aabf3e365538",
                "crates/metal2vulkan-runtime/src/memory.rs", variant).read_text()
    start = "fn note_oom(" if variant == "observe" else "\nfn place(\n"
    Path("functions.rs").write_text(data[data.index(start):])
    shutil.copyfile(src / "test.rs", "test.rs")
    run("rustc", "--edition=2021", "--test", "--cfg", variant, "test.rs", "-o", "test")
    run("./test", "--nocapture")
