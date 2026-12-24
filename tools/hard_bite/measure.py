"""What the person feels, after every physics step (card 399).

* ``total``: card 374's number, the sizes of the forces on every piece of the person added up. A person who bites on a spoon with
  B newton adds 2 B to it (upper and lower teeth), without any robot.
* ``added``: what is left without the person's own bite. The jaw's muscle turns the jaw, with its teeth, lower lip and tongue, about
  its hinge. From the moment that the spoon's forces on these have about the hinge follows which part of them is that muscle's
  work (a tooth further back is pressed harder by the same muscle). This part is the person's own, below and, as its counterpart,
  above. What is more than that counts, above and below, and so do the corners of the mouth and the cheeks in full. What the
  lips press by themselves is not taken off. A tooth that hits the spoon because the person's own jaw snaps shut counts as added.
* ``net``: the size of all these forces added as vectors: how hard the spoon pushes or pulls the head as a whole.
"""
import mujoco
import numpy as np

from tools.feed_faces.episode import Force


class Push(Force):
    def __init__(self, sim, human, tool, eater, front, robot=()):
        super().__init__(sim, human, tool, robot)
        m = sim.model
        self.eater, self.added, self.net, self.own = eater, [], [], []
        jaw = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, 'human/jaw')
        self.low = np.array([self._on(m, m.geom_bodyid[g], jaw) for g in range(m.ngeom)])
        self.side = np.array([any(w in m.geom(g).name for w in ('corner', 'lining', 'face_')) for g in range(m.ngeom)])
        self.up = ~self.low & ~self.side
        self.low &= ~self.side
        self.jaw, self.front = jaw, front                    # front(): the spoon's front end (world)
        self.sinks = 0.0

    @staticmethod
    def _on(m, body, jaw):
        while body > 0 and body != jaw:
            body = m.body_parentid[body]
        return body == jaw

    def __call__(self):
        d, m = self.sim.data, self.sim.model
        k = np.sort(self.kind[d.contact.geom[:d.ncon]], axis=1) if d.ncon else np.zeros((0, 2), int)
        on, plain, moment = {}, 0.0, 0.0
        hinge, across = d.xpos[self.jaw], d.xmat[self.jaw].reshape(3, 3)[:, 0]
        for i in np.nonzero((k[:, 0] > 0) & (k[:, 0] < 20) & (k[:, 1] >= 20))[0]:
            c = d.contact[int(i)]
            if c.efc_address < 0:
                continue
            mujoco.mj_contactForce(m, d, int(i), self.buffer)
            plain += float(self.buffer[0])
            who = c.geom[0] if 0 < self.kind[c.geom[0]] < 20 else c.geom[1]
            f = (1 if who == c.geom[1] else -1) * (c.frame.reshape(3, 3).T @ self.buffer[:3])
            on[who] = on.get(who, 0) + f
            if self.low[who]:
                moment += float(np.cross(c.pos - hinge, f) @ across)
            self.sinks = max(self.sinks, -float(c.dist))
            if k[i, 1] == 21:
                self.robot = max(self.robot, float(self.buffer[0]))
        now = np.zeros(len(self.PARTS))
        for g, f in on.items():
            now[self.kind[g] - 1] += np.linalg.norm(f)
        size = {g: float(np.linalg.norm(f)) for g, f in on.items()}
        muscle = self.eater.now_bites * self.eater.mouth.reach if self.eater.bites_on else max(0.0, -float(d.actuator_force[self.eater.jaw_a]))       # N m
        whole = lambda which: float(np.linalg.norm(sum(f for g, f in on.items() if which[g]))) if on else 0.0
        low, up = whole(self.low), whole(self.up)
        total = float(now.sum())
        own = low * min(1.0, muscle / max(abs(moment), 1e-9))
        added = low - own + max(0.0, up - own) + sum(f for g, f in size.items() if self.side[g])
        if added > max(self.added, default=0.0):
            self.when = (round(d.time, 2), {m.geom(g).name.split('mouth_')[-1]: round(f, 1) for g, f in size.items() if f > 1}, round(own, 1))
        self.total.append(total); self.plain.append(plain); self.own.append(own)
        self.added.append(added)
        self.net.append(float(np.linalg.norm(sum(on.values()))) if on else 0.0)
        self.parts = np.maximum(self.parts, now)
        self.eater.beat(self.front(), bool(total > 0.05), bool(now[self.PARTS.index('teeth')] > 0.05))
