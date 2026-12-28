"""Everything that RESULTS.md says of the one test: python -m tools.bent_elbows.numbers FOLDER"""
import statistics
import sys

from tools.bent_elbows.table import NEW, OLD, marks, number, read

#: Of the test's people with an elbow bent further, those whose arm trembles (``u.impairment`` after the scene's reset with the person's number).
TREMBLE = {650096, 650114, 650116, 650117, 650119, 650132, 650150, 650152, 650156}


def say(name, R):
    if not R:
        return
    f = [number(r, 'peak_n') for r in R]
    print('   %-34s good %2d and %2d of %2d | on %d | over 10 N %2d, over 15 N %2d | middle %.1f, largest %s | robot over 10 N %d' % (
        name, sum(r['good'] == '1' for r in R), sum(r['good15'] == '1' for r in R), len(R), sum(r['up'] not in ('', '0') for r in R), sum(x > 10 for x in f), sum(x > 15 for x in f), statistics.median(f), ', '.join('%.0f' % x for x in sorted(f)[::-1][:3]), sum(number(r, 'robot_n') > 10 for r in R)))


def main(folder):
    marks(folder)
    T = {k: read('%s/%s.csv' % (folder, k)) for k in ('moist_today', 'moist_half_step', 'moist_fine', 'dry_today', 'dry_fine', 'dry_as_asked')}
    few = T['moist_fine'][OLD].keys()
    for k, t in T.items():
        print('\n' + k)
        for m, name in ((OLD, 'earlier'), (NEW, 'new')):
            v = t.get(m, {})
            if v:
                say(name, list(v.values()))
                say(name + ', steady', [r for p, r in v.items() if p not in TREMBLE])
                say(name + ', trembling', [r for p, r in v.items() if p in TREMBLE])
            if len(v) > len(few):
                say(name + ', the first 24 numbers', [r for p, r in v.items() if p in few])
    print('\npeople, earlier way, moist: today, half step, finer; new way finer; dry today, finer')
    for p in sorted(few):
        c = lambda k, m: '%6s%s' % (T[k][m][p]['peak_n'], ' ' if T[k][m][p]['up'] in ('0', '') else '*') if p in T[k].get(m, {}) else '   -   '      # noqa: E731
        print(p, 'trembles' if p in TREMBLE else '        ', c('moist_today', OLD), c('moist_half_step', OLD), c('moist_fine', OLD), '|', c('moist_fine', NEW), '|', c('dry_today', OLD), c('dry_fine', OLD))


if __name__ == '__main__':
    main(sys.argv[1])
