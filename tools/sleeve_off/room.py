"""Room for the sleeve (hub card 522): a person who holds the arm so that the sleeve is not pinched, and a sleeve that is wide enough for the arm.

In MuJoCo the sleeve's cloth is 10 mm thick, and with a contact that gives way like a person (card 513) it can't sink into the body any more. An arm that hangs down holds it between upper arm and chest (20 to 176 N on 12 of 15 used
people of real US sizes, before any robot comes) or lies on the wheelchair's armrest (card 516). And the script that puts the sleeve on before sleeve off goes back from every force over 8 N: from 57 mm of the arm's radius it
stayed below the elbow for 24 of 26 people.

ASSISTIVE_ROOM=arm,sleeve,start switches all three on, or some of them; without it nothing changes. They belong to the scene: they go by the body's measures alone and are the same for every method.

- ``free``: sleeve off. The person lowers the arm as asked (``run.ARMS``), but only so far that ``CHAIR`` is left to the wheelchair (Duet's rule, card 516) and ``TRUNK`` between the trunk and the part of the upper arm that is in the
  sleeve. Not lowering it is tried first; if that is not enough, the arm goes up, two parts in the shoulder and one in the shoulder girdle.
- 'start': sleeve off, real US sizes. Where the sleeve is still below the elbow at the end, the script puts it on once more and goes back only from 30 N: the person who is undressed already wears the sleeve, and how it got there is not what is counted.
- ``width``: sleeve on and off, real US sizes. The smallest of the sleeves of card 358 whose narrow end is ``EASY`` wider all round than the arm.
"""
import copy
import os

import mujoco
import numpy as np

CHAIR, TRUNK, STEP, MOST = 0.030, 0.015, 2.5, 45.0                       # m, m, degrees, degrees. Trunk: of 33 used people nobody with 10 mm or more was pressed with more than 5 N, below 5 mm 10 of 10 lowered arms with more than 100 N
SHARE = 0.70                                                            # so far up the upper arm the sleeve reaches
EASY = 0.02                                                             # m, as in card 358
FORE, UPPER, BODY = ('left_elbow', 'left_forearm', 'left_wrist', 'left_hand'), ('left_upperarm',), ('chest', 'waist', 'pelvis', 'hips', 'left_thigh')


def wanted(what):
    asked = [x for x in os.environ.get('ASSISTIVE_ROOM', '').split(',') if x]
    assert set(asked) <= {'arm', 'sleeve', 'start'}, 'ASSISTIVE_ROOM: arm, sleeve, start, not ' + ','.join(asked)
    return what in asked


def paper():
    """The first paper's setup (card 531)."""
    return os.environ.get('ASSISTIVE_CLOTH_SKIN') == 'arm, shared'


