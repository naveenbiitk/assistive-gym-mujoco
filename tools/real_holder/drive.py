"""Card #408's path for cotton, driven by something real (hub card #420): the hoop is a body on a stem, the stem points out along the elbow's own axis, so that the turn at the
elbow is a turn about the stem alone. A robot holds the stem in line with its last joint; that joint turns it (``wrist``), or a servo in the holder (``motor``), or nothing (``swivel``)."""
import mujoco
import numpy as np

from tools.measured_fabric.around import Around, unit


def frame(look, n):
    x = unit(n - (n @ look) * look)
    return np.array([x, look, np.cross(x, look)]).T


def rotvec(R):
    q, v = np.zeros(4), np.zeros(3)
    mujoco.mju_mat2Quat(q, R.ravel())
    mujoco.mju_quat2Vel(v, q, 1.0)
    return v


class Way:
    """The way of the opening for an arm that the robot was told: places of its middle, and the holder's axes at each."""

    def __init__(self, s, e, w, hand, v, side=None):
        inward, upper = unit(e - w), unit(s - e)
        tip = w - 2 * hand * inward
        n = np.cross(inward, upper)                                      # the elbow's axis; away from the person is +x for the left arm
        n = n * (1 if (n[0] if side is None else n @ side) > 0 else -1)      # side: the way it looked when the robot chose its stand; near n[0] = 0 it could change over (card #421)
        bent = float(np.linalg.norm(n))
        out = np.array([1.0, 0, 0.4]) - (np.array([1.0, 0, 0.4]) @ inward) * inward
        n = unit(n + max(0.0, 0.4 - bent) * unit(out))                   # an almost straight arm has no clear axis
        c = v['corner']
        crook = unit(upper - (upper @ inward) * inward) if bent > 0.2 else np.array([0, 0, 1.0])
        front = unit(-inward + (inward @ upper) * upper) if bent > 0.2 else crook
        P = np.array([tip - v['front'] * inward + v['up'] * crook, tip + v['up'] * crook, e - c * inward + v['up'] * crook, e + c * upper + v['up2'] * front, s + v['beyond'] * upper + v['up2'] * front])
        self.P, self.inward, self.upper, self.n, self.v = P + v['out'] * n, inward, upper, n, v
        self.tip, self.across0, self.shift = tip, unit(np.cross(n, inward)) * (1 if np.cross(n, inward) @ crook >= 0 else -1), np.zeros(3)      # shift: the way along the hand and forearm is this much aside; it ends at the elbow (card #421)
        self.angle, self.across = float(np.arccos(np.clip(inward @ upper, -1, 1))), unit(upper - (upper @ inward) * inward)
        self.far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.P, axis=0), axis=1))])
        self.elbow, self.before = (self.far[2] + self.far[3]) / 2, v['before']
        if v['arm'] and bent > 0.2:                                      # the hoop's upper end must be turned away before it comes to a thick or a leaning upper arm (card #421)
            self.before = max(v['before'], (v['arm'] - v['high'] * float(inward @ upper)) / bent + v['early'])

    def shift_at(self, at):
        return float(np.interp(at, [self.far[1] + 0.08, self.far[2]], [1, 0])) * self.shift

    def middle(self, at):
        return np.array([np.interp(at, self.far, self.P[:, k]) for k in range(3)]) + self.shift_at(at)

    def share(self, at):
        return float(np.interp(at, [self.elbow - self.before, self.elbow + self.v['after']], [0, 1]))

    def axes(self, at):
        a = self.v['turn'] * self.share(at) * self.angle
        return frame(np.cos(a) * self.inward + np.sin(a) * self.across, self.n)


def told(u, person, wrong=0.02):
    """Shoulder, elbow, wrist as every method of card #389 is told them, and the hand's radius."""
    e = np.random.default_rng([341, person]).normal(size=3)
    return wrong * e / np.linalg.norm(e)


