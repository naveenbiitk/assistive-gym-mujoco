"""Learning by trial and error from zero, sleeve off (card 431): PPO, with the learning of rl.py.

    ASSISTIVE_FRICTION=true python -m tools.compare.rl --task "sleeve off" --slow 0.03 --out DIR --steps 1000000 --workers 14
    python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task "sleeve off" --methods "script|slow=0.03;rl=DIR/policy_1000000.npz|slow=0.03" --people 446000-446149 --out rows.csv

It takes over where the script begins to take the sleeve off: the sleeve is on, the hand is back in front of the person, the arm has moved. It says where the hand goes, up to 6 cm ahead, and
whether the fingers close or open. They take the edge that is nearest, at most as far away as the script's hand is when it closes, and three neighbouring points of it, as the script does.
It gets what the script gets: the arm 2 cm wrong, the sleeve, the force of the cloth, the pull in the hand, how many of the sleeve's rings are still on the arm.
Reward, in training only: the way the sleeve has come towards the finger tips, before it holds an edge the way of the hand to the nearest one, less for more than 5 N; over 10 N the run ends with
a loss, with the arm out it ends with a gain.

Card 446: ``--sizes real --step 0.005`` trains on bodies as thick as US adults have them, from the start of the common command for them (``--start today``).

To make a start takes about 200 steps, so each is used AGAIN times (``Kept``), with real sizes REAL_AGAIN times, with another measuring error each time.
"""
import os

import gymnasium as gym
import mujoco
import numpy as np

from assistive_mujoco.closed import Closed
from tools.compare.rl import FAR, SleeveOn, layers, real, strain
from tools.dressing_path.run import ROBOTS

SEES, DOES, PEOPLE, AGAIN, REAL_AGAIN = 71, 4, 570000, 8, 16              # real sizes: beside a thick person it takes the robot 10 to 150 s to find its start
STEPS, REACH, OPENS = 300, 0.085, -0.8                                  # 0.1 s; m, the script's hand is 8.1 cm from the edge it closes on; the fingers open only on a clear order
CHANGED = ('body_mass', 'body_invweight0', 'dof_invweight0', 'eq_data', 'body_pos', 'body_quat')


class Taken(BaseException):
    """The sleeve is on and the arm has moved: here a policy takes over. Not an Exception, so that no run on the way here makes a missed run of it."""


