"""What counts as turned well, and the table of results (card #379).

    python marks.py results/test.csv [--why]
"""
import csv
import math
import sys

MOVES = 'restless'                                                     # this group moves by itself; it is counted apart


def why(x):
    """What went wrong with this person, in words; an empty list: turned well."""
    f = lambda k: float(x.get(k) or 0)                                 # noqa: E731
    if x['done'] != '1':
        return ['did not finish: ' + x['why']]
    out = []
    for bad, text in (
            (not (20 <= f('chest') <= 50 and 20 <= f('hips') <= 50), 'lies %.0f/%.0f degrees over' % (f('chest'), f('hips'))),
            (f('sacrum') > 0.6 * f('sacrum_before'), 'sacrum %.0f, before %.0f mmHg' % (f('sacrum'), f('sacrum_before'))),
            (f('arm') > 20 or f('arm_worst') > 50, 'lower arm pressed %.0f N, on the way %.0f N' % (f('arm'), f('arm_worst'))),
            (f('twist') > 25 or f('neck') > 45, 'trunk twisted %.0f, neck %.0f degrees' % (f('twist'), f('neck'))),
            (f('links') > 60 or f('aside') > 80, 'a robot pressed %.0f N, the lower arm %.0f N' % (f('links'), f('aside'))),
            (f('bump') > 1, 'a robot bumped into something, %.0f N' % f('bump')),
            (f('pull') > 294, 'pull %.0f N' % f('pull')),
            (f('edge') < 0.05, 'trunk or head %.2f m from the edge' % f('edge'))):
        if bad:
            out.append(text)
    return out


def range95(k, n):
    """Wilson's 95 % range for k of n, in percent."""
    if not n:
        return 0.0, 100.0
    p, z = k / n, 1.96
    mid, half, d = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)), 1 + z * z / n
    return 100 * (mid - half) / d, 100 * (mid + half) / d


def middle(v, q=0.5):
    v = sorted(v)
    i = q * (len(v) - 1)
    return v[int(i)] + (v[min(int(i) + 1, len(v) - 1)] - v[int(i)]) * (i - int(i)) if v else float('nan')


def table(rows, tell=False):
    kinds = {}
    for x in rows:
        kinds.setdefault((x['who'], x['way'], x['errors'], x['settings']), []).append(x)
    for key, X in kinds.items():
        still = [x for x in X if x['group'] != MOVES]
        print('\n%s, %s, errors x %s, %s' % key)
        for name, S in [('cannot move', still)] + [(g, [x for x in X if x['group'] == g]) for g in ('usual', 'heavy', 'light', 'stiff', MOVES)]:
            if S:
                good = sum(not why(x) for x in S)
                print('  %-12s %3d of %3d turned well: %3.0f %% (%.0f to %.0f)' % (name, good, len(S), 100 * good / len(S), *range95(good, len(S))))
        D = [x for x in still if x['done'] == '1']
        for k, unit in (('chest', 'degrees'), ('hips', 'degrees'), ('pull', 'N'), ('wrap', 'mmHg'), ('aside', 'N'), ('links', 'N'), ('arm_worst', 'N'), ('twist', 'degrees'), ('neck', 'degrees'),
                        ('speed', 'degrees/s'), ('trunk_before', 'mmHg'), ('trunk', 'mmHg'), ('sacrum_before', 'mmHg'), ('sacrum', 'mmHg'), ('load', 'of the motors'), ('time', 's'), ('edge', 'm'), ('hand', 'm')):
            v = [float(x[k] or 0) for x in D]
            if v:
                print('    %-14s middle %7.2f, least %7.2f, most %7.2f, 95 of 100 below %7.2f %s' % (k, middle(v), min(v), max(v), middle(v, 0.95), unit))
        if tell:
            for x in sorted(X, key=lambda x: int(x['person'])):
                if why(x):
                    print('    %s %-8s %3.0f kg: %s' % (x['person'], x['group'], float(x['kg']), '; '.join(why(x))))


if __name__ == '__main__':
    table([x for f in sys.argv[1:] if not f.startswith('-') for x in csv.DictReader(open(f))], '--why' in sys.argv)
