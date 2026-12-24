"""A path for cloth that does not stretch (hub card #408): the middle of the sleeve's opening goes along the arm itself, finger tips, elbow, shoulder, cutting the corner at
the elbow a little. It looks at the opening, not at the middle of the sleeve, slows down when the cloth presses and goes back a little when it presses hard.

The script of card #389 goes 31 cm past a bent elbow before it turns up: a stretchy sleeve follows, a sleeve that does not stretch is pulled tight round the upper arm.
"""
import mujoco
import numpy as np

from assistive_mujoco.envs.human_params import human_params
from tools.dressing_path.ring import ring_up
from tools.dressing_path.teacher import PathTeacher


def unit(v):
    return v / max(float(np.linalg.norm(v)), 1e-9)


class Around(PathTeacher):
    """corner: the turn begins and ends this far (m) from the elbow; up, up2: the opening's middle this much (m) towards the held side of the arm's line, along the forearm and along the
    upper arm; speed: m per step of 0.1 s; soft, hard: N, slower from here on, standing still there; beyond: the end of the path, m past the shoulder along the upper arm; done: share of the
    upper arm at which the sleeve's middle is far enough; turn: share of the arm's bend by which the grip turns with the arm at the elbow."""
    V = dict(corner=0.06, up=0.02, up2=0.02, speed=0.01, soft=3.0, hard=7.0, beyond=0.03, done=0.66, front=0.05, slow=0.05, turn=1.0)

    def __init__(self, env, room=None, **v):
        super().__init__(env)
        unknown = set(v) - set(self.V)
        assert not unknown, unknown
        self.v, self.room, self.at, self.hang, self.finished = dict(self.V, **v), room, 0.0, None, False
        env.sim.data.mocap_quat[env.sleeve.anchor_mocap] = (1, 0, 0, 0)

    def path(self):
        """The places of the opening's middle, and at each the direction the opening looks in."""
        b, d, v = self.env, self.env.sim.data, self.v
        s, e, w = (d.xpos[i] + self.wrong for i in (b.shoulder_id, b.elbow_id, b.wrist_id))
        inward, upper = unit(e - w), unit(s - e)
        tip = w - 2 * (self.size or human_params(b.gender).hand_radius) * inward
        c = v['corner']
        crook = unit(upper - (upper @ inward) * inward) if np.linalg.norm(np.cross(upper, inward)) > 0.2 else np.array([0, 0, 1.0])      # across the forearm, on the side of the upper arm
        front = unit(-inward + (inward @ upper) * upper) if np.linalg.norm(np.cross(upper, inward)) > 0.2 else crook                     # across the upper arm, on the side of the forearm
        P = [tip - v['front'] * inward + v['up'] * crook, tip + v['up'] * crook, e - c * inward + v['up'] * crook, e + c * upper + v['up2'] * front, s + v['beyond'] * upper + v['up2'] * front]
        return np.array(P), [inward, inward, inward, upper, upper]

    def action(self):
        b, v = self.env, self.v
        d, sleeve = b.sim.data, b.sleeve
        ee = d.site_xpos[b.ee_site].copy()
        held = d.mocap_pos[sleeve.anchor_mocap].copy()             # the point of the edge that the hand holds
        middle = sleeve.positions()[:sleeve.N_AROUND].mean(axis=0)
        P, D = self.path()
        if self.hang is None:                                    # first in front of the finger tips, from where it hangs
            self.hang, self.first, self.quat = held - middle, middle, np.array([1.0, 0, 0, 0])
        frame = np.array([turned(self.quat, a) for a in np.eye(3)]).T
        self.hang = self.hang + v['slow'] * (frame.T @ (held - middle) - self.hang)      # as seen from the grip
        P = np.array([self.first, *P])
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        self.finished = self.finished or ring_up(b)[0] >= v['done']
        if self.finished:
            return np.zeros(b.action_robot_len, np.float32)
        pace = float(np.clip((v['hard'] - b.cloth_force_newtons) / (v['hard'] - v['soft']), -0.5, 1))
        look = unit(np.array([np.interp(self.at, far[1:], np.array(D)[:, k]) for k in range(3)]))
        look = unit(D[0] + v['turn'] * (look - D[0]))
        self.quat = smallest_turn(np.array([0, 1.0, 0]), look)
        d.mocap_quat[sleeve.anchor_mocap] = self.quat
        goal = np.array([np.interp(self.at, far, P[:, k]) for k in range(3)]) + np.array([turned(self.quat, a) for a in np.eye(3)]).T @ self.hang + ee - held
        if np.linalg.norm(goal - ee) < 0.04 or pace < 0:
            self.at = float(np.clip(self.at + v['speed'] * pace, 0, far[-1]))
        return self._move(goal - ee, d)


def smallest_turn(a, b):
    q = np.array([1 + a @ b, *np.cross(a, b)])
    return q / np.linalg.norm(q)


def turned(q, v):
    out = np.zeros(3)
    mujoco.mju_rotVecQuat(out, np.asarray(v, float), q)
    return out
