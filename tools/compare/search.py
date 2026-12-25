"""A search tunes the numbers of the five cloth scripts, CMA-ES (card 392).

    ASSISTIVE_FRICTION=true python -m tools.compare.search look --task "sleeve on" --out DIR --workers 4       # 1,200 runs of search, 300 of comparison
    ASSISTIVE_FRICTION=true python -m tools.compare.search on --task "sleeve on" --out DIR --workers 4         # only after a gain of 3 points: up to 5,000 runs in all
    python -m tools.compare.search tell --out DIR
    ... look --task "sleeve on" --points --step 0.005 [--sizes real] --out DIR            # card 434: the script of points beside the arm (by_way.py) in place of the first script

Bib, blanket and towel also with ASSISTIVE_BODY=real. The script, the scene, the senses and the rule are those of the common command (tools/compare/run.py); the search only changes numbers in the
way's text. It goes on where it stopped. Every run is a row in runs.csv, so the number of tries is the number of rows. PLAN: SEARCH_PLAN.md.
"""
import argparse
import csv
import json
import multiprocessing as mp
import os
import pickle
import time
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.compare.run import LOCKED, several, sign                                                      # noqa: E402
from tools.dressing_path.run import ROBOTS, SIX                                                          # noqa: E402

BED = dict(above_body=(0.06, 0.26, 0.15), lay=(0.08, 0.32, 0.2), spread=(0.0, 0.08, 0.03), speed=(0.04, 0.18, 0.1), near=(0.0, 0.15, 0.0), give=(5.0, 15.0, 15.0))
# name: what stands before the numbers, then number: (lowest, highest, by hand), the search's people, the comparison's people. All of them were used before; the script's own numbers were chosen on others where there are enough.
TASKS = {
    'sleeve on': dict(way='script', search=['400000-400999'], check=['405000-405299'], numbers=dict(
        shift=(0.05, 0.25, 0.15), higher=(-0.03, 0.06, 0.0), feedback=(0.0, 0.8, 0.35), hold=(4.0, 9.5, 8.0), sway=(0.0, 0.06, 0.03), period=(6.0, 20.0, 10.0), see=(0.0, 0.12, 0.05), ease=(0.0, 0.12, 0.05),
        on=(0.0, 0.2, 0.1), room=(0.02, 0.14, 0.08), gain=(1.0, 8.0, 4.0))),
    'sleeve off': dict(way='ours|moment=True', search=['423000-423080', '427000-427084'], check=['421000-421239'], numbers=dict(
        speed=(0.2, 1.0, 0.5), until=(0.0, 0.4, 0.15), room=(0.02, 0.12, 0.06), high=(0.0, 0.08, 0.03), above=(0.03, 0.12, 0.07), ahead=(0.0, 0.08, 0.04), over=(0.03, 0.12, 0.06), out=(0.0, 2.0, 1.0),
        turn=(0.0, 1.5, 0.7), lift=(-0.03, 0.06, 0.0))),
    'bib': dict(way='shut|straps=0.2|wrong=0.02', search=['0-59'], check=['1000-1071', '2000-2071'], numbers=dict(
        pass_by=(0.01, 0.08, 0.03), corridor=(0.1, 0.9, 0.4), high=(0.03, 0.15, 0.09), down=(0.0, 0.06, 0.0), speed=(0.05, 0.2, 0.1))),
    'blanket': dict(way='wide|wrong=0.02|sees=0.01', search=['0-69', '1000-1069', '7000-7069'], check=['2000-2069', '3170-3239', '3100-3109'], numbers=dict(
        BED, edge=(0.0, 0.1, 0.05), lay_ridge=(0.08, 0.4, 0.2), taut=(0.0, 0.12, 0.04), ridge=(0.0, 0.12, 0.0))),
    'towel': dict(way='ours|wrong=0.02|sees=0.01', search=['3000-3069', '7050-7069', '8000-8069'], check=['7000-7049', '9000-9069'], numbers=dict(
        BED, chin=(0.04, 0.09, 0.06), lay_ridge=(0.1, 0.45, 0.3), taut=(0.0, 0.14, 0.08), ridge=(0.0, 0.12, 0.06))),
}
# card 434: the script of points beside the arm, at a physics step of 0.005 s; by hand from PPO's good runs. Compared with the first script as it is used at that step
POINTS = dict(way='way', numbers=dict(
    speed=(4.0, 34.0, 20.0), up_speed=(3.0, 24.0, 14.0), high=(15.0, 26.0, 20.5), past=(14.0, 36.0, 27.0), out=(8.0, 19.0, 13.0), end_out=(0.5, 1.4, 0.8), lean=(-6.0, 6.0, 0.0), back=(0.0, 14.0, 4.0),
    top=(28.0, 46.0, 37.0), retry=(0.0, 24.0, 8.0), hold=(3.0, 9.5, 8.0), thread=(0.0, 0.14, 0.08), room=(0.02, 0.14, 0.08), gain=(1.0, 8.0, 4.0)))
