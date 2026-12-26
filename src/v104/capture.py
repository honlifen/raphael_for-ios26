"""Collect numeric transition events only. Never issue UI or display commands."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v101d"))
from observe import request

NAMES = ("Preferences", "SpringBoard", "backboardd", "iconservicesagen", "iconservicesagent")
TAGS = ("TwoPlaneBlend", "fixed_frag_lph_cph", "VK_ERROR_OUT_OF_DEVICE_MEMORY",
        "VK_ERROR_OUT_OF_HOST_MEMORY", "VK_ERROR_DEVICE_LOST",
        "Metal failed to build render pipeline", "wait timeout", "pool: no ",
        "render pipeline refused", "in-place", "R104 ", "SWEET GPU: recover")


def sample(d):
    s, g, v, rt = (d[key] for key in ("system", "gpu", "display", "runtime"))
    required = {"raptouch=1", "sweetfb_delay=1", "sweetfb_gpuflip=3",
                "sweetfb_gpustage=1", "sweetfb_nogpu=0"}
    if not required <= set(s["boot_args"].split()) or (
            v["panel_w"], v["panel_h"], v["panel_stride"]) != (1080, 2340, 4320):
        raise ValueError("expected raphael v103 probe, original layout")
    return dict(t=s["uptime_ms"], end=s["klog_bytes_total"], on=v["power_on"],
                direct=v["direct_present"], forced=v["force_cpu"], gpu=v["gpu_presents"],
                cpu=v["cpu_presents"], swap=v["swaps_total"], sync=v["vsync_count"],
                fail=g["pool_alloc_failures"], used=g["pool_used_mb"], peak=g["pool_peak_mb"],
                resets=g["recoveries"], crashes=rt["crashes_total"],
                submitted=g["fence_submitted"], done=g["fence_done"],
                clients={c["name"]: c["pool_kb"] for c in g["clients"] if c["name"] in NAMES},
                client_stats={c["name"]: [c["cap_refused"], c["submits"], c["faults"]]
                              for c in g["clients"] if c["name"] in NAMES},
                recent=[[c["uptime_ms"], c["name"], c["sig"]] for c in rt["recent_crashes"]
                        if c["name"] in NAMES])


def parse(line):
    match = re.match(rb"\[\s*(\d+\.\d+)\]", line)
    if not match:
        return
    t = round(float(match[1]) * 1000)
    if line[match.end():].strip() == b"exec Preferences":
        yield [t, "exec:Preferences"]
        return
    band = re.search(rb"R104 band=([0-3]) seq=(\d+)\s*$", line)
    if band:
        yield [t, "band", *map(int, band.groups())]
        return
    tick = re.search(rb"R103 tick=(\d+) copy=(\d+) drop=(\d+) phase=(\d+) passed=(\d+)", line)
    if tick:
        yield [t, "tick", *map(int, tick.groups())]
    if b"SWEET SURF:" in line:
        for name in NAMES:
            if b"SWEET SURF: " + name.encode() + b" " in line:
                yield [t, name]
    failed = re.search(rb"pool: no (\d+) bytes free \((\d+) MB in use\)", line)
    if failed:
        yield [t, "pool", *map(int, failed.groups())]
        return
    for tag in TAGS:
        if tag.encode().lower() in line.lower():
            yield [t, tag]


def run(host, out, duration):
    os.umask(0o077)
    start = time.monotonic()
    first = prev = None
    tail = b""
    with open(out, "x") as fp:
        while time.monotonic() - start < duration:
            row = sample(json.loads(request(host, "DIAG")[1]))
            if first is None:
                first = row
                print(row, flush=True)
                cursor = max(0, row["end"] - 220000)
            elif row["t"] <= prev["t"] or row["end"] < prev["end"]:
                raise ValueError("new boot")
            events = []
            if row["end"] - cursor > 500000:
                events.append([row["t"], "gap"])
                cursor = row["end"] - 500000
                tail = b""
            while cursor < row["end"]:
                size = min(262144, row["end"] - cursor)
                n, part = request(host, f"KLOG {cursor} {size}")
                if not part or n != cursor + len(part) or n > row["end"]:
                    raise ValueError("KLOG gap")
                cursor = n
                lines = (tail + part).split(b"\n")
                tail = lines.pop()[-4096:]
                for line in lines:
                    events.extend(parse(line))
            row["events"] = events
            print(json.dumps(row), file=fp, flush=True)
            if row["resets"] != first["resets"] or row["crashes"] != first["crashes"]:
                print("counter changed", row["t"], row["recent"], flush=True)
                break
            prev = row
            time.sleep(.24)
    print("end", row["t"], row["fail"], row["crashes"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("host")
    parser.add_argument("out")
    parser.add_argument("--seconds", type=int, default=150)
    args = parser.parse_args()
    run(args.host, args.out, args.seconds)
