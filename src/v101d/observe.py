"""Read only aggregate raphael display counters. Never store raw logs or addresses."""
import argparse
import ipaddress
import json
import re
import socket
import time


def request(host, command):
    if not re.fullmatch(r"DIAG|KLOG [0-9]+ [0-9]+", command):
        raise ValueError("unexpected request")
    with socket.create_connection((host, 2223), timeout=5) as sock:
        sock.sendall((command + "\n").encode())
        with sock.makefile("rb") as stream:
            header = stream.readline(80)
            pattern = rb"OK (\d+)\n" if command == "DIAG" else rb"OK (\d+) (\d+)\n"
            match = re.fullmatch(pattern, header)
            if not match:
                raise ValueError("bad header")
            size = int(match.groups()[-1])
            if size > (32768 if command == "DIAG" else 262144):
                raise ValueError("oversize")
            data = stream.read(size)
            if len(data) != size:
                raise ValueError("short read")
            return int(match[1]), data


def snapshot(host):
    d = json.loads(request(host, "DIAG")[1])
    s, g, v = d["system"], d["gpu"], d["display"]
    if not ("raptouch=1" in s["boot_args"].split() and
            (v["panel_w"], v["panel_h"]) == (1080, 2340)):
        raise ValueError("unexpected profile")
    return dict(t=s["uptime_ms"], end=s["klog_bytes_total"], failures=g["pool_alloc_failures"],
                used=g["pool_used_mb"], total=g["pool_total_mb"], recoveries=g["recoveries"],
                gpu=v["gpu_presents"], cpu=v["cpu_presents"], fps=v["fps_5s"],
                crashes=d["runtime"]["crashes_total"], submitted=g["fence_submitted"],
                done=g["fence_done"], peak=g["pool_peak_mb"],
                clients={c["name"]: c["pool_kb"] for c in g["clients"]
                         if c["name"] in ("backboardd", "SpringBoard", "Preferences")})


def events(host, start, end):
    raw = bytearray()
    if not 0 <= end - start <= 8 * 1024 * 1024:
        raise ValueError("invalid window")
    while start < end:
        cursor, data = request(host, f"KLOG {start} {min(end-start, 262144)}")
        if not data or cursor != start + len(data) or cursor > end:
            raise ValueError("log gap or wrapped ring")
        raw.extend(data)
        start = cursor
    return parse_events(raw)


def parse_events(raw):
    pattern = rb"\[\s*(\d+\.\d+)\] SWEET GPU: pool: no (\d+) bytes free \((\d+) MB in use\)"
    pattern += rb"(?: free_bytes=(\d+) largest=(\d+) holes=(\d+))?"
    return [[float(t), int(n), int(u)] + [int(x) for x in extra if x]
            for t, n, u, *extra in re.findall(pattern, raw)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("host", type=ipaddress.IPv4Address)
    parser.add_argument("--seconds", type=int, default=0)
    args = parser.parse_args()
    host = str(args.host)
    first = snapshot(host)
    print(json.dumps(first), flush=True)
    stop = time.monotonic() + args.seconds
    last = first
    while time.monotonic() < stop:
        time.sleep(0.5)
        row = snapshot(host)
        if row["t"] < last["t"] or row["end"] < last["end"]:
            raise ValueError("new boot")
        print(json.dumps(row), flush=True)
        last = row
    print(json.dumps({"events": events(host, first["end"] if args.seconds else 0, last["end"])}))
