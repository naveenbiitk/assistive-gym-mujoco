"""What if one method were treated like another? One change at a time, on the methods of the one command, for card 414.

A method's name in tools.fair.measure may end with ``@`` and changes with ``+`` between them: ``follows@links+stop``. Nothing here is a method of the comparison; it only measures what an unequal
treatment is worth. Each change is put in place for one run and taken away again.

Sleeve on, sleeve off
    links      the simple controller gets the script's rule that keeps the robot's links off the person (tools/dressing_path/aside.py), told 2 cm wrong like the script
    exact      that rule knows the person's exact place, as in every row from before 24 December
Sleeve on
    told up    how far the sleeve is up the arm is judged by the arm the robot is told (2 cm wrong), not by the real one
    stop       the simple controller stands still once the sleeve is up, as the script does
    start      the robot starts with the scene's own posture, not with the one of 13 that has the most room along the SCRIPT's path
    own start  the posture with the most room along the simple controller's own path
Sleeve off
    near       the script's hand holds only what is within 5 cm of the place between its fingers, as the simple controller's
    far        the simple controller's hand holds the nearest piece of the edge however far it is, as the script's
Blanket, towel
    edge       the simple controller sees the cloth's front edge as the script does (1 cm wrong) and stops by it
All
    half step  the physics in steps half as long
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
def links(room):
    """ArmHand.toward with the script's rule behind it, and the person told as wrong as for the hand's path."""
    from tools.classic import hands, sleeves
    from tools.dressing_path.aside import aside
    plain, begin = hands.ArmHand.toward, sleeves.Arm.__init__

    def toward(self, goal):
        u, act = self.u, plain(self, goal)
        return aside(u, act, self.jpos[:, u.robot_dofadr], u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale(), room, float(np.linalg.norm(goal - self.at()))).astype(np.float32)

    def arm(self, u, person, mean=None):
        begin(self, u, person, mean)
        u.told_wrong = self.wrong
    with put(hands.ArmHand, 'toward', toward), put(sleeves.Arm, '__init__', arm):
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


def told_up(u):
    """``ring_up`` and the benchmark's own measure for the arm as the robot is told it."""
    from assistive_mujoco.envs.human_params import human_params
    from assistive_mujoco.envs.util import sleeve_on_arm
    from tools.dressing_path.ring import through
    d, s, r = u.sim.data, u.sleeve, human_params(u.gender).hand_radius
    arm = [d.xpos[i] + u.told_wrong for i in (u.shoulder_id, u.elbow_id, u.wrist_id)]
    state = sleeve_on_arm(*s.triangle_points(), *arm, r, r, r)
    tip = arm[2] + (arm[2] - arm[1]) / np.linalg.norm(arm[2] - arm[1]) * 2 * r
    ring = s.positions().reshape(-1, 3)[s.RING * s.N_AROUND:(s.RING + 1) * s.N_AROUND]
    net, at = through(ring, np.array([*arm, tip]))
    upper = [t for k, t in at if k == 0]
    return (state['distance_along_upperarm'] / state['upperarm_length'], 1 - float(np.mean(upper))) if net and upper else (0.0, 0.0), state


@contextlib.contextmanager
def by_told_arm():
    from tools.dressing_path import ring

    def before(u, act):
        up, state = told_up(u)
        was, u.sleeve_state = u.sleeve_state, state
        try:
            with put(ring, 'ring_up', lambda u: up):
                return act()
        finally:
            u.sleeve_state = was
    with acting(before):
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
def near(most=0.05):
    """The script's hand closes on the piece of the edge nearest to the place between its fingers, if it is within ``most`` m. Keeps how far that was."""
    from tools.sleeve_off import grip, run
    S, W = grip.TwoGripSleeve, run.Walk
    pick, hold, seen = S.points, S.hold, {}

    def points(self, edge, direction, pinch=False):
        out = pick(self, edge, direction, pinch)
        seen.update(at=self.positions()[out[len(out) // 2]].copy(), n=len(out), first=0 if edge == 'top' else len(self.vertices) - self.N_AROUND, goal=None)
        return out

    class Walk(W):
        def __init__(self, u, teacher, pts, *a, **kw):
            super().__init__(u, teacher, pts, *a, **kw)
            if seen.get('goal', 0) is None:                             # the first walk after the choice ends over the chosen point
                seen['goal'] = np.array(pts[-1])

    def closes(self, points, gripper):
        p, n, a = self.positions(), self.N_AROUND, seen['first']
        far = np.linalg.norm(p[a:a + n] - (gripper - (seen['goal'] - seen['at'])), axis=1)
        j = int(np.argmin(far))
        if far[j] <= most:
            hold(self, [a + (j + i) % n for i in ((0,) if len(points) == 1 else (-1, 0, 1))], gripper)
    with put(S, 'points', points), put(S, 'hold', closes), put(run, 'Walk', Walk):
        yield


@contextlib.contextmanager
def far():
    from tools.classic import sleeves
    with put(sleeves, 'GRIPS', 9.0):
        yield


@contextlib.contextmanager
def edge():
    from tools.classic import beds
    plain, Way = beds.bed_numbers, beds.towel.Way

    def sees(method, v):
        out = dict(plain(method, v), edge=0.05, sees=0.01)
        return dict(out, chin=0.06) if 'chin' in v else out

    def evenly(**kw):                                                   # the towel's middle over the part's middle, measured at its edge, as the script
        return Way(**dict(kw, evenly=True))
    evenly.length = Way.length
    with put(beds, 'bed_numbers', sees), put(beds.towel, 'Way', evenly):
        yield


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
def changed(task, names):
    """All these changes for one run."""
    has = {'links': lambda: links(0.08 if task == 'sleeve on' else 0.06), 'exact': exact, 'told up': by_told_arm, 'stop': stop, 'start': scenes_own_start, 'own start': own_start, 'near': near, 'far': far,
           'edge': edge, 'half step': lambda: half_step(task)}
    with contextlib.ExitStack() as all_of:
        for n in filter(None, names):
            all_of.enter_context(has[n]())
        yield
