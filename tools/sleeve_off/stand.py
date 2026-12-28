"""Sleeve off: a robot on the wheelchair whose foot is not where the person's hand will come down (card 441).

The base of the Jaco and the Panda is fixed to the wheelchair. It is the same place for everybody, and the start only looks whether it is free of the person as they sit there. When the sleeve is on, the person
lowers the arm; a few people whose elbow does not open far then come down with the hand on the base or the first links and lie on them until the end (11 to 27 N, before the robot has moved). No method can do anything about it.

So the start is checked before anything moves, with the arm as the person will hold it afterwards: ``room``. Only if that is under ``LEAST`` the base goes aside, by the smallest move that leaves ``ENOUGH``, and the robot takes its
start from there. It belongs to the scene and is the same for every method. Everybody else starts exactly as before. The robot takes the person to be 2 cm from where they are, as in every task (``told``).
"""
import os

import mujoco
import numpy as np

LEAST, ENOUGH = 0.03, 0.05                                              # m. On 150 used people the hand touched the base where the room was 1.1 cm or less, and all others had 4.0 cm or more
MOVES = np.arange(0.02, 0.2001, 0.02)                                   # m
WAYS = {'out': (1.0, 0.0, 0.0), 'front': (0.0, -1.0, 0.0), 'down': (0.0, 0.0, -1.0), 'out and front': (0.7071, -0.7071, 0.0), 'out and down': (0.7071, 0.0, -0.7071), 'front and down': (0.0, -0.7071, -0.7071)}
ARM = ('left_elbow', 'left_forearm', 'left_wrist', 'left_hand')


def told(person, wrong=0.02):
    """The same error as everywhere in this task."""
    z = np.random.default_rng([341, person]).normal(size=3)
    return wrong * z / np.linalg.norm(z)


def _touches(m, g):
    return bool(m.geom_contype[g] or m.geom_conaffinity[g])


def postures(u, delta, shares=(0.0, 0.2, 0.4, 0.6, 0.8, 1.0)):
    """The places of the forearm and the hand while the arm goes from how it is held to ``delta`` (degrees, as in ``run.ARMS``), if nothing is in its way: [(geom, places, axes)]. The scene is left as it was."""
    m, d, h = u.sim.model, u.sim.data, u.human
    H = [g for g in u.human_geoms if m.body(m.geom_bodyid[g]).name.split('/')[-1] in ARM and _touches(m, g)]
    q, (lo, hi), some = d.qpos.copy(), m.jnt_range[h.joint_ids].T, []
    held = np.array(h.target_angles, float)
    change = np.radians([delta.get(j.replace('j_left_', ''), 0.0) for j in h.live_joints])
    for s in shares:
        a = held + s * change
        d.qpos[h.qadr] = np.where(m.jnt_limited[h.joint_ids], np.clip(a, lo, hi), a)
        mujoco.mj_kinematics(m, d)
        some.append((d.geom_xpos[H].copy(), d.geom_xmat[H].copy()))
    d.qpos[:] = q
    mujoco.mj_kinematics(m, d)
    return H, some


def room(u, arm, wrong, moved=(0.0, 0.0, 0.0), most=0.3):
    """The smallest distance (m, negative: inside) between the robot's base with its first links, ``moved`` that far, and the arm on its way (``postures``)."""
    m, d, seg, (H, some) = u.sim.model, u.sim.data, np.zeros(6), arm
    G, least, now = [g for g in u.robot.mount_geoms if _touches(m, g)], most, (d.geom_xpos[H].copy(), d.geom_xmat[H].copy())
    for x, axes in some:
        d.geom_xpos[H], d.geom_xmat[H] = x + wrong - np.asarray(moved), axes
        least = min([least, *(mujoco.mj_geomDistance(m, d, int(g), int(h), most, seg) for g in G for h in H)])
    d.geom_xpos[H], d.geom_xmat[H] = now
    return float(least)


