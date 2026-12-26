"""Summarize one continuous R102 window. Flush completion is a proxy only."""
import json
import re
import sys

FIELDS = ("tick", "flip", "flush_done", "copy", "drop", "fail", "time")
ROW = re.compile(r"\bR102 " + " ".join(k + r"=(\d+)" for k in FIELDS) + r"\b")


def summarize(lines, hz=19_200_000):
    first = prev = None
    count = 0
    for line in lines:
        if "R102 tick=" not in line:
            continue
        match = ROW.search(line)
        if not match:
            raise ValueError("truncated R102 sample")
        row = dict(zip(FIELDS, map(int, match.groups())))
        if row["flush_done"] > row["flip"] or row["tick"] % 60:
            raise ValueError("invalid counters")
        if prev is not None:
            if row["tick"] - prev["tick"] != 60 or row["time"] <= prev["time"]:
                raise ValueError("gap, duplicate or reboot")
            if any(row[k] < prev[k] for k in FIELDS):
                raise ValueError("counter reset")
        first = first or row
        prev = row
        count += 1
    if count < 2 or hz <= 0:
        raise ValueError("need two samples and a positive timebase")
    delta = {k: prev[k] - first[k] for k in FIELDS}
    seconds = delta.pop("time") / hz
    return dict(seconds=seconds, counts=delta,
                per_second={k: round(delta[k] / seconds, 2) for k in FIELDS[:4]})


if __name__ == "__main__":
    print(json.dumps(summarize(sys.stdin), indent=2))
