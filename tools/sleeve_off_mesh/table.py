"""Tables of card #528: python -m tools.sleeve_off_mesh.table [FOLDER]; ``--hardest FILE``: the ten people whom our script presses hardest there, and ``--started FILE``: whose sleeve was on at the start, both for run.sh."""
import csv
import os
import random
import statistics as st
import sys

HERE = os.path.join(os.path.dirname(__file__), 'results')
BENT = os.path.join(os.path.dirname(__file__), '..', 'bent_elbows', 'results', 'test')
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


def only(R, people):
    return {k: r for k, r in R.items() if k[1] in people}


def main(folder=HERE):
    R = {n: rows('%s/%s.csv' % (folder, n)) for n in ('dry_today', 'moist_today', 'dry_fine', 'dry_half_step', 'bent_today', 'bent_fine', 'moist_fine', 'dry_fine_hard', 'dry_third')}
    R['dry_later 0.3'], R['dry_later 0.6'] = (rows(folder + '/dry_later.csv', x) for x in ('0.3', '0.6'))
    R['bent_today'].update(only(rows(BENT + '/dry_today.csv'), B))         # our script on B: card 524's rows
    R['bent_fine'].update(only(rows(BENT + '/dry_fine.csv'), B))
    on = lambda *names: [p for p in (*A, *B) if all(any(k[1] == p for k in R[n]) for n in names)]                    # noqa: E731
    a = on('dry_today', 'dry_fine') if R['dry_fine'] else on('dry_today')
    b = on('bent_today', 'bent_fine')
    print('A: %d people with the sleeve on on both meshes, B: %d. Good by posture: %s' % (len(a), len(b), ', '.join(POSTURES)))
    for n in R:
        scene(n, R[n], b if n.startswith('bent') else a)
    print('\nThe same people, first -> second')
    for m in METHODS:
        print(m)
        for g in ('good', 'good15'):
            for x, y, q in (('dry_today', 'dry_fine', a), ('dry_today', 'dry_half_step', a), ('dry_half_step', 'dry_fine', a), ('dry_fine', 'dry_fine_hard', a), ('dry_today', 'dry_fine_hard', a), ('dry_today', 'dry_later 0.3', a), ('dry_today', 'dry_later 0.6', a),
                            ('bent_today', 'bent_fine', b), ('moist_today', 'moist_fine', a), ('dry_fine', 'dry_third', a)):
                compare('%s -> %s' % (x, y), R[x], R[y], m, m, q, g)
    fine, today = {**R['dry_fine'], **R['bent_fine']}, {**R['dry_today'], **R['bent_today']}
    print('\nMethods against each other')
    for name, X, q in (('today, A', R['dry_today'], a), ('fine, A', R['dry_fine'], a), ('fine hard, A', R['dry_fine_hard'], a), ('today, A and B', today, a + b), ('fine, A and B', fine, a + b), ('third', R['dry_third'], a), ('moist today, A', R['moist_today'], a), ('moist fine, A', R['moist_fine'], a)):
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
