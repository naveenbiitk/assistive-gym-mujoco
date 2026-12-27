"""The one test of card 441 (STAND_PLAN.md): the same new people with the robot's base where it always was and with the check of tools/sleeve_off/stand.py.

    ASSISTIVE_FRICTION=true python tools/sleeve_off/stand_test.py run --out FOLDER [--people 446000-446149 --methods "script|slow=0.03;follows|slow=0.03" --all] [--sizes real --step 0.005]
    python tools/sleeve_off/stand_test.py marks FOLDER

With the base where it always was only the people run whose base goes aside, and the first --same of the others: for them the check does nothing, and that is looked at.
Goes on where it stopped. --all: every robot and arm, not only the two robots on the wheelchair with a lowered arm.
"""
import argparse
import csv
import json
import multiprocessing as mp
import os
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

NEW, METHOD, SAME = '595000-596999', 'script|slow=0.03', 60
BASES = ('fixed', 'checked')


def one(job):
    base, sizes, step, methods, person = job
    os.environ.update(ASSISTIVE_STAND='fixed' if base == 'fixed' else '', ASSISTIVE_STEP=step, ASSISTIVE_START='today' if sizes == 'real' else '', ASSISTIVE_MORE='', ASSISTIVE_WRONG='')
    from tools.compare import run
    return [dict(r, task='sleeve off', sizes=sizes, step=step) for some in run.jobs_of('sleeve off', methods.split(';'), [person]) for r in run.several(some)]


def people_of(text, everybody):
    from tools.compare.others import ARMS
    from tools.dressing_path.run import ROBOTS
    lo, hi = map(int, text.split('-'))
    return [p for p in range(lo, hi + 1) if everybody or ROBOTS[p % 5] in ('Jaco', 'Panda') and 'low' in ARMS[p // 5 % 4]]


def run_all(a):
    from tools.compare import run, sizes
    people = people_of(a.people, a.all)
    locked = {p for x in run.LOCKED for p in (x if isinstance(x, range) else (x,))}                      # two ranges here, one set of numbers on card-433-search-on
    assert not locked & set(people), 'locked for the final test'
    sizes.choose('sleeve off', a.sizes)
    if a.sizes == 'usual':
        os.environ['ASSISTIVE_BODY'] = 'tubes'
    note = run.made_by('sleeve off', a.sizes, False)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'made_by.jsonl'), 'a') as f:
        f.write(json.dumps(dict(note, people=a.people, methods=a.methods, sizes=a.sizes, step=a.step)) + '\n')
    for base in BASES[::-1]:                                            # first with the check: it says whose base goes aside
        path, done = os.path.join(a.out, base + '.csv'), set()
        if os.path.exists(path):
            with open(path) as f:
                done = {int(r['person']) for r in csv.DictReader(f)}
        if base == 'fixed':
            with open(os.path.join(a.out, 'checked.csv')) as f:
                aside = {int(r['person']) for r in csv.DictReader(f) if json.loads(r['raw']).get('stand_moved')}
            people = sorted({*aside, *[p for p in people if p not in aside][:a.same]})
        jobs = sorted(((base, a.sizes, a.step, a.methods, p) for p in people if p not in done), key=lambda j: (j[-1] % 5, j[-1]))
        with open(path, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20 if a.sizes == 'usual' else 4) as pool:
            w = csv.DictWriter(f, run.FIELDS, restval='', extrasaction='ignore')
            if not f.tell():
                w.writeheader()
            for rows in pool.imap_unordered(one, jobs):
                w.writerows(rows)
                f.flush()


