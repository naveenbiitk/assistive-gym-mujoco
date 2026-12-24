"""Learning by trial and error from zero for the tasks of two robots: towel, blanket, bib (card 416). The training itself is rl.py's, with the same settings as for the sleeve (card 400).

    ASSISTIVE_BODY=real python tools/friction/friction.py cone=1,impratio=100 tools.compare.rl --task towel --out DIR --steps 500000 --workers 4 --rollout 7168
    ASSISTIVE_BODY=real python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task towel --methods "script;rl=DIR/policy_500000.npz" --people 441000-441099 --out rows.csv

Nobody shows it anything. Its senses are those of the taught networks (``Eyes`` in two_hands.py): the person 2 cm from where the person is, the cloth's edge, the pull on each hand, the time;
beside them which part of the body the towel is for. Ten times a second it says seven numbers: for each hand its speed along the bed and how far it shall go sideways and up, and whether to let go.
After letting go the hands move away as in every method. Reward, in training only: how much nearer the cloth has come to its place, less for more than 5 N; over a limit of the task's own rule
(10 N for the cloth) the run ends with a loss, with a good end it ends with a gain.
"""
import threading

import gymnasium as gym
import numpy as np

from tools.blanket_cover.scene import Forces
from tools.compare.two_hands import LONGEST, Eyes, job_of, parts

PAIRS = dict(towel=('towel chest', 'towel middle', 'towel lower legs'), blanket=('blanket',), bib=('bib',))
PEOPLE = dict(towel=(484000, 5000), blanket=(489000, 5000), bib=(494000, 4000))                            # training people, card 416: first one and how many
SENSES = dict(towel=108, blanket=108, bib=56)
LIMITS = dict(cloth=10.0, robot_person=1.0, robots=1.0, robot_bed=5.0, robot_chair=5.0, neck=2.0)          # each task's own rule, with 10 N for the cloth


class Stop(Exception):
    """The training ends this run."""


class QuickForces(Forces):
    """The same contact forces, read all at once also with the true friction (cone=1), where the scene asks for them one by one. Only for the training: it takes a sixth less time."""

    def read(self):
        d = self.sim.data
        c, n = d.contact, d.ncon
        self.geom, self.flex, start, dim = c.geom[:n], c.flex[:n].max(axis=1) >= 0, c.efc_address[:n], c.dim[:n]
        self.normal, self.size, on = np.zeros(n), np.zeros(n), start >= 0
        self.normal[on] = d.efc_force[start[on]]
        self.size[on] = abs(self.normal[on])
        on &= dim >= 3
        self.size[on] = np.sqrt((d.efc_force[start[on, None] + np.arange(3)] ** 2).sum(axis=1))


class Senses:
    def __init__(self, scene, pair):
        self.eyes, pairs = Eyes(scene), PAIRS[pair.split()[0]]
        self.which = [float(p == pair) for p in pairs] if len(pairs) > 1 else []

    def see(self):
        return np.concatenate([self.eyes.see(), self.which]).astype(np.float32)


def sense_count(task):
    return SENSES[task] + (len(PAIRS[task]) if len(PAIRS[task]) > 1 else 0)


class Lying:
    """How near the towel or blanket is to its place: the share of the target under it; before that, minus how far (m) its front edge still is from the target's near end; less for a covered head."""

    def __init__(self, scene):
        self.s, a = scene, scene.area
        on = getattr(a, 'goal', a.body)
        self.low, self.x = float(a.y[on.any(axis=0)].min()), a.x[on.any(axis=1)]

    def far(self):
        """How far the front edge still is from the target's near end, m."""
        V = self.s.sim.data.flexvert_xpos[self.s.ny - 1::self.s.ny]
        k = np.argsort(V[:, 0])
        return max(0.0, self.low - float(np.interp(self.x, V[k, 0], V[k, 1]).mean()))

    def now(self):
        share, head = self.s.area.look()
        return share - head - self.far()

    def end(self, r):
        return (r['target_min'] if 'target_min' in r else r['cover_min']) - r['head_after'] - self.far()


class Sitting:
    """How near the bib is to its place. Its straps end in two stiff tabs with magnets that catch each other behind the neck: minus the way (m, mean of the two) that the tabs' tips still have to go
    round the head, out beside it, back past the neck and in again until they meet; caught, it is 0. In the end the share of the chest that is covered, less for a covered face."""

    def __init__(self, scene):
        v = scene.view
        self.s, self.side, self.middle = scene, np.array(v.head_x) + [-0.02, 0.02], float(v.neck[0])
        self.high = float(v.neck[2]) + np.arange(0, 0.26, 0.03)
        self.back = [v.room(z)[0] for z in self.high]                    # behind the neck and head, at these heights

    def now(self):
        if self.s.caught:
            return 0.0
        tips, out, past = self.s.tab_tips(), 0.0, True
        for sign, side, (x, y, z) in zip((-1, 1), self.side, tips):
            wide, back = abs(side - self.middle), float(np.interp(z, self.high, self.back))
            out += max(0.0, wide - sign * (x - self.middle)) + back - y + wide if y < back else abs(x - self.middle)
            past = past and y >= back
        together = float(np.linalg.norm(tips[1] - tips[0])) / 2 if past else 0.0
        return -max(out / 2, together) - 0.1

    def end(self, r):
        return self.now() + r['cover_min'] - r['face_max']


