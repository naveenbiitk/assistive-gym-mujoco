"""Moves close to the script's, what the robot senses before each, and what follows each of them (card 391).

The script (tools/compare/sleeve.py, ``script``) goes along its path. Here it can also go along it differently for a moment: eight moves, one is the script's own.
``Ahead`` tries a move in the simulator itself and puts everything back: this is perfect foresight, for the ceiling and for the data to learn from. No method may use it.
"""
import mujoco
import numpy as np

from tools.dressing_path.teacher import PathTeacher, _unit, bend, raised, up_the_arm

SIDE = 0.03                                                             # m: how far the hand goes beside the script's path
#         name      rate along the path (None: the script's own, with its waiting), place beside the path: to the side, up (None: stays)
MOVES = (('script', None, (0.0, 0.0)), ('left', None, (-SIDE, 0.0)), ('right', None, (SIDE, 0.0)), ('higher', None, (0.0, SIDE)), ('lower', None, (0.0, -SIDE)),
         ('wait', 0, None), ('back', -1, None), ('fast', 2, None))
FAR = tuple(('%+d %+d' % (100 * x, 100 * y), None, (x, y)) for x, y in ((-0.06, 0), (0.06, 0), (0, 0.06), (0, -0.06), (-0.04, 0.04), (0.04, 0.04), (-0.04, -0.04), (0.04, -0.04)))      # further aside, only for the small controller
NAMES = tuple(m[0] for m in MOVES)
STEPS = 10                                                              # it looks 1 s ahead
EVERY = 5                                                               # and chooses again after 0.5 s


class Mover(PathTeacher):
    """The script with a move that can be changed from outside. With move 0 all the time it is the script, step for step."""
    move, beside = 0, np.zeros(2)

    def axes(self):
        """(along the limb the hand is at, to its side, up from it), by the arm the robot is told."""
        s, e, w = told(self.env, self.wrong)
        along = _unit(s - e) if self.phase() > 1.0 else _unit(e - w)
        side = np.cross(along, [0, 0, 1.0])
        side = side / max(np.linalg.norm(side), 1e-6) if np.linalg.norm(side) > 0.05 else np.array([1.0, 0, 0])
        return along, side, np.cross(side, along)

    def phase(self):
        t = self.steps
        return float(np.interp(self.env.iteration - self.late - self.held, t, [0, 0, 1, 2, 2]))

    def action(self):
        _, rate, to = (MOVES + FAR)[self.move]
        if self.thread:                                                 # the opening is still being brought over the hand: nothing to choose yet
            return super().action()
        if to is not None:
            d = np.asarray(to) - self.beside
            self.beside = self.beside + d * min(1.0, 0.01 / max(np.linalg.norm(d), 1e-9))          # 1 cm a step
        if rate is None:
            return super().action()
        hold, self.hold, extra = self.hold, None, self.extra
        self.held += 1 - rate
        a = super().action()
        self.hold = hold
        if rate <= 0:
            self.extra = max(0.0, extra + 0.004 * rate)
        return a

    def _move(self, err, d):
        self.last_err = err
        if not self.thread and self.beside.any():
            _, side, up = self.axes()
            err = err + self.beside[0] * side + self.beside[1] * up
        return super()._move(err, d)


def mover(u, way, person):
    """The script as tools/tuned_script builds it, able to take the other moves."""
    from tools.tuned_script.run import HAND, teacher_with
    t = teacher_with(u, HAND, way, person)
    t.__class__ = Mover
    t.beside, t.move, t.last_err = np.zeros(2), 0, np.zeros(3)
    return t


def told(u, wrong):
    d = u.sim.data
    return [d.xpos[i] + wrong for i in (u.shoulder_id, u.elbow_id, u.wrist_id)]


def place(u, wrong):
    """How far (m) the sleeve's middle is along the arm the robot is told: 0 at the wrist, on over the elbow to the shoulder."""
    s, e, w = told(u, wrong)
    c = np.concatenate(u.sleeve.triangle_points()).mean(axis=0)
    fore, upper = np.linalg.norm(e - w), np.linalg.norm(s - e)
    a, b = float((c - w) @ _unit(e - w)), float((c - e) @ _unit(s - e))
    near = np.linalg.norm(c - (w + np.clip(a, -0.3, fore) * _unit(e - w))) <= np.linalg.norm(c - (e + np.clip(b, 0, upper) * _unit(s - e)))
    return min(a, fore) if near else fore + max(b, 0.0)


SENSES = ('cloth_force_newtons', 'robot_force_newtons', 'robot_force_on_human', 'cloth_force_sum', 'total_force_on_human', 'cloth_forces', 'sleeve_state', 'iteration', 'task_success')


class Ahead:
    """Tries a move in the simulator and puts everything back as it was."""

    def __init__(self, u, t):
        self.u, self.t, self.d = u, t, mujoco.MjData(u.sim.model)

    def keep(self):
        mujoco.mj_copyData(self.d, self.u.sim.model, self.u.sim.data)
        self.env = {k: getattr(self.u, k) for k in SENSES}
        self.of = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in self.t.__dict__.items() if k != 'env'}

    def back(self):
        mujoco.mj_copyData(self.u.sim.data, self.u.sim.model, self.d)
        for k, v in self.env.items():
            setattr(self.u, k, v)
        env = self.t.env
        self.t.__dict__.clear()
        self.t.__dict__.update({k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in self.of.items()}, env=env)

    def follow(self, move, steps=STEPS):
        """(force of the cloth, force of the robot's own arm, place of the sleeve) after each step of this move, from the state that was kept."""
        out = np.zeros((steps, 3))
        self.t.move = move
        for k in range(steps):
            self.u.step(np.clip(self.t.action(), -1, 1))
            out[k] = self.u.cloth_force_newtons, self.u.robot_force_newtons, place(self.u, self.t.wrong)
        self.back()
        return out


