"""Where the robot stands and how its arm starts, so that the whole way of the holder is in reach (hub card #420). Card #350 looked at places only; here also at directions.

It uses what the robot is told of the arm. The holder's way is cut into places; from a random stand and posture the joints follow them, kinematics only."""
import mujoco
import numpy as np

from assistive_mujoco.core.transforms import quat_from_euler
from assistive_mujoco.envs.human_params import human_params
from tools.real_holder.drive import Way, rotvec

#          x, y of the stand (m; the person sits at 0, 0 and looks to -y, the arm is at +x), its height, how far it may be turned away from the person (rad)
STANDS = {'Baxter': ((0.6, 1.4), (-1.1, 0.5), None, 1.2), 'Sawyer': ((0.6, 1.4), (-1.1, 0.5), None, 1.2), 'PR2': ((0.7, 1.4), (-1.1, 0.6), None, 1.2),
          'Panda': ((0.55, 1.2), (-0.9, 0.4), (0.4, 0.9), 1.6), 'Jaco': ((0.55, 1.2), (-0.9, 0.4), (0.4, 0.9), 1.6)}


class Look:
    """The scene's joints without its physics."""

    def __init__(self, u):
        self.u, self.m = u, u.sim.model
        self.d = mujoco.MjData(self.m)
        self.d.qpos[:] = u.sim.data.qpos
        m, h = self.m, u.sleeve.holder
        self.jp, self.jr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        hand = m.body_weldid[m.site_bodyid[u.ee_site]]
        on = [g for g in u.robot_geoms if m.geom_contype[g] or m.geom_conaffinity[g]]
        near = lambda g: m.body_weldid[m.geom_bodyid[g]] == hand or g in h.geoms      # noqa: E731
        self.links, self.tip = [g for g in on if not near(g)], [g for g in on if near(g)]
        self.person = [g for g in u.human_geoms if m.geom_contype[g] or m.geom_conaffinity[g]]
        self.chair = [g for g in u.furniture_geoms if m.geom_contype[g] or m.geom_conaffinity[g]]
        j = m.dof_jntid[u.robot_dofadr]
        self.lo, self.hi = (np.where(m.jnt_limited[j], x, y) for x, y in ((m.jnt_range[j, 0], -np.inf), (m.jnt_range[j, 1], np.inf)))
        self.turns = h.kind == 'wrist'
        self.body = m.site_bodyid[u.ee_site]

    def now(self):
        mujoco.mj_kinematics(self.m, self.d)
        mujoco.mj_comPos(self.m, self.d)

    def holder(self):
        from assistive_mujoco.envs.agents.holder import frame_in_site
        return self.d.site_xpos[self.u.ee_site], self.d.site_xmat[self.u.ee_site].reshape(3, 3) @ frame_in_site(self.u.robot.name)

    def reach(self, p, R, tries, step=0.3):
        """Damped least squares from the posture it is in. Returns what is left: m, rad."""
        u, arm = self.u, 0.15
        for k in range(tries + 1):
            self.now()
            at, A = self.holder()
            e, r = p - at, rotvec(R @ A.T)
            only = np.eye(3) if self.turns else np.eye(3) - np.outer(A[:, 0], A[:, 0])
            r = only @ r
            left = float(np.linalg.norm(e)), float(np.linalg.norm(r))
            if k == tries or (left[0] < 0.004 and left[1] < 0.02):
                return left
            mujoco.mj_jacSite(self.m, self.d, self.jp, self.jr, u.ee_site)
            J = np.vstack([self.jp[:, u.robot_dofadr], arm * only @ self.jr[:, u.robot_dofadr]])
            dq = J.T @ np.linalg.solve(J @ J.T + 3e-3 * np.eye(6), np.concatenate([e, arm * r]))
            dq *= min(1.0, step / max(np.abs(dq).max(), 1e-9))
            self.d.qpos[u.robot_qadr] = np.clip(self.d.qpos[u.robot_qadr] + dq, self.lo, self.hi)

    def distance(self, A, B, most):
        m, d, seg, best = self.m, self.d, np.zeros(6), most
        B = np.array(B)
        for g in A:
            for h in B[np.linalg.norm(d.geom_xpos[B] - d.geom_xpos[g], axis=1) < m.geom_rbound[B] + m.geom_rbound[g] + best]:
                best = min(best, mujoco.mj_geomDistance(m, d, int(g), int(h), best, seg))
        return best

    def clear(self):
        """Room (m): of the links to the person, of hand and holder to the person, of both to the chair; at most 10, 3 and 3 cm."""
        return self.distance(self.links, self.person, 0.10), self.distance(self.tip, self.person, 0.03), self.distance(self.links + self.tip, self.chair, 0.03)


    def folded(self):
        """Whether the robot or what it holds touches itself (Jaco, Panda, Sawyer; the gym lets the links of the other two pass through each other)."""
        mujoco.mj_collision(self.m, self.d)
        own = self.u.robot.geom_set
        return any(c.dist < 0 and int(c.geom1) in own and int(c.geom2) in own for c in self.d.contact)


