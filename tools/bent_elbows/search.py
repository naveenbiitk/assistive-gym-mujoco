"""The simple controller of sleeve off searched once more, for elbows that are bent further alone (hub card #524).

    ASSISTIVE_FRICTION=true ASSISTIVE_CLOTH_SKIN=arm ASSISTIVE_WRIST=measured python -m tools.bent_elbows.search --out DIR --workers 4

As tools/over_hand/search.py (card #516): successive halving, a run stops over 25 N. New settings, drawn from its ranges with another seed: half at the shoulder end where the only good runs were, half from the wide ranges, cuff and
shoulder end. The best one of card #516 starts with them. Used people with a bent elbow, moist skin in the first two stages, dry skin in the last.
"""
import argparse
import csv
import os
import subprocess
import sys

import numpy as np

from tools.over_hand.search import drawn, score

BEST = 'follows|speed=0.0962|over=0.124|high=0.154|cuff=0|steps=700|slow=0.03'
STAGES = ((24, '650013,650016,650032', '0.65'), (7, '650010,650034,650036,650055,650073', '0.65'), (3, '650014,650013,650016,650032,650034,650036,650055,650073', ''))      # stopped in the first stage: all 24 settings, 68 runs, 0 good, the sleeve still on in every one


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--out', required=True)
    a.add_argument('--workers', default='4')
    a = a.parse_args()
    os.makedirs(a.out, exist_ok=True)
    env, S = dict(os.environ, OVER_HAND_STOP='25'), {}
    ways = [BEST, *drawn(12, 524, True), *drawn(11, 525)]
    for k, (n, people, friction) in enumerate(STAGES):
        ways, path = ways[:n], '%s/stage%d.csv' % (a.out, k)
        subprocess.run([sys.executable, '-W', 'ignore', '-m', 'tools.bent_elbows.many', '--people', people, '--methods', ';'.join(ways), '--clear', '30', '--workers', a.workers, '--out', path] + (['--more', 'friction=' + friction] if friction else []), env=env, check=True)
        with open(path) as f:
            for r in csv.DictReader(f):
                if not r['start']:
                    S.setdefault(r['method'], {})[r['person'], r['moist']] = score(r)
        ways = sorted(ways, key=lambda w: -np.mean(list(S.get(w, {0: 0}).values())))
        print('stage %d' % k, *('%.3f of %d  %s' % (np.mean(list(S[w].values())), len(S[w]), w) for w in ways[:8] if w in S), sep='\n   ', flush=True)


if __name__ == '__main__':
    main()
