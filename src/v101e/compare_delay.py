"""Compare complete Direct samples without pairing across trial boundaries."""
import argparse
import json
from collections import Counter
from pathlib import Path
from statistics import median

from analyze import analyze


def summarize(windows):
    counts = Counter()
    copy, probe, changed = [], [], []
    for lines in windows:
        rows = analyze(lines)["samples"]
        recent = []
        for row in rows:
            if row["path"] != "D" or not row["comparable"]:
                recent.clear()
                counts["excluded"] += 1
                continue
            if recent and (row["seq"] != recent[-1]["seq"] + 1 or
                           row["swap"] != recent[-1]["swap"] + 1):
                recent.clear()
            for lag, other in enumerate(reversed(recent), 1):
                counts[f"pairs_{lag}"] += 1
                counts[f"same_id_{lag}"] += int(other["surface"] == row["surface"])
            recent = recent[-1:] + [row]
            state = "pending" if row["busy_before"] else "not_pending"
            counts[state] += 1
            counts[state + "_changed"] += int(bool(row["changed"]))
            counts[state + "_mismatch"] += int(bool(row["mismatch"]))
            counts["mismatch"] += int(bool(row["mismatch"]))
            counts["changed"] += int(bool(row["changed"]))
            copy.append(row["copy_us"])
            probe.append(row["probe_us"])
            changed.append(row["changed"])
    if not copy:
        raise ValueError("no comparable Direct samples")
    return dict(counts, samples=len(copy), median_copy_us=median(copy),
                median_probe_us=median(probe), median_changed=median(changed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("logs", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps(summarize(path.read_text().splitlines() for path in args.logs),
                     sort_keys=True, indent=2))
