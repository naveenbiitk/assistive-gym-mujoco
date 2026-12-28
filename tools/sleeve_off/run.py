"""A robot takes one sleeve off a sitting person (card 339).

Before: our own script puts the sleeve on, the robot lets go and goes back to where it started, the person moves the arm. The shoulder end
stays where it is on the upper arm, as if the rest of the garment held it; a loose sleeve would slide down to the elbow. Then the task
begins: the robot takes an edge of the sleeve, pulls the sleeve off and is judged by whether the arm is out and by the force meanwhile.

    python -m tools.sleeve_off.run --people 185100-185139 --arms same,low --ways 'top;cuff' --workers 4 --out rows.csv
    python -m tools.sleeve_off.run --summarize rows.csv
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                                                            # noqa: E402
import numpy as np                                                                                       # noqa: E402

from tools.dressing_path.run import CONDS, ROBOTS                                                        # noqa: E402

FIELDS = ('robot', 'cond', 'arm', 'way', 'person', 'on_up', 'on_n', 'on_steps', 'bend', 'raised', 'moved_n', 'before_n', 'up_moved', 'rings_on', 'rings_left', 'least_left', 'off_n', 'off_cloth_n', 'off_robot_n', 'off_steps', 'miss', 'down_n', 'reach_n', 'pull_n', 'seconds', 'error')
WATCHED = ('stand_n', 'lowered_n', 'stand_room', 'stand_moved', 'stand_way', 'stand_after', 'touch', 'near_cm', 'near_hand_cm', 'held', 'tight', 'gave_up', 'not_begun', 'room_first', 'room_now', 'lifted', 'width')      # what the robot pressed before it moved and while the arm came down, its base's room and move (card 441); where it pressed most, and what the watcher did (card 426)
ON = 'ML up fit'                                                        # the script that puts it on (card 317)
WAYS = {
    'top': dict(edge='top'),                                            # take the shoulder end and pull it back the way the sleeve went on
    'ours': dict(edge='cuff', speed=0.5, first_down=True, room=0.06, high=0.03, pinch='tremor'),      # shoulder end down to the elbow, then the cuff: with the whole hand, or as between two finger tips when the arm trembles; the arm's links keep away from the person
    'cuff': dict(edge='cuff'),                                          # take the cuff's edge and pull it along the forearm and off the hand
}
ARMS = {                                                                # what the person does with the arm between putting on and taking off, degrees
    'same': {},
    'bent': dict(elbow=-30),
    'low': dict(shoulder_x=25),
    'bent and low': dict(elbow=-30, shoulder_x=25),
}
STEPS = 240                                                             # most steps for pulling, 0.1 s each
TREMBLES = 0.01                                                         # m: an arm trembles when the wrist moves by more than this within 1.5 s; here 17 to 48 mm with tremor, 0 without


def way_of(name):
    """'cuff' or a change of it: 'cuff|speed=0.8'."""
    import ast
    base, *more = name.split('|')
    return dict(WAYS[base], **{k: ast.literal_eval(v) for k, v in (m.split('=') for m in more)})


def arm_line(u):
    from assistive_mujoco.envs.human_params import human_params
    s, e, w = (u.sim.data.xpos[i].copy() for i in (u.shoulder_id, u.elbow_id, u.wrist_id))
    return s, e, w, w + (w - e) / np.linalg.norm(w - e) * 2 * human_params(u.gender).hand_radius


def told_line(u):
    """The arm's line as the robot is told it: every point wrong by the same way (way ``wrong=0.02``: 2 cm in a random direction, as in the other tasks of card 389)."""
    wrong = u.__dict__.get('told_wrong')
    return arm_line(u) if wrong is None else tuple(x + wrong for x in arm_line(u))


def rings(u):
    """How many of the sleeve's rings still have the arm in them. This is what is counted; a method asks ``seems_on``."""
    return _on(u, arm_line(u))


def seems_on(u):
    """The same as the robot sees it, with the arm where it is told the arm is (card 414)."""
    return _on(u, told_line(u))


def _on(u, line):
    from tools.dressing_path.ring import through
    s, line = u.sleeve, np.array(line)
    p = s.positions().reshape(-1, 3)
    return sum(bool(through(p[k * s.N_AROUND:(k + 1) * s.N_AROUND], line)[1]) for k in range(s.N_ALONG))


def line_of(t, arm, phase, past, lift, u):
    """Where PathTeacher wants the middle of the sleeve: phase 0 at the hand, 1 at the elbow's corner, 2 at the shoulder."""
    from assistive_mujoco.envs.human_params import human_params
    from tools.dressing_path.teacher import PATHS, bend, raised
    from tools.rl_teachers import _unit
    b, r = bend(*arm), raised(*arm[:2])
    away = 1.0 - (float(np.interp(b, t.ramp, (0, 1))) * float(np.interp(r, t.low, (0, 1))) if t.fit else 0.0)
    shoulder, elbow, wrist = (x + away * t.margin for x in arm)
    s, w = max(float(np.interp(b, t.ramp, (0, 1))), float(np.interp(r, t.low, (1, 0)))), PATHS['wide slow']
    along, high = _unit(wrist - elbow), np.array([0, 0, s * w['lift'] + lift])
    hand = wrist + (2.0 * human_params(u.gender).hand_radius + t.lead) * along
    corner = elbow - (s * w['past'] + past) * along + high
    return hand + (corner - hand) * phase if phase <= 1 else corner + (shoulder + high - corner) * (phase - 1) * t.pull


