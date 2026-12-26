"""Sleeve on, Diffusion Policy that copies the script ``way``: the same runs, senses, hand and rule as plain copying (copying.py, card 444), Duet's network and settings (card 393, tools/diffusion).

    python -m tools.compare.diffusion fit --runs OUT/s0/a OUT/s0/b --seed 0 --out diffusion.npz              # numpy only, one core
    python -m tools.compare.run --task "sleeve on" --step 0.005 --methods "way;diffusion=diffusion.npz|slow=0.03" --people 446000-446099 --out rows.csv

Sleeve off the same from the runs of copying_off.py: ``fit --fingers``, and ``--task "sleeve off"``; there copying_off.py carries the orders out.

A plan of 16 orders is cleaned from noise in 16 steps; 8 of them (0.8 s) are carried out, then it looks and plans anew. The network says the clean plan, not the noise. It is our own small network
(three residual blocks, 384 wide) in place of the paper's U-Net or transformer (Chi and others 2023, arXiv 2303.04137).
"""
import argparse
import json
from pathlib import Path

import numpy as np

from tools.compare.rl import UP, Policy

PAIR = 'all'                                                            # one scale for all robots; which robot it is stands in the senses, as for plain copying


def runs_of(folders, clearer=None):
    """The good runs as tools/diffusion wants them: (pair, person, senses, orders). ``clearer``: as in copying.py."""
    out = []
    for folder in folders:
        for f in sorted({r['file'] for r in map(json.loads, open(Path(folder) / 'rows.jsonl')) if r['file']}):
            z, at = dict(np.load(Path(folder) / f)), 0
            for n, person, good in zip(z['n'], z['person'], z['good']):
                if good:
                    S, A = z['S'][at:at + n], z['A'][at:at + n]
                    out.append((PAIR, int(person), S, clearer(S, A) if clearer else A))
                at += int(n)
    return out


class Diffusion(Policy):
    def __init__(self, path, u, person, way, robot):
        path, *more = path.split('|')
        v = dict(m.split('=') for m in more)
        from tools.compare.rl import Hand, Senses
        from tools.diffusion.net import Net
        self.net, self.hand, self.u = Net.load(path), Hand(u, person, way), u
        self.hand.t.slow = float(v['slow']) if 'slow' in v else None
        self.senses, self.every = Senses(u, robot, self.hand.t.wrong, self.net.n_obs == 63), int(v.get('every', 8))
        self.rng, self.n = np.random.default_rng([393, person]), 0

    def action(self):
        x = self.senses.see()
        if self.senses.ring >= UP:                                      # it stands still like every method; if the sleeve slips, it plans anew
            self.n = 0
            return np.zeros(self.u.action_robot_len, np.float32)
        if self.n % self.every == 0:
            self.plan = self.net.plans(PAIR, np.asarray(x)[None], self.rng)[0]
        self.senses.act = np.clip(self.plan[self.n % self.every], -1, 1)
        self.n += 1
        return self.hand.joints(self.senses.act)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    f = p.add_subparsers(dest='what', required=True).add_parser('fit')
    f.add_argument('--runs', nargs='+', required=True, help="folders of 'tools.compare.copying drive' in which the script drove")
    f.add_argument('--seed', type=int, default=0)
    f.add_argument('--steps', type=int, default=10000)
    f.add_argument('--near', type=float, help='with --fingers: from how many m away the network learns to close and open them; else 0.015')
    f.add_argument('--fingers', action='store_true', help='sleeve off: closing and opening are learned by the place of the hand (copying_off.py: clearer)')
    f.add_argument('--out', required=True)
    a = p.parse_args()
    from tools.compare import copying_off
    from tools.diffusion.learn import train
    R = runs_of(a.runs, (lambda S, A: copying_off.clearer(S, A, a.near)) if a.fingers else None)
    held = [r for r in R if r[1] // 30 % 20 == 7]                       # the same people as in copying.py only tell how well it copies
    R = [r for r in R if r[1] // 30 % 20 != 7]
    print('%d good runs, %d held out, %d moments' % (len(R), len(held), sum(len(r[2]) for r in R)), flush=True)
    net = train(R, 'diffusion', a.seed, a.steps, 384, held=held, says='plan')
    if a.fingers and held:                                              # the people of a block can miss the ones that are held out (577000 to 577374, card 470)
        rng, (S, A) = np.random.default_rng(1), (np.concatenate([r[k] for r in held]) for k in (2, 3))
        copying_off.tell(S, A, np.concatenate([net.plans(PAIR, s, rng)[:, 0] for s in np.array_split(S, len(S) // 2000 + 1)]))
    net.save(a.out)


if __name__ == '__main__':
    main()
