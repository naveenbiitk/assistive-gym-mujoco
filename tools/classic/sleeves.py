"""Sleeve on and sleeve off with classic control (card 390).

The scene, the start, the robots and the rule are the tasks' own (cards 382, 385 and 354). The path is straight lines along the arm, at one speed, the same rule for every posture:
nothing looks at how the sleeve comes along. The robot's links go aside by the scripts' own rule since card 414 (``ROOM``), except on the fixed path, which knows nothing of the person.
"""
import numpy as np

from assistive_mujoco.envs.human_params import human_params
from tools.classic.hands import ArmHand, Compliance, IdealHand, Stiff, pull_on_hand
from tools.classic.numbers import MEAN, numbers
from tools.sleeve_off import run as off

WRONG, PALM = 0.02, 0.043                                               # m; the radius of a usual hand, for the fixed path
ROOM = {'sleeve on': 0.08, 'sleeve off': 0.06}                            # m: the links keep this far from the person where they can, as the scripts' links
GRIPS = 0.05                                                            # m: the fingers close on what is this near
OFF_SCRIPT = "ours|moment=True|side='outer'|around=0.1"                 # card 354


def error_of(person):
    """The same 2 cm in the same direction as every method gets (card 389)."""
    e = np.random.default_rng([341, person]).normal(size=3)
    return WRONG * e / np.linalg.norm(e)


def unit(v):
    return v / max(float(np.linalg.norm(v)), 1e-9)


class Arm:
    """Shoulder, elbow, wrist and finger tips as the method takes them to be."""

    def __init__(self, u, person, mean=None):
        self.u, self.wrong, self.mean = u, error_of(person), None if mean is None else [np.array(mean[k]) for k in ('shoulder', 'elbow', 'wrist')]

    def now(self):
        if self.mean is not None:
            s, e, w, r = *self.mean, PALM
        else:
            x, r = self.u.sim.data.xpos, human_params(self.u.gender).hand_radius
            s, e, w = (x[i] + self.wrong for i in (self.u.shoulder_id, self.u.elbow_id, self.u.wrist_id))
        return s, e, w, w + 2 * r * unit(w - e)


class Lines:
    """The hand goes along straight lines at one speed and waits when it cannot follow."""

    def __init__(self, hand, speed, soft):
        self.hand, self.step, self.soft, self.at, self.done = hand, speed * 0.1, soft, 0.0, False

    def action(self, points, force):
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
        keep = np.concatenate([[True], np.diff(far) > 1e-9])
        far, points = far[keep], np.asarray(points)[keep]
        e = self.soft.feel(force)
        where = lambda s: np.array([np.interp(s, far, points[:, k]) for k in range(3)])                  # noqa: E731
        miss = float(np.linalg.norm(where(self.at) + e - self.hand.at()))
        if miss < 0.06:
            self.at = min(self.at + self.step, far[-1])
        self.done = self.at >= far[-1] and miss < 0.03
        return self.hand.toward(where(self.at) + e)


class PullOn:
    """Finger tips, elbow, shoulder: the middle of the sleeve goes along these lines."""

    def __init__(self, u, person, v, method):
        self.u, self.v = u, v
        self.arm = Arm(u, person, MEAN['sleeve on'] if method == 'fixed' else None)
        soft = Compliance(v['stiff'], v['slow'], v['dead']) if method == 'gives way' else Stiff()
        self.lines, self.start = Lines(ArmHand(u, None if method == 'fixed' else ROOM['sleeve on'], self.arm.wrong, v.get('damper')), v['speed'], soft), u.sim.data.site_xpos[u.ee_site].copy()
        self.offset = self.start - np.concatenate(u.sleeve.triangle_points()).mean(axis=0)      # how it holds the sleeve, seen once
        self.ties = [u.sim.model.equality(u.sleeve.n('hold%d' % k)).id for k in u.sleeve.held]

    def action(self):
        v, (s, e, w, tip) = self.v, self.arm.now()
        along, up = unit(w - e), np.array([0, 0, v['higher']])
        front, corner = tip + v['front'] * along + up, e - v['past'] * along + up
        return self.lines.action([self.start, front + self.offset, corner + self.offset, corner + v['end'] * (s + up - corner) + self.offset], pull_on_hand(self.u.sim, self.ties, -1.0))


class Ceiling:
    """An ideal hand with the best script, told the arm exactly."""

    def __init__(self, u, teacher):
        self.hand, self.teacher = IdealHand(u), teacher
        teacher._move = lambda err, d: self.hand.toward(self.hand.hand + err)
        teacher.room = None

    def action(self):
        return self.teacher.action()