FIELDS = ('phase', 'round', 'candidate', 'robot', 'cond', 'method', 'person', 'good', 'up', 'peak_n', 'error', 'start', 'score')
ROUNDS, CANDIDATES, SCENES, CHECK = 5, 10, 24, 150                        # look: 5 x 10 x 24 + 2 x 150 = 1,500 runs
MORE, SCENES_ON, CHECK_ON = 10, 28, 350                                   # on: 10 x 10 x 28 + 2 x 350 = 3,500 more
WORTH = 3.0                                                               # points


def people(parts):
    out = [p for part in parts for lo, hi in [map(int, part.split('-'))] for p in range(lo, hi + 1)]
    assert not set(out) & set(LOCKED)
    return out


def scenes(task, P):
    """(robot, condition, person) as the common command gives them to these people."""
    if task == 'sleeve on':
        return [(ROBOTS[p % 5], SIX[p // 5 % 6], p) for p in P]
    if task == 'sleeve off':
        from tools.compare.others import ARMS
        return [(ROBOTS[p % 5], ARMS[p // 5 % 4], p) for p in P]
    return [('', c, p) for p in P for c in (('chest', 'middle', 'lower legs') if task == 'towel' else ('',))]


def text(task, v):
    """The way with these numbers; four digits are enough."""
    return TASKS[task]['way'] + ''.join('|%s=%.4g' % k for k in v.items())


def script(task):
    if TASKS[task]['numbers'] is POINTS['numbers']:
        return 'script|on=0|sway=0|slow=0.03'
    from tools.compare.others import TASKS as OTHERS
    return 'script' if task == 'sleeve on' else OTHERS[task]['methods']['script']


def jobs(task, S, ways):
    """All ways of one scene together: the worker keeps its model."""
    return [[(scene[0], scene[1], w, scene[2]) if task == 'sleeve on' else (task, scene[0], scene[1], w, scene[2]) for w in ways] for scene in S]


def score(task, r):
    """1 for a good run and up to 0.1 more the further its force is below 10 N; a failed one gets at most 0.3 for what it did cover, less for force over the limit."""
    n = float(r['peak_n']) if r['peak_n'] not in ('', None) else 99.0
    if int(r['good']):
        return 1.0 + 0.1 * max(0.0, 1 - n / 10)
    if r['error'] or r['up'] in ('', None):
        return 0.0
    share = max(0.0, 1 - float(r['up']) / 9) if task == 'sleeve off' else min(float(r['up']) / (0.6 if task == 'sleeve on' else 0.9), 1.0)
    return 0.3 * share - 0.1 * min(max(n - 10, 0) / 20, 1)


class Runs:
    def __init__(self, a):
        self.a, self.path = a, Path(a.out) / 'runs.csv'
        self.task = a.task

    def go(self, pool, phase, rnd, S, ways):
        """Runs what is not there yet and returns {(way, scene): row}."""
        rows = {}
        if self.path.exists():
            with open(self.path) as f:
                rows = {(r['method'], r['cond_asked'], int(r['person'])): r for r in csv.DictReader(f) if r['phase'] == phase and int(r['round']) == rnd}
        todo = [[j for j in some if (j[-2], s[1], s[2]) not in rows] for s, some in zip(S, jobs(self.task, S, ways))]
        todo, new = [j for j in todo if j], not self.path.exists()
        todo, going = [j[i:i + 5] for j in todo for i in range(0, len(j), 5)], []
        with open(self.path, 'a', newline='') as f:
            w = csv.DictWriter(f, (*FIELDS, 'cond_asked'), restval='')
            if new:
                w.writeheader()
            while todo or going:
                while todo and len(going) < self.a.workers and time.time() < self.a.until:
                    going.append(pool.apply_async(asked, (todo.pop(0),)))
                ready = [g for g in going if g.ready()]
                if not going:
                    print('%s: time is up, %d pieces of %s %d are left; the same command goes on' % (time.strftime('%H:%M:%S'), len(todo), phase, rnd), flush=True)
                    raise SystemExit(3)
                if not ready:
                    time.sleep(0.2)
                going = [g for g in going if g not in ready]
                for cond, r in [x for g in ready for x in g.get()]:
                    r = {'start': '', **{k: v for k, v in r.items() if k in FIELDS}, 'phase': phase, 'round': rnd, 'candidate': ways.index(r['method']), 'cond_asked': cond}
                    r['score'] = round(score(self.task, r), 4)
                    w.writerow(r)
                    rows[r['method'], cond, int(r['person'])] = r
                f.flush()
        return rows


def asked(some):
    """The rows with the condition that was asked for (a blanket's row says the pose)."""
    return [(j[1] if len(j) == 4 else j[2], r) for j, r in zip(some, several(some))]


def counts(rows, S, way):
    """1 or 0 for every scene; None where the task never began (a sleeve that was not on cannot come off)."""
    return [None if rows[way, s[1], s[2]]['start'] else int(rows[way, s[1], s[2]]['good']) for s in S]


def compare(rows, S, way, hand):
    x, y = counts(rows, S, way), counts(rows, S, hand)
    K = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    over = lambda w: sum(float(rows[w, s[1], s[2]]['peak_n'] or 99) > 10 for s, a in zip(S, counts(rows, S, w)) if a is not None)        # noqa: E731
    b, w = sum(a > c for a, c in K), sum(a < c for a, c in K)
    return dict(n=len(K), found=sum(a for a, _ in K), hand=sum(c for _, c in K), better=b, worse=w, p=round(sign(b, w), 5), over_found=over(way), over_hand=over(hand), points=round(100 * (b - w) / len(K), 1))


def run(a):
    from assistive_mujoco.handover.cmaes import CMAES
    from tools.compare import sizes
    if a.points:
        assert a.task == 'sleeve on'
        TASKS[a.task].update(POINTS)
    sizes.choose(a.task, a.sizes)
    os.environ['ASSISTIVE_STEP'] = a.step
    T, out = TASKS[a.task], Path(a.out)
    names, (lo, hi, hand) = list(T['numbers']), np.array(list(T['numbers'].values())).T
    body = os.environ.get('ASSISTIVE_BODY', '') or 'tubes'
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true', 'ASSISTIVE_FRICTION=true'
    assert (body == 'real') == (a.sizes == 'real' or a.task in ('bib', 'blanket', 'towel')), 'body: ' + body
    out.mkdir(parents=True, exist_ok=True)
    state, info = out / 'state.pkl', out / 'info.json'
    if state.exists():
        with open(state, 'rb') as f:
            es, done = pickle.load(f)
        I = json.loads(info.read_text())
    else:
        es, done = CMAES((hand - lo) / (hi - lo), 0.15, np.random.default_rng([392, list(TASKS).index(a.task)]), CANDIDATES), 0
        I = dict(task=a.task, body=body, sizes=a.sizes, step=a.step, numbers=names, hand=hand.tolist(), rounds=[])
    at = lambda p: text(a.task, dict(zip(names, lo + (hi - lo) * np.clip(p, 0, 1))))                      # noqa: E731
    R, P, C = Runs(a), people(T['search']), people(T['check'])
    each = 3 if a.task == 'towel' else 1                                # scenes a person
    if a.what == 'on':
        assert I['look']['points'] >= WORTH, 'the look found no %g points: stop' % WORTH
    last = ROUNDS if a.what == 'look' else ROUNDS + MORE
    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=6) as pool:
        for r in range(done, last):
            t, many = time.time(), (SCENES if r < ROUNDS else SCENES_ON) // each
            first = r * SCENES // each if r < ROUNDS else (ROUNDS * SCENES + (r - ROUNDS) * SCENES_ON) // each
            S = scenes(a.task, [P[(first + k) % len(P)] for k in range(many)])
            _, inside = es.ask()
            ways = [at(p) for p in inside]
            rows = R.go(pool, 'search', r, S, ways)
            sc = [float(np.mean([float(rows[w, s[1], s[2]]['score']) for s in S if not rows[w, s[1], s[2]]['start']])) for w in ways]
            gd = [100 * float(np.mean([g for g in counts(rows, S, w) if g is not None])) for w in ways]
            es.tell(inside, [1 - s for s in sc])                        # the points as they were run, inside the box
            I['rounds'].append(dict(round=r, good=[round(g, 1) for g in gd], score=[round(s, 4) for s in sc], sigma=round(es.sigma, 4), middle=at(es.mean), seconds=round(time.time() - t)))
            with open(str(state) + '.new', 'wb') as f:
                pickle.dump((es, r + 1), f)
            os.replace(str(state) + '.new', state)
            info.write_text(json.dumps(I, indent=1))
            print('%s round %d: good %.0f %% of the runs, best candidate %.0f %%, score %.3f, %d s' % (time.strftime('%H:%M:%S'), r, np.mean(gd), max(gd), np.mean(sc), time.time() - t), flush=True)
        n = (CHECK if a.what == 'look' else CHECK_ON) // each
        S, way, by_hand = scenes(a.task, C[:n]), at(es.mean), script(a.task)
        rows = R.go(pool, 'check ' + a.what, 0, S, [way, by_hand])
    I[a.what] = dict(way=way, people=n, **compare(rows, S, way, by_hand))
    info.write_text(json.dumps(I, indent=1))
    tell(a)


def tell(a):
    I = json.loads((Path(a.out) / 'info.json').read_text())
    with open(Path(a.out) / 'runs.csv') as f:
        n = sum(1 for _ in csv.DictReader(f))
    print('%s, body: %s, %d runs' % (I['task'], I['body'], n))
    for r in I['rounds']:
        print('  round %d: good %.0f %% on average, best %.0f %%, score %.3f, step %.3f' % (r['round'], np.mean(r['good']), max(r['good']), np.mean(r['score']), r['sigma']))
    for k in ('look', 'on'):
        if k in I:
            c = I[k]
            print('  %s: found %.0f %% (%d of %d), by hand %.0f %% (%d); better %d, worse %d, p = %.2g; over 10 N %d and %d; %+.1f points\n    %s' % (
                k, 100 * c['found'] / c['n'], c['found'], c['n'], 100 * c['hand'] / c['n'], c['hand'], c['better'], c['worse'], c['p'], c['over_found'], c['over_hand'], c['points'], c['way']))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('what', choices=('look', 'on', 'tell'))
    a.add_argument('--task', choices=list(TASKS))
    a.add_argument('--out', required=True)
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--points', action='store_true', help='card 434: the script of points beside the arm, sleeve on')
    a.add_argument('--sizes', default='usual', choices=('usual', 'real'))
    a.add_argument('--step', default='', help='the physics step in seconds, in place of 0.01')
    a.add_argument('--seconds', type=float, default=1e9, help='start no new runs after this time; the same command then goes on where it stopped')
    a = a.parse_args()
    a.until = time.time() + a.seconds
    tell(a) if a.what == 'tell' else run(a)


if __name__ == '__main__':
    main()