class Gaps:
    """How much room (m, negative: inside) the arm has in a posture, by geometry alone. Nothing of the scene is touched: the places are worked out in a copy."""

    def __init__(self, u):
        self.u, self.m, self.d = u, u.sim.model, copy.copy(u.sim.data)
        m = self.m
        touches = lambda g: m.geom_contype[g] or m.geom_conaffinity[g]                                    # noqa: E731
        part = lambda names: [g for g in u.human_geoms if touches(g) and m.body(int(m.geom_bodyid[g])).name.split('/')[-1] in names]      # noqa: E731
        self.fore, self.upper, self.body = part(FORE), part(UPPER), part(BODY)
        self.chair = [g for g in u.furniture_geoms if touches(g)]
        h = u.human
        self.held = np.array(h.target_angles, float)
        self.swings = [s * np.array(h.tremors, float) for s in (-1, 0, 1)] if u.impairment == 'tremor' else [np.zeros(len(self.held))]

    def least(self, A, B, most=0.3):
        seg = np.zeros(6)
        return min((mujoco.mj_geomDistance(self.m, self.d, int(a), int(b), most, seg) for a in A for b in B), default=most)

    def _here(self):
        """(to the wheelchair, from the sleeve's part of the upper arm to the trunk, from elbow, forearm and hand to the trunk) for the joints that stand in the copy."""
        u, m, d = self.u, self.m, self.d
        mujoco.mj_kinematics(m, d)
        chair, fore, usual = self.least(self.fore + self.upper, self.chair), self.least(self.fore, self.body), m.geom_size[self.upper].copy()
        s, e = d.xpos[u.shoulder_id].copy(), d.xpos[u.elbow_id].copy()
        long = float(np.linalg.norm(s - e))
        try:
            for g in self.upper:                                        # the capsule only as far up from the elbow as the sleeve goes
                axis = d.geom_xmat[g].reshape(3, 3)[:, 2]
                lower, upper = sorted(float((d.geom_xpos[g] + k * m.geom_size[g][1] * axis - e) @ (s - e)) / long for k in (-1, 1))
                upper = min(upper, SHARE * long)
                m.geom_size[g][1] = (upper - lower) / 2
                d.geom_xpos[g] = e + (s - e) / long * (upper + lower) / 2
            trunk = self.least(self.upper, self.body)
        finally:
            m.geom_size[self.upper] = usual
        return chair, trunk, fore

    def at(self, change):
        """(to the wheelchair, from the sleeve's part of the upper arm to the trunk) with the joints ``change`` (degrees) from how they are held; a trembling arm at the worst end of its swing."""
        m, d, h = self.m, self.d, self.u.human
        lo, hi = m.jnt_range[h.joint_ids].T
        delta, out = np.radians([change.get(j.replace('j_left_', ''), 0.0) for j in h.live_joints]), []
        for swing in self.swings:
            a = self.held + swing + delta
            d.qpos[h.qadr] = np.where(m.jnt_limited[h.joint_ids], np.clip(a, lo, hi), a)
            out.append(self._here()[:2])
        return tuple(float(x) for x in np.min(out, axis=0))

    def now(self):
        """The three distances of ``_here`` for the arm where it really is at this moment, not where it is held to be."""
        self.d.qpos[:] = self.u.sim.data.qpos
        return tuple(float(x) for x in self._here())


def free(u, asked, row=None):
    """The change of the joints (degrees) in place of ``asked``: the same if there is room, else lowered less or lifted, as little as it takes. If nothing is enough, the posture with the most room."""
    if not wanted('arm'):
        return asked
    gaps, x, best = Gaps(u), asked.get('shoulder_x', 0.0), None
    lowered = np.arange(x, -1e-9, -STEP) if x > 0 else np.array([x])
    ways = [dict(asked, shoulder_x=float(k)) if k else dict(asked) if not x else {**asked, 'shoulder_x': 0.0} for k in lowered]
    ways += [dict(asked, shoulder_x=min(x, 0.0) - 2 * k / 3, pecs_y=asked.get('pecs_y', 0.0) - k / 3) for k in np.arange(STEP, MOST + 1e-9, STEP)]
    first = None
    for way in ways:
        now = gaps.at(way)
        first = first or now
        short = max(CHAIR - now[0], TRUNK - now[1], 0.0)
        if best is None or short < best[0] - 1e-9:
            best = short, way, now
        if short == 0:
            break
    short, way, now = best
    if row is not None:
        row.update(room_first='%.1f %.1f' % (1000 * first[0], 1000 * first[1]), room_now='%.1f %.1f' % (1000 * now[0], 1000 * now[1]), lifted='%.1f %.1f' % (asked.get('shoulder_x', 0.0) - way.get('shoulder_x', 0.0), -way.get('pecs_y', 0.0)))
    return way if way != asked else asked


