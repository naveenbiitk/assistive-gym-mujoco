"""What would have helped a group that loses (card 396): the script with one number changed, on used people only. A look for the cause, not a tested repair.

    python -m tools.other_people.why "sleeve on" "1.3 times thicker;1.6 times thicker" 446000-446014 "|wrong=0;|easy=0.035" rows.csv
"""
import csv
import multiprocessing as mp
import os
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.other_people import run as R                                                                  # noqa: E402


def one(job):
    task, group, person, target, way = job
    from tools.compare import others, sleeve
    base = getattr(sleeve, 'FIRST', sleeve.OURS), others.TASKS[task]['methods'].setdefault('first', others.TASKS[task]['methods']['script']) if task in others.TASKS else ''
    sleeve.FIRST, off = base[0], others.OFF
    if task == 'sleeve on':
        sleeve.OURS = base[0] + way
    else:
        others.TASKS[task]['methods']['script'] = base[1] + way
        others.OFF = base[1] + way if task == 'sleeve off' else off
    try:
        return dict(R.episode((task, group, person, target)), way=way or 'as it is')
    finally:
        sleeve.OURS, others.OFF = base[0], off
        if task in others.TASKS:
            others.TASKS[task]['methods']['script'] = base[1]


def main():
    task, groups, people, ways, out = sys.argv[1:6]
    lo, hi = map(int, people.split('-'))
    assert hi < 500000, 'only used people'
    jobs = [(task, g, p, t, w) for g in groups.split(';') for p in range(lo, hi + 1) for t in (('chest', 'middle', 'lower legs') if task == 'towel' else ('',)) for w in ways.split(';')]
    rows = []
    with open(out, 'x', newline='') as f, mp.get_context('spawn').Pool(int(os.environ.get('WORKERS', 4)), maxtasksperchild=20) as pool:
        w = csv.DictWriter(f, ('way', *R.FIELDS), restval='')
        w.writeheader()
        for r in pool.imap_unordered(one, jobs):
            w.writerow(r)
            f.flush()
            rows.append(r)
    for g in groups.split(';'):
        for x in ways.split(';'):
            v = [r for r in rows if r['group'] == g and r['way'] == (x or 'as it is') and r.get('start') != 'was not on']
            print('%s | %s | good %d of %d | over 10 N %d | share %s' % (g, x or 'as it is', sum(r['good'] for r in v), len(v), sum(float(r.get('peak_n') or 0) > 10 for r in v), sorted(r.get('share', '') for r in v if r.get('share', '') != '')))


if __name__ == '__main__':
    main()
