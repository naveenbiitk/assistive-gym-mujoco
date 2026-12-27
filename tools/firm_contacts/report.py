"""The tables of RESULTS.md from the rows in results/: python -m tools.firm_contacts.report

results/arm_sleeve_on.csv and arm_sleeve_off.csv are copies of card #513's rows (tools/skin_contact/results/on_arm.csv, off_arm.csv, draft PR 186).
"""
import csv
import json
import math
import os

HERE = os.path.join(os.path.dirname(__file__), 'results')
STORED = os.path.join(os.path.dirname(__file__), '..', 'compare', 'results')      # today's rows of three networks of sleeve on, same people, same step (cards 467, 444, 393)
TASKS = {'sleeve on': ('way, by the elbow', 'follows|slow=0.03'), 'sleeve off': ('script|slow=0.03', 'follows|slow=0.03'), 'bib': ('script, repaired', 'follows'),
         'blanket': ('script, repaired', 'follows, looks'), 'towel': ('script, repaired', 'follows, looks')}
CELLS = ('today', 'todaysmall', 'firm', 'firmsmall', 'firmquarter', 'skin', 'arm', 'finetoday', 'finefirmhalf', 'finefirm')


def rows(name):
    p = os.path.join(HERE, name + '.csv')
    return [r for r in csv.DictReader(open(p)) if not r.get('start')] if os.path.exists(p) else []


def key(r):
    return r['method'], r['cond'] if r.get('task') == 'towel' else '', r['person']


def sign(b, w):
    n = b + w
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, w) + 1)) / 2 ** n) if n else 1.0


def chance(by):
    """Two-sided, exact: how often random signs of the people's differences give a sum as far from 0."""
    ways = {0: 1}
    for x in filter(None, by):
        new = {}
        for v, n in ways.items():
            for w in (v + x, v - x):
                new[w] = new.get(w, 0) + n
        ways = new
    return sum(n for v, n in ways.items() if abs(v) >= abs(sum(by))) / sum(ways.values())


def middle(x, p=0.5):
    x = sorted(x)
    return x[min(len(x) - 1, int(p * len(x)))] if x else float('nan')


def line(a, b, name):
    """Cell b beside cell a on the people that both have."""
    K = sorted(set(a) & set(b))
    if not K:
        return
    raw = [json.loads(b[k]['raw'] or '{}') for k in K]
    s = '  %-11s n %3d' % (name, len(K))
    for g, n in (('good', '10 N'), ('good15', '15 N')):
        A, B = [int(a[k][g]) for k in K], [int(b[k][g]) for k in K]
        up, down = sum(y > x for x, y in zip(A, B)), sum(y < x for x, y in zip(A, B))
        s += ' | %s: %d -> %d (+%d -%d, p %.2g)' % (n, sum(A), sum(B), up, down, sign(up, down))
    P = [float(b[k]['peak_n'] or 0) for k in K]
    s += ' | hardest press median %.1f, 9 of 10 under %.1f, most %.1f N' % (middle(P), middle(P, 0.9), max(P))
    sink = [r.get('sink_most_mm') for r in raw]
    if all(x not in (None, '') for x in sink):
        s += ' | in the person: deepest %.1f, by force %.1f mm' % (middle(sink), middle([r['sink_by_force_mm'] for r in raw if r.get('sink_by_force_mm') not in (None, '')]))
    print(s)