def move_arm(u, delta, share):
    """The person's arm joints go to ``share`` (0 to 1) of the change ``delta`` (degrees) from where the task holds them."""
    h = u.human
    h.target_angles = h.before + share * np.radians([delta.get(j.replace('j_left_', ''), 0.0) for j in h.live_joints])
    m = u.sim.model
    lo, hi = m.jnt_range[h.joint_ids].T
    u.sim.data.ctrl[h.actuators] = np.where(m.jnt_limited[h.joint_ids], np.clip(h.target_angles, lo, hi), h.target_angles)


def toward(u, t, goal):
    """The action that takes the hand to ``goal``."""
    if t.mobile:
        return t.stretch.action_toward(goal)
    from tools.rl_teachers import _damped_pos_ik
    d = u.sim.data
    mujoco.mj_jacSite(u.sim.model, d, t.jpos, t.jrot, u.ee_site)
    J, scale = t.jpos[:, u.robot_dofadr], u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale()
    act = _damped_pos_ik(J, 2.5 * (goal - d.site_xpos[u.ee_site]), scale)
    if getattr(t, 'room', None):                                        # the links go aside with the movement that leaves the hand where it is
        from tools.dressing_path.aside import aside
        act = aside(u, act, J, scale, t.room, float(np.linalg.norm(goal - d.site_xpos[u.ee_site])), t.gain)
    if getattr(t, 'slow', None):
        from tools.dressing_path.damper import damped
        act = damped(u, act, J, t.slow, limits=getattr(t, 'limits', False))
    return np.asarray(act, np.float32)


class Walk:
    """Moves the hand along a list of points, a given distance per step."""

    def __init__(self, u, teacher, pts, speed=1.0, step=0.012, feel=None, back=0.0, soft=0, least=0.1):
        self.u, self.t, self.miss, self.least = u, teacher, 1.0, least
        teacher.walk = self                                             # for who watches it (card 426)
        pts = np.array([u.sim.data.site_xpos[u.ee_site].copy(), *pts])
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        keep = np.concatenate([[True], np.diff(far) > 1e-9])
        self.pts, self.far, self.at, self.step, self.feel = pts[keep], far[keep], 0.0, step * speed, feel
        self.soft, self.steps = soft, 0                                 # it takes so many steps to come to its speed (card 472)
        self.back = back                                                # above ``feel`` N it goes back, at most this share of its speed

    def action(self):
        goal = np.array([np.interp(self.at, self.far, self.pts[:, k]) for k in range(3)])
        self.miss = float(np.linalg.norm(goal - self.u.sim.data.site_xpos[self.u.ee_site]))
        if self.miss < 0.06:                                            # it waits when the arm cannot follow
            slower = 1.0 if self.feel is None else float(np.clip(2 - 2 * self.u.sleeve.pull() / self.feel, -self.back or self.least, 1))      # from half of ``feel`` N on slower, at ``feel`` a tenth, or ``least`` (0: it stands still, card 524)
            self.steps += 1
            if self.soft:
                slower *= min(1.0, self.steps / self.soft)
            self.at = float(np.clip(self.at + self.step * slower, 0, self.far[-1]))
        return toward(self.u, self.t, goal)

    @property
    def done(self):
        return self.at >= self.far[-1] and self.miss < 0.03


def rest(walk, go, steps=8):
    """The hand comes to rest before it closes, or it presses the fabric it takes onto the arm."""
    before = None
    for _ in range(steps):
        go(walk.action())
        now = walk.u.sim.data.site_xpos[walk.u.ee_site].copy()
        if before is not None and np.linalg.norm(now - before) < 0.001:
            break
        before = now


def shakes_by(seen, t):
    """Whether elbow or wrist moved while the hand came: by more than ``TREMBLES`` along one axis, or, with ``t.sees`` (m), by more than that in space. Some trembling arms swing 1.4 cm and less than 1 cm along each axis:
    the hand then closed without waiting, and the next swing pressed 14 N (card 472). Returns elbow or wrist, wrist."""
    swing = np.ptp(np.array(seen[-15:]), axis=0).reshape(2, 3)
    far = np.linalg.norm(swing, axis=1) > t.sees if getattr(t, 'sees', None) else swing.max(1) > TREMBLES
    return bool(far.any()), bool(far[1])


def wait_for_the_arm(u, go, walk, point, look=6, close=0.004):
    """Watches the trembling arm and the edge it is about to take (number ``point``) for ``look`` steps. The best moment to close the hand is the one at which the
    held edge stays clear of the arm in all the places the arm has been seen at (else the next swing drives the arm into the hand); it waits for the next such moment, the arm within ``close`` m of it."""
    def far(p, arm):
        s, e, w = arm
        d = []
        for a, b in ((e, w), (e, s)):
            d.append(np.linalg.norm(p - a - np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1) * (b - a)))
        return min(d)

    seen = []
    for _ in range(look):
        go(walk.action())
        seen.append((u.sleeve.positions()[point].copy(), told_line(u)[:3]))
    best = seen[int(np.argmax([min(far(p, arm) for _, arm in seen) for p, _ in seen]))][1]
    for _ in range(look):
        if max(np.linalg.norm(a - b) for a, b in zip(told_line(u)[1:3], best[1:])) < close:
            break
        go(walk.action())


