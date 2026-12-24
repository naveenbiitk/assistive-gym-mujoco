"""The tables of RESULTS.md: python -m tools.thick_bodies.table tools/thick_bodies/results/test_*.csv

Before and after on the same people. A person counts in every row, also when the run stopped or the sleeve was not on at the start (then it is a miss);
for the sleeve the second number leaves out those whose sleeve was not on, as card 396 counted.
"""
import csv
import sys
from collections import Counter

import numpy as np

from tools.dressing_path.run import sign_test


def rows_of(paths):
    out = []
    for p in paths:
        with open(p) as f:
            for r in csv.DictReader(f):
                r['task'] = r.get('task') or 'sleeve off'
                r['force'] = float(r.get('off_n') or r.get('peak_n') or 0)
                out.append(r)
    return out


def pair(before, after, label, key=lambda r: (r['person'], r.get('target', ''))):
    b, a = {key(r): r for r in before}, {key(r): r for r in after}
    both = [k for k in a if k in b]
    text = [label.ljust(34)]
    for good in ('good', 'good15'):
        x, y = np.array([int(b[k][good]) for k in both]), np.array([int(a[k][good]) for k in both])
        w, l = int((y > x).sum()), int((y < x).sum())
        text.append('%s: %3.0f %% (%d) -> %3.0f %% (%d) of %d, better %d, worse %d, p = %.2g' % ('10 N' if good == 'good' else '15 N', 100 * x.mean(), x.sum(), 100 * y.mean(), y.sum(), len(both), w, l, sign_test(w, l)))
    print(' | '.join(text))
    for name, v in (('before', [b[k] for k in both]), ('after', [a[k] for k in both])):
        z = [r['force'] for r in v if not r['error']]
        on = [r for r in v if r.get('start') != 'was not on']
        n = Counter(w for r in v for w in r['why'].split(', ') if w)
        print('      %-6s force median %.1f, most %.1f N%s | %s' % (name, np.median(z), max(r['force'] for r in v), ' | of those with the sleeve on %d of %d (15 N %d)' % (sum(int(r['good']) for r in on), len(on), sum(int(r['good15']) for r in on)) if v[0]['task'] == 'sleeve off' else '',
                                                                ', '.join('%s %d' % x for x in n.most_common())))


def main():
    R = rows_of(sys.argv[1:])
    pick = lambda task, body, way, target=None: [r for r in R if r['task'] == task and r['body'] == body and r['way'] == way and target in (None, r.get('target'))]      # noqa: E731
    print('SLEEVE OFF')
    for body in ('real', 'usual', '1.3', '1.6'):
        for one, two in (('old|', 'new2|after'), ('old|', 'new2|'), ('new2|', 'new2|after')):
            if pick('sleeve off', body, one) and pick('sleeve off', body, two):
                pair(pick('sleeve off', body, one), pick('sleeve off', body, two), '%s: %s to %s' % (body, one, two))
    print('TOWEL')
    for body in ('real', 'usual', '1.3', '1.6', '1.3 shaped', '1.6 shaped', 'short'):
        for target in (None, 'chest', 'middle', 'lower legs'):
            for way in ('|after', '|after2'):
                if pick('towel', body, '|', target) and pick('towel', body, way, target):
                    pair(pick('towel', body, '|', target), pick('towel', body, way, target), '%s, %s, %s' % (body, target or 'all three', way[1:]))
    print('BIB, script unchanged')
    for body in ('real', 'usual', '1.3', '1.6', '1.3 shaped', '1.6 shaped'):
        v = pick('bib', body, '|')
        if v:
            print('%-12s 10 N %3.0f %% (%d of %d), 15 N %d | neck: median %.1f, most %.1f N | force most %.1f | %s' % (body, 100 * np.mean([int(r['good']) for r in v]), sum(int(r['good']) for r in v), len(v), sum(int(r['good15']) for r in v), np.median([float(r['neck_n'] or 0) for r in v]),
                  max(float(r['neck_n'] or 0) for r in v), max(r['force'] for r in v), dict(Counter(w for r in v for w in r['why'].split(', ') if w))))
    for one, two in (('1.3', '1.3 shaped'), ('1.6', '1.6 shaped')):
        if pick('bib', one, '|') and pick('bib', two, '|'):
            pair(pick('bib', one, '|'), pick('bib', two, '|'), 'bib, body %s to %s' % (one, two))
    print('SIZES of the real group')
    for task in ('sleeve off', 'towel', 'bib'):
        v = {r['person']: r for r in R if r['task'] == task and r['body'] == 'real' and r.get('gender')}
        for g in ('female', 'male'):
            x = [float(r.get('waist_cm') or r.get('round_cm') or 'nan') for r in v.values() if r['gender'] == g]
            if x:
                print('  %-10s %-6s %d people, %s %.0f to %.0f cm round, mean %.0f' % (task, g, len(x), 'arm' if task == 'sleeve off' else 'waist', np.nanmin(x), np.nanmax(x), np.nanmean(x)))


if __name__ == '__main__':
    main()
