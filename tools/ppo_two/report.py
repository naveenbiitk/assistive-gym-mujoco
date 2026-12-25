"""The tables of RESULTS.md from the rows of the common command (card 416).

    python -m tools.ppo_two.report tools/ppo_two/results/towel.csv ...
"""
import csv
import json
import sys

from tools.compare.run import sign


def short(m):
    return 'PPO (%s)' % m.split('/')[-1][:-4] if m.startswith('rl=') else m


def table(R, by):
    print('| Method | Good at 10 N | Good at 15 N | Over 10 N | Over 15 N | Worst force of the cloth | Worst press of a robot | Against the script at 10 N |')
    print('|---|---:|---:|---:|---:|---:|---:|---|')
    good = {(r['method'], by(r)): int(r['good']) for r in R}
    for m in dict.fromkeys(r['method'] for r in R):
        S = [r for r in R if r['method'] == m]
        n, raw = len(S), [json.loads(r['raw'] or '{}') for r in S]
        P = [by(r) for r in S if ('script', by(r)) in good]
        b, w = sum(good[m, p] > good['script', p] for p in P), sum(good[m, p] < good['script', p] for p in P)
        force, robot = [float(r['cloth_n'] or r['peak_n'] or 0) for r in S], [float(x.get('robot_person_n', 0) or 0) for x in raw]
        print('| %s | **%d of %d** | %d | %d | %d | %.0f N | %.0f N | %s |' % (short(m), sum(int(r['good']) for r in S), n, sum(int(r['good15'] or 0) for r in S), sum(f > 10 for f in force), sum(f > 15 for f in force), max(force), max(robot),
              '' if m == 'script' else 'better %d, worse %d (p = %.2g)' % (b, w, sign(b, w))))


def main():
    for path in sys.argv[1:]:
        with open(path) as f:
            R = list(csv.DictReader(f))
        task = R[0]['task']
        by = lambda r: (r['person'], r['cond'] if task == 'towel' else '')                                # noqa: E731
        print('\n**%s**, %d people\n' % (task, len({r['person'] for r in R})))
        table(R, by)
        print()
        kinds = lambda r: r['cond'] if task == 'towel' else r['cond'] or ''                              # noqa: E731
        for name, of in (('Place' if task == 'towel' else 'Posture', kinds), *((('Posture', lambda r: json.loads(r['raw'] or '{}').get('pose', '')),) if task == 'towel' else ())):
            M = list(dict.fromkeys(r['method'] for r in R))
            print('| %s | %s |\n|---|%s' % (name, ' | '.join(map(short, M)), '---:|' * len(M)))
            for k in dict.fromkeys(of(r) for r in R):
                print('| %s | %s |' % (k, ' | '.join('%d of %d' % (sum(int(r['good']) for r in R if r['method'] == m and of(r) == k), sum(r['method'] == m and of(r) == k for r in R)) for m in M)))
            print()


if __name__ == '__main__':
    main()
