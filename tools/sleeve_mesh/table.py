"""The main table of card #518 from results/: python -m tools.sleeve_mesh.table"""
import csv
import os
import statistics as st

HERE = os.path.join(os.path.dirname(__file__), 'results')
BENT = range(446000, 446010)                                               # the people whose elbow is bent to 75 to 83 degrees
ROWS = (('today\'s, 2.5 ms', '', 'm1_stop'), ('today\'s, 1.25 ms', '', 'm1q'), ('today\'s, robot begins 0.2 s later', '', 'later0.2'), ('0.4 s', '', 'later0.4'), ('0.6 s', '', 'later0.6'), ('0.8 s', '', 'later0.8'),
        ('twice as fine, 1.25 ms', '', 'm2q m2qf'), ('today\'s, 2.5 ms', 'still', 'still1'), ('today\'s, 1.25 ms', 'still', 'still1q'), ('twice as fine, 1.25 ms', 'still', 'still2q still2qf'), ('three times as fine, 0.83 ms', 'still', 'still3'),
        ('today\'s, 2.5 ms', 'no armrest', 'nochair0'), ('twice as fine, the ten bent', 'no armrest', 'nochair2q nochair2qf'), ('twice as fine, whole held edge gripped', '', 'way2bar'))


def rows(names):
    out = {}
    for n in names.split():
        if os.path.exists('%s/%s.csv' % (HERE, n)):
            with open('%s/%s.csv' % (HERE, n)) as f:
                out.update({(r['method'], int(r['person'])): r for r in csv.DictReader(f)})
    return out


def main():
    for m, short in (('way, by the elbow', 'our script'), ('follows|slow=0.03', 'simple controller')):
        print('\n%s | people | good at 10 N | at 15 N | of the 10 bent, 10 N | middle of the hardest presses, N | 9th of 10 | most | s a run' % short)
        for label, start, names in ROWS:
            r = {p: x for (k, p), x in rows(names).items() if k == m}
            if r:
                f = sorted(float(x['cloth_n']) for x in r.values())
                print('%s, %s | %d | %d | %d | %d of %d | %.1f | %.1f | %.1f | %.0f' % (label, start or 'swing', len(r), sum(int(x['good']) for x in r.values()), sum(int(x['good15']) for x in r.values()),
                      sum(int(r[p]['good']) for p in BENT if p in r), sum(p in r for p in BENT), st.median(f), f[int(0.9 * len(f))], f[-1], st.median(float(x['seconds']) for x in r.values())))


if __name__ == '__main__':
    main()
