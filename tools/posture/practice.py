"""Practice on used people, a list of them, each with some methods; prints every run with what the method did (card 413).

    python tools/friction/friction.py cone=1,impratio=100 tools.posture.practice --people 511038,511068 --methods "posture=plan" --out rows.csv
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

NEW = ('plans', 'asked', 'room', 'waits', 'asides', 'air', 'before', 'there', 'fit', 'plan_s', 'near', 'near_hand', 'held')


def one(job):
    from tools.compare import sleeve
    kept, make = [], sleeve.method

    def keep(*a):
        kept.append(make(*a))
        return kept[-1]
    sleeve.method = keep
    try:
        r = sleeve.episode(job)
    finally:
        sleeve.method = make
    return dict(r, **(getattr(kept[0], 'log', {}) if kept else {}))


def main():
    from tools.compare.run import FIELDS, LOCKED, jobs_of
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people', required=True, help='numbers, or first-last, with commas')
    a.add_argument('--methods', required=True)
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    people = [p for t in a.people.split(',') for p in range(int(t.split('-')[0]), int(t.split('-')[-1]) + 1)]
    assert not set(people) & set(LOCKED)
    names = a.methods.split(';')
    J = [j for g in jobs_of('sleeve on', names, people) for j in g]
    F, R = [k for k in FIELDS if k not in ('task', 'body', 'start')] + list(NEW), []
    with open(a.out, 'w', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.DictWriter(f, F, restval='', extrasaction='ignore')
        w.writeheader()
        for r in pool.imap_unordered(one, J):
            w.writerow(r), f.flush()
            R.append(r)
            print(' '.join('%s=%s' % (k, r.get(k, '')) for k in ('robot', 'cond', 'person', 'good', 'up', 'peak_n', 'cloth_n', 'robot_n', 'at', *NEW, 'error', 'method') if r.get(k, '') != ''), flush=True)
    for m in names:
        v = [r for r in R if r['method'] == m]
        print('%s: good %d of %d, over 10 N %d, not up %d, errors %d' % (m, sum(r['good'] for r in v), len(v), sum(r['peak_n'] > 10 and not r['error'] for r in v), sum(r['up'] < 0.6 and not r['error'] for r in v), sum(bool(r['error']) for r in v)))


if __name__ == '__main__':
    main()
