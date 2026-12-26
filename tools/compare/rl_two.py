"""Learning by trial and error from zero for the tasks of two robots: towel, blanket, bib (card 416). The training itself is rl.py's, with the same settings as for the sleeve (card 400).

    ASSISTIVE_BODY=real python tools/friction/friction.py cone=1,impratio=100 tools.compare.rl --task towel --out DIR --steps 500000 --workers 4 --rollout 7168
    ASSISTIVE_BODY=real python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task towel --methods "script;rl=DIR/policy_500000.npz" --people 441000-441099 --out rows.csv

Nobody shows it anything. Its senses are those of the taught networks (``Eyes`` in two_hands.py): the person 2 cm from where the person is, the cloth's edge, the pull on each hand, the time;
beside them which part of the body the towel is for. Ten times a second it says seven numbers: for each hand its speed along the bed and how far it shall go sideways and up, and whether to let go.
After letting go the hands move away as in every method. Reward, in training only: how much nearer the cloth has come to its place, less for more than 5 N and while a robot touches the person,
the bed or the other robot; over 10 N the run ends with a loss, with a good end (the task's own rule) it ends with a gain.
"""
import copy
import gc
import threading

import gymnasium as gym
import numpy as np

from tools.blanket_cover.scene import Forces
from tools.compare.others import scene_text
from tools.compare.two_hands import LONGEST, Eyes, job_of, parts

PAIRS = dict(towel=('towel chest', 'towel middle', 'towel lower legs'), blanket=('blanket',), bib=('bib',))
PEOPLE = dict(towel=(484000, 5000), blanket=(489000, 5000), bib=(494000, 4000))                            # training people, card 416: first one and how many
SENSES = dict(towel=108, blanket=108, bib=56)
LATEST = dict(towel=60, blanket=140, bib=95)                                                                # the script takes about 175 steps with the blanket, for the bib about 95 until the straps catch; with --ahead a practice run begins at one of its first so many, more often late than early
HARD = 10.0                                                                                                # N, cloth on the person: over it the training run ends, as for the sleeve
TOUCH = dict(robot_person=('both', 'person', 1.0), robots=('one', 'two', 1.0), robot_bed=('both', 'bed', 5.0), robot_chair=('both', 'chair', 5.0))      # the other limits of the tasks' rules, N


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


def settled_once(settle):
    """The towel meets each person three times in a row: the body has to come to rest only the first time."""
    kept = {}

    def settled(p, size, in_bed=False):
        if kept.get('who') != (p, size, in_bed):
            kept.update(who=(p, size, in_bed), at=settle(p, size, in_bed))
        return copy.deepcopy(kept['at'])
    settled.once = True
    return settled


def looks_late(look):
    """What the bib covers counts only after the hands have let go: before that nobody has to look."""
    def late(self):
        return (0.0, 0.0) if self.bib.sim.data.eq_active[self.bib.grips[0]] else look(self)
    late.once = True
    return late


KNOWS = 15                                                                                                    # numbers that only the guess of what is still to come gets, in training, with --knows


class Senses:
    def __init__(self, scene, pair):
        self.eyes, pairs, self.count = Eyes(scene), PAIRS[pair.split()[0]], 0
        self.which = [float(p == pair) for p in pairs] if len(pairs) > 1 else []

    def see(self):
        return np.concatenate([self.eyes.see(), self.which]).astype(np.float32)

    def opening(self, act, on_end):
        """The hands open when ``on_end`` orders on end say so (1: at once, as for the other methods). Meanwhile the policy sees how many it has said so far in place of its last seventh number.
        0, for the bib: they open when the straps have caught each other, which every method senses, and the seventh number does nothing."""
        if on_end == 0:
            self.eyes.act = np.r_[act[:6], 1.0 if self.eyes.t.caught else -1.0]
            return self.eyes.act.copy()
        self.count = self.count + 1 if act[6] > 0 else 0
        done = self.count >= on_end
        self.eyes.act = act if on_end == 1 else np.r_[act[:6], 2 * min(self.count / on_end, 1) - 1]
        return np.r_[act[:6], act[6] if on_end == 1 else 1.0 if done else -1.0]


def sense_count(task):
    return SENSES[task] + (len(PAIRS[task]) if len(PAIRS[task]) > 1 else 0)


