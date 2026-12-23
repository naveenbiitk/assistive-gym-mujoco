"""The numbers of CYCLE_RESULTS.md: the marks of CYCLE_PLAN.md and what is reported beside them.

    python -m tools.towel.cycle_check tools/towel/results/cycle_test.csv
"""
import csv
import json
import re
import sys

import numpy as np

from tools.dressing_path.run import sign_test
from tools.towel.cycle_run import why_not

TARGETS, SIDE = ('chest', 'middle', 'lower legs'), ('left side', 'right side', 'curled up')


def pressed(r):
    """More than 10 N from the towel at any time. Runs that stopped in the first laying have no numbers, only the force in their message; they count too."""
    stopped = re.search(r'cloth (\d+) N', r['error'])
    return float(stopped.group(1)) > 10 if stopped else not r['error'] and max(float(r['cloth_n']), float(r['lay_cloth_n'])) > 10


def main(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    ways = list(dict.fromkeys(r['way'] for r in rows))
    ways.sort(key=lambda w: (w != 'ours', w))
    bad = {(r['way'], r['person'], r['target']): why_not(r) for r in rows}
    assert len(bad) == len(rows) and all(int(r['good']) == (not bad[r['way'], r['person'], r['target']]) for r in rows)
    pct = lambda q: '%3.0f %% (%d of %d)' % (100 * np.mean([not bad[r['way'], r['person'], r['target']] for r in q]), sum(not bad[r['way'], r['person'], r['target']] for r in q), len(q))  # noqa: E731
    share = lambda q, name: '%.1f %% (%d of %d)' % (100 * np.mean([name in bad[r['way'], r['person'], r['target']] for r in q]), sum(name in bad[r['way'], r['person'], r['target']] for r in q), len(q))  # noqa: E731
    people = sorted({r['person'] for r in rows})
    for way in ways:
        q = [r for r in rows if r['way'] == way]
        z = [r for r in q if not r['error']]
        print('\n%s: all %s | %s' % (way, pct(q), ' | '.join('%s %s' % (t, pct([r for r in q if r['target'] == t])) for t in TARGETS)))
        print('   on the back %s, on the side or curled up %s | the first laying good too: %d' % (pct([r for r in q if r['pose'] not in SIDE]), pct([r for r in q if r['pose'] in SIDE]), sum(not bad[way, r['person'], r['target']] and r['lay_good'] == '1' for r in q)))
        print('   poses: ' + ', '.join('%s %s' % (p, pct([r for r in q if r['pose'] == p])) for p in dict.fromkeys(r['pose'] for r in q)))
        names = [x for v in q for x in bad[way, v['person'], v['target']]]
        print('   why not good (a run can have more than one): ' + ', '.join('%s %d' % (x, names.count(x)) for x in sorted(set(names), key=lambda x: -names.count(x))))
        for t in TARGETS:
            names = [x for v in q if v['target'] == t for x in bad[way, v['person'], t]]
            print('      %-10s %s' % (t, ', '.join('%s %d' % (x, names.count(x)) for x in sorted(set(names), key=lambda x: -names.count(x)))))
        a = lambda k: np.array([float(r[k]) for r in z if r[k] not in ('', 'nan')])                       # noqa: E731
        print('   steps reached: folded %d, laid again %d, taken off %d of %d | towel median %.1f N, most %.1f | robot on the person: most %.1f N, first laying %.1f N | median %.0f s for the whole task' % (
            sum(r['done'] != '' for r in z), sum(r['done'] in ('laid again', 'taken off') for r in z), sum(r['done'] == 'taken off' for r in z), len(q), np.median(a('cloth_n')), a('cloth_n').max(), a('robot_person_n').max(), a('lay_robot_n').max(), np.median(a('seconds_task'))))
        if way.startswith('ours'):
            one = [sum(g[0] == k for g in json.loads(r['grips'])) for r in z for k in ('take 1', 'take 2', 'take 3') if any(g[0] == k for g in json.loads(r['grips']))]
            print('   takes: %d, with one hand %d | runs where the robots drew the towel on once more: %d' % (len(one), one.count(1), sum(int(r['mended'] or 0) > 0 for r in z)))
    score = {(w, p): sum(not bad[w, p, t] for t in TARGETS if (w, p, t) in bad) for w in ways for p in people}
    print()
    for other in ways[1:]:
        w, l = (sum(int(np.sign(score['ours', p] - score[other, p]) == s) for p in people) for s in (1, -1))
        print('per person, ours against %s: %d better, %d worse, p = %.2g' % (other, w, l, sign_test(w, l)))
    q = [r for r in rows if r['way'] == 'ours']
    w, l = (sum(int(np.sign(score['ours', p] - score['backwards', p]) == s) for p in people) for s in (1, -1))
    touch = [('robot touches' in bad['ours', r['person'], r['target']]) for r in q]
    good = lambda v: np.mean([not bad['ours', r['person'], r['target']] for r in v])                      # noqa: E731
    marks = [('1. all runs, at least 70 %', pct(q), good(q) >= 0.70),
             ('2. each target, at least 60 %', ', '.join(pct([r for r in q if r['target'] == t]) for t in TARGETS), min(good([r for r in q if r['target'] == t]) for t in TARGETS) >= 0.60),
             ('3. better than backwards, p < 0.01', '%d better, %d worse, p = %.2g' % (w, l, sign_test(w, l)), w > l and sign_test(w, l) < 0.01),
             ('4. over 10 N, at most 8 %', '%.1f %% (%d of %d), of these %d stopped in the first laying' % (100 * np.mean([pressed(r) for r in q]), sum(pressed(r) for r in q), len(q), sum(pressed(r) and bool(r['error']) for r in q)), np.mean([pressed(r) for r in q]) <= 0.08),
             ('5. a robot touches the person, at most 3 %', share(q, 'robot touches'), np.mean(touch) <= 0.03)]
    print('\nMarks')
    for name, got, ok in marks:
        print('   %-45s %s: %s' % (name, got, 'met' if ok else 'NOT MET'))


if __name__ == '__main__':
    main(sys.argv[1])
