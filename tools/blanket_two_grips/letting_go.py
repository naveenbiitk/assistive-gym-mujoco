"""Where does the two-grip fold fail: while carrying, or after letting go? Runs two-grip test episodes again (they repeat exactly).

    python tools/blanket_two_grips/letting_go.py 9202,9214,9218 out.csv
"""
import csv
import json
import sys
from pathlib import Path

from two_grips import FIELDS, episode

TWO = tuple(json.loads(Path(__file__).with_name('path.json').read_text())['paths']['two']['params'])
with open(sys.argv[2], 'x', newline='') as f:
    w = csv.writer(f)
    w.writerow('seed steps_held target_held rest_held target_1s_later rest_1s_later target_end rest_end scene'.split())
    for seed in map(int, sys.argv[1].split(',')):
        seen = []
        row = dict(zip(FIELDS, episode(('two', TWO, seed, 250), lambda env: seen.append((env.goal is not None, *env.exposed)))))
        n = sum(s[0] for s in seen)                        # control steps with the blanket held
        w.writerow([seed, n, *(round(x, 3) for x in (*seen[n - 1][1:], *seen[n + 9][1:])), row['target'], row['rest'], row['scene']])
        f.flush()
