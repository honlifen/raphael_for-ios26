"""Summarize a single boot without guessing which app was foreground."""
import json
from pathlib import Path
import argparse
from collections import Counter


def summarize(rows, start=None, end=None):
    all_rows = rows
    rows = [r for r in rows if (start is None or r["t"] >= start)
            and (end is None or r["t"] <= end)]
    if len(rows) < 2:
        raise ValueError("need at least two samples")
    counters = ("gpu", "cpu", "swap", "sync", "fail", "resets", "crashes")
    first, last = rows[0], rows[-1]
    changes, events, gaps = [], [], []
    previous_tick = None
    for a, b in zip(rows, rows[1:]):
        dt = b["t"] - a["t"]
        if dt <= 0 or any(b[k] < a[k] for k in counters):
            raise ValueError("counter reset or unordered samples")
        if dt > 1000 or not b["on"]:
            gaps.append([a["t"], b["t"]])
        delta = {k: b[k] - a[k] for k in counters}
        if any(delta[k] for k in ("fail", "resets", "crashes", "cpu")):
            changes.append([a["t"], b["t"], delta])
    pools = Counter()
    for row in all_rows:
        for event in row["events"]:
            t, tag, *args = event
            if t < first["t"] or t > last["t"]:
                continue
            if tag == "pool":
                pools[tuple(args)] += 1
            elif tag == "band":
                events.append([t, t, tag, *args])
            elif tag == "gap":
                gaps.append([t, t])
            elif tag == "tick":
                tick, copy, drop, phase, passed = args
                if phase or passed:
                    raise ValueError("probe has run")
                if previous_tick:
                    old, n, c, d = previous_tick
                    if tick != n + 60 or copy < c or drop < d:
                        gaps.append([old, t])
                    elif drop > d:
                        events.append([old, t, "staging_drops", drop - d])
                previous_tick = t, tick, copy, drop
            elif tag in ("SpringBoard", "Preferences", "backboardd"):
                if events and events[-1][2] == tag and t - events[-1][1] < 250:
                    events[-1][1] = t
                    events[-1][3] += 1
                else:
                    events.append([t, t, tag, 1])
            else:
                events.append([t, t, tag, 1])
    return dict(window_ms=[first["t"],last["t"]], samples=len(rows),
                delta={k:last[k]-first[k] for k in counters},
                sampled_max_mb=max(x["used"] for x in rows),
                pool_requests=[[size, used, count] for (size, used), count in sorted(pools.items())],
                recent=sorted({tuple(x) for r in rows for x in r["recent"]
                               if first["t"] <= x[0] <= last["t"]}),
                changes=changes, events=events, gaps=gaps, ticks_seen=bool(previous_tick))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument("--start", type=int)
    parser.add_argument("--end", type=int)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.file.read_text().splitlines()]
    print(json.dumps(summarize(rows, args.start, args.end), indent=2))