def held_apart(env, person, options=None):
    """Sleeve on, usual body (card 531): the person holds the arm so that the sleeve has room, at the start and at the end of a movement of their own, as ``settled_arm(apart=True)`` does it for real sizes. Who has room already
    keeps the start bit for bit. The robot is 5 m away meanwhile, so the change goes by the person alone."""
    u = env.unwrapped
    h = u.human
    h.__dict__.pop('setup_joints', None)
    u.__dict__.pop('moves_to', None)                                    # the usual body's scene is shared: this may be the last person's
    u.init_robot_pose = lambda *a, **k: away(u)
    try:
        env.reset(seed=person, options=options)
    finally:
        u.__dict__.pop('init_robot_pose', None)
    h, asked, row = u.human, getattr(u, 'asked_move', {}), {}
    change = free(u, {}, row)
    turn = np.radians([change.get(j.replace('j_left_', ''), 0.0) for j in h.live_joints])
    if change:
        h.target_angles = np.array(h.target_angles, float) + turn       # what the movement starts from
    moves = free(u, asked) if asked else asked
    if moves != asked:
        u.moves_to = moves
    h.apart = dict(row, change=change, moves=moves)                     # for who watches
    if change:
        seat = h.setup_joints

        def seated(*a, **kw):
            seat(*a, **kw)
            h.target_angles = np.array(h.target_angles, float) + turn
            u.sim.data.qpos[h.qadr] = u.sim.data.ctrl[h.actuators] = h.target_angles
        h.setup_joints = seated


def away(u):
    """In place of the robot's search for its start."""
    u.sim.model.body_pos[u.robot.base_id] = u.sim.model.body_pos[u.robot.base_id] + [5.0, 0, 0]
    u.ik_success, u.ik_restarts, u.init_pose_samples, u.toc_goals_reached, u.init_human_clearance = True, 0, 1, None, 1.0
    mujoco.mj_kinematics(u.sim.model, u.sim.data)


class Dresser:
    """Who puts the sleeve on before sleeve off, in the paper's setup (card 531): an ideal hand in the air (tools/thick_arms/hand.py) with the paper's own way for sleeve on ('way, by the elbow'), told the arm exactly. The person already wears the sleeve when the
    task begins, and how it got there is not what is counted. The robot stands at its start meanwhile. When it did it itself, it pressed its own links on the person (up to 59 N of 30 used people of the usual body), could not
    reach far enough up the arm, or the sleeve caught at the elbow. There is one try. The numbers of card 434, which the start had until then, press 2 N more on thick arms (60 used people of real sizes: 7 not on
    within 10 N, with these 3). Nothing here goes by a method or by how one does afterwards."""
    STEPS = 300                                                         # 0.1 s each, at most

    def __init__(self, u, person):
        from tools.compare.by_way import ByWay
        from tools.thick_arms.hand import IdealHand
        others = [x for x in u.sim.substep_hooks if x != u._follow_gripper]
        self.u, self.hand, self.way = u, IdealHand(u), ByWay(u, person, wrong=0.0, by_elbow=True)
        self.way._move = lambda err, d: self.hand.toward(self.hand.hand + err)
        self.way.room = None
        u.sim.substep_hooks[:] = [*others, self.feel, self.hand._move]

    def feel(self):
        """``DressingEnv._follow_gripper`` also reads the forces after every physics step; the ideal hand takes its place."""
        u = self.u
        if u.EVERY_PHYSICS_STEP and u._largest is not None:
            cloth = float(sum(np.linalg.norm(f) for _, _, f, _ in u.sleeve.contacts(u.human_geoms)))
            u._largest = np.maximum(u._largest, (cloth, cloth, 0.0))

    def dress(self, watch=None):
        """Until the sleeve is up or the time is over. Returns the hand's way as the robot has it to go back (none), the largest force at the ends of the control steps and the last step's number."""
        from tools.dressing_path.ring import ring_up
        u, peak = self.u, 0.0
        here, stay = u.sim.data.site_xpos[u.ee_site].copy(), np.zeros(u.action_robot_len, np.float32)
        try:
            for k in range(self.STEPS):
                self.way.action()                                       # tells the ideal hand where to go
                _, _, _, _, info = u.step(stay)
                peak = max(peak, info['total_force_on_human_newtons'])
                if watch:
                    watch(u)
                if ring_up(u)[0] >= self.way.n['up']:
                    break
        finally:
            self.hand.restore()
            u.sim.forward()
        return [here], peak, k