def begin_real(robot, arm, person):
    """(scene, teacher) of a person with real sizes where the script would begin to take the sleeve off, on the start of the common command for them."""
    from tools.compare.others import ARMS, OFF
    from tools.compare.sizes import puts_on, scene
    from tools.sleeve_off import run as off
    from tools.thick_bodies import off as thick
    assert (robot, arm) == (ROBOTS[person % 5], ARMS[person // 5 % 4])

    def here(u, t, go, **kw):
        raise Taken(u, t)
    script, off.undress = off.undress, here
    try:
        r = thick.episode((None, (puts_on() or 'new2') + '|', person), cond=scene(robot, 'nominal', person), text=OFF + '|wrong=0.02')
    except Taken as x:
        return x.args
    finally:
        off.undress = script
    raise RuntimeError(r['error'] or 'the sleeve was not on')


class Kept:
    """Everything a run changes, so that the next run begins at the same place: MuJoCo's state, what the grip changes in the model, and the numbers the scene's objects hold."""

    def __init__(self, u, teacher):
        self.u, self.sim = u, u.sim
        self.d = mujoco.MjData(u.sim.model)
        mujoco.mj_copyData(self.d, u.sim.model, u.sim.data)
        self.m = {k: getattr(u.sim.model, k).copy() for k in CHANGED}
        self.own = [(x, {k: self.copy(v) for k, v in x.__dict__.items() if self.simple(v)}) for x in (u, u.sim, u.sleeve, u.human, u.robot, teacher, getattr(teacher, 'stretch', None)) if hasattr(x, '__dict__')]
        self.chance = u.np_random.bit_generator.state

    @classmethod
    def simple(cls, v):
        return v is None or isinstance(v, (bool, int, float, str, np.ndarray, np.generic)) or isinstance(v, (tuple, list)) and all(map(cls.simple, v)) or isinstance(v, dict) and all(map(cls.simple, v.values()))

    @classmethod
    def copy(cls, v):
        if isinstance(v, np.ndarray):
            return v if v.base is not None or not v.flags.owndata else v.copy()                          # a window into MuJoCo's own numbers stays one
        if isinstance(v, (tuple, list)):
            return type(v)(map(cls.copy, v)) if type(v) in (tuple, list) else v
        return {k: cls.copy(x) for k, x in v.items()} if type(v) is dict else v

    def back(self):
        u = self.u
        assert u.sim is self.sim
        mujoco.mj_copyData(u.sim.data, u.sim.model, self.d)
        for k, v in self.m.items():
            getattr(u.sim.model, k)[:] = v
        for x, then in self.own:
            for k in [k for k, v in x.__dict__.items() if k not in then and self.simple(v)]:
                del x.__dict__[k]
            x.__dict__.update({k: self.copy(v) for k, v in then.items()})
        u.np_random.bit_generator.state = self.chance


class Fingers:
    """The hand of a policy: the same classical layer as the script's hand, and an ideal grip as the script has it."""

    def __init__(self, u, teacher, slow):
        self.u, self.t, self.held = u, teacher, []
        teacher.room, teacher.gain, teacher.slow = 0.06, 4.0, slow

    def at(self):
        return self.u.sim.data.site_xpos[self.u.ee_site].copy()

    def nearest(self):
        """(number, distance, place) of the point of the two edges that is nearest to the hand."""
        s, x = self.u.sleeve, self.at()
        k = np.array(s.edge_points())
        p = s.positions()[k]
        far = np.linalg.norm(p - x, axis=1)
        j = int(np.argmin(far))
        return int(k[j]), float(far[j]), p[j]

    def takes(self):
        """What the fingers get hold of when they close here."""
        k, far, _ = self.nearest()
        n = self.u.sleeve.N_AROUND
        first = 0 if k < n else len(self.u.sleeve.positions()) - n
        return [first + (k - first + i) % n for i in (-1, 0, 1)] if far <= REACH else []

    def joints(self, a):
        from tools.sleeve_off.run import toward
        a, s = np.clip(np.asarray(a, float), -1, 1), self.u.sleeve
        if not self.held and a[3] > 0:
            self.held = self.takes()
            if self.held:
                s.release()                                             # the garment lets go of the shoulder end, as for the script
                s.hold(self.held, self.at())
        elif self.held and a[3] < OPENS:
            s.let_go()
            self.held = []
        return np.clip(toward(self.u, self.t, self.at() + FAR * a[:3]), -1, 1)


class Senses:
    """From the robot's hand, in the room's directions: the arm as told, the sleeve's two ends and middle, the nearest edge, the hand's direction, how all this moved, the pull in the hand, the force of
    the cloth, how many rings are on the arm, the time, which robot, how thick the arm is."""

    def __init__(self, u, robot, fingers):
        self.u, self.f, self.robot, self.last, self.act, self.force, self.k, self.on = u, fingers, [float(r == robot) for r in ROBOTS], None, np.zeros(DOES), 0.0, 0, 9

    def see(self):
        from assistive_mujoco.envs.human_params import human_params
        from tools.classic.hands import pull_on_hand
        from tools.dressing_path.teacher import bend
        from tools.sleeve_off.run import seems_on, told_line
        from tools.tuned_script.run import arm_radius
        u, s = self.u, self.u.sleeve
        ee, q = u.sim.site_pose(u.ee_site)
        P, n, arm, R = s.positions(), s.N_AROUND, told_line(u)[:3], np.zeros(9)
        mujoco.mju_quat2Mat(R, np.asarray(q, float))
        now = np.concatenate([*[a - ee for a in arm], *[P[k * n:(k + 1) * n].mean(axis=0) - ee for k in (0, s.RING, s.N_ALONG - 1)], R.reshape(3, 3)[:, :2].T.ravel()])
        move = now - self.last if self.last is not None else np.zeros_like(now)
        self.last, self.on = now, seems_on(u)
        pull = pull_on_hand(u.sim, [s.grab_eq[k] for k in self.f.held], -1.0) if self.f.held else np.zeros(3)
        return np.concatenate([now, 10 * move, self.f.nearest()[2] - ee, self.act, np.clip(pull, -30, 30) / 10,
                               [human_params(u.gender).hand_radius, float(bool(self.f.held)), float(s.sim.data.eq_active[s.top_eq].any()), self.on / 9, min(self.force, 30.0) / 10, self.k / STEPS, bend(*arm) / 90],
                               self.robot, [10 * arm_radius(u)]]).astype(np.float32)


def along(u):
    """How far the sleeve is from being off, m: for every ring where the arm goes through it, along the arm from the finger tips; 0 for a ring that is off; the mean of all rings."""
    from tools.dressing_path.ring import through
    from tools.sleeve_off.run import arm_line
    s, line = u.sleeve, np.array(arm_line(u))[::-1]
    far, P, n = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]), u.sleeve.positions().reshape(-1, 3), u.sleeve.N_AROUND
    at = [through(P[k * n:(k + 1) * n], line)[1] for k in range(s.N_ALONG)]
    return float(np.mean([np.mean([far[k] + t * (far[k + 1] - far[k]) for k, t in a]) if a else 0.0 for a in at]))


