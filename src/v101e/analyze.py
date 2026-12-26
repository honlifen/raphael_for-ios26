"""Analyze R101E lines. Only aggregate diagnostics are emitted."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re

FIELDS = ("seq swap surface path start sampled copied end fence busy_before busy_after "
          "writers_before writers_after brightness changed mismatch moved bad "
          "sx sy sw sh dx dy dw dh").split()


def parse(line):
    if "R101E " not in line:
        return None
    tokens = line.split("R101E ", 1)[1].split()
    if len(tokens) != len(FIELDS):
        raise ValueError("wrong field count")
    row = {}
    for key, value in zip(FIELDS, tokens):
        if key == "path":
            if value not in ("D", "V", "B"):
                raise ValueError(key)
            row[key] = value
            continue
        mask = key in ("moved", "bad")
        if not re.fullmatch(r"[0-9a-fA-F]{1,16}" if mask else r"[0-9]{1,20}", value):
            raise ValueError(key)
        row[key] = int(value, 16 if mask else 10)
        width = 64 if mask or key in ("start", "sampled", "copied", "end") else 32
        if row[key] >= 1 << width:
            raise ValueError(key)
    if not row["start"] <= row["sampled"] <= row["copied"] <= row["end"]:
        raise ValueError("clock")
    if any(row[k] > 1 for k in ("busy_before", "busy_after", "brightness")):
        raise ValueError("flag")
    for prefix in ("s", "d"):
        for a, b in (("x", "w"), ("y", "h")):
            if row[prefix+b] == 0 or row[prefix+a] + row[prefix+b] > 8192:
                raise ValueError("rectangle")
    if row["changed"] + row["mismatch"] > 2048:
        raise ValueError("sample count")
    for key, label in (("moved", "changed"), ("bad", "mismatch")):
        count = row[key].bit_count()
        if not count <= row[label] <= 32 * count:
            raise ValueError("cell count")
        row[key] = [i for i in range(64) if row[key] >> i & 1]
    row["copy_us"] = row["copied"] - row["sampled"]
    row["probe_us"] = row["end"] - row["start"] - row["copy_us"]
    row["comparable"] = not (row["brightness"] or row["writers_before"] or row["writers_after"])
    return row


def region(row, cell):
    # The 8 x 8 cells partition the clipped destination, not the whole camera image.
    i, j = cell % 8, cell // 8
    return (row["dx"] + i * row["dw"] // 8, row["dy"] + j * row["dh"] // 8,
            row["dx"] + (i + 1) * row["dw"] // 8, row["dy"] + (j + 1) * row["dh"] // 8)


def annotate(rows, marks, anchors, tolerance):
    # Two matched events on the camera and device clocks. Do not extrapolate.
    (v0, t0), (v1, t1) = anchors
    if v1 <= v0 or t1 <= t0 or tolerance < 0:
        raise ValueError("clock anchors")
    out = []
    for item in marks:
        v = int(item["video_us"])
        t = t0 + (v-v0) * (t1-t0) // (v1-v0)
        matches = [r for r in rows if abs(r["copied"] - t) <= tolerance]
        row = matches[0] if v0 <= v <= v1 and len(matches) == 1 else None
        mark = dict(video_us=v, observed=item["observed"], device_us=t,
                    candidate=row["seq"] if row else None)
        if any(item.get(k) for k in ("left", "top", "right", "bottom")):
            x, y, right, bottom = (int(item[k]) for k in ("left", "top", "right", "bottom"))
            if not (0 <= x < right <= 1080 and 0 <= y < bottom <= 2340):
                raise ValueError("panel coordinates")
            if row and row["comparable"]:
                for key in ("moved", "bad"):
                    boxes = (region(row, c) for c in row[key])
                    mark[key + "_overlap"] = any(a < right and b < bottom and c > x and d > y
                                                for a, b, c, d in boxes)
        out.append(mark)
    return out


def analyze(lines):
    rows = []
    for line in lines:
        row = parse(line)
        if row is None:
            continue
        if rows and (row["seq"] <= rows[-1]["seq"] or row["start"] < rows[-1]["end"]):
            raise ValueError("mixed or non-monotonic traces")
        rows.append(row)
    if not rows:
        raise ValueError("no R101E samples")
    counts = Counter()
    for row in rows:
        counts[row["path"]] += 1
        if not row["comparable"]:
            counts["uncertain"] += 1
        else:
            counts["source_changed"] += int(bool(row["changed"]))
            counts["stable_source_mismatch"] += int(bool(row["mismatch"]))
    return {"counts": dict(counts), "samples": rows}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("log", type=Path)
    p.add_argument("--marks", type=Path)
    p.add_argument("--anchors", type=int, nargs=4)
    p.add_argument("--tolerance-us", type=int)
    args = p.parse_args()
    with args.log.open(errors="replace") as stream:
        report = analyze(stream)
    if args.marks:
        if args.anchors is None or args.tolerance_us is None:
            p.error("video annotations require two anchors and a tolerance")
        with args.marks.open() as stream:
            report["video"] = annotate(report["samples"], csv.DictReader(stream),
                                       [args.anchors[:2], args.anchors[2:]], args.tolerance_us)
    print(json.dumps(report, ensure_ascii=False))
