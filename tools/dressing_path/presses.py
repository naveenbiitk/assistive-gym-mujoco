"""Card 499, on top of card 487's rule: what runs in its test, and its tables (PLAN_PRESSES.md).

    python -m tools.dressing_path.presses jobs "sleeve on" usual 695000-695199 ROWS.csv JOBS.json      # without ROWS.csv: card 487's rule on everybody; with it: the repairs for whom they can change something
    python -m tools.dressing_path.presses ROWS.csv ... [--presses]

Old: ``needed``, card 487's rule. New: all three repairs. Every row of the old rule says in how many steps each repair would have done something (``chair``, ``free``, ``done``); where that is nowhere, the run with the
repairs is the same run, and every tenth person shows it.
"""
import csv
import json
import os
import sys

from tools.dressing_path.limits import line, number, pressed, short
from tools.dressing_path.limits_run import METHODS, rows

OLD, NEW = 'needed', 'needed+chair+free+done'
SAME = ('up', 'peak_n', 'robot_n', 'cloth_n', 'good')


def touched(r):
    return any(int(r[k] or 0) for k in ('chair', 'free', 'done'))


def jobs(task, size, people, base, out):
    first, last = map(int, people.split('-'))
    if not os.path.exists(base):
        J = [[task, m, p, 'dry', OLD] for p in range(first, last + 1) for m in METHODS[task, size]]
    else:
        R = [r for r in rows(base) if r['version'] == OLD and r['task'] == task and first <= int(r['person']) <= last]
        J = [[task, r['method'], int(r['person']), 'dry', NEW] for r in R if not r['start'] and (r['error'] or touched(r) or int(r['person']) % 10 == 0)]
    with open(out, 'w') as f:
        json.dump(J, f)
    print(len(J), 'runs')


def read(paths, new=NEW):
    W, same, checked = {}, 0, 0
    for path in paths:
        with open(path) as f:
            for r in csv.DictReader(f):
                W.setdefault((r['task'], r['sizes'], r['skin'], r['method'], int(r['person'])), {})[r['version']] = r
    out = {}
    for k, v in W.items():
        if OLD not in v or v[OLD]['start']:                             # a sleeve that was not on cannot come off
            continue
        old = v[OLD]
        assert new in v or new != NEW or not (touched(old) or old['error']), 'no new row for %s' % (k,)
        if new in v and not touched(old) and not old['error']:
            checked += 1
            same += all(old[x] == v[new][x] for x in SAME)
        out[k] = old, v.get(new, old)
    return out, same, checked


def main(paths, presses, new):
    R, same, checked = read(paths, new)
    print('where no repair would do anything and it ran with them all the same: %d of %d identical' % (same, checked))
    for task in sorted({k[0] for k in R}, reverse=True):
        T = {k: v for k, v in R.items() if k[0] == task}
        print('runs in which a repair would do something: chair %d, link that cannot leave %d, done %d, any %d of %d' % (*(sum(int(a[c] or 0) > 0 for a, _ in T.values()) for c in ('chair', 'free', 'done')), sum(touched(a) for a, _ in T.values()), len(T)))
        line(task, T)
        for size in sorted({k[1] for k in T}, reverse=True):
            line('  ' + size, {k: v for k, v in T.items() if k[1] == size})
        names = {k[3]: short(k[3]).replace('_real_sizes', '').replace('_repaired_body', '').replace(', tuned for real sizes', '').replace(', thick bodies', '') for k in T}
        for m in dict.fromkeys(names.values()):
            line('  ' + m, {k: v for k, v in T.items() if names[k[3]] == m})
        for size in sorted({k[1] for k in T}, reverse=True):
            for m in dict.fromkeys(k[3] for k in T if k[1] == size):
                line('    %s, %s' % (size, short(m)), {k: v for k, v in T.items() if k[1] == size and k[3] == m})
    for k, (a, b) in sorted(R.items()) if presses else ():
        if pressed(a) or pressed(b) or a['good'] != b['good'] or a['good15'] != b['good15']:
            print(*k[:3], short(k[3]), k[4], a['robot'], a['cond'], '| robot %.0f -> %.0f, all %.1f -> %.1f, up %s -> %s, good %s -> %s, at 15 N %s -> %s | chair %s free %s done %s' % (
                number(a['robot_n']), number(b['robot_n']), number(a['peak_n']), number(b['peak_n']), a['up'], b['up'], a['good'], b['good'], a['good15'], b['good15'], a['chair'], a['free'], a['done']), a['pair'], '|', b['pair'])


if __name__ == '__main__':
    if sys.argv[1] == 'jobs':
        jobs(*sys.argv[2:7])
    else:
        main([p for p in sys.argv[1:] if not p.startswith('--')], '--presses' in sys.argv, next((x[6:] for x in sys.argv if x.startswith('--new=')), NEW))