class SleeveOff(gym.Env):
    def __init__(self, number, first=PEOPLE, n=0):
        self.robot, self.number, self.first, self.n, self.kept, self.uses = ROBOTS[number % 5], number, first, n, None, REAL_AGAIN if real() else AGAIN
        if real():                                                      # as for sleeve on (card 417)
            from assistive_mujoco.envs.dressing import DressingEnv
            DressingEnv.ik_max_restarts = 30
        self.action_space, self.observation_space = gym.spaces.Box(-1, 1, (DOES,), np.float32), gym.spaces.Box(-np.inf, np.inf, (SEES,), np.float32)

    def make(self, person):
        """The sleeve on the arm of this person, and all of it kept; None if the sleeve is not on or something presses already."""
        from tools.compare.others import ARMS
        from tools.dressing_path.ring import ring_up
        from tools.sleeve_off import run as off
        self.kept, row = None, {}
        try:
            if real():                                                  # every person is a scene of their own
                self.u = None
                SleeveOn.forget()
                u, self.teacher = begin_real(self.robot, ARMS[person // 5 % 4], person)
                most = float(os.environ.get('ASSISTIVE_RL_BEFORE') or 5)                                 # card 474: with 5 it never meets the people whose sleeve presses more before the robot comes: a quarter of real sizes, mostly thick arms
                if ring_up(u)[0] >= 0.4 and u.cloth_force_newtons + u.robot_force_newtons <= most:
                    self.u, self.kept = u, Kept(u, self.teacher)
                return
            u = off.scene(self.robot, 'nominal')
            u.told_wrong = None
            if getattr(u.sleeve, 'top_eq', None):
                u.sleeve.hold_again()
            self.teacher = off.ready(u, ARMS[person // 5 % 4], person, row)
            if off.was_on(row) and row['before_n'] <= 5:
                self.u, self.kept = u, Kept(u, self.teacher)
        except Closed:
            raise                                                       # a person who is kept for a final test: the training stops, it does not take the next one
        except Exception as x:                                                                           # noqa: BLE001  no starting posture for this person
            off._SCENES.clear()
            print('no start', self.robot, person, str(x)[:80], flush=True)

    def reset(self, *, seed=None, options=None):
        for _ in range(60 * self.uses):
            again, person = self.n % self.uses, self.first + 1000 * self.number + 5 * (self.n // self.uses % 200) + self.number % 5
            self.n += 1
            if again and self.kept is None:                             # this person had no start, or the training was just started again
                continue
            if again:
                self.kept.back()
            else:
                self.make(person)
            if self.kept is not None:
                break
        u, o = self.u, self.u.sim.model.opt
        assert o.cone == 1 and o.impratio == 100, 'not the true friction'
        e = np.random.default_rng([431, person, again]).normal(size=3)
        u.told_wrong = 0.02 * e / np.linalg.norm(e)
        self.fingers = Fingers(u, self.teacher, float(os.environ.get('ASSISTIVE_RL_SLOW') or 0) or None)
        self.senses = Senses(u, self.robot, self.fingers)
        obs = self.senses.see()
        self.at, self.peak, self.begin = self.worth(), 0.0, along(u)
        return obs, {}

    def worth(self):
        return -2 * along(self.u) - (0.0 if self.fingers.held else max(0.0, self.fingers.nearest()[1] - REACH))

    def step(self, a):
        _, _, _, _, info = self.u.step(self.fingers.joints(a))
        s, f = self.senses, float(info['total_force_on_human_newtons'])
        s.act, s.force, s.k = np.clip(np.asarray(a, float), -1, 1), float(info['cloth_force_on_human_newtons']), s.k + 1      # it feels the cloth only; the reward counts everything
        obs, at = s.see(), self.worth()
        self.peak = max(self.peak, f)
        r = 10 * (at - self.at) - strain(f) - 0.005
        self.at, off, hard, late = at, s.on == 0, f > 10 or not np.isfinite(obs).all(), s.k >= STEPS
        r += 5.0 * (off and not hard) - 3.0 * hard
        over = off or hard or late
        return np.nan_to_num(obs), float(r), bool(off or hard), bool(late and not (off or hard)), dict(done=dict(good=int(off and not hard), hard=int(hard), at=1 - along(self.u) / self.begin, robot=self.robot)) if over else {}


def undress(path):
    """What stands in the place of the script's ``undress`` when a policy takes the sleeve off."""
    path, _, slow = path.partition('|slow=')
    w = dict(np.load(path))
    assert len(w['mean']) == SEES

    def run(u, t, go, robot):
        fingers = Fingers(u, t, float(slow) if slow else None)
        senses, clear = Senses(u, robot, fingers), 0
        t.phase = 'pull'
        for _ in range(STEPS):
            x = senses.see()
            clear = clear + 1 if senses.on == 0 else 0                  # it sees that the arm is out of the sleeve, stands still and watches for a second, as the script does
            if clear > 10:
                break
            senses.act = np.zeros(DOES) if clear else np.clip(layers(w, x), -1, 1)
            go(np.zeros(u.action_robot_len, np.float32) if clear else fingers.joints(senses.act))
            senses.k += 1
            senses.force = u.cloth_force_newtons
        return 0.0
    return run
