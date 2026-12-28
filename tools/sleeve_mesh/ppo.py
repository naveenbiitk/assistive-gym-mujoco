"""PPO's three trainings against our script on both meshes, by person (hub card #518): python -m tools.sleeve_mesh.ppo

p: the signs of the persons' differences turned at random, 20,000 times; a person's PPO is the mean of the three trainings, as in the final plan.
"""
import csv
import os
import random
import statistics as st

HERE = os.path.join(os.path.dirname(__file__), 'results')
PEOPLE, TRAININGS, SCRIPT = range(446000, 446030), ('ppo0', 'ppo1', 'ppo2'), 'way, by the elbow'


def rows(name):
    with open('%s/%s.csv' % (HERE, name)) as f:
        return {(r['method'].split('sleeve_on_')[-1][:4] if 'rl=' in r['method'] else r['method'], int(r['person'])): r for r in csv.DictReader(f)}


def flip(d, n=20000):
    d, draw = [x for x in d if abs(x) > 1e-9], random.Random(0)
    return sum(abs(sum(x * draw.choice((-1, 1)) for x in d)) >= abs(sum(d)) - 1e-9 for _ in range(n)) / n


def main():
    today, fine, bar = rows('ppo1'), rows('ppo2q'), rows('ppo2bar') if os.path.exists(HERE + '/ppo2bar.csv') else {}
    script = {'today': rows('m1_stop'), 'fine': rows('m2q')}
    script['fine, the ten bent elbows without the armrest'] = {**script['fine'], **rows('nochair2q')}
    for g in ('good', 'good15'):
        mean = lambda d: {p: sum(int(d[t, p][g]) for t in TRAININGS) / 3 for p in PEOPLE}                 # noqa: E731
        A, B = mean(today), mean(fine)
        print('%s: PPO today %s, fine %s, p = %.4f' % (g, [sum(int(today[t, p][g]) for p in PEOPLE) for t in TRAININGS], [sum(int(fine[t, p][g]) for p in PEOPLE) for t in TRAININGS], flip([B[p] - A[p] for p in PEOPLE])))
        if bar:
            C = mean(bar)
            print('   fine, whole held edge gripped %s, against today p = %.4f' % ([sum(int(bar[t, p][g]) for p in PEOPLE) for t in TRAININGS], flip([C[p] - A[p] for p in PEOPLE])))
        for k, s in script.items():
            Q = A if k == 'today' else B
            print('   %s: PPO %.1f, script %d, p = %.4f' % (k, sum(Q.values()), sum(int(s[SCRIPT, p][g]) for p in PEOPLE), flip([Q[p] - int(s[SCRIPT, p][g]) for p in PEOPLE])))
    for k, d in (('today', today), ('fine', fine), ('bar', bar)):
        if d:
            f = sorted(float(r['cloth_n']) for r in d.values())
            print('%s: hardest press, middle %.1f, 9th of 10 %.1f, most %.1f N; %.0f s a run' % (k, st.median(f), f[int(0.9 * len(f))], f[-1], st.median(float(r['seconds']) for r in d.values())))
    moments = [rows(n) for n in ('ppo1', 'ppolater0.2', 'ppolater0.4', 'ppolater0.6', 'ppolater0.8')]
    print('five moments of the swing: PPO %s; verdict changes for %d of %d' % (['%.1f' % (sum(int(r['good']) for r in d.values()) / 3) for d in moments], sum(len({d[k]['good'] for d in moments}) > 1 for k in today), len(today)))


if __name__ == '__main__':
    main()
