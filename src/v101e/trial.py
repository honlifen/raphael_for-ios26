"""Private host only. Bounded scrolling trial. Never changes display mode."""
import argparse
import json
import os
from pathlib import Path
import re
import socket
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "v101d"))
from observe import request
from analyze import analyze


def status(host):
    d = json.loads(request(host, "DIAG")[1])
    s, v, g = d["system"], d["display"], d["gpu"]
    args = set(s["boot_args"].split())
    if not ({"raptouch=1", "sweetfb_nogpu=1", "sweetpanelh=2340"} <= args and
            (v["panel_w"], v["panel_h"]) == (1080, 2340) and v["power_on"] and
            v["direct_present"] and not v["force_cpu"] and v["present_mode"] == "cpu_fallback"):
        raise ValueError("unexpected device or mode")
    return dict(t=s["uptime_ms"], end=s["klog_bytes_total"], swaps=v["swaps_total"],
                copies=v["cpu_presents"], failures=g["pool_alloc_failures"],
                resets=g["recoveries"], crashes=d["runtime"]["crashes_total"],
                rate=next((a.split("=")[1] for a in args if a.startswith("rapcpu_trace=")), "0"))


def swipe(host, i):
    a, b = (1510, 790) if i % 2 == 0 else (790, 1510)
    with socket.create_connection((host, 2223), timeout=4) as sock:
        sock.sendall(f"CMD swipe 500 {a} 500 {b} 380\n".encode())
        with sock.makefile("rb") as stream:
            reply = re.fullmatch(rb"OK (\d+)\n", stream.readline(80))
            if not reply or int(reply[1]) > 16384:
                raise ValueError("invalid acknowledgment")
            data = stream.read(int(reply[1]))
            if len(data) != int(reply[1]) or f"SWEET CMD: swipe 500,{a} -> 500,{b} in 38 steps".encode() not in data:
                raise ValueError("unconfirmed gesture")


def traces(host, start, end):
    if not 0 <= end - start <= 8 << 20:
        raise ValueError("invalid window")
    buf = bytearray()
    while start < end:
        n, part = request(host, f"KLOG {start} {min(end-start, 262144)}")
        if not part or n != start + len(part) or n > end:
            raise ValueError("log gap")
        buf.extend(part)
        start = n
    return [line[line.index(b"R101E "):].decode("ascii") for line in buf.splitlines()
            if b"R101E " in line]


def run(host, out, active):
    out.mkdir(mode=0o700, exist_ok=False)
    first = status(host)
    rows = [first]
    with (out / "stats.jsonl").open("x") as fp:
        print(json.dumps(first), file=fp, flush=True)
        for i in range(10):
            if active:
                swipe(host, i)
            time.sleep(0.54 if active else 1)
            r = status(host)
            print(json.dumps(r), file=fp, flush=True)
            if r["t"] <= rows[-1]["t"] or r["resets"] != first["resets"] or r["crashes"] != first["crashes"]:
                raise RuntimeError("interrupted boot, GPU recovery or process crash")
            if active and i % 2 == 1 and r["swaps"] - rows[-2]["swaps"] < 6:
                raise RuntimeError("insufficient screen updates")
            rows.append(r)
    lines = traces(host, first["end"], rows[-1]["end"])
    print("swaps", rows[-1]["swaps"] - first["swaps"], "trace records", len(lines))
    if lines:
        result = analyze(lines)
        (out / "samples.txt").write_text("\n".join(lines) + "\n")
        (out / "analysis.json").write_text(json.dumps(result) + "\n")
    elif first["rate"] != "0" and rows[-1]["swaps"] > first["swaps"]:
        raise ValueError("no eligible samples; check profile and trace collection")


if __name__ == "__main__":
    from ipaddress import IPv4Address
    parser = argparse.ArgumentParser()
    parser.add_argument("host", type=IPv4Address)
    parser.add_argument("output", type=Path)
    parser.add_argument("--settings-ready", action="store_true",
                        help="send exactly ten alternating swipes to a confirmed Settings list")
    opt = parser.parse_args()
    if not opt.host.is_private or opt.host.is_loopback or opt.host.is_link_local:
        parser.error("use the private IPv4 address of the verified device")
    os.umask(0o077)
    run(str(opt.host), opt.output, opt.settings_ready)
