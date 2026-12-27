"""The simple controller of sleeve off searched again, with the count over the hand and the measured contact (hub card #516).

    ASSISTIVE_FRICTION=true ASSISTIVE_CLOTH_SKIN=arm python -m tools.over_hand.search --out DIR --workers 4

Successive halving on used people, arms 3 cm off the armrest: many settings meet a few people, the better ones meet more. The settings are drawn evenly from the ranges, for the hand that does not give way (``follows``) and the one that does
(``gives way``), half of them at the cuff and half at the shoulder end; the settings that earlier searches found start with them. A run stops where the cloth presses with more than 25 N. Every run is a row and counts as a try.
"""
import argparse
import csv
import json
import os
import subprocess
import sys

import numpy as np

STAGES = ((40, '446001,446013,446022,446008', ''), (10, '446003,446027,446033,446051', '0.65'), (4, '446030,446037,446044,446046,446049,446053,446055,446059', ''))
NEAR = 24                                                                  # settings of the second search
OLD = ('follows|slow=0.03', 'follows|cuff=0|slow=0.03', 'follows, both skins|slow=0.03', 'gives way, both skins|slow=0.03', 'gives way|slow=0.03')

GOOD = ('follows|cuff=0|slow=0.03', 'gives way|speed=0.033|over=0.117|high=0.102|cuff=0|stiff=40.4|dead=0.63|steps=700|slow=0.03')      # of the first look


def drawn(n, seed=516, near=False):
    """``near``: where the first look (74 runs, 19 settings) had its only good runs: at the shoulder end, low. Nothing at the cuff came off (0 of 44 runs)."""
    g, out = np.random.default_rng(seed), []
    U = np.stack([(g.permutation(n) + g.uniform(size=n)) / n for _ in range(7)], 1)                       # every number spread evenly over its range
    for k, u in enumerate(U):
        log = lambda lo, hi, x: lo * (hi / lo) ** x                                                      # noqa: E731
        speed, over, high = (log(0.02, 0.15, u[0]), 0.03 + 0.12 * u[1], -0.04 + 0.2 * u[2]) if near else (log(0.015, 0.15, u[0]), 0.03 + 0.17 * u[1], 0.6 * u[2])
        text = 'speed=%.3g|over=%.3g|high=%.3g|cuff=%d' % (speed, over, high, not near and k % 4 < 2)
        out.append(('gives way|%s|stiff=%.3g|dead=%.3g|steps=700' % (text, log(30, 300, u[3]), 2 * u[4]) if k % 2 else 'follows|%s|steps=700' % text) + '|slow=0.03')
    return out


def score(r):
    if int(r['good'] or 0):
        return 1.0 + 0.05 * max(0.0, 1 - float(r['peak_n']) / 10)
    if int(r['good15'] or 0):
        return 0.6
    x = json.loads(r['raw'] or '{}').get('left_at_cm', '').split()
    return 0.3 * sum(v not in ('on', '-') and float(v) <= 5 for v in x) / 9


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--out', required=True)
    a.add_argument('--workers', default='4')
    a.add_argument('--near', action='store_true')
    a = a.parse_args()
    os.makedirs(a.out, exist_ok=True)
    env, ways, S = dict(os.environ, OVER_HAND_STOP='25'), [*OLD, *drawn(STAGES[0][0] - len(OLD))] if not a.near else [*GOOD, *drawn(38, 517, True)][:NEAR], {}
    for k, (n, people, friction) in enumerate(STAGES):
        ways, path = ways[:n], '%s/stage%d.csv' % (a.out, k)
        subprocess.run([sys.executable, '-W', 'ignore', '-m', 'tools.over_hand.many', '--people', people, '--methods', ';'.join(ways), '--clear', '30', '--workers', a.workers, '--out', path] + (['--more', 'friction=' + friction] if friction else []), env=env, check=True)
        with open(path) as f:
            for r in csv.DictReader(f):
                if not r['start']:
                    S.setdefault(r['method'], {})[r['person'], r['moist']] = score(r)
        ways = sorted(ways, key=lambda w: -np.mean(list(S.get(w, {0: 0}).values())))
        print('stage %d' % k, *('%.3f of %d  %s' % (np.mean(list(S[w].values())), len(S[w]), w) for w in ways[:8] if w in S), sep='\n   ', flush=True)


if __name__ == '__main__':
    main()
