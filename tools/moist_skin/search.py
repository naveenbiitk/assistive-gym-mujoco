"""Numbers that hold for dry and for moist skin: a search (CMA-ES) in which every setting meets both (card 432). Goes on where it stopped; every run is a row.

    ASSISTIVE_FRICTION=true python -m tools.moist_skin.search --what "sleeve on, low arms" --out DIR --generations 8
    python -m tools.moist_skin.search --tell DIR

Every setting of a generation meets the same people, two of three with moist skin (0.65), the others with dry skin. No method is told which. Used people only. At the end the found setting meets other people beside the one it began with, each with both skins.
"""
import argparse
import csv
import json
import multiprocessing as mp
import os
import pickle
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.compare.run import LOCKED, one, sign                                                          # noqa: E402
from tools.fair.search_on import RANGE, job                                                              # noqa: E402
from tools.fair.tune import score                                                                        # noqa: E402

MOIST, SETTINGS, SCENES = 0.65, 8, 12
FIELDS = ('phase', 'task', 'method', 'person', 'friction', 'cond', 'robot', 'good', 'good15', 'up', 'peak_n', 'start', 'error', 'score', 'seconds')
SIMPLE = {'sleeve on': dict(RANGE['sleeve on'], speed=(0.03, 0.30), past=(0.0, 0.35)), 'sleeve off': dict(RANGE['sleeve off'], over=(0.03, 0.25), high=(0.0, 0.28)), 'towel': RANGE['towel']}      # with the wider limits of card 433
span = lambda a, n: list(range(a, a + n))                                                                # noqa: E731
hard = lambda P: [p for p in P if p // 5 % 6 in (3, 4)]                 # noqa: E731                      # the arm is raised high or hangs low with the elbow bent ('posture+', 'posture-'): nearly all misses on moist skin
#: what: (task, the method's text before the numbers, ranges, people of the search, people of the check)
WHAT = {
    'sleeve on, hard arms': ('sleeve on', 'way|patience=2', dict(past=(22, 44), gap=(6, 24), top=(38, 50), retry=(6, 30), end_out=(0.3, 1.1), hold=(5, 9.5), up_speed=(6, 30), high=(16, 26), out=(8, 22)), hard(span(559130, 800)), hard(span(562000, 90))),
    'simple, sleeve on': ('sleeve on', 'follows', SIMPLE['sleeve on'], span(511000, 300) + span(559100, 800), span(562000, 60)),
    'simple, sleeve off': ('sleeve off', 'follows', SIMPLE['sleeve off'], span(585000, 600), span(562000, 60)),
    'simple, towel': ('towel', 'follows, looks', SIMPLE['towel'], span(8000, 70) + span(3000, 70) + span(7000, 70) + span(545200, 180), span(9000, 63)),
}


def run(x):
    phase, task, method, p, friction = x
    os.environ['ASSISTIVE_MORE'] = '|friction=%g' % friction if friction else ''
    r = one(job(task, method + ('|slow=0.03' if task.startswith('sleeve') else ''), p))
    return dict(r, phase=phase, task=task, method=method, friction=friction or 'dry', score=round(score(dict(r, task=task, place=r['up'], good=int(r['good']))), 4))


def go(a, pool, task, phase, methods, scenes):
    assert not {p for p, _ in scenes} & LOCKED
    path = Path(a.out, 'runs.csv')
    if path.exists():
        with open(path, 'rb+') as f:
            f.truncate(f.read().rfind(b'\n') + 1)
    rows = [r for r in csv.DictReader(open(path)) if r['phase'] == phase] if path.exists() else []
    have = {(r['method'], int(r['person']), r['friction']) for r in rows}
    todo = [(phase, task, m, p, f) for p, f in sorted(scenes, key=lambda s: (s[0] % 5, s[0] // 5 % 6, s[0])) for m in methods if (m, p, str(f or 'dry')) not in have]
    with open(path, 'a', newline='') as f:
        w = csv.DictWriter(f, FIELDS, restval='', extrasaction='ignore')
        if not f.tell():
            w.writeheader()
        for r in pool.imap_unordered(run, todo, chunksize=2):
            w.writerow(r)
            f.flush()
            rows.append({k: str(r.get(k, '')) for k in FIELDS})
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--what', choices=list(WHAT))
    p.add_argument('--first', default='', help="where it begins, 'gap=14|line=24|...'; '' the simple controller's own numbers")
    p.add_argument('--out')
    p.add_argument('--generations', type=int, default=5)
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--tell')
    a = p.parse_args()
    if a.tell:
        return tell(a.tell)
    from assistive_mujoco.handover.cmaes import CMAES
    from tools.classic.numbers import numbers
    from tools.fair.search_on import settings
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true', 'ASSISTIVE_FRICTION=true'
    task, base, R, people, check = WHAT[a.what]
    if task == 'towel':
        os.environ['ASSISTIVE_BODY'] = 'real'
    settings(task, 'usual', '0.005' if task == 'sleeve on' else '')
    os.environ['ASSISTIVE_PLACE'] = ''
    Path(a.out).mkdir(parents=True, exist_ok=True)
    lo, hi = np.array(list(R.values()), float).T
    text = lambda x: base + '|' + '|'.join('%s=%.4g' % (k, v) for k, v in zip(R, lo + (hi - lo) * np.clip(x, 0, 1)))      # noqa: E731
    path = Path(a.out, 'state.pkl')
    if path.exists():
        s = pickle.loads(path.read_bytes())
    else:
        v = dict(m.split('=') for m in a.first.split('|') if m) if a.first or base.startswith('way') else numbers(task, base)
        x = (np.array([float(v[k]) for k in R]) - lo) / (hi - lo)
        s = dict(what=a.what, first=text(x), generation=0, es=CMAES(x, 0.2, np.random.default_rng([432, len(a.what)]), SETTINGS))
    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=6) as pool:
        while s['generation'] < a.generations:
            _, inside = s['es'].ask()
            some, ways = [people[(s['generation'] * SCENES + i) * 11 % len(people)] for i in range(SCENES)], [text(x) for x in inside]
            rows = go(a, pool, task, 'search %d' % s['generation'], ways, [(p, 0 if i % 3 == 2 else MOIST) for i, p in enumerate(some)])
            S = [np.mean([float(r['score']) for r in rows if r['method'] == w and not r['start']] or [0]) for w in ways]
            s['es'].tell(inside, [1 - v for v in S])
            s['generation'] += 1
            path.write_bytes(pickle.dumps(s))
            print('%s %d: score %.3f on average, best %.3f, step %.3f | %s' % (a.what, s['generation'], np.mean(S), max(S), s['es'].sigma, text(s['es'].mean)), flush=True)
        go(a, pool, task, 'check', [text(s['es'].mean), s['first']], [(p, f) for p in check for f in (0, MOIST)])
    Path(a.out, 'found.json').write_text(json.dumps(dict(what=a.what, task=task, range=R, first=s['first'], found=text(s['es'].mean), at_border=[k for k, v in zip(R, s['es'].mean) if not 0.05 < v < 0.95]), indent=1))
    tell(a.out)


def tell(folder):
    I, R = json.loads(Path(folder, 'found.json').read_text()), list(csv.DictReader(open(Path(folder, 'runs.csv'))))
    C = {(r['method'], r['person'], r['friction']): r for r in R if r['phase'] == 'check' and not r['start']}
    print('%s: %d runs\n   first %s\n   found %s | at a border: %s' % (I['what'], len(R), I['first'], I['found'], ', '.join(I['at_border']) or 'none'))
    for f in ('dry', str(MOIST)):
        P = [p for m, p, g in C if m == I['found'] and g == f and (I['first'], p, f) in C]
        for c in ('good', 'good15'):
            x, y = ([int(C[m, p, f][c]) for p in P] for m in (I['found'], I['first']))
            b, w = sum(i > j for i, j in zip(x, y)), sum(i < j for i, j in zip(x, y))
            print('   %-5s %s: found %d, first %d of %d (%d better, %d worse, p %.2g)' % (f, '10 N' if c == 'good' else '15 N', sum(x), sum(y), len(P), b, w, sign(b, w)))


if __name__ == '__main__':
    main()
