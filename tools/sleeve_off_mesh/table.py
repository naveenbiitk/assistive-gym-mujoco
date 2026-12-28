"""Tables of card #528: python -m tools.sleeve_off_mesh.table [FOLDER]; ``--hardest FILE``: the ten people whom our script presses hardest there, and ``--started FILE``: whose sleeve was on at the start, both for run.sh."""
import csv
import os
import random
import statistics as st
import sys

HERE = os.path.join(os.path.dirname(__file__), 'results')
A = range(650000, 650040)
B = [*range(650090, 650100), *range(650110, 650120), *range(650130, 650134)]
POSTURES = ('same', 'low', 'bent', 'bent and low')
METHODS = ('script', 'simple', 'PPO')


def short(name):
    base = name.split('|')
    later = [x[6:] for x in base if x.startswith('later=')]
    first = {'script, both ends': 'script', 'follows': 'simple'}.get(base[0]) or (base[0].startswith('rl=') and 'ppo' + base[0][-5]) or None
    return first, later[0] if later else ''


def rows(path, later=''):
    """{(method, person): row}; people whose sleeve was not on have no row."""
    out = {}
    if os.path.exists(path):
        with open(path) as f:
            for r in csv.DictReader(f):
                m, when = short(r['method'])
                if m and when == later and not r['start']:
                    out[m, int(r['person'])] = r
    return out


def value(R, m, p, what):
    """Of one person: 0 or 1, for PPO the mean of its trainings; None if a run is missing."""
    ks = [('ppo%d' % i, p) for i in range(3)] if m == 'PPO' else [(m, p)]
    if any(k not in R for k in ks):
        return None
    return st.mean(float(R[k][what] or 0) for k in ks)


def flip(d, n=20000):
    d, draw = [x for x in d if abs(x) > 1e-9], random.Random(0)
    return sum(abs(sum(x * draw.choice((-1, 1)) for x in d)) >= abs(sum(d)) - 1e-9 for _ in range(n)) / n if d else 1.0


def compare(name, X, Y, m, n, people, what='good'):
    """Method m in X against method n in Y, the same people."""
    both = [(value(X, m, p, what), value(Y, n, p, what)) for p in people]
    d = [b - a for a, b in both if a is not None and b is not None]
    got = [(a, b) for a, b in both if a is not None and b is not None]
    if got:
        print('  %-46s %-6s %2d people: %5.1f -> %5.1f (%+.1f), better %d, worse %d, p = %.3f' % (name, what, len(got), sum(a for a, _ in got), sum(b for _, b in got), sum(d), sum(x > 1e-9 for x in d), sum(x < -1e-9 for x in d), flip(d)))


def scene(name, R, people):
    here = [p for p in people if all(value(R, m, p, 'good') is not None for m in METHODS)] or [p for p in people if any(value(R, m, p, 'good') is not None for m in METHODS)]
    for m in ('script', 'simple', 'ppo0', 'ppo1', 'ppo2', 'PPO'):
        v = [p for p in here if value(R, m, p, 'good') is not None]
        if not v:
            continue
        f = sorted(float(R[k, p]['peak_n'] or 0) for p in v for k in (('ppo0', 'ppo1', 'ppo2') if m == 'PPO' else (m,)))
        by = ' '.join('%.1f/%d' % (sum(value(R, m, p, 'good') for p in q), len(q)) for a in range(4) if (q := [p for p in v if p // 5 % 4 == a]) or True)
        print('%-22s %-6s %2d people | 10 N %5.1f | 15 N %5.1f | %s | press: middle %.1f, 9th of 10 %.1f, most %.1f N | over 15 N %d of %d | %.0f s' % (
            name, m, len(v), sum(value(R, m, p, 'good') for p in v), sum(value(R, m, p, 'good15') for p in v), by, st.median(f), f[int(0.9 * len(f))], f[-1], sum(x > 15 for x in f), len(f), st.median(float(R[k, p]['seconds'] or 0) for p in v for k in (('ppo0',) if m == 'PPO' else (m,)))))


PARTS = ('dry_today', 'dry_fine', 'shared_today', 'shared_half_step', 'shared_fine', 'shared_third', 'shared_moist_today', 'shared_moist_fine', 'shared_bent_today', 'shared_bent_fine')
PAIRS = (('shared_today', 'shared_fine'), ('shared_today', 'shared_half_step'), ('shared_half_step', 'shared_fine'), ('shared_fine', 'shared_third'), ('shared_today', 'later 0.3'), ('shared_today', 'later 0.6'), ('shared_bent_today', 'shared_bent_fine'),
         ('shared_moist_today', 'shared_moist_fine'), ('dry_today', 'dry_fine'), ('dry_today', 'shared_today'), ('dry_fine', 'shared_fine'))


def main(folder=HERE):
    R = {n: rows('%s/%s.csv' % (folder, n)) for n in PARTS}
    R['later 0.3'], R['later 0.6'] = (rows(folder + '/shared_later.csv', x) for x in ('0.3', '0.6'))
    on = lambda P, *names: [p for p in P if all(any(k[1] == p for k in R[n]) for n in names)]                        # noqa: E731
    a, b = on(A, 'shared_today', 'shared_fine') or on(A, 'dry_today', 'dry_fine'), on(B, 'shared_bent_today', 'shared_bent_fine')
    print('A: %d people with the sleeve on on both meshes, B: %d. Good by posture: %s' % (len(a), len(b), ', '.join(POSTURES)))
    for n in R:
        scene(n, R[n], b if 'bent' in n else a)
    print('\nThe same people, first -> second')
    for m in METHODS:
        print(m)
        for g in ('good', 'good15'):
            for x, y in PAIRS:
                compare('%s -> %s' % (x, y), R[x], R[y], m, m, b if 'bent' in x else a, g)
    print('\nMethods against each other')
    fine, today = {**R['shared_fine'], **R['shared_bent_fine']}, {**R['shared_today'], **R['shared_bent_today']}
    for name, X, q in (('fine, A and B', fine, a + b), ('fine, A', R['shared_fine'], a), ('today, A and B', today, a + b), ('today, A', R['shared_today'], a), ('third', R['shared_third'], a), ('moist today, A', R['shared_moist_today'], a), ('moist fine, A', R['shared_moist_fine'], a), ('old contact, today, A', R['dry_today'], a), ('old contact, fine, A', R['dry_fine'], a)):
        for m, n in (('script', 'PPO'), ('script', 'simple'), ('simple', 'PPO')):
            for g in ('good', 'good15'):
                compare('%s: %s -> %s' % (name, m, n), X, X, m, n, q, g)


def hardest(file, n=10):
    R = rows(file)
    print(','.join(map(str, sorted(sorted((p for m, p in R if m == 'script'), key=lambda p: -float(R['script', p]['peak_n']))[:n]))))


if __name__ == '__main__':
    if sys.argv[1:2] == ['--hardest']:
        hardest(sys.argv[2])
    elif sys.argv[1:2] == ['--started']:
        print(','.join(map(str, sorted({p for _, p in rows(sys.argv[2])}))))
    else:
        main(*sys.argv[1:2])
