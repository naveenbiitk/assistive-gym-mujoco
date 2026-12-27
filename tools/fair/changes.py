"""What if one method were treated like another? One change at a time, on the methods of the one command, for card 414.

A method's name in tools.fair.measure may end with ``@`` and changes with ``+`` between them: ``follows@links+stop``. Nothing here is a method of the comparison; it only measures what an unequal
treatment is worth. Each change is put in place for one run and taken away again.

Sleeve on, sleeve off
    links free the simple controller goes without the script's rule that keeps the robot's links off the person (tools/dressing_path/aside.py), as in every row from before this card
    exact      that rule knows the person's exact place, as in every row from before 24 December
Sleeve on
    real up    how far the sleeve is up the arm is judged by the real arm, not by the one the robot is told (2 cm wrong), as in every row from before this card
    stop       the simple controller stands still once the sleeve is up, as the script does
    start      the robot starts with the scene's own posture, not with the one of 13 that has the most room along the SCRIPT's path
    own start  the posture with the most room along the simple controller's own path
Sleeve off
    any        the script's hand holds the piece it went for however far that is, as in every row from before this card
    far        the simple controller's hand holds the nearest piece of the edge however far it is, as the script's
    grip 5     PPO's hand closes on what is within 5 cm, as the script's and the copies' hands do; it learned with 8.5 cm (card 479)
Both sleeves
    no force   a network reads 0 where it otherwise reads the exact force of the cloth on the person, which no real robot can measure; the recorded force stays the real one (card 479)
All
    half step  the physics in steps half as long
    a hair     every order of the robot is wrong by at most a millionth of the largest one: how much of a difference between two rows is nothing but rounding
"""
import contextlib

import numpy as np


@contextlib.contextmanager
def put(place, name, new):
    old = getattr(place, name)
    setattr(place, name, new)
    try:
        yield old
    finally:
        setattr(place, name, old)


@contextlib.contextmanager
def links_free():
    from tools.classic import sleeves
    with put(sleeves, 'ROOM', dict.fromkeys(sleeves.ROOM)):
        yield


@contextlib.contextmanager
def exact():
    from tools.dressing_path import aside
    push = aside.push

    def knows(u, room, gain=4.0):
        wrong = u.__dict__.pop('told_wrong', None)
        try:
            return push(u, room, gain)
        finally:
            u.told_wrong = wrong
    with put(aside, 'push', knows):
        yield


@contextlib.contextmanager
def acting(before):
    """``before(u, act)`` stands between a sleeve-on method and its action: it calls ``act()`` or not."""
    from tools.compare import sleeve
    make = sleeve.method

    def method(name, u, *a, **kw):
        m = make(name, u, *a, **kw)
        act = m.action
        m.action = lambda: before(u, act)
        return m
    with put(sleeve, 'method', method):
        yield


@contextlib.contextmanager
def real_arm():
    from tools.dressing_path import ring
    with put(ring, 'as_told', lambda u: contextlib.nullcontext()):
        yield


@contextlib.contextmanager
def stop():
    from tools.dressing_path.ring import ring_up
    with acting(lambda u, act: np.zeros(u.action_robot_len, np.float32) if ring_up(u)[0] >= 0.65 else act()):
        yield


@contextlib.contextmanager
def scenes_own_start():
    from tools.dressing_path import starts

    def first(env, person, way, x, tries, options=None):
        env.reset(seed=person, options=options)
        return 0
    with put(starts, 'best_start', first):
        yield


