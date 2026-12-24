"""Sleeve on with the unchanged script, which gets the person's arm from the robot's own depth camera instead of being told it (card 394).

Everything the script knows about where the person is comes from the camera: shoulder, elbow, wrist, how far up the arm the sleeve is, and the body that the robot's links
keep away from (an average body that sits where the seen shoulder and arm are). As for every method of the comparison it is told: its own joints, the wheelchair, the sleeve, how thick
the arm and the hand are, the force of the cloth. The starting posture belongs to the scene, as in card 389.
"""
from contextlib import contextmanager

import numpy as np
from scipy.spatial.transform import Rotation

from tools.by_sight.arm import Arm
from tools.by_sight.camera import Eye
from tools.compare import sleeve as told

HOLDER, AT = (0.75, -0.75, 1.15), (0.3, -0.12, 0.93)                     # where the camera stands, in front of the person's left hand, and what it looks at, m
EVERY = 2                                                               # one picture in so many steps of 0.1 s
ARM = {'left_upperarm': 0, 'left_shoulder': 0, 'left_elbow': 1, 'left_forearm': 1, 'left_wrist': 1, 'left_hand': 1}
WAYS = {'script, exact arm': None, 'script': None, 'camera': {}, 'camera, one look': dict(once=True), 'camera without faults': dict(perfect=True)}


class Seeing:
    def __init__(self, u, teacher, person, once=False, perfect=False, every=EVERY):
        m, d = u.sim.model, u.sim.data
        self.u, self.t, self.once, self.every, self.steps = u, teacher, once, every, 0
        self.t.wrong = np.zeros(3)
        self.arm, self.x = Arm(), None
        self.geoms = np.array(list(u.human_geoms))
        self.part = np.array([ARM.get(m.body(m.geom_bodyid[g]).name.split('/')[-1], 2) for g in self.geoms])
        self.eye = Eye(m, d, self.geoms, np.random.default_rng([394, person]), HOLDER, AT, perfect=perfect)
        self.log = []                                                   # mm: shoulder, elbow, wrist off; points on the elbow

    def joints(self):
        u = self.u
        return [u.shoulder_id, u.elbow_id, u.wrist_id]

    @contextmanager
    def believed(self):
        """The person where the robot takes the person to be, for as long as the script thinks."""
        from assistive_mujoco.envs.human_params import human_params
        from assistive_mujoco.envs.util import sleeve_on_arm
        u, d, g = self.u, self.u.sim.data, self.geoms
        J, x = self.joints(), self.x
        keep = d.xpos[J].copy(), d.geom_xpos[g].copy(), d.geom_xmat[g].copy(), u.sleeve_state
        true, P, M = keep[0], keep[1].copy(), keep[2].reshape(-1, 3, 3).copy()
        for i in (0, 1):
            a, b = true[i + 1] - true[i], x[i + 1] - x[i]
            a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
            c = np.cross(a, b)
            s = np.linalg.norm(c)
            R = Rotation.from_rotvec(c / max(s, 1e-12) * np.arctan2(s, a @ b)).as_matrix()
            k = self.part == i
            P[k], M[k] = (P[k] - true[i]) @ R.T + x[i], R @ M[k]
        P[self.part == 2] += x[0] - true[0]
        r = human_params(u.gender).hand_radius
        try:
            d.xpos[J], d.geom_xpos[g], d.geom_xmat[g] = x, P, M.reshape(-1, 9)
            u.sleeve_state = sleeve_on_arm(*u.sleeve.triangle_points(), *x, r, r, r)
            yield
        finally:
            d.xpos[J], d.geom_xpos[g], d.geom_xmat[g] = keep[:3]
            u.sleeve_state = keep[3]

    def action(self):
        d = self.u.sim.data
        if self.x is None or (self.steps % self.every == 0 and not self.once):
            P, C, _ = self.eye.look(d)
            self.x = self.arm.look(P, C, self.eye)
        self.steps += 1
        self.log.append([*(1000 * np.linalg.norm(self.x - d.xpos[self.joints()], axis=1)), self.arm.seen['elbow'], self.arm.seen['upper'], self.arm.seen['fore'] + self.arm.seen['hand']])
        with self.believed():
            return self.t.action()

    def close(self):
        self.eye.close()


FIELDS = ('first_s', 'first_e', 'first_w', 'mid_s', 'mid_e', 'mid_w', 'far_s', 'far_e', 'far_w', 'elbow_hidden', 'elbow_off_hidden', 'elbow_off_seen')


def episode(job, watch=None):
    """The same run as ``tools.compare.sleeve.episode``, with this way's senses, and how far off the camera was."""
    robot, cond, name, person = job
    if WAYS[name] is None:
        return told.episode(job, watch)
    kept, made, old = {}, [], told.method

    def method(_, u, way, p):
        made.append(Seeing(u, old('script', u, way, p), p, **WAYS[name]))
        return made[0]
    told.method, told.SCRIPTS[name] = method, ''
    try:
        row = told.episode(job, watch and (lambda u: watch(u, made[0])))
    finally:
        told.method = old
        del told.SCRIPTS[name]
        if made:
            made[0].close()
    if made and made[0].log:
        L = np.array(made[0].log)
        hid = L[:, 3] < 10
        kept = dict(zip(FIELDS, [*L[0, :3], *np.median(L[:, :3], axis=0), *np.quantile(L[:, :3], 0.9, axis=0), hid.mean(), *(np.median(L[k, 1]) if k.any() else np.nan for k in (hid, ~hid))]))
        row.update({k: round(float(v), 2) for k, v in kept.items()})
    return row