def places(u, arm, wrong, ways=tuple(WAYS)):
    """The moves of the base that leave enough room, the smallest first, as far as the posture the robot stands in now can tell: [(m, name)]. Not into the wheelchair, and not closer to the person as they sit there."""
    m, d, seg = u.sim.model, u.sim.data, np.zeros(6)
    G = [g for g in u.robot.mount_geoms if _touches(m, g)]
    body, chair = [g for g in u.human_geoms if _touches(m, g)], [g for g in u.furniture_geoms if _touches(m, g)]

    def near(others, move, most):
        there, least = d.geom_xpos[G].copy(), most
        d.geom_xpos[G] = there + move
        for g in G:
            for o in others:
                least = min(least, mujoco.mj_geomDistance(m, d, int(g), int(o), most, seg))
        d.geom_xpos[G] = there
        return least
    sits, some = near(body, np.zeros(3), ENOUGH), []
    for far in MOVES:
        for w in ways:
            move = far * np.array(WAYS[w])
            if room(u, arm, wrong, move) >= ENOUGH and near(chair, move, 0.01) > 0.002 and near(body, move, ENOUGH) >= sits - 1e-6:
                some.append((float(far), w))
    return some


class Clear:
    """Starts a person's scene so that the arm has room to come down. ``row`` gets what it did. Off with ASSISTIVE_STAND=fixed (the place of all rows before card 441); ASSISTIVE_STAND=front allows only that way."""

    def __init__(self, u, delta, person, row):
        self.u, self.asked, self.delta, self.wrong, self.row = u, delta, delta, told(person), row
        asked = os.environ.get('ASSISTIVE_STAND', '')
        self.on, self.ways = asked != 'fixed' and u.robot.placement == 'wheelchair', tuple(asked.split(',')) if asked not in ('', 'fixed') else tuple(WAYS)
        self.move, self.put = np.zeros(3), None

    def start(self, begin, tries=6):
        """``begin`` resets the scene to its start, robot and all. If there is room, that was all. Else it begins again with the base aside; the robot then finds another posture, so the room is looked at again."""
        from tools.sleeve_off.room import free, wanted
        if wanted('arm'):                                               # card 522: how far down the arm goes is settled first, from how the person sits there; the robot's place doesn't change it
            usual = begin

            def begin():
                out = usual()
                self.delta = free(self.u, self.asked, self.row)
                return out
        if not self.on:
            return begin()
        from assistive_mujoco.envs.agents.robot import InitialPoseError
        self.u.place_robot = self.aside
        try:
            out, now = begin(), self.room()
            first, some = now, places(self.u, *self.arm(), self.ways) if now < LEAST else []
            way, far = '', 0.0
            for far, way in some[:tries]:
                self.move = far * np.array(WAYS[way])
                try:
                    out, now = begin(), self.room()
                except InitialPoseError:                                # no posture from there: the next place
                    continue
                if now >= LEAST:
                    break
            if now < LEAST:                                             # nowhere: as it was
                self.move, far, way = np.zeros(3), 0.0, 'none found'
                out, now = begin(), first
            self.row.update(stand_room=round(100 * first, 1), stand_moved=round(100 * far, 1), stand_way=way, stand_after=round(100 * now, 1))
            return out
        finally:
            self.u.__dict__.pop('place_robot', None)

    def arm(self):
        return postures(self.u, self.delta), self.wrong

    def room(self):
        return room(self.u, *self.arm())

    def aside(self):
        """At every reset, before the robot looks for its start."""
        u = self.u
        self.back()                                                     # a second reset has the model of the first
        if self.move.any():
            m, b = u.sim.model, u.robot.base_id
            usual = m.body_pos[b].copy()
            m.body_pos[b] = usual + self.move
            self.put = m, b, m.body_pos[b].copy(), usual
            mujoco.mj_kinematics(m, u.sim.data)

    def back(self):
        """The base as it was, if it still stands where this put it."""
        if self.put is not None and np.array_equal(self.put[0].body_pos[self.put[1]], self.put[2]):
            self.put[0].body_pos[self.put[1]] = self.put[3]
        self.put = None
