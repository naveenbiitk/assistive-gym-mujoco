"""A policy of card 393 as a method of the common command: ``dp=net.npz`` or ``dp=net.npz|every=4`` (tools/compare/run.py).

It senses what the script senses (``Eyes`` in tools/compare), makes a plan of 16 orders, carries out the first ``every`` of them and plans anew. On the sleeve the script's rule that takes the
robot's own arm away from the person stays in place in every step, as for the laptop's networks (card 389).
"""
import numpy as np

from tools.diffusion.net import CLEAN, Net


class Plans:
    def __init__(self, name, pair, person):
        path, *more = name.split('|')
        v = dict(m.split('=') for m in more)
        self.net, self.pair, self.every = Net.load(path), pair, int(v.get('every', 8))
        self.every, self.clean, self.mean_of = min(self.every, self.net.plan), int(v.get('clean', CLEAN)), int(v.get('mean', 1))
        self.rng, self.n, self.plan = np.random.default_rng([393, person]), 0, None

    def next(self, obs):
        k = self.n % self.every
        if k == 0:
            self.plan = self.net.plans(self.pair, obs[None], self.rng, self.clean, self.mean_of)[0]
        self.n += 1
        return self.plan[k]


class Towel:
    """For ``run(pilot=...)``: seven orders for the two hands."""

    def __init__(self, name, pair, person):
        self.plans, self.eyes = Plans(name, pair, person), None

    def __call__(self, scene, order):
        from tools.compare.two_hands import LONGEST, Eyes
        self.eyes = self.eyes or Eyes(scene)
        obs = self.eyes.see()
        if self.plans.n >= LONGEST:
            return None
        self.eyes.act = np.clip(self.plans.next(obs), -1, 1)
        return self.eyes.act


class Sleeve:
    def __init__(self, name, u, person, teacher, robot):
        from tools.compare.learn import Eyes, tell_apart
        self.plans, self.teacher, self.force = Plans(name, robot, person), tell_apart(teacher), 0.0
        self.eyes = Eyes(u, teacher.wrong)

    def action(self):
        from tools.compare.learn import links_aside
        *act, behind = self.plans.next(self.eyes.see(self.force))
        act = links_aside(self.teacher, np.clip(act, -1, 1).astype(np.float32), float(behind) / 10)
        self.eyes.act = np.clip(act, -1, 1).astype(np.float32)
        return self.eyes.act

    def felt(self, info):
        self.force = float(info['total_force_on_human_newtons'])