def sleeve_on(method, person, change, robot, cond):
    from tools.compare.sleeve import Nothing, start
    from tools.dressing_path.ring import ring_up
    from tools.tuned_script import run as script
    v, ideal = numbers('sleeve on', method, change), None
    env, way, _ = start(robot, cond, person)
    u = env.unwrapped
    if method == 'nothing':
        m = Nothing(u)
    elif method in ('script', 'ideal'):
        m = script.teacher_with(u, script.HAND, way + ('|wrong=0' if method == 'ideal' else ''), person)
        if method == 'ideal':
            m = ideal = Ceiling(u, m)
    else:
        m = PullOn(u, person, v, method)
    most, peak, steps = np.zeros(2), 0.0, 0
    try:
        while True:
            _, _, term, trunc, info = env.step(np.clip(m.action(), -1, 1))
            steps, peak = steps + 1, max(peak, info['total_force_on_human_newtons'])
            most = np.maximum(most, (info['cloth_force_on_human_newtons'], u.robot_force_newtons))
            if term or trunc:
                break
        up = float(ring_up(u)[0])
    finally:
        if ideal:
            ideal.hand.restore()
    return dict(scene='%s, %s' % (robot, cond), error='', good=int(script.good(round(up, 3), round(peak, 2))), done=int(round(up, 3) >= script.UP), peak_n=round(peak, 2), cloth_n=round(float(most[0]), 2), robot_n=round(float(most[1]), 2),
                place=round(up, 3), steps=steps, gender=u.gender)


def pull_off(u, t, go, person, v, method):
    """Over the arm to the edge of the sleeve, close the hand, along the forearm (or back the way the sleeve went on) and off."""
    fixed = MEAN['sleeve off'] if method == 'fixed' else None
    arm, sleeve = Arm(u, person, fixed), u.sleeve
    s, e, w, tip = arm.now()
    along, edge = unit(w - e), 'cuff' if v['cuff'] >= 0.5 else 'top'
    middle = sleeve.points(edge, (0, 0, 1))[1]
    place = np.array(fixed[edge]) if fixed else sleeve.positions()[middle].copy()      # the highest point of the edge, seen once
    away = np.array([0, 0, 0.07]) + 0.04 * along                        # as our script holds it: the hand is this far from the fabric between its fingers
    soft = Compliance(v['stiff'], v['slow'], v['dead']) if method == 'gives way' else Stiff()
    over = np.array([0, 0, v['over']])
    hand = ArmHand(u, None if fixed else ROOM['sleeve off'], arm.wrong, v.get('damper'))
    t.phase, lines, start = 'reach', Lines(hand, 0.12, Stiff()), hand.at()
    for _ in range(150):
        go(lines.action([start, tip + away + over, place + away + over, place + away], np.zeros(3)))
        if lines.done:
            break
    p = sleeve.positions()
    n = sleeve.N_AROUND
    first = 0 if edge == 'top' else len(p) - n
    near = np.linalg.norm(p[first:first + n] - (hand.at() - away), axis=1)
    j = int(np.argmin(near))
    sleeve.release()
    points = [first + (j + i) % n for i in (-1, 0, 1)] if near[j] <= GRIPS else []      # the fingers close on what is within 5 cm; nothing there: nothing held
    if points:
        sleeve.hold(points, hand.at())
    base = u.robot_base_frame()[0] - tip
    side = np.array([base[0], base[1], 0]) / np.linalg.norm(base[:2])
    out = tip + away + [0, 0, v['high']]
    path = ([e + away + [0, 0, v['high']]] if edge == 'top' else []) + [out, out + 0.32 * unit(along + 0.7 * side)]
    ties = [sleeve.grab_eq[k] for k in points]
    t.phase, lines, start = 'pull', Lines(hand, v['speed'], soft), hand.at()
    for _ in range(int(v.get('steps', off.STEPS))):
        go(lines.action([start, *path], pull_on_hand(u.sim, ties, -1.0) if ties else np.zeros(3)))
        if lines.done:
            break
    return 0.0


def sleeve_off(method, person, change, robot, arm):
    """The task's own episode, with another way to take the sleeve off."""
    v, script, true_line, true_rings, true_toward = numbers('sleeve off', method, change), off.undress, off.arm_line, off.rings, off.toward
    ideal = []

    def undress(u, t, go, **kw):
        if method == 'nothing':
            t.phase = 'pull'
            for _ in range(off.STEPS):
                go(np.zeros(u.action_robot_len, np.float32))
            return 0.0
        if method in ('fixed', 'follows', 'gives way'):
            return pull_off(u, t, go, person, v, method)
        wrong = error_of(person) if method == 'script' else np.zeros(3)
        off.rings = lambda u: _true(true_rings, u)                      # what is counted goes by the real arm
        off.arm_line = lambda u: tuple(x + wrong for x in true_line(u))
        if method == 'ideal':
            ideal.append(IdealHand(u))
            off.toward = lambda u, t, goal: ideal[0].toward(goal)
        return script(u, t, go, **kw)

    def _true(f, *a):
        told, off.arm_line = off.arm_line, true_line
        try:
            return f(*a)
        finally:
            off.arm_line = told
    off.undress = undress
    try:
        r = off.episode((robot, 'nominal', arm, OFF_SCRIPT, person))
    finally:
        off.undress, off.arm_line, off.rings, off.toward = script, true_line, true_rings, true_toward
        for h in ideal:
            h.restore()
    if r['error'] and 'off_n' not in r:
        return dict(scene='%s, %s' % (robot, arm), error=r['error'], good=0, done=0, peak_n=99.0)
    return dict(scene='%s, %s' % (robot, arm), error=r['error'], good=int(off.good(r)), done=int(int(r['rings_left']) == 0), counts=int(off.was_on(r)), peak_n=r['off_n'], cloth_n=r['off_cloth_n'], robot_n=r['off_robot_n'], place=r['rings_left'],
                steps=r['off_steps'], before_n=r['before_n'], on_n=r['moved_n'])
