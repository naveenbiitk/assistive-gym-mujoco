"""What a policy does on practice people, without chance tries (card 416).

    python tools/friction/friction.py cone=1,impratio=100 tools.ppo_two.look towel policy.npz 441000-441014 [--on-end 10]
"""
import argparse

import numpy as np

from tools.compare.rl import layers
from tools.compare.rl_two import PAIRS, TOUCH, TwoHands


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('task')
    a.add_argument('policy')
    a.add_argument('people')
    a.add_argument('--on-end', type=int)
    a = a.parse_args()
    lo, hi = map(int, a.people.split('-'))
    assert not range(max(lo, 500000), min(hi, 549999) + 1), 'only practice people'
    w, all_ = dict(np.load(a.policy)), []
    env = TwoHands(a.task, 0, 4, on_end=a.on_end or int(w.get('on_end', 1)))
    for person in range(lo, hi + 1):
        for pair in PAIRS[a.task]:
            seen, over = env.reset(pair=pair, person=person)[0], False
            while not over:
                seen, _, over, _, info = env.step(np.clip(layers(w, seen), -1, 1))
            d, p, r = info['done'], env.scene.peak, env.row
            over_limit = [k for k, v in TOUCH.items() if p.get(k, 0) > v[2]] + ['cloth'] * (p['cloth'] > 10)
            all_.append(d['good'])
            print('%-17s %d %-13s good %d steps %3d at %.2f covered %s over the limit: %s' % (pair, person, getattr(env.scene.person, 'pose', '') or env.scene.person.posture, d['good'], d['steps'], d['at'],
                  r.get('target_min', r.get('cover_min')), ['%s %.1f' % (k, p[k]) for k in over_limit]), flush=True)
    print('good %d of %d' % (sum(all_), len(all_)))


if __name__ == '__main__':
    main()
