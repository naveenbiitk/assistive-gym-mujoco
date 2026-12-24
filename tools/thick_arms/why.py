"""Sleeve on with the robots, on used people: the rule for thick arms (card 358) as it is, and with other numbers for the turn at the elbow (card 411).

    python -m tools.thick_arms.why "1.6 times thicker:446000-446014" "as it is;out=4,ahead=3,shift=0,base=0.15" rows.csv

A way gives what the rule adds for every metre that the arm's radius is over 4.3 cm, and ``base``: the turn at the elbow for everybody. After a | it can add to the script's own text.
"""
import csv
import multiprocessing as mp
import os
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.blanket_cover.run import people_of                                                            # noqa: E402
from tools.other_people import run as R                                                                  # noqa: E402


def with_rule(way):
    from tools.compare import sleeve
    from tools.tuned_script import run as script
    way, _, extra = way.partition('|')
    sleeve.OURS = sleeve.OURS.split('|+=1')[0] + ('|+=1|' + extra if extra else '')
    if not hasattr(script, 'first_rule'):
        script.first_rule = script.for_thickness
    if way == 'as it is':
        script.for_thickness = lambda u, times=1.0, keep=False: script.first_rule(u, times)      # before the repair
        return
    if way == 'repaired':
        script.for_thickness = lambda u, times=1.0, keep=False: script.first_rule(u, times, True)
        return
    v = dict(out=0.0, ahead=0.0, shift=0.0, base=0.15, least=script.THICK)
    v.update((k, float(x)) for k, x in (m.split('=') for m in way.split(',')))

    def rule(u, times=1.0, keep=False):
        more = script.arm_radius(u) - script.USUAL if script.arm_radius(u) >= v['least'] else 0.0
        return '|out=%.4f|ahead=%.4f|shift=%.4f' % (v['out'] * more, v['ahead'] * more, v['base'] + v['shift'] * more) if more > 0 else ''
    script.for_thickness = rule


def several(jobs):
    out = []
    for g, p, w in jobs:
        with_rule(w)
        out.append(dict(R.episode(('sleeve on', g, p, '')), way=w))
    return out


def main():
    people, ways, out = sys.argv[1:4]
    jobs = []
    for part in people.split(';'):
        g, r = part.split(':')
        who = people_of(r)
        assert max(who) < 500000, 'used people only'
        for k in range(5):
            v = [(g, p, w) for p in who if p % 5 == k for w in ways.split(';')]
            jobs += [v[i:i + 6] for i in range(0, len(v), 6)]
    rows = []
    with open(out, 'x', newline='') as f, mp.get_context('spawn').Pool(int(os.environ.get('WORKERS', 4)), maxtasksperchild=6) as pool:
        w = csv.DictWriter(f, ('way', *R.FIELDS), restval='')
        w.writeheader()
        for some in pool.imap_unordered(several, [j for j in jobs if j]):
            w.writerows(some)
            f.flush()
            rows += some
    for g in dict.fromkeys(r['group'] for r in rows):
        for x in ways.split(';'):
            for sex in ('female', 'male', ''):
                v = [r for r in rows if r['group'] == g and r['way'] == x and r.get('gender', '') == sex]
                if v:
                    print('%-18s %-42s %-7s good %d of %d | %s' % (g, x, sex, sum(r['good'] for r in v), len(v), sorted(r.get('why') or r.get('error') for r in v if not r['good'])))


if __name__ == '__main__':
    main()
