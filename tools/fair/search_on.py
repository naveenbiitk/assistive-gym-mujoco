"""The simple controller gets better numbers until more search brings nothing (card 433).

    ASSISTIVE_FRICTION=true python -m tools.fair.search_on --task blanket --out DIR --workers 4         # goes on where it stopped
    python -m tools.fair.search_on --tell DIR

``tools.fair.tune`` (card 414) with an end: rounds of 480 runs (CMA-ES: 5 generations, 8 settings, 12 people) through the one command, on the scenes of the final test. After each round the found setting meets the same 150 people as the best
one so far. It takes that place if more of them are good at 10 N. A round has gained if it brings 2 points or more. After a round that gained the search goes on as it stands; after one that did not it starts again
from the best setting with wide steps, so that a search that has only grown narrow is not taken for the end. Two rounds in a row without a gain end it. Used people only.

The towel's chest can be searched by itself (``--place chest``), because the script has numbers of its own for the chest.

A best setting at a border of its range is no end (rule of 25 December, written before the runs it is for): the range is made wider there (``--range``), and the search starts again from that setting in a new folder until two rounds in a row bring nothing.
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
from tools.fair.tune import score                                                                        # noqa: E402

GENERATIONS, SETTINGS, SCENES, GAIN = 5, 8, 12, 0.02
#: Wider than in card 390 wherever its search or card 414's ended at a border, and wide enough for what the scripts of cards 415 and 424 do (hands that come together, higher over the body).
RANGE = {
    'sleeve on': dict(speed=(0.03, 0.15), front=(0.0, 0.08), past=(0.0, 0.25), higher=(-0.04, 0.08), end=(0.6, 1.15)),
    'sleeve off': dict(speed=(0.02, 0.15), over=(0.03, 0.14), high=(0.0, 0.14)),
    'blanket': dict(speed=(0.05, 0.25), taut=(-0.08, 0.08), lay=(0.05, 0.45), spread=(-0.12, 0.06), above=(0.02, 0.35), before=(-0.08, 0.10)),
    'towel': dict(speed=(0.05, 0.20), taut=(-0.06, 0.10), lay=(0.08, 0.45), spread=(-0.08, 0.08), above=(0.03, 0.35), before=(-0.08, 0.08), chin=(0.0, 0.10)),
    'bib': dict(speed=(0.05, 0.18), beside=(0.10, 0.20), high=(0.04, 0.20), behind=(0.06, 0.20), down=(0.0, 0.06)),
}
span = lambda a, n: list(range(a, a + n))                                                                # noqa: E731
#: People whom earlier cards have used up: (for the search, for the check after each round). ``COMPARE`` meets neither.
PEOPLE = {
    'sleeve on': (span(511000, 300) + span(559000, 900), span(562000, 150)),
    'sleeve off': (span(585000, 600), span(562000, 150)),
    'bib': (span(1000, 72) + span(512000, 100) + span(545310, 100) + span(2000, 72), span(563000, 150)),
    'blanket': (span(7000, 70) + span(514000, 100) + span(541100, 70) + span(2000, 120), span(446000, 150)),
    'towel': (span(8000, 70) + span(3000, 70) + span(4000, 70) + span(7000, 70) + span(545200, 180), span(9000, 120) + span(446000, 30)),
}
COMPARE = {'sleeve on': span(562200, 200), 'sleeve off': span(562200, 200), 'bib': span(510000, 100) + span(446000, 70) + span(516000, 30), 'blanket': span(510000, 100) + span(563200, 100), 'towel': span(510000, 100) + span(555000, 100)}
FIELDS = ('phase', 'task', 'method', 'person', 'cond', 'robot', 'good', 'good15', 'up', 'peak_n', 'start', 'error', 'score', 'seconds')


def base_of(task):
    return 'follows, looks' if task in ('blanket', 'towel') else 'follows'


def job(task, method, p):
    """One run of the one command. Towel: one place a person, in turn."""
    from tools.compare.others import ARMS, TASKS
    from tools.compare.run import ROBOTS, SIX
    if task == 'sleeve on':
        return ROBOTS[p % 5], SIX[p // 5 % 6], method, p
    if task == 'sleeve off':
        return task, ROBOTS[p % 5], ARMS[p // 5 % 4], method, p
    return task, '', (os.environ.get('ASSISTIVE_PLACE') or TASKS['towel']['conds'][p // 7 % 3]) if task == 'towel' else '', method, p


def run(x):
    phase, task, method, p = x
    r = one(job(task, method + ('|slow=0.03' if task.startswith('sleeve') else ''), p))
    s = score(dict(r, task=task, place=r['up'], good=int(r['good'])))
    return dict(r, phase=phase, task=task, method=method, score=round(s, 4))


def settings(task, sizes='usual', step='', scene='final', start=''):
    """The final test's: for this process and the workers it starts. Real sizes, sleeve off: card 418's script puts the sleeve on, for every method (``--start today``), or the one of card 434 (``way``)."""
    from tools.compare import sizes as S
    os.environ.update(ASSISTIVE_SCENE=scene, ASSISTIVE_STEP=step, ASSISTIVE_START=start or 'today' if (task, sizes) == ('sleeve off', 'real') else '', ASSISTIVE_MORE='', ASSISTIVE_WRONG='')
    S.choose('', sizes)


def go(a, pool, phase, methods, people):
    assert not set(people) & LOCKED, 'these people are locked for the final test'
    path = Path(a.out, 'runs.csv')
    if path.exists():                                                    # a line that was cut off when it stopped is not a row
        with open(path, 'rb+') as f:
            f.truncate(f.read().rfind(b'\n') + 1)
    rows = [r for r in csv.DictReader(open(path)) if r['phase'] == phase] if path.exists() else []
    have = {(r['method'], int(r['person'])) for r in rows}
    todo = [(phase, a.task, m, p) for p in sorted(people, key=lambda p: (p % 5, p // 5 % 6, p)) for m in methods if (m, p) not in have]
    with open(path, 'a', newline='') as f:
        w = csv.DictWriter(f, FIELDS, restval='', extrasaction='ignore')
        if not f.tell():
            w.writeheader()
        for r in pool.imap_unordered(run, todo, chunksize=4 if a.task.startswith('sleeve') else 1):
            w.writerow(r)
            f.flush()
            rows.append({k: str(r.get(k, '')) for k in FIELDS})
    return rows


def rate(rows, method, c='good'):
    v = [int(r[c]) for r in rows if r['method'] == method and not r['start']]
    return sum(v), len(v)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--task', choices=list(RANGE))
    p.add_argument('--out')
    p.add_argument('--sizes', default='usual', choices=('usual', 'real'))
    p.add_argument('--step', default='')
    p.add_argument('--first', default='', help="settings it may start from, 'speed=0.1|...;speed=0.2|...', '' the one of tools/classic/numbers.py: the best of them on the people of the check")
    p.add_argument('--range', default='', help="wider limits for some numbers, 'high=0:0.28;over=0.03:0.25'")
    p.add_argument('--place', default='', help="towel: only this part of the body, 'chest': the script has numbers of its own for it (card 424)")
    p.add_argument('--start', default='', choices=('', 'today', 'way'), help='sleeve off, real sizes: who puts the sleeve on, for every method alike (card 446)')
    p.add_argument('--most', type=int, default=8, help='rounds at most')
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--tell')
    a = p.parse_args()
    assert not a.place or a.task == 'towel'
    assert not a.start or (a.task, a.sizes) == ('sleeve off', 'real')
    if a.tell:
        return tell(a.tell)
    from assistive_mujoco.handover.cmaes import CMAES
    from tools.classic.numbers import numbers
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true', 'ASSISTIVE_FRICTION=true'
    if a.task in ('bib', 'blanket', 'towel'):
        os.environ['ASSISTIVE_BODY'] = 'real'
    settings(a.task, a.sizes, a.step, start=a.start)
    from tools.compare.sizes import body
    os.environ['ASSISTIVE_PLACE'] = a.place
    Path(a.out).mkdir(parents=True, exist_ok=True)
    R, base, (people, check) = dict(RANGE[a.task]), base_of(a.task), PEOPLE[a.task]
    for m in filter(None, a.range.split(';')):
        k, v = m.split('=')
        assert k in R, k
        R[k] = tuple(map(float, v.split(':')))
    lo, hi = np.array(list(R.values())).T
    text = lambda x: base + '|' + '|'.join('%s=%.4g' % (k, v) for k, v in zip(R, lo + (hi - lo) * np.clip(x, 0, 1)))      # noqa: E731
    path = Path(a.out, 'state.pkl')
    if path.exists():
        s = pickle.loads(path.read_bytes())
        assert s.get('range', dict(RANGE[a.task])) == R and s.get('place', '') == a.place and s.get('start', '') == a.start and s.get('body', body()) == body(), 'this search began with other limits, another start or another body'
    else:
        s = None
        X = [(np.array([numbers(a.task, base, f)[k] for k in R]) - lo) / (hi - lo) for f in a.first.split(';')]
        new = lambda x: dict(task=a.task, sizes=a.sizes, step=a.step, place=a.place, start=a.start, body=body(), range=R, best=text(x), at=x, first=text(x), round=0, generation=0, idle=0, history=[], es=CMAES(x, 0.15, np.random.default_rng([433, len(a.task), a.sizes == 'real']), SETTINGS))      # noqa: E731
    keep = lambda: path.write_bytes(pickle.dumps(s))                                                     # noqa: E731
    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=6) as pool:
        if s is None:
            rows = go(a, pool, 'check', [text(x) for x in X], check) if len(X) > 1 else []
            s = new(max(X, key=lambda x: rate(rows, text(x))[0]))
        while s['idle'] < 2 and s['round'] < a.most:
            while s['generation'] < GENERATIONS:
                _, inside = s['es'].ask()
                k = s['round'] * GENERATIONS + s['generation']          # 11 apart: robots, postures and places of the towel all come up
                some, ways = [people[(k * SCENES + i) * 11 % len(people)] for i in range(SCENES)], [text(x) for x in inside]
                rows = go(a, pool, 'round %d.%d' % (s['round'], s['generation']), ways, some)
                S = [np.mean([float(r['score']) for r in rows if r['method'] == w and not r['start']] or [0]) for w in ways]
                s['es'].tell(inside, [1 - v for v in S])
                s['generation'] += 1
                keep()
                print('%s round %d.%d: score %.3f on average, best %.3f, step %.3f' % (a.task, s['round'], s['generation'], np.mean(S), max(S), s['es'].sigma), flush=True)
            found = text(s['es'].mean)
            rows = go(a, pool, 'check', [found, s['best']], check)
            (g, n), (b, _) = rate(rows, found), rate(rows, s['best'])
            gained = (g - b) / n >= GAIN
            s['history'].append(dict(found=found, good=g, good15=rate(rows, found, 'good15')[0], of=n, best_before=s['best'], best_good=b, best_good15=rate(rows, s['best'], 'good15')[0], gained=gained))
            s['idle'] = 0 if gained else s['idle'] + 1
            if g > b:
                s.update(best=found, at=s['es'].mean.copy())
            s.update(round=s['round'] + 1, generation=0)
            if not gained:
                s['es'] = CMAES(s['at'], 0.25, np.random.default_rng([433, len(a.task), a.sizes == 'real', s['round']]), SETTINGS)
            keep()
            Path(a.out, 'found.json').write_text(json.dumps(dict(task=a.task, sizes=a.sizes, step=a.step, place=a.place, start=a.start, body=body(), range=R, at_border=[k for k, v in zip(R, s['at']) if not 0.05 < v < 0.95], first=s['first'], best=s['best'], ended=s['idle'] >= 2, rounds=s['round'], history=s['history']), indent=1))
            print('%s round %d done: found %d, best before %d of %d%s' % (a.task, s['round'], g, b, n, '' if s['idle'] < 2 else ': two rounds without a gain, the end'), flush=True)
    tell(a.out)


def tell(folder):
    I = json.loads(Path(folder, 'found.json').read_text())
    R = list(csv.DictReader(open(Path(folder, 'runs.csv'))))
    print('%s, %s bodies%s%s: %d runs, %d rounds, %s' % (I['task'], I['sizes'], ' (%s)' % I['body'] if I.get('body') else '', ', step ' + I['step'] if I['step'] else '', len(R), I['rounds'], 'ended' if I['ended'] else 'NOT at its end'))
    for h in I['history']:
        print('   found %d (15 N: %d), best before %d (%d) of %d%s' % (h['good'], h['good15'], h['best_good'], h['best_good15'], h['of'], ', gained' if h['gained'] else ''))
    C = {(r['method'], r['person']): r for r in R if r['phase'] == 'check' and not r['start']}
    P = [p for m, p in C if m == I['best'] and (I['first'], p) in C]
    for c, name in (('good', '10 N'), ('good15', '15 N')):
        x, y = ([int(C[m, p][c]) for p in P] for m in (I['best'], I['first']))
        b, w = sum(i > j for i, j in zip(x, y)), sum(i < j for i, j in zip(x, y))
        print('   %s: %d against %d of %d where it began (%d better, %d worse, p %.2g)' % (name, sum(x), sum(y), len(P), b, w, sign(b, w)))
    print('   first', I['first'], '\n   best ', I['best'], '| at a border: ' + ', '.join(I['at_border']) if I.get('at_border') else '')


if __name__ == '__main__':
    main()