def mirrored(task, sees):
    """Left and right exchanged, as (places, signs) for what is seen and for the orders: x[..., places] * signs. The two robots stand on both sides of the person, so a run seen in the mirror is
    (nearly) another run; in training it counts too, with --mirror."""
    x, m = lambda i: (i, -1.0), lambda i: (i, 1.0)                       # noqa: E731  one number with its sign changed, or as it is
    two = lambda at: [x(at + 3), m(at + 4), m(at + 5), x(at), m(at + 1), m(at + 2)]                      # noqa: E731  two points: the other one, x the other way
    order = [m(3), x(4), m(5), m(0), x(1), m(2), m(6)]                   # along, sideways, up of each hand; opening
    if task == 'bib':                                                    # the outer four heights lie beside the grid of the body's view and say nothing: they stay
        n, cloth = 14, lambda at: [*two(at), m(at + 6), m(at + 7)]       # noqa: E731  tips of the tabs, collar, caught
        body = [x(1), x(0), m(3), m(2), *[m(k) for k in (4, 5, 9, 8, 7, 6, 10, 11)], m(12), m(13), x(14), m(15), m(16)]
    else:
        n, cloth = 28, lambda at: [q for k in range(6, -1, -1) for q in (x(at + 3 * k), m(at + 3 * k + 1), m(at + 3 * k + 2))] + [m(at + 21)]                       # noqa: E731  seven points of the front edge, gap
        body = [q for k in range(11) for q in (m(3 * k), x(3 * k + 2), x(3 * k + 1))] + [m(33), m(34), m(35), m(36), m(37), x(38), m(39), m(40)]
    all_ = [q for at in (0, n) for q in (*two(at), *cloth(at + 6))]
    at = 2 * n
    all_ += [m(at + 1), m(at), *[(at + 2 + i, k) for i, k in order], m(at + 9), m(at + 10), *[(at + 11 + i, k) for i, k in body]]
    assert len(all_) == SENSES[task]
    known = [m(k) for k in range(KNOWS)]
    if task == 'bib':
        known[11], known[12] = m(12), m(11)                              # the ways that the two tabs still have to go
    rest = sees - len(all_)
    all_ += [m(len(all_) + k) for k in range(rest - KNOWS * (rest >= KNOWS))]
    all_ += [(len(all_) + i, k) for i, k in known] if rest >= KNOWS else []
    return tuple((np.array([i for i, _ in q]), np.array([k for _, k in q], np.float32)) for q in (all_, order))


class Lying:
    """How near the towel or blanket is to its place: the share of the target under it; before that, minus how far (m) its front edge still is from the target's near end; less for a covered head."""

    def __init__(self, scene):
        self.s, a = scene, scene.area
        on = getattr(a, 'goal', a.body)
        self.low = float(a.y[on.any(axis=0)].min())

    def far(self):
        """How far the front edge, from one corner to the other, still is from the target's near end, m."""
        return float(np.maximum(0.0, self.low - self.s.sim.data.flexvert_xpos[self.s.ny - 1::self.s.ny, 1]).mean())

    def now(self):
        share, self.head = self.s.area.look()
        self.ways = self.far(), self.head
        return share - self.head - self.ways[0]

    def end(self, r, at):
        """After letting go: what is covered then. Where it still was too far away nothing more is lost, else opening the hands by chance early in the training costs more than all the rest."""
        return (r['target_min'] if 'target_min' in r else r['cover_min']) - r['head_after'] + min(0.0, at)


class Sitting:
    """How near the bib is to its place. Its straps end in two stiff tabs with magnets that catch each other behind the neck: minus the way (m, half the mean of the two and half the longer one, so that no strap is left behind) that the tabs' tips still have to go
    round the head, out beside it, back past the neck and in again until they meet, and how far they are too low (on the shoulders, under 5 cm above the neck's middle); behind the neck the last 24 cm between them count three times more; caught, it is 0. Before a tip is beside the head, going back counts only up to 5 cm in front of the face. In the end the share of the chest that is covered, less for a covered face."""

    def __init__(self, scene):
        v = scene.view
        self.s, self.side, self.middle = scene, np.array(v.head_x) + [-0.02, 0.02], float(v.neck[0])
        self.face, self.neck = -float(v.front[v.face].max()) - 0.05, float(v.neck[1])
        self.high = float(v.neck[2]) + np.arange(0, 0.26, 0.03)
        self.back = [v.room(z)[0] for z in self.high]                    # behind the neck and head, at these heights

    head = 0.0

    def now(self):
        self.ways = 0.0, 0.0
        if self.s.caught:
            return 0.0
        tips, out, past = self.s.tab_tips(), [], True
        for sign, side, (x, y, z) in zip((-1, 1), self.side, tips):
            wide, back = abs(side - self.middle), float(np.interp(z, self.high, self.back))
            in_front = max(0.0, wide - sign * (x - self.middle))
            way = in_front + back - (min(y, self.face) if in_front > 0.01 and y < self.neck else y) + wide if y < back else abs(x - self.middle)
            out.append(way + max(0.0, self.high[0] + 0.05 - z))
            past = past and y >= back
        self.ways = tuple(out)
        together = float(np.linalg.norm(tips[1] - tips[0])) / 2 if past else 0.0
        return -max(sum(out) / 4 + max(out) / 2, together) - 0.1 - 3 * (min(together, 0.12) if past else 0.12)

    def end(self, r, at):
        return min(0.0, max(at, self.now())) + 0.3 * (r['cover_min'] - r['face_max'])                    # not more: a rare large reward hides the small ones on the way