def places(u, wrong, v, count=12, other=False):
    d = u.sim.data
    u.stem_side = None
    W = Way(*(d.xpos[i] + wrong for i in (u.shoulder_id, u.elbow_id, u.wrist_id)), human_params(u.gender).hand_radius, v)
    if other:                                                            # the stem from the other side of the arm (card #421)
        W = Way(*(d.xpos[i] + wrong for i in (u.shoulder_id, u.elbow_id, u.wrist_id)), human_params(u.gender).hand_radius, v, -W.n)
    u.stem_side = W.n
    return [(W.middle(a) + W.axes(a) @ u.sleeve.holder.out, W.axes(a)) for a in np.linspace(0, W.far[-1], count)]


def choose(u, person, robot, wrong, v, tries=60, stay=False, other=False):
    """The best of ``tries`` stands and postures; ``stay``: only of postures, the robot stands where the gym has put it. Returns (score, base place, base turn, joints, what it is like)."""
    L, G, rng, best = Look(u), places(u, wrong, v, other=other), np.random.default_rng([420, person]), None
    xs, ys, zs, away = STANDS[robot]
    base = u.robot.base_pose()[0]
    height = base[2]
    lo, hi = np.maximum(L.lo, -np.pi), np.minimum(L.hi, np.pi)
    mid = np.mean([p for p, _ in G], axis=0)
    count, usual = 0, (L.m.body_pos[u.robot.base_id].copy(), L.m.body_quat[u.robot.base_id].copy())
    for k in range(40 * tries):
        if count >= tries:
            break
        p = np.array([rng.uniform(*xs), rng.uniform(*ys), height if zs is None else rng.uniform(*zs)])
        yaw = np.arctan2(*(mid - p)[[1, 0]]) + rng.uniform(-away, away)
        pos, quat = usual if stay else u.robot.root_pose(p, quat_from_euler([0, 0, yaw]), offset=u.robot.base_offset)
        L.m.body_pos[u.robot.base_id], L.m.body_quat[u.robot.base_id] = pos, quat
        L.d.qpos[u.robot_qadr] = rng.uniform(lo, hi)
        left = L.reach(*G[len(G) // 2], 40)                              # the turn at the elbow first: who cannot do that is out
        if left[0] > 0.02 or left[1] > 0.1:
            continue
        count += 1
        q, room, miss, stop, margin = {}, np.full(3, 1.0), np.zeros(2), False, 9.0
        half = L.d.qpos[u.robot_qadr].copy()
        for order in (range(len(G) // 2, len(G)), range(len(G) // 2 - 1, -1, -1)):
            L.d.qpos[u.robot_qadr] = half
            for i in order:
                left = L.reach(*G[i], 15)
                miss, room = np.maximum(miss, left), np.minimum(room, L.clear())
                q[i] = L.d.qpos[u.robot_qadr].copy()
                margin = min(margin, float(np.minimum(q[i] - L.lo, L.hi - q[i]).min()))
                if miss[0] > 0.08 or miss[1] > 0.5 or room.min() < -0.02 or L.folded():
                    stop = True
                    break
            if stop:
                break
        if stop:
            continue
        score = min(room[0], 0.08) / 0.08 + min(room[1], 0.015) / 0.015 + min(room[2], 0.02) / 0.02 + min(margin, 0.3) / 0.3 - 20 * max(0, miss[0] - 0.01) - 4 * max(0, miss[1] - 0.05)
        if best is None or score > best[0]:
            best = (score, pos, quat, q[0], dict(room=room.round(3).tolist(), miss=miss.round(3).tolist(), margin=round(margin, 2), stand=p.round(2).tolist(), tried=count))
        if best[0] >= 4 - 1e-6:
            break
    return best


def begin(robot, cond, person, longer=100, drive=(), wrong=None, tries=60, driver=None, settle=False):
    """The scene with the holder at the beginning of its way. ``drive``: numbers for ``Drive``. Returns the environment and the driver."""
    from tools.real_holder.drive import Drive, told
    from tools.tuned_script import run as script
    env = script.env_of(robot, cond)
    u = env.unwrapped
    drive = dict(drive)
    stay = not drive.pop('stand', 1)                                     # 'stand=0': the robot stands where the gym puts it
    v = {k: x for k, x in drive.items() if k != 'room'}
    hand = u.sleeve.holder.kind == 'hand'
    wrong = told(u, person) if wrong is None else wrong

    lies = {}

    def away(*a, **k):                                                   # card #421: the person alone, the robot 5 m off
        if lies:
            u.sim.data.qpos[lies['adr']] = lies['q']
        u.sim.model.body_pos[u.robot.base_id] = u.sim.model.body_pos[u.robot.base_id] + [5.0, 0, 0]
        u.ik_success, u.ik_restarts, u.init_pose_samples, u.toc_goals_reached, u.init_human_clearance = True, 0, 1, None, 1.0
        mujoco.mj_kinematics(u.sim.model, u.sim.data)

    def init(*a, **k):
        if lies:
            u.sim.data.qpos[lies['adr']] = lies['q']
            mujoco.mj_kinematics(u.sim.model, u.sim.data)
        if hand:
            type(u).init_robot_pose(u, *a, **k)
            p, R = places(u, wrong, dict((driver or Drive).V, **v))[0]
            u.sleeve.holder.put(p, R)
            u.stand = {}
            mujoco.mj_kinematics(u.sim.model, u.sim.data)
            return
        if stay:
            type(u).init_robot_pose(u, *a, **k)
        was = u.sim.model.body_pos[u.robot.base_id].copy(), u.sim.model.body_quat[u.robot.base_id].copy()
        found = choose(u, person, robot, wrong, dict((driver or Drive).V, **v), tries, stay)
        if found is None and settle:
            u.sim.data.qpos[lies['adr']] = lies['q']
            found = choose(u, person, robot, wrong, dict((driver or Drive).V, **v), tries, stay, other=True)
        if found is None:
            u.sim.model.body_pos[u.robot.base_id], u.sim.model.body_quat[u.robot.base_id] = was
            raise RuntimeError('no stand from which the way is in reach')
        u.sim.model.body_pos[u.robot.base_id], u.sim.model.body_quat[u.robot.base_id] = found[1:3]
        u.sim.data.qpos[u.robot_qadr] = found[3]
        u.stand = dict(found[4], score=round(found[0], 2))
        u.ik_success, u.ik_restarts, u.init_pose_samples, u.toc_goals_reached = True, 0, 1, None
        mujoco.mj_kinematics(u.sim.model, u.sim.data)
        if u.sleeve.holder.joint >= 0:
            u.sleeve.holder.turn_to(places(u, wrong, dict((driver or Drive).V, **v))[0][1][:, 1])
            mujoco.mj_kinematics(u.sim.model, u.sim.data)
        u.init_human_clearance = u.sim.min_distance(u.robot_geoms, u.human_geoms, 1.0)
    try:
        if settle:                                                       # a thick person's arm comes to rest beside the trunk, not in it: the robot looks at it there
            u.init_robot_pose = away
            for _ in range(5):
                env.reset(seed=person)
                m, before = u.sim.model, lies.get('q')
                lies['adr'] = [int(m.jnt_qposadr[j]) for j in range(m.njnt) if m.joint(j).name.startswith('human/')]
                lies['q'] = u.sim.data.qpos[lies['adr']].copy()
                if before is not None and np.abs(lies['q'] - before).max() < 0.02:      # rad in the last second
                    break
        u.init_robot_pose = init
        env.reset(seed=person)
    finally:
        u.__dict__.pop('init_robot_pose', None)
    u.EPISODE_STEPS, e = type(u).EPISODE_STEPS + longer, env
    while e is not u:
        if hasattr(e, '_max_episode_steps'):
            e._max_episode_steps = u.EPISODE_STEPS
        e = e.env
    t = (driver or Drive)(u, wrong, **drive)
    if hand:
        t.draw()
    return env, t