def main():
    for task, methods in TASKS.items():
        print('\n' + task)
        D = {c: {key(r): r for r in rows('%s_%s' % (c, task.replace(' ', '_')))} for c in CELLS}
        for m in methods:
            print(' ' + m)
            own = {c: {k: r for k, r in D[c].items() if k[0] == m} for c in CELLS}
            line(own['today'], own['today'], 'today')
            for c in CELLS[1:]:
                line(own['today'], own[c], c)
        for c in ('today', 'firmsmall', 'skin', 'arm', 'finefirm'):
            both = [k for k in D[c] if k[0] == methods[0] and (methods[1], *k[1:]) in D[c] and k in D['today'] and (methods[1], *k[1:]) in D['today']]
            if both:
                x, y = [int(D[c][k]['good']) for k in both], [int(D[c][methods[1], *k[1:]]['good']) for k in both]
                print(' script against simple controller, %-9s n %d: %d and %d, script better for %d, worse for %d, p %.2g' % (c, len(both), sum(x), sum(y), sum(a > b for a, b in zip(x, y)), sum(a < b for a, b in zip(x, y)), sign(sum(a > b for a, b in zip(x, y)), sum(a < b for a, b in zip(x, y)))))

    print('\nlearned methods, today -> firm at half the step')
    today = {}
    for f, k in (('one_script/dry.csv', 'ppo0'), ('copying/used_usual.csv', 's0/copied.npz'), ('diffusion/used_usual.csv', 'diffusion0')):
        for r in csv.DictReader(open(os.path.join(STORED, f))):
            if k in r['method'] and r['step'] == '0.005':
                today[{'ppo0': 'sleeve_on_ppo0', 's0/copied.npz': 'sleeve_on_copied0', 'diffusion0': 'sleeve_on_diffusion0'}[k], '', r['person']] = r
    short = lambda r: (r['method'].split('/')[-1].split('.npz')[0], r['cond'] if r.get('task') == 'towel' else '', r['person'])      # noqa: E731
    today.update({short(r): r for n in ('learnedtoday_sleeve_on', 'through_ppo', 'ppotoday_towel', 'ppotoday_blanket') for r in rows(n)})
    firm = {short(r): r for n in ('learnedfirm_sleeve_on', 'ppofirm_sleeve_off', 'ppofirm_towel', 'ppofirm_blanket') for r in rows(n)}
    arm = {short(r): r for r in rows('armlearned_sleeve_on')}
    for r in today.values():
        r.setdefault('raw', '')
    for m in sorted({k[0] for k in firm}):
        line({k: r for k, r in today.items() if k[0] == m}, {k: r for k, r in firm.items() if k[0] == m}, m)
    half = {short(r): r for r in rows('todaysmall_sleeve_on') if 'ppo' in r['method']}
    for task, script in (('sleeve_on', 'way, by the elbow'), ('sleeve_off', 'script|slow=0.03')):
        for name, nets, cell in (('today', today, 'today'), ('today, half the step', half, 'todaysmall'), ('firm', firm, 'firmsmall'), ('like an arm', arm, 'arm')):
            S = {r['person']: int(r['good']) for r in rows('%s_%s' % (cell, task)) if r['method'] == script}
            P = [p for p in S if all(('%s_ppo%d' % (task, i), '', p) in nets for i in range(3))]
            by = [3 * S[p] - sum(int(nets['%s_ppo%d' % (task, i), '', p]['good']) for i in range(3)) for p in P]
            if not P:
                continue
            print('  %s, %s, %d people: script %d, PPO %.1f (three trainings together), p %.2g' % (task, name, len(P), sum(S[p] for p in P), sum(S[p] for p in P) - sum(by) / 3, chance(by)))

    print('\nlearned methods, sleeve on, today -> like an arm (card 513)')
    for m in sorted({k[0] for k in arm}):
        line({k: r for k, r in today.items() if k[0] == m}, {k: r for k, r in arm.items() if k[0] == m}, m)

    print('\nsleeve off, today\'s contacts: where the rings lose the arm')
    T = [r for n in ('through_main', 'through_ppo', 'through_rest') for r in rows(n)]
    for m in dict.fromkeys(r['method'] for r in T):
        S = [r for r in T if r['method'] == m]
        far = lambda r, x: sum(q not in ('on', '-') and float(q) > x for q in r['left_at_cm'].split())   # noqa: E731
        ok = [r for r in S if far(r, 5) < 5]
        print('  %-46s n %2d | good %d (15 N %d) | five or more rings lost it above 5 cm: %d, above 12 cm: %d, any ring above 12 cm: %d | good and over the hand (12 cm): %d (15 N %d)' % (
            m.replace('tools/compare/policies/', '')[:46], len(S), sum(int(r['good']) for r in S), sum(int(r['good15']) for r in S), len(S) - len(ok), sum(far(r, 12) >= 5 for r in S), sum(far(r, 12) > 0 for r in S),
            sum(int(r['good']) and not far(r, 12) for r in S), sum(int(r['good15']) and not far(r, 12) for r in S)))
    print('\nsleeve off: good and over the hand (at most one ring lost more than 5 cm from the finger tips)')
    for name, files in (('today', ('through_main', 'through_ppo')), ('today, half the step', ('through_todaysmall',)), ('firm, half the step', ('through_firmsmall',))):
        T, D = [r for f in files for r in rows(f) if r['method'] in ('follows|slow=0.03', 'script|slow=0.03') or 'ppo' in r['method']], {}
        for r in T:
            D.setdefault(r['method'].split('/')[-1], {})[r['person']] = r
        over = lambda r: int(r['good']) * (sum(q not in ('on', '-') and float(q) > 5 for q in r['left_at_cm'].split()) <= 1)      # noqa: E731
        for m, d in D.items():
            print('  %-21s %-32s n %2d | good %2d (15 N %2d) | good and over the hand %2d' % (name, m, len(d), sum(int(r['good']) for r in d.values()), sum(int(r['good15']) for r in d.values()), sum(map(over, d.values()))))
        nets, S = [D[m] for m in D if 'ppo' in m], D.get('script|slow=0.03', {})
        P = [p for p in S if nets and all(p in d for d in nets)]
        for what, g in (('good', lambda r: int(r['good'])), ('good and over the hand', over)):
            by = [len(nets) * g(S[p]) - sum(g(d[p]) for d in nets) for p in P]
            if P:
                print('  %-21s script against PPO, %s: n %d, %d and %.1f, p %.2g' % (name, what, len(P), sum(g(S[p]) for p in P), sum(g(S[p]) for p in P) - sum(by) / len(nets), chance(by)))
    print('\nsleeve on: rings that got the arm above the hand')
    T = rows('through_on')
    for m in dict.fromkeys(r['method'] for r in T):
        S = [r for r in T if r['method'] == m]
        print('  %-46s n %2d | runs with a ring that got the arm more than 12 cm from the finger tips: %d' % (m[-46:], len(S), sum(any(q not in ('on', '-') and float(q) > 12 for q in r['left_at_cm'].split()) for r in S)))
    print('\nsleeve on, today\'s contacts: how far the edge in the hand is in the person')
    T = rows('edge_today')
    for m in dict.fromkeys(r['method'] for r in T):
        h = [float(r['held_mm']) for r in T if r['method'] == m]
        print('  %-20s n %d | touching %d, over 5 mm %d, over 13 mm %d, most %.0f mm' % (m, len(h), sum(x > 0 for x in h), sum(x > 5 for x in h), sum(x > 13 for x in h), max(h)))


if __name__ == '__main__':
    main()
