"""Sleeve off: a robot on the wheelchair whose foot is not where the person's hand will come down (card 441).

The base of the Jaco and the Panda is fixed to the wheelchair. It is the same place for everybody, and the start only looks whether it is free of the person as they sit there. When the sleeve is on, the person
lowers the arm; a few people whose elbow does not open far then come down with the hand on the base or the first links and lie on them until the end (11 to 27 N, before the robot has moved). No method can do anything about it.

So the place is checked before anything begins, with the arm as the person will hold it afterwards: ``room``. Only if that is under ``LEAST`` the base goes aside, by the smallest move that leaves ``ENOUGH``. It belongs to the
scene and is the same for every method. Everybody else starts exactly as before. The robot takes the person to be 2 cm from where they are, as in every task (``told``).
"""
import os

import mujoco
import numpy as np

LEAST, ENOUGH = 0.03, 0.05                                              # m. On 150 used people the hand came down on the stand where the room was under 1 cm, and all others had 4 cm or more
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


def place(u, delta, wrong, ways=tuple(WAYS)):
    """Where the base goes for this person: (room at the usual place, the move, the way's name, room there). No move if there is room, or if no place on the list has enough of it."""
    m, d, arm = u.sim.model, u.sim.data, postures(u, delta)
    before = room(u, arm, wrong)
    if before >= LEAST:
        return before, np.zeros(3), '', before
    G, seg = [g for g in u.robot.mount_geoms if _touches(m, g)], np.zeros(6)
    near = lambda others, move, most: min(mujoco.mj_geomDistance(m, d, int(g), int(o), most, seg) for g in _at(d, G, move) for o in others)       # noqa: E731
    body, chair = [g for g in u.human_geoms if _touches(m, g)], [g for g in u.furniture_geoms if _touches(m, g)]
    sits = min(ENOUGH, near(body, (0, 0, 0), ENOUGH))
    for far in MOVES:
        for w in ways:
            move = far * np.array(WAYS[w])
            if near(chair, move, 0.01) > 0.002 and near(body, move, ENOUGH) >= sits - 1e-6:      # not into the wheelchair, and not closer to the person as they sit there
                there = room(u, arm, wrong, move)
                if there >= ENOUGH:
                    return before, move, w, there
    return before, np.zeros(3), 'none found', before


def _at(d, G, move):
    """The geoms ``G`` one after the other, each ``move`` away from its place while it is looked at."""
    for g in G:
        d.geom_xpos[g] += move
        try:
            yield g
        finally:
            d.geom_xpos[g] -= move


class Clear:
    """While this is entered, every reset of ``u`` puts the base where ``place`` says, before the robot looks for its start. ``row`` gets what it did. Off with ASSISTIVE_STAND=fixed (the place of all rows before card 441)."""

    def __init__(self, u, delta, person, row):
        self.u, self.delta, self.person, self.row = u, delta, person, row
        self.asked = os.environ.get('ASSISTIVE_STAND', '')
        self.put = None

    def __enter__(self):
        if self.asked != 'fixed' and self.u.robot.placement == 'wheelchair':
            self.u.place_robot = self.move
        return self

    def __exit__(self, *_):
        self.u.__dict__.pop('place_robot', None)

    def back(self):
        """The base as it was, if it still stands where this put it."""
        if self.put is not None and np.array_equal(self.put[0].body_pos[self.put[1]], self.put[2]):
            self.put[0].body_pos[self.put[1]] = self.put[3]
        self.put = None

    def move(self):
        u = self.u
        self.back()                                                     # at a second reset the scene has the model of the first
        m, b = u.sim.model, u.robot.base_id
        mujoco.mj_kinematics(m, u.sim.data)
        usual = m.body_pos[b].copy()
        before, move, way, there = place(u, self.delta, told(self.person), tuple(self.asked.split(',')) if self.asked else tuple(WAYS))
        if move.any():
            m.body_pos[b] = usual + move
            self.put = m, b, m.body_pos[b].copy(), usual
            mujoco.mj_kinematics(m, u.sim.data)
        self.row.update(stand_room=round(100 * before, 1), stand_moved=round(100 * float(np.linalg.norm(move)), 1), stand_way=way)