class Drive(Around):
    """``Around`` with a holder that is a body. ``stiff``: how much a turn of 1 rad counts against 1 m for the arm's joints; own: 1: the middle of the hoop itself goes along the way, 0: the middle of the cloth's edge as it hangs; arm, high: radius (m) of the arm, by tape measure, and how far (m) the hoop's upper end is from its middle: the turn then begins early enough, ``early`` m to spare; ``room``: the links keep this far from the person."""
    V = dict(Around.V, stiff=0.15, own=1.0, arm=0.0, high=0.0, early=0.03)

    def __init__(self, env, wrong, **v):
        room = v.pop('room', 0.08)
        super(Around, self).__init__(env)
        assert not set(v) - set(self.V), v
        self.v, self.room, self.at, self.hang, self.finished, self.wrong = dict(self.V, **v), room, 0.0, None, False, wrong
        self.holder = env.sleeve.holder
        self.worst = np.zeros(2)                                         # how far the holder ever was from where it should be: m, rad

    def way(self):
        from assistive_mujoco.envs.human_params import human_params
        b, d = self.env, self.env.sim.data
        return Way(*(d.xpos[i] + self.wrong for i in (b.shoulder_id, b.elbow_id, b.wrist_id)), self.size or human_params(b.gender).hand_radius, self.v, getattr(b, 'stem_side', None))

    def goal(self):
        """Where the holder should be now, or None at the end."""
        b, v, W = self.env, self.v, self.way()
        p, R = self.holder.pose()
        middle = b.sleeve.positions()[:b.sleeve.N_AROUND].mean(axis=0)
        from tools.dressing_path.ring import ring_up
        now = R.T @ (p - middle)
        self.hang = now if self.hang is None else self.hang + v['slow'] * (now - self.hang)      # from the opening's middle to the hand, as seen from the holder
        if self.finished or (self.at > W.far[2] and ring_up(b)[0] >= v['done']):
            self.finished = True
            return None
        self.felt = b.cloth_force_newtons + sum(f for _, _, _, f in b.sim.contacts(self.holder.geoms, b.human_geoms))      # what a force sensor in the wrist feels: cloth and holder
        pace = float(np.clip((v['hard'] - self.felt) / (v['hard'] - v['soft']), -0.5, 1))
        if 0 < W.share(self.at) < 1:
            pace *= v['careful'] if pace > 0 else 1
        to = W.axes(self.at)
        place = W.middle(self.at) + to @ (v['own'] * self.holder.out + (1 - v['own']) * self.hang)
        r = rotvec(to @ R.T)
        if self.holder.kind == 'swivel':                                 # it turns about the stem as cloth and arm make it
            self.behind, r = max(getattr(self, 'behind', 0.0), abs(float(r @ R[:, 0]))), r - (r @ R[:, 0]) * R[:, 0]
        miss, turn = float(np.linalg.norm(place - p)), float(np.linalg.norm(r))
        self.worst = np.maximum(self.worst, (miss, turn))
        if (miss < 0.04 and turn < 0.35) or pace < 0:
            self.at = float(np.clip(self.at + v['speed'] * pace, 0, W.far[-1]))
        return place, to

    def action(self):
        b, still = self.env, np.zeros(self.env.action_robot_len, np.float32)
        g = self.goal()
        if g is None:
            if self.holder.kind == 'hand':
                self.hand_to = None
            return still
        if self.holder.kind == 'hand':
            self.hand_to = g
            return still
        p, R = self.holder.pose()
        if self.holder.kind == 'motor':
            b.sim.data.ctrl[self.holder.servo] = np.clip(self.holder.angle() + 2.0 * float(rotvec(g[1] @ R.T) @ R[:, 0]), -1.7, 1.7)
        return self.carry(g[0] - p, g[1] @ R.T, R[:, 0], turns=self.holder.kind == 'wrist')

    def carry(self, err, turn, stem, turns):
        """Joint movements that take the holder ``err`` further and by ``turn`` round; without ``turns`` the turn about the stem is not the arm's business."""
        from tools.dressing_path.aside import push
        b, m, d = self.env, self.env.sim.model, self.env.sim.data
        mujoco.mj_jacSite(m, d, self.jpos, self.jrot, b.ee_site)
        scale, arm, r = b.ACTION_REPEAT * b.ACTION_SCALE * b.action_scale(), self.v['stiff'], rotvec(turn)
        only = np.eye(3) if turns else np.eye(3) - np.outer(stem, stem)
        J = np.vstack([self.jpos[:, b.robot_dofadr], arm * only @ self.jrot[:, b.robot_dofadr]])
        want = 2.5 * np.concatenate([err * min(1.0, 0.048 / max(np.linalg.norm(err), 1e-9)), arm * only @ r * min(1.0, 0.6 / max(np.linalg.norm(r), 1e-9))])
        j = m.dof_jntid[b.robot_dofadr]
        at, (lo, hi) = d.qpos[m.jnt_qposadr[j]], m.jnt_range[j].T
        limited, can = m.jnt_limited[j].astype(bool), np.ones(len(j), bool)
        for _ in range(3):                                               # a joint at its limit does not take part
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

    def draw(self, speed=0.25, turn=1.5):
        """The ideal hand: the robot is parked and touches nothing, and in its place a hand draws the holder, at most ``speed`` m/s and ``turn`` rad/s."""
        u, h = self.env, self.holder
        m, d = u.sim.model, u.sim.data
        for g in u.robot_geoms:
            m.geom_contype[g] = m.geom_conaffinity[g] = 0
        self.hand_to = None

        def move():
            if self.hand_to is None:
                return
            p, q = d.mocap_pos[h.mocap], d.mocap_quat[h.mocap]
            R = np.zeros(9)
            mujoco.mju_quat2Mat(R, q)
            v, r = self.hand_to[0] - p, rotvec(self.hand_to[1] @ R.reshape(3, 3).T)
            d.mocap_pos[h.mocap] = p + v * min(1.0, speed * u.sim.timestep / max(np.linalg.norm(v), 1e-9))
            r = r * min(1.0, turn * u.sim.timestep / max(np.linalg.norm(r), 1e-9))
            dq, out = np.zeros(4), np.zeros(4)
            a = float(np.linalg.norm(r))
            mujoco.mju_axisAngle2Quat(dq, r / max(a, 1e-9), a)
            mujoco.mju_mulQuat(out, dq, q)
            d.mocap_quat[h.mocap] = out / np.linalg.norm(out)
        u.sim.substep_hooks.insert(0, move)