class TwoHands(gym.Env):
    """One task as a gym environment. The task's own ``run`` goes on in a thread and waits for each order, so a run here is the same as in the common command."""

    def __init__(self, task, number, workers, n=0, gain=5.0, loss=3.0, strict=False, firm=False, on_end=1, ahead=0.0, knows=False, press=0.02, hurry=0.005, limit=HARD, soft=False, free=5.0):
        first, many = PEOPLE[task]
        self.task, self.block, self.n, self.thread = task, many // workers, n, None
        self.ahead, self.helped, self.knows, self.press, self.hurry, self.limit = ahead, 0, knows, press, hurry, limit
        self.soft, self.free = soft, free
        self.first, self.gain, self.loss, self.strict, self.firm, self.on_end = first + self.block * number, gain, loss, strict, firm, on_end
        self.action_space, self.observation_space = gym.spaces.Box(-1, 1, (7,), np.float32), gym.spaces.Box(-np.inf, np.inf, (sense_count(task) + KNOWS * knows,), np.float32)
        import tools.bib_place.scene as bib
        import tools.blanket_cover.scene as lying
        bib.Forces = lying.Forces = QuickForces
        bib.View.look = bib.View.look if hasattr(bib.View.look, 'once') else looks_late(bib.View.look)
        lying.settle = lying.settle if hasattr(lying.settle, 'once') else settled_once(lying.settle)
        self.lately, self.rng = dict.fromkeys(PAIRS[task], 0.0), np.random.default_rng([416, number, n])
        self.poses, self.count = np.zeros(7), np.full(7, n // 7)
        self.order, self.seen = threading.Semaphore(0), threading.Semaphore(0)

    def reset(self, *, seed=None, options=None, pair=None, person=None):
        assert self.thread is None or not self.thread.is_alive(), 'the last run is not over'
        pairs, practice = PAIRS[self.task], person is None
        miss = np.array([1.1 - self.lately[p] for p in pairs])           # the place that goes worst is practised most
        self.pair = pair or pairs[self.rng.choice(len(pairs), p=miss / miss.sum())]
        self.pose = None
        if practice and self.task != 'bib':                        # and of the seven postures the one that goes worst
            miss = 1.1 - self.poses
            self.pose = int(self.rng.choice(7, p=miss / miss.sum()))
            person = self.first + (self.pose - self.first) % 7 + 7 * (self.count[self.pose] % (self.block // 7 - 1))
            self.count[self.pose] += 1
        self.person = person or self.first + (self.n // len(pairs)) % self.block
        self.n += 1
        self.scene = self.senses = self.near = self.script = None
        gc.collect()                                                     # the last scene's model holds much memory that Python does not count
        self.row, self.steps, self.last = None, 0, None
        self.thread = threading.Thread(target=self._whole, daemon=True)
        self.thread.start()
        self.seen.acquire()
        if self.row is not None:                                         # the scene could not be built
            print('no start', self.pair, self.person, self.row['error'], flush=True)
            return self.reset()
        o = self.scene.sim.model.opt
        assert o.cone == 1 and o.impratio == 100, 'not the true friction'
        self.helped = 0 if not practice or self.rng.random() >= self.ahead else 1 + int(LATEST[self.task] * self.rng.random() ** 0.5)
        for _ in range(self.helped):                                     # practice only: the script brings the hands part of the way, from there the policy goes on
            self.act = self.senses.opening(np.r_[np.clip(self.script[:6], -1, 1), -1.0], self.on_end)
            self.steps += 1
            self.order.release()
            self.seen.acquire()
            if self.row is not None or self.scene.peak['cloth'] > HARD or not np.isfinite(self.last).all():
                if self.row is None:
                    self.act = None
                    self.order.release()
                    self.seen.acquire()
                self.thread.join()
                return self.reset()
        self.at = self.near.now()
        return self.seen_and_known(True), {}

    def seen_and_known(self, read=False):
        """What the policy sees; with ``knows`` also, for the guess of what is still to come alone (training only), the forces and distances that decide how the run ends."""
        seen = np.nan_to_num(self.last)
        if not self.knows:
            return seen
        s, f = self.scene, self.scene.forces
        if read:
            f.read()
        if self.row is None:
            now = [f.between(a, b) / most if b in f.is_in else 0.0 for a, b, most in TOUCH.values()]
            self.known = np.r_[s.now / 10, s.peak['cloth'] / 10, now, [s.peak.get(k, 0) / v[2] for k, v in TOUCH.items()], self.at, self.near.ways, self.steps / 100, float(getattr(s, 'caught', False))].clip(-3, 3).astype(np.float32)
        return np.concatenate([seen, self.known])

    def nearly(self, good):
        """The end counts 1 where the task's own rule calls it good, else 0. ``soft``, for training only: half of that, and half by how near it came: from 70 to 95 % covered, less for a head that is covered at the end or was on
        the way. So 88 % covered is worth more than 75 %, though neither is good."""
        if not self.soft or self.task == 'bib' or self.row is None or self.row['error']:
            return float(good)
        r = self.row
        cover, head = float(r['target_min'] if 'target_min' in r else r['cover_min']), max(float(r['head_after']), float(r['head_max']) - 0.08)
        return 0.5 * good + 0.5 * float(np.clip((cover - 0.7) / 0.25, 0, 1) * np.clip(1 - head / 0.1, 0, 1))

    def _whole(self):
        task, cond, t, run = parts(self.pair)
        (*who, way), = job_of(task, cond, t, self.person)
        self.row = run.episode((*who, way + scene_text(task, cond)), pilot=self._pilot)      # the same scene as in the common command, with --scene final the bed of the final test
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
        self.act = self.senses.opening(np.clip(np.asarray(a, float), -1, 1), self.on_end)
        self.steps += 1
        if self.steps >= LONGEST:
            self.act = np.r_[self.act[:6], 1.0]
        if self.act[6] > 0 and self.at < 0 and self.task != 'bib':       # opened before the cloth is over its place: nothing is covered then, no need to watch it fall
            self.act = None
            self.order.release()
            self.seen.acquire()
            self.thread.join()
            return self.seen_and_known(), -0.005 - self.loss * self.firm, True, False, dict(done=dict(good=0, hard=0, at=float(self.at), robot=self.pair + ' ahead' * bool(self.helped), pose=self.pose, helped=self.helped, steps=self.steps, touch=int(any(self.scene.peak.get(k, 0) > v[2] for k, v in TOUCH.items()))))
        self.order.release()
        self.seen.acquire()
        s, over = self.scene, self.row is not None
        hard = s.peak['cloth'] > self.limit or not np.isfinite(self.last).all() or bool(over and self.row['error'])
        hard = hard or self.strict and (any(s.peak.get(k, 0) > v[2] for k, v in TOUCH.items()) or s.peak.get('neck', 0) > 2.0 or self.near.head > 0.1)
        good = False
        if hard and not over:
            self.act = None
            self.order.release()
            self.seen.acquire()
        if self.row is not None:
            self.thread.join()
        touch = 0.0
        if over and not hard:
            at, good = self.near.end(self.row, self.at), bool(parts(self.pair)[3].good(self.row, force=HARD))
        elif hard:
            at = self.at
        else:
            at, f = self.near.now(), s.forces
            f.read()                                                     # the contacts as they are now
            touch = float(any(b in f.is_in and f.between(a, b) > most for a, b, most in TOUCH.values())) + float(self.task == 'bib' and f.cloth('neck') + f.between('tabs', 'neck') > 2.0)
        near = self.nearly(good) if over and not hard else 0.0
        r = 10 * (at - self.at) - self.press * max(0.0, s.now - self.free) - 0.1 * touch - self.hurry + self.gain * near - self.loss * (1.0 if hard else (1 - near) * self.firm * over)
        self.at = at
        self.lately[self.pair] += 0.05 * (good - self.lately[self.pair]) if over or hard else 0.0
        if self.pose is not None and (over or hard):
            self.poses[self.pose] += 0.1 * (good - self.poses[self.pose])
        done = dict(good=int(good), hard=int(hard), at=float(at), robot=self.pair + ' ahead' * bool(self.helped), pose=self.pose, helped=self.helped, steps=self.steps, touch=int(any(s.peak.get(k, 0) > v[2] for k, v in TOUCH.items())))
        return self.seen_and_known(), float(r), bool(over or hard), False, dict(done=done) if over or hard else {}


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
        return self.senses.opening(act, int(self.w.get('on_end', 1)))
