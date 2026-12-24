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
    """corner: the turn begins and ends this far (m) from the elbow; up, up2: the opening's middle this much (m) off the arm's line towards the crook of the elbow, along the forearm and along the
    upper arm; out: and this much to the side, away from the person; speed: m per step of 0.1 s; soft, hard: N, slower from here on, standing still there; beyond: the end of the path, m past the shoulder along the upper arm; done: share of the
    upper arm at which the sleeve's middle is far enough; turn: share of the arm's bend by which the grip turns with the arm at the elbow; before,
    after: it begins and ends to turn this far (m) from the elbow; careful: share of the speed while it turns; wrist: 0: the holder turns the bow by itself and the robot's
    wrist may stand as it likes (as the gym's grip always did, which never turned), 1: the bow is fixed to the gripper, so the robot's wrist has to turn it."""
    V = dict(corner=0.03, up=0.0, up2=-0.02, out=0.01, speed=0.009, careful=0.85, soft=2.7, hard=7.0, beyond=0.04, done=0.63, front=0.08, slow=0.05, turn=1.0, before=0.07, after=0.11, wrist=0.0)

    def __init__(self, env, room=None, **v):
        super().__init__(env)
        unknown = set(v) - set(self.V)
        assert not unknown, unknown
        self.v, self.room, self.at, self.hang, self.finished = dict(self.V, **v), room, 0.0, None, False
        env.sim.data.mocap_quat[env.sleeve.anchor_mocap] = (1, 0, 0, 0)
        env.sleeve.__dict__.pop('move_anchor', None)
        self.first_way = self.gripper_way()
        if self.v['wrist']:
            def move_anchor(gripper, sleeve=env.sleeve, d=env.sim.data):      # after every physics step: the bow goes and turns with the gripper
                R, q = self.gripper_way() @ self.first_way.T, np.zeros(4)
                mujoco.mju_mat2Quat(q, R.ravel())
                d.mocap_quat[sleeve.anchor_mocap] = q
                d.mocap_pos[sleeve.anchor_mocap] = gripper + R @ np.array(sleeve.HOLD_OFFSET)
            env.sleeve.move_anchor = move_anchor

    def gripper_way(self):
        return self.env.sim.data.site_xmat[self.env.ee_site].reshape(3, 3).copy()

    def path(self):
        """The places of the opening's middle, and at each the direction the opening looks in."""
        b, d, v = self.env, self.env.sim.data, self.v
        s, e, w = (d.xpos[i] + self.wrong for i in (b.shoulder_id, b.elbow_id, b.wrist_id))
        inward, upper = unit(e - w), unit(s - e)
        tip = w - 2 * (self.size or human_params(b.gender).hand_radius) * inward
        c = v['corner']
        crook = unit(upper - (upper @ inward) * inward) if np.linalg.norm(np.cross(upper, inward)) > 0.2 else np.array([0, 0, 1.0])      # across the forearm, on the side of the upper arm
        front = unit(-inward + (inward @ upper) * upper) if np.linalg.norm(np.cross(upper, inward)) > 0.2 else crook                     # across the upper arm, on the side of the forearm
        side = np.cross(inward, upper)
        side = v['out'] * unit(side) * (1 if side[0] > 0 else -1)      # the left arm: away from the person is +x
        P = [tip - v['front'] * inward + v['up'] * crook, tip + v['up'] * crook, e - c * inward + v['up'] * crook, e + c * upper + v['up2'] * front, s + v['beyond'] * upper + v['up2'] * front]
        return np.array(P) + side, inward, upper

    def action(self):
        b, v = self.env, self.v
        d, sleeve = b.sim.data, b.sleeve
        ee = d.site_xpos[b.ee_site].copy()
        held = d.mocap_pos[sleeve.anchor_mocap].copy()             # the point of the edge that the hand holds
        middle = sleeve.positions()[:sleeve.N_AROUND].mean(axis=0)
        P, inward, upper = self.path()
        if self.hang is None:                                    # first in front of the finger tips, from where it hangs
            self.hang, self.first, self.quat = held - middle, middle, np.array([1.0, 0, 0, 0])      # hang: from the opening's middle to the held point
        frame = np.array([turned(d.mocap_quat[sleeve.anchor_mocap], a) for a in np.eye(3)]).T
        self.hang = self.hang + v['slow'] * (frame.T @ (held - middle) - self.hang)      # as seen from the grip
        clear = P[1] - v['front'] * inward                       # an opening beside the fingers first goes back until it is in front of them
        P = np.array([self.first, self.first - max(0.0, float((self.first - clear) @ inward)) * inward, *P])
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        self.finished = self.finished or (self.at > far[4] and ring_up(b)[0] >= v['done'])      # not before the elbow
        if self.finished:
            return np.zeros(b.action_robot_len, np.float32)
        pace = float(np.clip((v['hard'] - b.cloth_force_newtons) / (v['hard'] - v['soft']), -0.5, 1))
        elbow = (far[4] + far[5]) / 2
        share = float(np.interp(self.at, [elbow - v['before'], elbow + v['after']], [0, 1]))
        angle = np.arccos(np.clip(inward @ upper, -1, 1))
        across = unit(upper - (upper @ inward) * inward)
        a = v['turn'] * share * angle
        look = np.cos(a) * inward + np.sin(a) * across
        self.quat = smallest_turn(np.array([0, 1.0, 0]), look)
        if 0 < share < 1:
            pace *= v['careful'] if pace > 0 else 1
        if not v['wrist']:
            d.mocap_quat[sleeve.anchor_mocap] = self.quat
        R = np.array([turned(self.quat, a) for a in np.eye(3)]).T
        offset = np.array(sleeve.HOLD_OFFSET)
        goal = np.array([np.interp(self.at, far, P[:, k]) for k in range(3)]) + R @ self.hang - (R @ offset if v['wrist'] else offset)
        if np.linalg.norm(goal - ee) < 0.04 or pace < 0:
            self.at = float(np.clip(self.at + v['speed'] * pace, 0, far[-1]))
        return self._reach(goal - ee, R) if v['wrist'] else self._move(goal - ee, d)

    def _reach(self, err, R):
        """The arm's joints take the hand to its place and turn it as well; what they have left takes the links away from the person."""
        from tools.dressing_path.aside import push
        b = self.env
        m, d = b.sim.model, b.sim.data
        mujoco.mj_jacSite(m, d, self.jpos, self.jrot, b.ee_site)
        scale, arm = b.ACTION_REPEAT * b.ACTION_SCALE * b.action_scale(), 0.15      # a turn of 1 rad counts as much as 15 cm
        J = np.vstack([self.jpos[:, b.robot_dofadr], arm * self.jrot[:, b.robot_dofadr]])
        turn, q = np.zeros(3), np.zeros(4)
        mujoco.mju_mat2Quat(q, (R @ self.first_way @ self.gripper_way().T).ravel())
        mujoco.mju_quat2Vel(turn, q, 1.0)
        want = 2.5 * np.concatenate([err * min(1.0, 0.048 / max(np.linalg.norm(err), 1e-9)), arm * turn * min(1.0, 0.6 / max(np.linalg.norm(turn), 1e-9))])
        j = m.dof_jntid[b.robot_dofadr]
        at, (lo, hi) = d.qpos[m.jnt_qposadr[j]], m.jnt_range[j].T
        limited, can = m.jnt_limited[j].astype(bool), np.ones(len(j), bool)
        for _ in range(3):                                       # a joint at its limit does not take part
            K = J * can
            dq = K.T @ np.linalg.solve(K @ K.T + 1e-3 * np.eye(6), want)
            stuck = can & limited & (((at < lo + 0.03) & (dq < 0)) | ((at > hi - 0.03) & (dq > 0)))
            if not stuck.any():
                break
            can &= ~stuck
        dq = dq / scale
        dq /= max(1.0, np.abs(dq).max())
        if self.room:
            free = np.where(can, push(b, self.room), 0.0)
            free = (free - K.T @ np.linalg.solve(K @ K.T + 1e-4 * np.eye(6), K @ free)) / scale
            free *= min(1.0, 0.5 / max(np.abs(free).max(), 1e-9)) * float(np.clip(2 - np.linalg.norm(err) / 0.04, 0, 1))
            left = np.where(free > 0, 1 - dq, 1 + dq) / np.maximum(np.abs(free), 1e-9)
            dq = dq + free * float(np.clip(left.min(), 0, 1))
        return dq.astype(np.float32)


def smallest_turn(a, b):
    q = np.array([1 + a @ b, *np.cross(a, b)])
    return q / np.linalg.norm(q)


def turned(q, v):
    out = np.zeros(3)
    mujoco.mju_rotVecQuat(out, np.asarray(v, float), q)
    return out
