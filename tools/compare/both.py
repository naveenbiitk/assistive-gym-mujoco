"""PPO leads the hand, the planner places the arm (card 422).

    tools.compare.run --task "sleeve on" --methods "both=POLICY.npz" --people 441000-441099 --out rows.csv

PPO (card 400) senses only what is seen from the robot's hand and says only where the hand goes. The planner of card 413 says how the rest of the arm goes. At the start the planner looks at the script's
path, as in card 413: if a link would come closer to the person than ``ask`` (m), it plans a chain of postures and the arm changes its posture in the air. Then PPO leads the hand, and the rest of
the arm goes along the chain, at the place nearest to where the hand is. PPO's clock stands meanwhile, and what it remembers of the hanging sleeve starts anew. Where nothing is planned it is PPO alone.

``slow=0.015`` (second version): PPO's hand goes other ways than the script's, for which the chain was made. So a link that is close to the person may come closer only slowly, and not closer than this (m):
a velocity damper (Faverjon and Tournassoud 1987). The arm first turns away with the hand where it is; only then the hand itself goes slower. ``ask=-1`` with it: PPO and the damper, no planner.
"""
import mujoco
import numpy as np

from tools.compare.rl import FAR, UP, Policy, Senses, layers
from tools.posture.method import SHARE, Posture


class Both(Posture):
    def __init__(self, name, u, way, person, robot):
        path, *more = name.split('|')
        super().__init__('|'.join(['plan', *more]), u, way, person)
        if path not in Policy._seen:
            Policy._seen.clear()
            Policy._seen[path] = dict(np.load(path))
        self.w, self.robot, self.senses, self.began, self.force = Policy._seen[path], robot, None, 0, 0.0

    def places(self):
        """Where the hand is at each posture of the chain."""
        out = []
        for q in self.t.way:
            self.arm.set(q)
            out.append(self.arm.at().copy())
        return np.array(out)

    def nearest(self):
        """The place on the chain nearest to the hand; it only goes on. PPO does not go back in front of the finger tips first, as the script does, so it looks at the whole rest of the chain."""
        self.k += int(np.argmin(np.linalg.norm(self.hands[self.k:] - self.u.sim.data.site_xpos[self.u.ee_site], axis=1)))
        return self.t.marks[self.k]

    def action(self):
        u, t = self.u, self.t
        if self.first:
            self.first = False
            self.arm.see()
            self.arm.set(u.sim.data.qpos[u.robot_qadr])
            self.at_first = self.arm.room()[:-2]
            from tools.posture.method import path_ahead
            now = path_ahead(u, t, self.arm)[3][:, :-2].min()
            t.offset = None
            self.log['asked'] = round(100 * float(now), 1)
            if now < self.v['ask']:
                self.plan(air=True)
        if self.still > 0 or self.before:                               # thinks, or changes its posture
            return super().action()
        if self.senses is None:
            self.senses, self.began = Senses(u, self.robot, t.wrong), u.iteration if self.plans else 0
            if t.way is not None:
                self.hands, self.k = self.places(), 0
                t.mark = self.nearest
        s = self.senses
        s.force = self.force
        x = s.see()
        x[-7] = (u.iteration - self.began) / 300
        if s.ring >= UP:
            return np.zeros(u.action_robot_len, np.float32)
        s.act = np.clip(layers(self.w, x), -1, 1)
        act = np.clip(t._move(FAR * s.act, u.sim.data), -1, 1)
        return self.damped(act) if self.v.get('slow') else act

    def damped(self, act, sees=0.08, rate=0.3, turns=60):
        """The movement next to ``act`` in which no link comes closer to the person than it may: by at most ``rate`` of what is left to the limit in a step. The person is where the robot is told."""
        u, arm, m, d = self.u, self.arm, self.arm.m, self.arm.d
        arm.see()
        arm.set(u.sim.data.qpos[u.robot_qadr])
        J, step = arm.jac().copy(), SHARE * u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale()
        d.geom_xpos[arm.person] += arm.wrong
        A, b, seg, Jp = [], [], np.zeros(6), np.zeros((3, m.nv))
        for g in arm.links:
            for h in arm.person[((d.geom_xpos[arm.person] - d.geom_xpos[g]) ** 2).sum(1) < (m.geom_rbound[arm.person] + m.geom_rbound[g] + sees) ** 2]:
                x = mujoco.mj_geomDistance(m, d, int(g), int(h), sees, seg)
                if x >= sees or abs(x) < 1e-6:
                    continue
                mujoco.mj_jac(m, d, Jp, None, seg[:3], m.geom_bodyid[g])
                A.append((seg[:3] - seg[3:]) / x @ Jp[:, arm.dof] * step)
                b.append(-rate * (x - self.v['slow']))
        d.geom_xpos[arm.person] -= arm.wrong
        if not A:
            return act
        A, b, W = np.array(A), np.array(b), np.linalg.inv(J.T @ J + 0.005 * np.eye(len(act)))            # the hand's movement counts most
        G, push, x = A @ W, np.zeros(len(b)), act.astype(float)
        size = np.maximum((G * A).sum(1), 1e-12)
        for _ in range(turns):                                          # Hildreth's method: one limit after the other
            for i in range(len(b)):
                k = max(-push[i], (b[i] - A[i] @ x) / size[i])
                push[i] += k
                x = x + k * G[i]
        self.log['slowed'] = self.log.get('slowed', 0) + int(np.abs(x - act).max() > 0.02)
        return x / max(1.0, float(np.abs(x).max()))

    def felt(self, info):
        self.force = float(info['cloth_force_on_human_newtons'])      # as the script: the robot does not feel how hard its own arm presses
