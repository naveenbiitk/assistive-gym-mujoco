"""Summarize matched, complete held-out ScratchItchJaco PPO pilot CSVs."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean


def read(path):
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    data = {}
    for r in rows:
        seed, ok, count, steps = (int(r[k]) for k in ("seed", "success", "scratches", "steps"))
        if seed in data or count < 0 or ok != int(count >= 25):
            raise ValueError(f"{path}: invalid or duplicated episode {seed}")
        status = r.get("status", "complete")
        if status == "unstable" and not (ok or count) and 0 <= steps < 200:
            data[seed] = 0, 0, None, None
            continue
        if status != "complete" or steps != 200:
            raise ValueError(f"{path}: invalid completion status for seed {seed}")
        force, reward = (float(r[k]) for k in ("peak_human_force_N", "raw_return"))
        if force < 0 or not math.isfinite(force) or not math.isfinite(reward):
            raise ValueError(f"{path}: invalid measurements for seed {seed}")
        data[seed] = ok, count, force, reward
    if not data:
        raise ValueError(f"{path}: no episodes")
    return data


def summarize(paths):
    baseline = read(paths[0])
    out = {}
    for path in paths:
        rows = read(path)
        if rows.keys() != baseline.keys():
            raise ValueError(f"{path}: evaluation seeds differ from {paths[0]}")
        complete = [r for r in rows.values() if r[2] is not None]
        out[path.stem] = dict(
            episodes=len(rows), successes=sum(r[0] for r in rows.values()),
            scratches_mean=mean(r[1] for r in rows.values()),
            unstable=len(rows) - len(complete),
            peak_force_mean_N=mean(r[2] for r in complete) if complete else None,
            peak_force_max_N=max(r[2] for r in complete) if complete else None,
            return_mean=mean(r[3] for r in complete) if complete else None,
            gained_successes_vs_teacher=sum(r[0] > baseline[s][0] for s, r in rows.items()),
            lost_successes_vs_teacher=sum(r[0] < baseline[s][0] for s, r in rows.items()),
        )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="+", type=Path, help="teacher CSV first, then comparison CSVs")
    args = parser.parse_args()
    print(json.dumps(summarize(args.csv), indent=2))