class Press:
    """The hardest press on the person (N, cloth and robot together, every physics step) from the moment the sleeve is placed to the last step of the preparation, whoever moves the scene (card 531).
    ``parts``: the same for 'hang' (the sleeve is placed at the hand and settles, inside the scene's reset), 'on' (it goes on), 'back' (the robot goes back), 'arm' (the person moves the arm) and 'rest'.

    The scene resets several times while the arm's posture and the robot's place are looked for, and the sleeve is placed anew each time. Every placing counts (the plan's limit is for the whole preparation; Codex's second check,
    28 December). ``placed``: how many there were, ``prep_last_n``: the hardest press since the last one, the one that the preparation goes on from. That is for the reader; no rule goes by it."""

    def __init__(self, u):
        u.__dict__.pop('step', None)                                    # of a run that stopped halfway
        u.sleeve.__dict__.pop('place', None)
        self.u, self.phase, self.parts, self.placed, self.last, step, place = u, 'on', {}, 0, 0.0, u.step, u.sleeve.place

        def seen(action):
            out = step(action)
            self.most(self.phase, float(out[4]['largest_forces_newtons'][0]))
            return out

        def placed(gripper):
            self.placed, self.last = self.placed + 1, 0.0
            place(gripper)
            u.sim.substep_hooks.append(self.between)                    # a reset takes it away again, and places the sleeve anew
        u.step, u.sleeve.place = seen, placed

    def most(self, part, newtons):
        self.parts[part], self.last = max(self.parts.get(part, 0.0), newtons), max(self.last, newtons)

    def between(self):
        """After every physics step that is not inside a step of the task; those are counted there."""
        u = self.u
        if u._largest is None:
            self.most('hang', float(sum(np.linalg.norm(f) for _, _, f, _ in u.sleeve.contacts(u.human_geoms))) + float(sum(f for _, _, _, f in u.sim.contacts(u.robot_geoms, u.human_geoms))))

    def done(self):
        u = self.u
        u.__dict__.pop('step', None)
        u.sleeve.__dict__.pop('place', None)
        u.sim.substep_hooks[:] = [x for x in u.sim.substep_hooks if x != self.between]
        return dict(prep_n=max(self.parts.values(), default=0.0), prep_parts=' '.join('%s=%.2f' % x for x in self.parts.items()), prep_last_n=self.last, placed=self.placed)      # prep_n as it is: 10.00004 N is over 10 N


PRESS, RINGS, UP, REST = 10.0, 9, 0.4, 2.0                               # N, rings, share of the upper arm, s


def ring_rule():
    """Which count of the rings the start is judged by: 'rings_on', to the shoulder joint's centre (strict), or with ASSISTIVE_RINGS=end 'rings_end', over the upper arm's round end, as the paper's progress along the arm has it."""
    asked = os.environ.get('ASSISTIVE_RINGS', '')
    assert asked in ('', 'end'), 'ASSISTIVE_RINGS: end, not ' + asked
    return 'rings_end' if asked else 'rings_on'


def faults(row):
    """Why this is not a dressed start (sleeve off), by the locked plan's row "Dressed start" and its row "Starts": empty if it is one. It goes by the preparation alone, before any method has moved."""
    if row.get('start_mm') in (None, ''):
        return ['stopped']
    chair, trunk, fore = map(float, row['start_mm'].split())
    return [why for why, bad in {'pressed over 10 N': float(row['prep_n']) > PRESS, 'a ring is not on': int(row[ring_rule()]) < RINGS, 'middle ring too low': float(row['up_moved']) < UP, 'no 2 s of rest': float(row['rest_s']) < REST,
                                 'no room to the chair': chair < 1000 * CHAIR, 'no room to the trunk': min(trunk, fore) < 1000 * TRUNK}.items() if bad]


def width(radius, narrow):
    """How many times as wide as the usual one the sleeve is, for an arm of this radius (m)."""
    from tools.tuned_script.run import SIZES
    return next((k for k in SIZES if k * narrow - radius >= EASY), SIZES[-1]) if wanted('sleeve') else 1.0