class TwoHands(gym.Env):
    """One task as a gym environment. The task's own ``run`` goes on in a thread and waits for each order, so a run here is the same as in the common command."""

    def __init__(self, task, number, workers, n=0):
        first, many = PEOPLE[task]
        self.task, self.block, self.n, self.thread = task, many // workers, n, None
        self.first = first + self.block * number
        self.action_space, self.observation_space = gym.spaces.Box(-1, 1, (7,), np.float32), gym.spaces.Box(-np.inf, np.inf, (sense_count(task),), np.float32)
        import tools.bib_place.scene as bib
        import tools.blanket_cover.scene as lying
        bib.Forces = lying.Forces = QuickForces
        self.order, self.seen = threading.Semaphore(0), threading.Semaphore(0)

    def reset(self, *, seed=None, options=None, pair=None, person=None):
        assert self.thread is None or not self.thread.is_alive(), 'the last run is not over'
        pairs = PAIRS[self.task]
        self.pair = pair or pairs[self.n % len(pairs)]
        self.person = person or self.first + (self.n // len(pairs)) % self.block
        self.n += 1
        self.scene, self.row, self.steps, self.last = None, None, 0, None
        self.thread = threading.Thread(target=self._whole, daemon=True)
        self.thread.start()
        self.seen.acquire()
        if self.row is not None:                                         # the scene could not be built
            print('no start', self.pair, self.person, self.row['error'], flush=True)
            return self.reset()
        o = self.scene.sim.model.opt
        assert o.cone == 1 and o.impratio == 100, 'not the true friction'
        self.at = self.near.now()
        return self.last, {}

    def _whole(self):
        task, cond, t, run = parts(self.pair)
        self.row = run.episode(*job_of(task, cond, t, self.person), pilot=self._pilot)
        self.seen.release()

    def _pilot(self, scene, script):
        if self.scene is None:
            self.scene, self.senses, self.near = scene, Senses(scene, self.pair), (Sitting if self.task == 'bib' else Lying)(scene)
        self.last, self.script = self.senses.see(), script                  # the script's orders are only for checks of the reward
        self.seen.release()
        self.order.acquire()
        if self.act is None:
            raise Stop
        return self.act

    def step(self, a):
        self.senses.eyes.act = self.act = np.clip(np.asarray(a, float), -1, 1)
        self.steps += 1
        if self.steps >= LONGEST:
            self.act = np.r_[self.act[:6], 1.0]
        self.order.release()
        self.seen.acquire()
        s, over = self.scene, self.row is not None
        peak = dict(s.peak)
        hard = any(peak.get(k, 0) > v for k, v in LIMITS.items()) or not np.isfinite(self.last).all() or bool(over and self.row['error'])
        good = False
        if hard and not over:
            self.act = None
            self.order.release()
            self.seen.acquire()
        if self.row is not None:
            self.thread.join()
        if over and not hard:
            r = self.row
            at, good = self.near.end(r), bool(parts(self.pair)[3].good(r, force=LIMITS['cloth']))
        else:
            at = self.at if hard else self.near.now()
        r = 10 * (at - self.at) - 0.02 * max(0.0, s.now - 5) - 0.005 + 5.0 * good - 3.0 * hard
        self.at = at
        done = dict(good=int(good), hard=int(hard), at=float(at), robot=self.pair, steps=self.steps)
        return np.nan_to_num(self.last), float(r), bool(over or hard), False, dict(done=done) if over or hard else {}


class Policy:
    """A trained policy as a method for ``run(pilot=...)``, without torch."""
    _seen = {}

    def __init__(self, path, pair):
        if path not in self._seen:
            self._seen.clear()
            self._seen[path] = dict(np.load(path))
        self.w, self.pair, self.senses, self.n = self._seen[path], pair, None, 0

    def __call__(self, scene, order):
        from tools.compare.rl import layers
        self.senses, self.n = self.senses or Senses(scene, self.pair), self.n + 1
        act = np.clip(layers(self.w, self.senses.see()), -1, 1)
        if self.n >= LONGEST:
            return None
        self.senses.eyes.act = act
        return act