class Joints:
    """Where the robot's own arm would go with each move: worked out from its joints alone, with the person where the robot is told the person is. No cloth, no forces, so a real robot can do it.
    For every move the smallest distance (m, at most 15 cm) of its links from the person in the next second, and that at the end of it."""

    def __init__(self, u, t):
        self.u, self.t = u, t

    def room(self, moves):
        from tools.dressing_path.starts import Ahead as Kinematic
        u, t, out = self.u, self.t, np.full((max(len(MOVES), max(moves) + 1), 2), np.nan, np.float32)
        q = u.sim.data.qpos[u.robot_qadr].copy()
        a = Kinematic(u, q)
        a.wrong = np.broadcast_to(t.wrong, (3, 3))[0]
        for m in moves:
            a.sim.data.qpos[u.robot_qadr] = q
            a.iteration = u.iteration
            a.now()
            c = Mover.__new__(Mover)
            c.__dict__.update({k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in t.__dict__.items()}, env=a, ring=False, move=m)
            r = []
            for k in range(STEPS):
                a.go(c.action())
                if k % 3 == 0:
                    r.append(a.clear())
            out[m] = min(r), r[-1]
        return out


class Senses:
    """What every method gets, as numbers in the arm's own directions, with a short memory. ``see`` after every step, ``now`` before a choice."""

    def __init__(self, u, t, robots):
        self.u, self.t, self.past, self.robots = u, t, [], robots
        self.robot = next(r for r in robots if r in type(u).__name__)
        self.first = None

    def raw(self):
        u, t = self.u, self.t
        P, d = u.sleeve.positions(), u.sim.data
        ee = d.site_xpos[u.ee_site].copy()
        return dict(ee=ee, opening=P[:u.sleeve.N_AROUND].mean(axis=0), middle=np.concatenate(u.sleeve.triangle_points()).mean(axis=0), cloth=u.cloth_force_newtons,
                    robot=u.robot_force_newtons, place=place(u, t.wrong))

    def see(self):
        self.past = self.past[-14:] + [self.raw()]

    def room(self, most=0.15):
        """Smallest distance (m) of the robot's links, without its hand, from the person where the robot is told the person is; the way from there to the robot, and the place, from the hand."""
        u, m, d, x, seg, at = self.u, self.u.sim.model, self.u.sim.data, most, np.zeros(6), None
        hand = m.body_weldid[m.site_bodyid[u.ee_site]]
        H = np.array([g for g in u.human_geoms if m.geom_contype[g] or m.geom_conaffinity[g]])
        was = d.geom_xpos[H].copy()
        d.geom_xpos[H] = was + self.t.wrong
        for g in u.robot_geoms:
            if m.geom_contype[g] and m.body_weldid[m.geom_bodyid[g]] not in (0, hand):
                for h in H[np.linalg.norm(d.geom_xpos[H] - d.geom_xpos[g], axis=1) < m.geom_rbound[H] + m.geom_rbound[g] + x]:
                    y = mujoco.mj_geomDistance(m, d, int(g), int(h), x, seg)
                    if y < x:
                        x, at = y, seg.copy()
        d.geom_xpos[H] = was
        if at is None:
            return x, np.zeros(3), np.zeros(3)
        n = (at[:3] - at[3:]) * (1 if x > 0 else -1)
        return x, n / max(np.linalg.norm(n), 1e-6), at[:3] - d.site_xpos[u.ee_site]

    def now(self):
        from tools.dressing_path.ring import ring_up
        u, t, p = self.u, self.t, self.past
        s, e, w = told(u, t.wrong)
        A = np.array(t.axes())
        x, bent = p[-1], bend(s, e, w)
        self.first = bent if self.first is None else self.first
        room, away, near = self.room()
        ago = lambda k: p[max(0, len(p) - 1 - k)]                                                        # noqa: E731
        cloth = [q['cloth'] for q in p]
        v = [t.phase(), u.iteration / 100, t.held / 20, t.eased * 20, t.extra * 10, *(t.beside / SIDE),
             *[ago(k)['cloth'] / 5 for k in (0, 1, 2, 3, 5, 8, 12)], max(cloth[-10:]) / 5, np.mean(cloth[-10:]) / 5, min(x['robot'], 20) / 5, max(min(q['robot'], 20) for q in p[-10:]) / 5,
             *(10 * A @ (x['opening'] - x['ee'])), *(10 * A @ (x['middle'] - x['ee'])), *(10 * A @ (x['middle'] - x['opening'])),
             *(5 * A @ (x['ee'] - e)), *(5 * A @ (x['ee'] - w)), *(5 * A @ (x['ee'] - s)), *(5 * A @ (x['middle'] - e)),
             *(20 * A @ (x['ee'] - ago(3)['ee'])), *(20 * A @ (x['middle'] - ago(3)['middle'])), *(20 * A @ (x['ee'] - ago(10)['ee'])), *(20 * A @ (x['middle'] - ago(10)['middle'])),
             10 * A[0][2], bent / 50, (bent - self.first) / 10, raised(s, e) / 50, np.linalg.norm(e - w) * 5, np.linalg.norm(s - e) * 5, (t.size or 0.04) * 25,
             x['place'] * 5, (x['place'] - ago(5)['place']) * 20, up_the_arm(u.sleeve_state), ring_up(u)[0], *(A @ away), *(3 * A @ near), room * 10, *(20 * A @ t.last_err),
             *[float(self.robot == r) for r in self.robots]]
        return np.array(v, np.float32)