def push_down(u, t, go, over, above, speed, out=1.0, until=0.15, pinch=False, moment=False, grips=None, ends=None):
    """The hand takes the sleeve's shoulder end at its top and brings it down along the upper arm to just above the elbow. ``ends``: (N, share, times): it goes slower from half of so many N on, back above them, and lets go
    when it has felt more in so many of the last four steps (card 472)."""
    ee = lambda: u.sim.data.site_xpos[u.ee_site].copy()                                                  # noqa: E731
    s, e, w, tip = told_line(u)
    line = np.array([line_of(t, (s, e, w), g, 0, 0, u) for g in np.linspace(0, 1.9, 77)]) + t.offset
    base = u.robot_base_frame()[0] - s
    points = u.sleeve.points('top', (*(out * base[:2] / np.linalg.norm(base[:2])), 1), pinch)      # the top, more on the robot's side than on the body's
    goal = u.sleeve.positions()[points[len(points) // 2]] + [0, 0, above]
    near = int(np.argmin(np.linalg.norm(line - goal, axis=1)))
    walk, seen = Walk(u, t, [*(line[:near + 1:4] + [0, 0, over]), goal + [0, 0, over], goal]), []
    for _ in range(150):
        go(walk.action())
        seen.append(np.concatenate(told_line(u)[1:3]))
        if walk.done:
            break
    rest(walk, go)
    if moment and shakes_by(seen, t)[0]:                                # this grip too closes at the right moment of the swing (card 354)
        wait_for_the_arm(u, go, walk, points[len(points) // 2])
    u.sleeve.release()
    held = u.sleeve.within(points, ee() - [0, 0, above], grips) if grips else points
    u.sleeve.hold(held, ee())
    points = held or points
    top = u.sleeve.positions()[points[len(points) // 2]]
    down = max(0.0, float((top - e) @ (s - e)) / float((s - e) @ (s - e)) - until) * (e - s)
    walk, felt = Walk(u, t, [ee() + down], speed, soft=getattr(t, 'soft', 0), **(dict(feel=ends[0], back=ends[1]) if ends else {})), []
    for _ in range(80):
        go(walk.action())
        felt.append(u.sleeve.pull())
        if walk.done or ends and sum(x > ends[0] for x in felt[-4:]) >= ends[2]:
            break
    u.sleeve.let_go()
    walk = Walk(u, t, [ee() + [0, 0, over]])
    for _ in range(15):
        go(walk.action())


def round_the_elbow(u, t, go, over, above, behind=0.5, drop=0.08, ahead=0.05, speed=0.5, feel=None, back=0.0, past=-0.02, grips=None, edge='cuff', loop=None, off=0.0, quit=None, enough=None):
    """The hand takes the cuff at its side away from the trunk, a little behind, and brings it straight on along the upper arm until it is ``drop`` past the elbow,
    then ``ahead`` along the forearm, and lets go. Else the cuff's back side stays hooked behind the elbow while its top is pulled along the forearm. Nothing to do if the
    back side is already past the elbow (``past``, m along the upper arm). ``edge='top'``: the same with the shoulder end, which then pushes the whole sleeve round the elbow, slack, onto the forearm (card 454).
    ``loop`` (m): the hand stays so near that the held edge keeps this much slack round the elbow's inside (``slack``): a loop that is pulled tight wedges itself between upper arm and forearm (card 524).
    ``off`` (m): the hand first takes the held edge so far away from the arm, then goes down: else it drags the edge over the elbow's side (card 524).
    ``quit`` (N): the hand lets go when it feels more; ``feel`` alone only makes it slower, and a slow hand that goes on pulled with up to 38 N (card 524).
    ``enough``: nothing to do either when at most so many of the cuff's points are still on the upper arm's side of the elbow; ``times`` in ``undress``'s ``heel``: it looks again and goes again, at most so often (card 524)."""
    ee = lambda: u.sim.data.site_xpos[u.ee_site].copy()                                                  # noqa: E731
    s, e, w, tip = told_line(u)
    ua, along = (s - e) / np.linalg.norm(s - e), (tip - e) / np.linalg.norm(tip - e)
    cuff = (u.sleeve.positions()[-u.sleeve.N_AROUND:] if edge == 'cuff' else u.sleeve.positions()[:u.sleeve.N_AROUND]) - e
    front = along - (along @ ua) * ua                                    # in the plane of the arm, square to the upper arm: the elbow's inside
    front = front / np.linalg.norm(front)
    if edge == 'cuff' and cuff[int(np.argmin(cuff @ front))] @ ua < past and (cuff @ along).min() > -0.03:
        return
    if enough is not None and np.sum(cuff @ (along - ua) < 0) <= enough:
        return
    outer = np.cross(ua, along)
    outer *= np.sign(outer @ (s - u.sim.data.body('human/chest').xpos)) / np.linalg.norm(outer)
    side = outer - behind * front
    side = side / np.linalg.norm(side)
    points = u.sleeve.points(edge, side)
    held = lambda: u.sleeve.positions()[points[len(points) // 2]]                                        # noqa: E731
    goal = held() + above * side
    line = np.array([line_of(t, (s, e, w), g, 0, 0, u) for g in np.linspace(0, 1.9, 77)]) + t.offset
    near = int(np.argmin(np.linalg.norm(line - goal, axis=1)))
    walk = Walk(u, t, [*(line[:near + 1:4] + [0, 0, over] + over * outer), goal + over * outer, goal])
    for _ in range(150):
        go(walk.action())
        if walk.done:
            break
    rest(walk, go)
    u.sleeve.release()
    u.sleeve.hold(u.sleeve.within(points, ee() - above * side, grips) if grips else points, ee())      # as in ``undress`` (card 414)
    if loop is not None:
        drop = slack(u, held() + off * side, e, ua, along, drop, edge, loop)
    down, away = -max(0.0, float((held() + off * side - e) @ ua) + drop) * ua, ee() + off * side
    walk = Walk(u, t, [away, away + down, away + down + ahead * along], speed, feel=feel, back=back, soft=getattr(t, 'soft', 0))
    for _ in range(120):
        go(walk.action())
        if walk.done or quit and u.sleeve.pull() > quit:
            break
    u.sleeve.let_go()
    walk = Walk(u, t, [ee() + over * outer, ee() + over * outer + [0, 0, 2 * over]])
    for _ in range(25):
        go(walk.action())
        if walk.done:
            break


def crook(e, ua, along, r=0.045):
    """The elbow's inside, where upper arm and forearm meet: the further the elbow is bent, the further from its middle."""
    half = np.arccos(np.clip(ua @ along, -1, 1)) / 2
    return e + r / np.sin(half) * (ua + along) / np.linalg.norm(ua + along)


def slack(u, held, e, ua, along, drop, edge, loop):
    """How far past the elbow the held point may go down the upper arm's line, at most ``drop``, with ``loop`` m left between it and the elbow's inside until the edge is a tight band round both (half the edge's length)."""
    s = u.sleeve
    reach = s.N_AROUND * (s.CUFF_RADIUS if edge == 'cuff' else s.BASE_RADIUS) * np.sin(np.pi / s.N_AROUND) - loop
    inside, there = crook(e, ua, along), held - (held - e) @ ua * ua
    fits = [x for x in np.arange(0.0, drop + 1e-9, 0.005) if np.linalg.norm(there - x * ua - inside) <= reach]
    return max(fits, default=0.0)


def took(u, *why):
    """Notes why the hand took the sleeve again (cards 432, 454, 463); it stands in the row."""
    u.__dict__.setdefault('took', []).append(why)


def slow_pull(u, t, go, over=0.138, high=0.2767, speed=0.447, feel=5.0, back=0.5, ahead=0.04, above=0.07, turn=0.7, beyond=0.32, grips=0.05, steps=600, more=0.0, after=300):
    """One grip of the simple controller (tools/classic/sleeves.py ``pull_off``, its numbers for both skins): the hand takes the cuff at its top and goes slowly (``speed``, share of 0.12 m/s) in one straight line to a place ``high`` (m)
    above the finger tips, then on past them. The cuff is lifted off the elbow instead of dragged along the forearm. ``feel``, ``back``: from half of ``feel`` N on it goes slower, above ``feel`` back again, so that it holds that force while the cloth creeps along (card 463). It looks whether the arm is out, as ``undress`` does. ``more``: after ``after`` steps of 0.1 s with the sleeve still on, ``feel`` grows by so many N in every
    10 s, by at most 4 N: some sleeves do not come at 5 N.
    Returns how far it was behind its goal, and whether the arm is out."""
    ee = lambda: u.sim.data.site_xpos[u.ee_site].copy()                                                  # noqa: E731
    s, e, w, tip = told_line(u)
    along = (tip - e) / np.linalg.norm(tip - e)
    away, up = ahead * along + [0, 0, above], np.array([0, 0, over])
    points = u.sleeve.points('cuff', (0, 0, 1))
    place = u.sleeve.positions()[points[1]] + away
    t.phase = 'reach'
    walk, seen = Walk(u, t, [tip + away + up, place + up, place]), []
    for _ in range(150):
        go(walk.action())
        seen.append(np.concatenate(told_line(u)[1:3]))
        if walk.done:
            break
    rest(walk, go)
    if shakes_by(seen, t)[0]:                                           # as in ``undress`` (cards 348 and 354)
        wait_for_the_arm(u, go, walk, points[1])
        points = points[1:2]
    u.sleeve.release()
    u.sleeve.hold(u.sleeve.within(points, ee() - away, grips), ee())
    base = u.robot_base_frame()[0] - tip
    out = along + turn * np.array([base[0], base[1], 0]) / np.linalg.norm(base[:2])
    end = tip + away + [0, 0, high]
    out = beyond * out / np.linalg.norm(out)
    walk, clear, empty, stands, lifts = Walk(u, t, [end, end + out], speed, feel=feel, back=back, soft=getattr(t, 'soft', 0)), 0, 0, 0, True
    t.phase = 'pull'
    for k in range(steps):
        before, walk.feel = walk.at, feel + float(np.clip(more * (k - after) / 100, 0, 4))
        go(walk.action())
        stands = stands + 1 if walk.at <= before and u.sleeve.pull() < feel / 2 else 0
        if stands >= 10 and lifts:                                      # the robot does not reach so high, and it is not the cloth that holds it: from here straight on past the finger tips
            walk, lifts = Walk(u, t, [ee() + out], speed, feel=feel, back=back), False
        clear = clear + 1 if seems_on(u) == 0 else 0
        empty = empty + 1 if u.sleeve.pull() < 0.05 else 0
        if walk.done or clear == 0 and empty >= 10:                      # not as soon as it sees the arm out: it is told the arm 2 cm wrong, and the last rings can still hang on the hand
            break
    return walk.miss, clear > 0


def undress(u, t, go, edge='cuff', side=(0, 0, 1), ahead=0.04, above=0.07, over=0.06, speed=1.0, past=0.0, lift=0.0, up=0.0, turn=0.7, beyond=0.32, feel=None, wait=0, first_down=False, out=1.0, until=0.15, room=None, high=0.0, pinch=False, gain=4.0, gentle=None, moment=False, around=0.0, grips=None, heel=None, stuck=None, tail=None, retry=0, most=None, late=None, soon=(), failed=0, limits=False, sees=None, soft=0, ends=None, first=None, up_there=False, then=None, still=False, straight=None, stop=None):
    """From the hand's start to the arm out of the sleeve. The hand comes along the arm from the front, ``over`` higher than the dressing
    path, goes down to the edge, takes it, and pulls, the cuff ``high`` over the fingers so that it does not catch; past the finger tips it turns towards the robot (``turn``), where it can reach further.
    ``grips``: the hand closes on the edge's nearest piece within this distance of the place between its fingers (m), or on nothing; None: it holds the piece it went for, however far it is (card 414).
    ``stuck``: (N, {numbers of ``round_the_elbow``}): when the hand feels more pull than this for 3 steps with the sleeve's last quarter not past the elbow yet, it lets go, brings the cuff's back side round the elbow and
    takes the cuff again. On moist skin the cloth sticks there; nobody tells the robot which skin it is (card 432).
    ``tail``: (N, {numbers of ``round_the_elbow``}[, times]): the same with the shoulder end: when the hand feels more than this while part of the sleeve is still round the elbow, it brings the shoulder end round the elbow and
    takes the cuff again. The cuff's pull stretches the sleeve tight over the elbow; the shoulder end pushes it over, slack (card 454).
    ``retry``: so many times it takes the cuff again when the pull ends with the sleeve still on: the hand came to the end of its way, stood still for 2 s, or feels nothing in its fingers for 1 s, or more than ``most`` (N) (card 454).
    ``late``: (n, {numbers of ``slow_pull``}, times): after ``n`` grips that ended like that (``failed``) one long, slow pull that lifts the cuff instead, at most so many times. ``soon``: 'stuck' and 'tail' name the signs of a sleeve
    that sticks after which that pull comes at once, in place of the way round the elbow that they stand for (card 463).
    Card 472, against single hard presses: ``limits``: the slow-down rule knows the joints' limits (``damped``); ``sees`` (m): what counts as a trembling arm (``shakes_by``); ``soft``: the pulls take so many steps to come to their speed;
    ``ends``: when the first move ends (``push_down``).
    ``first`` (degrees, {numbers of ``round_the_elbow``}, {changed numbers of ``tail``'s}[, its times]): an elbow that is bent further goes round at once, before the cuff is pulled at all, and by these numbers instead of ``stuck``'s; every other elbow as before. With ``up_there``
    even before the shoulder end is brought down, so that no slack cloth lies in the elbow's inside where a trembling arm closes on it. ``then``: the other numbers that change for such an elbow, also when the hand takes the cuff again:
    ``still``: the pulling hand stands still at ``feel`` N instead of going on at a tenth of its speed; ``straight`` (m): once the cuff's middle is so far along the forearm it is taken at its top and pulled along the forearm, not across it;
    ``stop`` (N): the last grip lets go too when it feels more, and the hand gives up.
    Returns how far it was behind its goal at the end."""
    again = dict(edge=edge, side=side, ahead=ahead, above=above, over=over, speed=speed, past=past, lift=lift, up=up, turn=turn, beyond=beyond, feel=feel, out=out, until=until, room=room, high=high, pinch=pinch, gain=gain, gentle=gentle, moment=moment, around=around, grips=grips, tail=tail, retry=retry, most=most, late=late, soon=soon, failed=failed, limits=limits, sees=sees, soft=soft)
    ee = lambda: u.sim.data.site_xpos[u.ee_site].copy()                                                  # noqa: E731
    t.room, t.gain, t.limits, t.sees, t.soft = room, gain, limits, sees, soft
    s, e, w, tip = told_line(u)
    along = (tip - e) / np.linalg.norm(tip - e)
    if late and failed >= late[0]:
        for _ in range(late[2]):
            miss, out_of_it = slow_pull(u, t, go, **late[1])
            took(u, 'slow', out_of_it)
            if out_of_it:
                break
            u.sleeve.let_go()
        return miss
    bent = first is not None and first_down and np.degrees(np.arccos(np.clip(-(s - e) @ along / np.linalg.norm(s - e), -1, 1))) > first[0]
    if first_down and not (bent and up_there):                          # take the shoulder end down to the elbow, let go, and only then go for the cuff
        push_down(u, t, go, over, above, speed, out, until, pinch == 'both', moment == 'both', grips, ends)
    if bent:
        heel, stuck, tail = first[1], stuck and (stuck[0], first[1]), tail and (tail[0], dict(tail[1], **first[2]), first[3] if len(first) > 3 else 1)
        again.update(tail=tail, **(then or {}))
        still, straight, stop, retry = again.get('still', still), again.get('straight', straight), again.get('stop', stop), again['retry']
    if heel:                                                            # then bring the cuff's back side down past the tip of the elbow (card 418)
        heel = dict(heel)
        for _ in range(heel.pop('times', 1)):
            round_the_elbow(u, t, go, over, above, grips=grips, **heel)
    outer = np.array([0, 0, 1.0])
    ua = (s - e) / np.linalg.norm(s - e)
    if side == 'outer':                                                 # the cuff's side away from the trunk, across the plane of the arm, if its underside is not past the elbow yet; else its top (card 354)
        cuff = u.sleeve.positions()[-u.sleeve.N_AROUND:]
        side = (0, 0, 1)
        if along @ ua > 0.3 and ((cuff - e) @ ua).min() > -0.06 and not (straight is not None and ((cuff - e) @ along).mean() > straight):
            outer = np.cross(ua, along)
            wrong = u.__dict__.get('told_wrong')
            outer *= np.sign(outer @ (s - u.sim.data.body('human/chest').xpos - (0 if wrong is None else wrong))) / np.linalg.norm(outer)      # the chest is where it is told too
            side = outer
        else:
            around = 0.0
    points = u.sleeve.points(edge, side, pinch is True)
    away = ahead * along + above * outer                                # the hand is over the fabric it holds and a little towards the person's hand
    line = np.array([line_of(t, (s, e, w), g, past, lift, u) for g in np.linspace(0, 1.9, 77)]) + t.offset
    goal = u.sleeve.positions()[points[len(points) // 2]] + away
    near = int(np.argmin(np.linalg.norm(line - goal, axis=1)))
    walk = Walk(u, t, [*(line[:near + 1:4] + [0, 0, over]), goal + over * outer, goal])
    seen, back = [], 0.0
    t.phase = 'reach'
    for _ in range(150):
        go(walk.action())
        seen.append(np.concatenate(told_line(u)[1:3]))
        if walk.done:
            break
    rest(walk, go)
    either, wrist = shakes_by(seen, t)
    shakes = wrist or moment and either                                 # with ``moment`` it also sees an elbow that swings while the wrist stays
    if moment and shakes:                                               # it closes the hand at the right moment of the swing: else the next swing drives the arm into the held edge (card 348)
        wait_for_the_arm(u, go, walk, points[len(points) // 2])
    if pinch == 'tremor' and shakes:      # it sees the wrist move: only one point, as between two finger tips
        points = points[1:2]
        if gentle:                                                      # and then it pulls more gently (card 348)
            speed, feel, back = gentle
    u.sleeve.release()                                                  # the garment lets go of the shoulder end
    u.sleeve.hold(u.sleeve.within(points, ee() - away, grips) if grips else points, ee())
    held_at = ee()
    for _ in range(wait):                                               # the loose shoulder end slides down by itself
        go(toward(u, t, held_at))
    base = u.robot_base_frame()[0] - tip
    away = along + turn * np.array([base[0], base[1], 0]) / np.linalg.norm(base[:2])
    away = away / np.linalg.norm(away) * beyond + [0, 0, up]
    if edge == 'top':
        pts = np.array([*line[near::-4], line[0]]) + ee() - line[near]      # the edge it holds goes back along the line
    else:                                                               # the cuff's middle goes round the elbow if it is still above it, then along the forearm
        c = u.sleeve.positions()[-u.sleeve.N_AROUND:].mean(axis=0)
        above_elbow = np.linalg.norm(c - s) < np.linalg.norm(e - s) and (c - e) @ along < 0
        pts = ([e - past * along + [0, 0, lift] + ee() - c] if above_elbow else []) + ([w - 0.05 * along + ee() - c] if high and (c - w) @ along < -0.05 else []) + [tip + [0, 0, high] + ee() - c]
    if around:                                                          # first straight away from the upper arm, so that the cuff's underside comes round the elbow; along the forearm alone it slides up a strongly bent arm
        off = along - (along @ ua) * ua
        pts = [ee() + around * off / np.linalg.norm(off), *pts]
    walk, clear = Walk(u, t, [*pts, pts[-1] + away], speed, feel=feel, back=back, soft=soft, least=0.0 if still else 0.1), 0
    def let_go():
        u.sleeve.let_go()
        t.phase = 'down'
        back = Walk(u, t, [ee() + over * outer, ee() + over * outer + [0, 0, over]])
        for _ in range(20):
            go(back.action())
            if back.done:
                break

    t.phase, tight, hard, empty, stands, at = 'pull', 0, 0, 0, 0, -1.0
    for k in range(STEPS):
        go(walk.action())
        if stuck:
            tight = tight + 1 if u.sleeve.pull() > stuck[0] else 0
            s, e, w, tip = told_line(u)
            if tight >= 3 and ((u.sleeve.positions()[-3 * u.sleeve.N_AROUND:] - e) @ (tip - e)).min() < 0:      # the last three rings: past the elbow it is only the way off the forearm
                took(u, 'stuck', k, round(u.sleeve.pull(), 1))
                let_go()
                if late and 'stuck' in soon:
                    return undress(u, t, go, **dict(again, failed=late[0]))
                return undress(u, t, go, **again, heel=stuck[1])
        if tail:
            hard = hard + 1 if u.sleeve.pull() > tail[0] else 0
            s, e, w, tip = told_line(u)
            if hard >= 3 and ((u.sleeve.positions()[:u.sleeve.N_AROUND] - e) @ (along - ua)).min() < 0:      # part of the shoulder end is still on the upper arm's side of the elbow, however far it is bent
                took(u, 'tail', k, round(u.sleeve.pull(), 1))
                let_go()
                if late and 'tail' in soon:
                    return undress(u, t, go, **dict(again, failed=late[0]))
                round_the_elbow(u, t, go, over, above, grips=grips, edge='top', **tail[1])
                left = tail[2] - 1 if len(tail) > 2 else 0
                return undress(u, t, go, **dict(again, tail=(tail[0], tail[1], left) if left > 0 else None))
        clear = clear + 1 if seems_on(u) == 0 else 0                    # it sees that the arm is out of the sleeve, and goes on for a second
        if retry:
            empty, stands, at = empty + 1 if u.sleeve.pull() < 0.05 else 0, stands + 1 if walk.at <= at else 0, max(at, walk.at)
            if clear == 0 and (walk.done or empty >= 10 or stands >= 20 or k == STEPS - 1 or most and u.sleeve.pull() > most):
                took(u, 'retry', k, round(u.sleeve.pull(), 1), 'end' if walk.done else 'empty' if empty >= 10 else 'stands' if stands >= 20 else 'steps' if k == STEPS - 1 else 'most')
                let_go()
                return undress(u, t, go, **dict(again, retry=retry - 1, failed=failed + 1))
        elif stop and u.sleeve.pull() > stop and clear == 0:
            took(u, 'gives up', k, round(u.sleeve.pull(), 1))
            let_go()
            break
        if walk.done or clear > 10:
            break
    return walk.miss


_SCENES = {}


def scene(robot, cond):
    from tools.generalization import variants
    from tools.sleeve_off.grip import TwoGripSleeve
    if (robot, cond) not in _SCENES:
        base = variants.variant_class('assistive_mujoco/Dressing%s-v0' % robot, *CONDS[cond][1:])
        _SCENES[robot, cond] = type(base.__name__ + '_two_grips', (base,), dict(sleeve_class=TwoGripSleeve, __module__=__name__))()
    return _SCENES[robot, cond]


def put_on(u, person, watch=None):
    """The scene at its start and the sleeve on the arm. Returns the teacher whose path the hand uses later, where the hand went, the largest force and the last step's number."""
    from tools.dressing_path.teacher import PATHS, PathTeacher, up_the_arm
    u.stand.start(lambda: u.reset(seed=person)) if getattr(u, 'stand', None) else u.reset(seed=person)
    u.human.before = np.array(u.human.target_angles, float)
    teacher, trail, peak = PathTeacher(u, **PATHS[ON]), [], 0.0
    teacher.thread, teacher.room = 0.08, 0.06                           # cards 343 and 342
    for k in range(200):
        _, _, _, _, info = u.step(np.clip(teacher.action(), -1, 1))
        trail.append(u.sim.data.site_xpos[u.ee_site].copy())
        peak = max(peak, info['total_force_on_human_newtons'])
        if watch:
            watch(u)
        if up_the_arm(u.sleeve_state) >= teacher.up:
            break
    return teacher, trail, peak, k


def ready(u, arm, person, row, watch=None):
    """From the scene's start to where the taking off begins: the sleeve goes on, the robot goes back, the person moves the arm. Returns the teacher; what happened stands in ``row``."""
    from tools.dressing_path.ring import ring_up
    from tools.dressing_path.teacher import bend, raised
    from tools.sleeve_off.stand import Clear
    if getattr(u, 'stand', None):                                       # where the last person's robot stood
        u.stand.back()
    u.stand = Clear(u, ARMS[arm], person, row)
    teacher, trail, peak, k = put_on(u, person, watch)
    row.update(on_up=round(ring_up(u)[0], 3), on_n=round(peak, 2), on_steps=k + 1)
    u.sleeve.held_by_garment(lambda: (lambda s, e, *_: (e + 0.65 * (s - e), (s - e) / np.linalg.norm(s - e)))(*arm_line(u)))
    home, peak, own = Walk(u, teacher, trail[::-1]), 0.0, 0.0
    for k in range(200):                                            # back to the start; then the arm moves: 3 s, and at least 2 s of rest
        walked = home.done and k > 20
        if not walked:
            begin = k + 1
        move_arm(u, u.stand.delta, 0.5 - 0.5 * np.cos(np.pi * np.clip((k - begin) / 30, 0, 1)))
        _, _, _, _, info = u.step(np.clip(home.action(), -1, 1))
        peak = max(peak, info['total_force_on_human_newtons'])
        own = max(own, info['largest_forces_newtons'][2]) if walked else 0.0
        if watch:
            watch(u)
        if walked and k - begin >= 50:
            break
    s, e, w, _ = arm_line(u)
    row.update(bend=round(bend(s, e, w)), raised=round(raised(s, e)), moved_n=round(peak, 2), up_moved=round(ring_up(u)[0], 3), rings_on=rings(u), lowered_n=round(float(own), 2))
    row.update(before_n=round(info['total_force_on_human_newtons'], 2))      # what the garment presses before the robot comes
    if u.sleeve.CUFF_RADIUS != 0.075:                                   # card 522
        row['width'] = round(u.sleeve.CUFF_RADIUS / 0.075, 2)
    return teacher


def episode(job, watch=None):
    robot, cond, arm, way, person = job
    t0, row, u = time.time(), dict(robot=robot, cond=cond, arm=arm, way=way, person=person, error=''), None
    try:
        u = scene(robot, cond)
        u.told_wrong = None                                             # nothing is wrong while the sleeve is put on: that belongs to the scene
        if getattr(u.sleeve, 'top_eq', None):                           # undo what the last person left behind
            u.sleeve.hold_again()
        teacher = ready(u, arm, person, row, watch)
        most, least, steps, part = np.zeros(3), 9, 0, dict(down=0.0, reach=0.0, pull=0.0)
        teacher.phase, hardest = 'down', 0.0

        def go(action):
            nonlocal most, least, steps, hardest
            _, _, _, _, info = u.step(np.clip(action, -1, 1))
            if u.robot_force_newtons > hardest:                          # as it is at the end of the control step
                hardest, m, (g, h, _, _) = u.robot_force_newtons, u.sim.model, max(u.sim.contacts(u.robot_geoms, u.human_geoms), key=lambda x: x[3])
                row['touch'] = ' on '.join(m.body(m.geom_bodyid[x]).name.split('/')[-1] for x in (g, h)) + ', ' + teacher.phase
            most, steps = np.maximum(most, info['largest_forces_newtons']), steps + 1
            part[teacher.phase] = max(part[teacher.phase], info['largest_forces_newtons'][0])
            if watch:
                watch(u)
            least = min(least, rings(u))

        taking = way_of(way)
        off, z = taking.pop('wrong', 0.0), np.random.default_rng([341, person]).normal(size=3)
        u.told_wrong = off * z / np.linalg.norm(z) if off else None
        teacher.slow = taking.pop('slow', None)                         # card 428
        u.sleeve.begins()
        u.took = []                                                     # why the hand took the sleeve again (cards 432, 454, 463)
        watched = taking.pop('watch', None)
        row['stand_n'] = round(float(u.robot_force_newtons), 2)         # what the robot presses before it moves
        if watched:                                                     # card 426
            from tools.dressing_path.watch import Watched
            miss = Watched(u, teacher, go, watched, row)(undress, **taking)
        else:
            miss = undress(u, teacher, go, **taking)
        row.update(took=u.took, rings_left=rings(u), least_left=least, off_n=round(float(most[0]), 2), off_cloth_n=round(float(most[1]), 2), off_robot_n=round(float(most[2]), 2), off_steps=steps, miss=round(miss, 3), **{k + '_n': round(v, 2) for k, v in part.items()})
    except Exception as x:                                                                               # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:120])
    if getattr(u, 'stand', None):                                       # the next task finds the robot at its usual place (card 441)
        u.stand.back()
    row['seconds'] = round(time.time() - t0)
    return row


def trembles(person):
    """Whether the scene draws this person with a tremor: its first three draws, as in ``env._sample_human`` (checked on 298 people)."""
    from gymnasium.utils import seeding
    r = seeding.np_random(person)[0]
    r.uniform(0.025, 0.5), r.choice(['male', 'female'])
    return str(r.choice(['none', 'limits', 'weakness', 'tremor'])) == 'tremor'


def was_on(r):
    """The start counts: the sleeve's middle is at least 40 % up the upper arm after the arm has moved."""
    return r['up_moved'] != '' and float(r['up_moved']) >= 0.4


def good(r, force=10.0):
    return not r['error'] and int(r['rings_left']) == 0 and float(r['off_n']) <= force


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    print('%d runs, %d errors, sleeve on at the start in %d' % (len(rows), sum(bool(r['error']) for r in rows), sum(map(was_on, rows))))
    for way in dict.fromkeys(r['way'] for r in rows):
        for cond in ('all', *dict.fromkeys(r['arm'] for r in rows)):
            v = [r for r in rows if r['way'] == way and cond in ('all', r['arm']) and was_on(r)]
            z = [r for r in v if not r['error']]
            if not z:
                continue
            a = lambda k: np.array([float(r[k]) for r in z])                                             # noqa: E731
            print('%-26s %-12s good %3.0f %% (%d of %d) | off %d | over 10 N %d | median %.1f, most %.0f N | rings left %.1f | steps %.0f | hand behind %d | %s' % (
                way, cond, 100 * np.mean([good(r) for r in v]), sum(map(good, v)), len(v), (a('rings_left') == 0).sum(), (a('off_n') > 10).sum(), np.median(a('off_n')), a('off_n').max(), a('rings_left').mean(), a('off_steps').mean(),
                (a('miss') > 0.05).sum(), ', '.join('%s %d of %d' % (b, sum(good(r) for r in v if r['robot'] == b), sum(r['robot'] == b for r in v)) for b in dict.fromkeys(r['robot'] for r in v))))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--robots', default=','.join(ROBOTS))
    a.add_argument('--conds', default='nominal')
    a.add_argument('--arms', default=','.join(ARMS))
    a.add_argument('--ways', default='top;cuff')
    a.add_argument('--each', action='store_true', help='every person once, robots and arms in turn, instead of all of them per person')
    a.add_argument('--tremor', action='store_true', help='only the people with a tremor')
    a.add_argument('--steady', action='store_true', help='only the people without a tremor')
    a.add_argument('--first', type=int, help='only the first so many of them')
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    low, high = map(int, a.people.split('-'))
    robots, conds, arms, ways, people = a.robots.split(','), a.conds.split(','), a.arms.split(','), a.ways.split(';'), range(low, high + 1)
    if a.tremor or a.steady:
        people = [p for p in people if trembles(p) == a.tremor][:a.first]
    if a.each:                                                          # with --tremor in turn along the list, or the robots and arms would not come equally often
        turn = {p: i if a.tremor or a.steady else p for i, p in enumerate(people)}
        jobs = [(robots[turn[p] % len(robots)], conds[0], arms[turn[p] % len(arms)], w, p) for p in people for w in ways]
    else:
        jobs = [(r, c, m, w, p) for p in people for r in robots for c in conds for m in arms for w in ways]
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.DictWriter(f, FIELDS, extrasaction='ignore')
        w.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
