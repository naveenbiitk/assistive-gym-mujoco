"""How many points an unequal treatment is worth (card 414): the one command, with changes to single methods (changes.py).

    ASSISTIVE_FRICTION=true python -m tools.fair.measure --task "sleeve on" --methods "script;follows;follows@links" --people 446000-446299 --workers 4 --out rows.csv
    python -m tools.fair.measure --summarize rows.csv --against follows

Used people only: it refuses the people of the final test. Goes on where it stopped: runs that are in the file are not run again. A change of the physics step goes in a file of its own.
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.compare.run import FIELDS, LOCKED, jobs_of, sign                                              # noqa: E402


def one(job):
    """One run of the one command with this method's changes."""
    from tools.compare import others, run
    from tools.fair.changes import changed
    off = job[0] in others.TASKS
    task, name = (job[0], job[3]) if off else ('sleeve on', job[2])
    plain, _, more = name.partition('@')
    job, t = tuple(plain if x == name else x for x in job), time.time()
    with changed(task, more.split('+')):
        r = run.one(job)                                                # with the physics step and the reading of the largest force that every row of the comparison has
    return dict(r, method=name, seconds=round(time.time() - t, 1), asked=job[2] if off else '')


def several(jobs):
    return [one(j) for j in jobs]


def key(r):
    return r['person'], r['asked'] if r['task'] == 'towel' else ''


def load(paths):
    return [r for p in paths.split(',') for r in csv.DictReader(open(p))]


def summarize(paths, against):
    R = load(paths)
    for task in dict.fromkeys(r['task'] for r in R):
        G = {}
        for r in R:
            if r['task'] == task and not r['start']:
                G.setdefault(r['method'], {})[key(r)] = r
        for m, g in G.items():
            for first in filter(None, (against, m.split('@')[0] if '@' in m else '')):
                h = G.get(first, {})
                K, out = [k for k in g if k in h], []
                for c in ('good', 'good15'):
                    b, w = sum(int(g[k][c]) > int(h[k][c]) for k in K), sum(int(g[k][c]) < int(h[k][c]) for k in K)
                    out.append('%s %d of %d, %s %d: %+.1f points (%d better, %d worse, p %.2g)' % ('10 N' if c == 'good' else '15 N', sum(int(g[k][c]) for k in K), len(K), first, sum(int(h[k][c]) for k in K), 100 * (b - w) / max(len(K), 1), b, w, sign(b, w)))
                print('%-10s %-34s %s' % (task, m, ' | '.join(out)))
                if first == against and '@' not in m:
                    break


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--task', default='sleeve on')
    a.add_argument('--methods')
    a.add_argument('--people')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--step', default='', help='the physics step in seconds, as in the one command')
    a.add_argument('--sizes', default='usual', choices=('usual', 'real'))
    a.add_argument('--start', default='', choices=('', 'today', 'way'), help='sleeve off: who puts the sleeve on')
    a.add_argument('--out')
    a.add_argument('--summarize')
    a.add_argument('--against', default='script')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize, a.against)
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true', 'ASSISTIVE_FRICTION=true'
    from tools.compare import sizes
    sizes.choose(a.task, a.sizes)
    assert (os.environ.get('ASSISTIVE_BODY') or 'tubes') == ('tubes' if a.task.startswith('sleeve') and a.sizes == 'usual' else 'real'), 'not the body of the comparison: ASSISTIVE_BODY'
    assert a.task != 'sleeve off' or a.sizes == 'usual' or a.start, 'sleeve off on real sizes needs --start'
    os.environ.update(ASSISTIVE_STEP=a.step, ASSISTIVE_START=a.start, ASSISTIVE_MORE='', ASSISTIVE_SCENE='')
    lo, hi = map(int, a.people.split('-'))
    assert not any(lo <= x <= hi for x in LOCKED), 'these people are locked for the final test'
    new = not os.path.exists(a.out)
    have = set() if new else {(r['method'], *key(r)) for r in load(a.out)}
    jobs = []
    for some in jobs_of(a.task, [m.split('@')[0] for m in a.methods.split(';')], range(lo, hi + 1)):      # the command's own scenes; only the names get their changes back
        for i, j in enumerate(some):
            jobs.append(j)
    names, todo = a.methods.split(';'), {}
    n = 2 if a.task == 'sleeve on' else 3
    at = {}
    for j in jobs:                                                      # methods come in the order asked, person by person
        scene = tuple(x for i, x in enumerate(j) if i != n)
        k = at[scene] = at.get(scene, -1) + 1
        m = names[k]
        if (m, str(j[-1]), j[2] if a.task == 'towel' else '') not in have:
            todo.setdefault(scene if a.sizes == 'real' else scene[:2] if a.task == 'sleeve on' else scene[:3] if a.task == 'sleeve off' else scene, []).append((*j[:n], m, *j[n + 1:]))
    pieces = [v[i:i + 8] for v in todo.values() for i in range(0, len(v), 8)]
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=4) as pool:
        w = csv.DictWriter(f, (*FIELDS, 'seconds', 'asked'), restval='', extrasaction='ignore')
        if not f.tell():
            w.writeheader()
            f.flush()
        for rows in pool.imap_unordered(several, pieces):
            w.writerows(dict(r, task=a.task, body=sizes.body(), sizes=a.sizes, step=a.step) for r in rows)
            f.flush()
    summarize(a.out, a.against)


if __name__ == '__main__':
    main()
