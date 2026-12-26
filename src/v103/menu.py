"""Create v103 entries from the original quiet D1 menu."""
from pathlib import Path
import sys
import tomllib

old = Path(sys.argv[1]).read_text()
cfg = tomllib.loads(old)
head, _, _, quiet, cpu, reset = old.split("[[entry]]")
assert cfg["entry"][2]["title"] == "Trace 1 quiet D1"
args = cfg["entry"][2]["args"]
entries = [head.replace("Raphael V101E CPU Trace", "Raphael V103 GPU")]
for mode, key, label in [(2, "gpu_copy_d1", "GPU Copy D1"), (3, "gpu_probe_d1", "GPU Probe D1")]:
    new = args.replace("sweetfb_nogpu=1", "sweetfb_nogpu=0") + f" sweetfb_gpuflip={mode}"
    assert len(new.encode()) < 1024
    entries.append(quiet.replace("gpu_quiet_stage", key).replace("Trace 1 quiet D1", label).replace(args, new))
out = "[[entry]]".join(entries + [quiet, cpu, reset])
menu = tomllib.loads(out)
assert menu["entry"][2:] == cfg["entry"][2:] and menu["boot"] == cfg["boot"]
Path("unixnu.toml").write_text(out)