def marks(folder):
    from tools.compare.run import sign
    R = {}
    for base in BASES:
        with open(os.path.join(folder, base + '.csv')) as f:
            for r in csv.DictReader(f):
                r['raw'] = json.loads(r['raw'])
                R.setdefault(r['method'], {}).setdefault(r['person'], {})[base] = r
    for method, P in R.items():
        n = lambda r, k: float(r['raw'].get(k) or 0)                                                     # noqa: E731
        moved = [p for p, r in P.items() if n(r['checked'], 'stand_moved') > 0]
        none = [p for p, r in P.items() if r['checked']['raw'].get('stand_way') == 'none found']
        both = [p for p, r in P.items() if len(r) == 2]
        for p, r in P.items():                                          # nothing was done for them, so this is their run with the old place too
            r.setdefault('fixed', r['checked'])
        assert set(moved) <= set(both), 'run them with the old place first'
        print('%s: %d people, the base goes aside for %d (%s cm), no place found for %d' % (method, len(P), len(moved), ', '.join('%g' % x for x in sorted(n(P[p]['checked'], 'stand_moved') for p in moved)), len(none)))
        for name, some in (('all', list(P)), ('moved', moved)):
            for base in BASES:
                S = [P[p][base] for p in some]
                on = [r for r in S if not r['start']]
                print('  %-6s %-8s sleeve on %d of %d | good at 10 N %d, 15 N %d | robot over 10 N %d | largest %.0f N, robot %.0f N | pressed over 3 N before it moves %d | errors %d' % (
                    name, base, len(on), len(S), sum(int(r['good']) for r in on), sum(int(r['good15']) for r in on), sum(float(r['robot_n'] or 0) > 10 for r in on), max([float(r['peak_n'] or 0) for r in on] or [0]),
                    max([float(r['robot_n'] or 0) for r in on] or [0]), sum(max(n(r, 'lowered_n'), n(r, 'stand_n')) > 3 for r in S), sum(bool(r['error']) for r in S)))
        ok = lambda r, k: int(r[k]) and not r['start']                                                   # noqa: E731
        up, down = (sum(bool(ok(P[p]['checked'], 'good')) > bool(ok(P[p]['fixed'], 'good')) for p in moved), sum(bool(ok(P[p]['checked'], 'good')) < bool(ok(P[p]['fixed'], 'good')) for p in moved))
        more = [sum(bool(ok(P[p][b], 'good15')) for p in moved) for b in BASES]
        same = [p for p in both if p not in moved]
        differ = [p for p in same if any(_row(P[p]['fixed'], k) != _row(P[p]['checked'], k) for k in P[p]['fixed'])]
        on = [sum(not P[p][b]['start'] for p in moved) for b in BASES]
        hard = [p for p, r in P.items() if max(n(r['checked'], 'lowered_n'), n(r['checked'], 'stand_n')) > 3]
        print('  mark 1, nobody pressed over 3 N before the robot moves: %s %s' % ('met' if not hard else 'MISSED', hard))
        print('  mark 2, more of the moved people good: %d better, %d worse, p = %.2g; 15 N %d to %d: %s' % (up, down, sign(up, down), *more, 'met' if up > down and sign(up, down) < 0.025 and more[1] >= more[0] else 'MISSED'))
        print('  mark 3, the same row for the %d others that ran twice: %s %s' % (len(same), 'met' if not differ else 'MISSED', differ[:20]))
        print('  mark 4, sleeve on for the moved people: %d to %d: %s' % (*on, 'met' if on[1] >= on[0] - 1 else 'MISSED'))


def _row(r, k):
    """What a run found, without its time and what the check wrote."""
    return {a: b for a, b in r['raw'].items() if a not in ('seconds', 'stand_room', 'stand_moved', 'stand_way', 'stand_after')} if k == 'raw' else None if k == 'seconds' else r[k]


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', choices=('run', 'marks'))
    p.add_argument('folder', nargs='?')
    p.add_argument('--out')
    p.add_argument('--people', default=NEW)
    p.add_argument('--methods', default=METHOD)
    p.add_argument('--sizes', default='usual', choices=('usual', 'real'))
    p.add_argument('--step', default='')
    p.add_argument('--all', action='store_true')
    p.add_argument('--same', type=int, default=SAME)
    p.add_argument('--workers', type=int, default=4)
    a = p.parse_args()
    run_all(a) if a.what == 'run' else marks(a.folder)
