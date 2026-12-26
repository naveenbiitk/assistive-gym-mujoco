"""The tables of RESULTS.md from the rows of the common command (card 448): three trainings of one recipe beside our script and the simple controller.

    python -m tools.ppo_three.report tools/ppo_three/results/towel.csv tools/ppo_three/results/blanket.csv
"""
import csv
import json
import sys

import numpy as np

from tools.compare.run import sign

SCRIPT = 'script, repaired'


def short(m):
    return 'PPO, training %s' % m.split('_')[-1][:-4] if m.startswith('rl=') else m


def interval(X, many=10000):
    """95 % interval of the mean of X (people x trainings), people and trainings both drawn again."""
    rng, X = np.random.default_rng(448), np.asarray(X, float)
    n, k = X.shape
    return np.percentile([X[rng.integers(n, size=n)][:, rng.integers(k, size=k)].mean() for _ in range(many)], [2.5, 97.5])


def main():
    for path in sys.argv[1:]:
        with open(path) as f:
            R = list(csv.DictReader(f))
        task, M = R[0]['task'], list(dict.fromkeys(r['method'] for r in R))
        M = sorted(M, key=lambda m: (m.startswith('rl='), m != SCRIPT, m))
        P, who = [m for m in M if m.startswith('rl=')], list(dict.fromkeys(r['person'] for r in R))
        at = {(r['method'], r['person'], r['cond'] if task == 'towel' else ''): r for r in R}
        keys = list(dict.fromkeys(k[1:] for k in at))
        assert len(at) == len(R) == len(M) * len(keys), 'not every method has met everybody once'
        raw = {k: json.loads(r['raw'] or '{}') for k, r in at.items()}
        num = lambda r, k: float(r.get(k) or 0)                                                         # noqa: E731
        print('\n**%s**, %d people, %d runs a method\n' % (task, len(who), len(keys)))
        print('| Method | Good at 10 N | Good at 15 N | Over 10 N | Over 15 N | Middle force | Worst force of the cloth | Worst press of a robot | Stopped by an error | Against the script at 10 N |\n|---|' + '---:|' * 8 + '---|')
        for m in M:
            S = [at[(m, *k)] for k in keys]
            force = [num(r, 'cloth_n') or num(r, 'peak_n') for r in S]
            b, w = (sum(int(at[(m, *k)]['good']) > int(at[(SCRIPT, *k)]['good']) for k in keys), sum(int(at[(m, *k)]['good']) < int(at[(SCRIPT, *k)]['good']) for k in keys))
            print('| %s | **%d of %d** | %d | %d | %d | %.1f N | %.0f N | %.0f N | %d | %s |' % (short(m), sum(int(r['good']) for r in S), len(S), sum(int(r['good15'] or 0) for r in S), sum(f > 10 for f in force), sum(f > 15 for f in force), np.median(force), max(force),
                  max(num(raw[(m, *k)], 'robot_person_n') for k in keys), sum(bool(r['error']) for r in S), '' if m == SCRIPT else 'better %d, worse %d (p = %.2g)' % (b, w, sign(b, w))))
        places = list(dict.fromkeys(k[1] for k in keys))
        for limit, g in ((10, 'good'), (15, 'good15')):
            X = np.array([[np.mean([int(at[(m, p, c)][g] or 0) for c in places]) for m in P] for p in who])
            s = np.array([np.mean([int(at[(SCRIPT, p, c)][g] or 0) for c in places]) for p in who])
            lo, hi = 100 * interval(X)
            dl, dh = 100 * interval(X - s[:, None])
            print('\nThe three trainings together at %d N: %.1f %% (%s), 95 %% interval %.0f to %.0f; standard deviation between trainings %.1f points; against the script %+.1f points (%.0f to %.0f)' % (
                limit, 100 * X.mean(), ' / '.join('%.0f' % (100 * x) for x in X.mean(0)), lo, hi, 100 * X.mean(0).std(ddof=1), 100 * (X.mean() - s.mean()), dl, dh))
        for name, of in (('Place', lambda k: k[1]), ('Posture', lambda k: raw[(M[0], *k)].get('pose') or at[(M[0], *k)]['cond'])):
            if name == 'Place' and task != 'towel':
                continue
            print('\n| %s | %s |\n|---|%s' % (name, ' | '.join(map(short, M)), '---:|' * len(M)))
            for v in dict.fromkeys(map(of, keys)):
                K = [k for k in keys if of(k) == v]
                print('| %s | %s |' % (v, ' | '.join('%d of %d' % (sum(int(at[(m, *k)]['good']) for k in K), len(K)) for m in M)))
        cover = 'target_min' if task == 'towel' else 'cover_min'
        print('\n| Why a run at 10 N was not good (one run can count twice) | %s |\n|---|%s' % (' | '.join(map(short, M)), '---:|' * len(M)))
        for name, f in (('covers too little', lambda k: not at[k]['error'] and num(raw[k], cover) < 0.9), ('on the face', lambda k: num(raw[k], 'head_max') > 0.10 or num(raw[k], 'head_after') > 0.02), ('cloth over 10 N', lambda k: num(raw[k], 'cloth_n') > 10),
                        ('robot on the person, the other robot or the bed', lambda k: num(raw[k], 'robot_person_n') > 1 or num(raw[k], 'robots_n') > 1 or num(raw[k], 'robot_bed_n') > 5), ('stopped by an error', lambda k: bool(at[k]['error']))):
            print('| %s | %s |' % (name, ' | '.join(str(sum(f((m, *k)) for k in keys if not int(at[(m, *k)]['good']))) for m in M)))
        print()


if __name__ == '__main__':
    main()