class Lines:
    """The simple controller's path for ``starts.look_along``: joints only, no cloth."""

    def __init__(self, a, person):
        from tools.classic.numbers import numbers
        from tools.classic.sleeves import error_of
        self.a, self.v, self.wrong = a, numbers('sleeve on', 'follows'), error_of(person)
        self.start, self.gone = a.sim.data.site_xpos[a.ee_site].copy(), 0.0
        self.offset, self.J = self.start - np.concatenate(a.sleeve.triangle_points()).mean(axis=0), np.zeros((3, a.sim.model.nv))

    def _move(self, err, d):
        import mujoco

        from tools.rl_teachers import _damped_pos_ik
        a = self.a
        mujoco.mj_jacSite(a.sim.model, d, self.J, None, a.ee_site)
        return _damped_pos_ik(self.J[:, a.robot_dofadr], 2.5 * err, a.ACTION_REPEAT * a.ACTION_SCALE * a.action_scale()).astype(np.float32)

    def action(self):
        from assistive_mujoco.envs.human_params import human_params
        a, v, d = self.a, self.v, self.a.sim.data
        s, e, w = (d.xpos[i] + self.wrong for i in (a.shoulder_id, a.elbow_id, a.wrist_id))
        along, up = (w - e) / np.linalg.norm(w - e), np.array([0, 0, v['higher']])
        front, corner = w + (2 * human_params(a.gender).hand_radius + v['front']) * along + up, e - v['past'] * along + up
        P = np.array([self.start, front + self.offset, corner + self.offset, corner + v['end'] * (s + up - corner) + self.offset])
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        goal, ee = np.array([np.interp(self.gone, far, P[:, k]) for k in range(3)]), d.site_xpos[a.ee_site]
        if np.linalg.norm(goal - ee) < 0.06:
            self.gone = min(self.gone + 0.1 * v['speed'], far[-1])
        return self._move(goal - ee, d)


@contextlib.contextmanager
def own_start():
    from tools.dressing_path import starts
    along = starts.look_along

    def look(u, q, person, way=None, x=None, every=3):
        class Script:                                                   # what look_along takes from tools.tuned_script.run
            teacher_with = staticmethod(lambda a, x, way, person: Lines(a, person))
        with put(starts, 'script', Script):
            return along(u, q, person, way, x, every)
    with put(starts, 'look_along', look):
        yield


@contextlib.contextmanager
def any_piece():
    from tools.sleeve_off.grip import TwoGripSleeve
    with put(TwoGripSleeve, 'within', lambda self, points, fingers, reach: points):
        yield


@contextlib.contextmanager
def far():
    from tools.classic import sleeves
    with put(sleeves, 'GRIPS', 9.0):
        yield


@contextlib.contextmanager
def grip_5():
    from tools.compare import copying_off, rl_off
    with put(rl_off, 'REACH', copying_off.REACH):
        yield


@contextlib.contextmanager
def no_force(task):
    from tools.compare import rl, rl_off
    kind = rl_off.Senses if task == 'sleeve off' else rl.Senses
    assert task.startswith('sleeve') and 'force' not in vars(kind), 'no force: only the sleeves'
    kind.force = property(lambda self: 0.0, lambda self, newtons: None)
    try:
        yield
    finally:
        del kind.force


@contextlib.contextmanager
def half_step(task):
    if task.startswith('sleeve'):
        from assistive_mujoco.envs.dressing import DressingEnv
        with put(DressingEnv, 'TIME_STEP', 0.005), put(DressingEnv, 'N_SUBSTEPS', 20):
            yield
    else:
        from tools.bib_place import scene as bib
        from tools.blanket_cover import scene as bed
        with put(bed, 'DT', bed.DT / 2), put(bed, 'SUBSTEPS', bed.SUBSTEPS * 2), put(bib, 'DT', bib.DT / 2), put(bib, 'SUBSTEPS', bib.SUBSTEPS * 2):
            yield


@contextlib.contextmanager
def a_hair(task):
    r = np.random.default_rng(414)
    if task.startswith('sleeve'):
        from assistive_mujoco.envs.dressing import DressingEnv as place
        name, step = 'step', place.step
        new = lambda self, action, *a, **kw: step(self, np.asarray(action, float) + r.uniform(-1e-6, 1e-6, np.shape(action)), *a, **kw)      # noqa: E731
    else:
        from tools.blanket_cover.scene import Base as place
        name, order = 'command', place.command
        new = lambda self, goal, *a, **kw: order(self, np.asarray(goal, float) + r.uniform(-1e-6, 1e-6, np.shape(goal)), *a, **kw)      # noqa: E731
    with put(place, name, new):
        yield


@contextlib.contextmanager
def changed(task, names):
    """All these changes for one run."""
    has = {'links free': links_free, 'exact': exact, 'real up': real_arm, 'stop': stop, 'start': scenes_own_start, 'own start': own_start, 'any': any_piece, 'far': far,
           'grip 5': grip_5, 'no force': lambda: no_force(task),
           'half step': lambda: half_step(task), 'a hair': lambda: a_hair(task)}
    with contextlib.ExitStack() as all_of:
        for n in filter(None, names):
            all_of.enter_context(has[n]())
        yield
