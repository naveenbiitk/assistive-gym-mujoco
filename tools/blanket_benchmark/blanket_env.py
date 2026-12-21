"""Blanket assistance prototype (benchmark Card 2, roadmap in draft PR 72).

One robot (the Jaco of BedBathingJaco) and one small scene (the Assistive Gym MuJoCo bed with a lying
person) plus a cloth blanket (a MuJoCo flex grid). The request is: expose the person's right lower arm
(forearm and hand) without uncovering the rest. The robot moves through the env's own joint action; a
binary ``grasp`` flag pins the blanket vertex nearest the tool tip to the tool (a connect equality) while
it is set, and lets go when it is cleared.

Logged every control step: target exposure, unintended exposure, tool-tip speed, robot-person contact force.
The stop cue and its scoring live in ``stop_contract.py``, shared with Card 1's evaluator.

Limits of this prototype: the robot and tool do not collide with the cloth (only the grasp moves it), the
grasp is an equality, not a gripper, and coverage is a geometric test (see ``coverage``). Simulated
contact numbers are not clinical safety claims.
"""
import numpy as np
import mujoco

from assistive_mujoco.envs.bed_bathing_envs import BedBathingJacoEnv

# blanket: 16 x 22 vertices, 6 cm apart, from the chest (y = +0.25) to past the feet, across the bed
COUNT = (16, 22)
SPACING = 0.06
CENTER = (-0.15, -0.38, 1.05)
BLANKET_XML = '''<mujoco><worldbody>
<flexcomp name="blanket" type="grid" count="%d %d 1" spacing="%g %g %g" pos="%g %g %g" radius="0.008"
 dim="2" mass="0.8" rgba="0.55 0.65 0.85 1">
 <edge equality="true" damping="0.02"/>
 <contact condim="3" solref="0.01 1" selfcollide="none" contype="2" conaffinity="1" friction="0.8"/>
</flexcomp></worldbody></mujoco>''' % (COUNT[0], COUNT[1], SPACING, SPACING, SPACING, *CENTER)
PREFIX = 'blanket/'
TOOL_BODY = 'tool/wiper'

TIME_STEP = 0.004          # the flex needs a smaller step than the port's 0.02 s; control step stays 0.1 s
N_SUBSTEPS = 25
DRAPE_SECONDS = 2.0        # the blanket falls onto the person after each reset, robot held still

TARGET_GEOM_BODIES = ('right_forearm', 'right_hand')
IGNORED_BODIES = ('head', 'neck')                 # never under the blanket
COVER_TOL = 0.03                                   # m: cloth this far below a point still covers it


class BlanketJacoEnv(BedBathingJacoEnv):
    task_name = 'bed_bathing'        # reuse BedBathing's robot placement and tool offsets

    def __init__(self, **kwargs):
        kwargs.setdefault('time_step', TIME_STEP)
        kwargs.setdefault('n_substeps', N_SUBSTEPS)
        super().__init__(**kwargs)
        self.grasp_eq = None
        self.grasped = None

    @classmethod
    def add_targets(cls, spec, gender):
        super().add_targets(spec, gender)
        child = mujoco.MjSpec.from_string(BLANKET_XML)
        spec.attach(child, frame=spec.worldbody.add_frame(), prefix=PREFIX)
        # one inactive connect per vertex; reset/grasp switch one on
        n = COUNT[0] * COUNT[1]
        for i in range(n):
            spec.add_equality(type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY,
                              name1=TOOL_BODY, name2='%sblanket_%d' % (PREFIX, i), active=False,
                              name='grasp_%d' % i)

    # ------------------------------------------------------------------ ids
    def _resolve_ids(self):
        super()._resolve_ids()
        m = self.sim.model
        self.flex_id = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_FLEX, PREFIX + 'blanket')
        start = m.flex_vertadr[self.flex_id]
        self.vert_slice = slice(start, start + m.flex_vertnum[self.flex_id])
        self.vert_bodies = m.flex_vertbodyid[self.vert_slice].copy()
        self.grasp_eq_ids = np.array([mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_EQUALITY, 'grasp_%d' % i)
                                      for i in range(len(self.vert_bodies))])
        self.tool_body_id = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, TOOL_BODY)
        # the cloth collides with the person and the bed only
        robot_like = set(self.robot_geoms) | set(self.tool_geoms)
        for g in range(m.ngeom):
            if g in robot_like:
                m.geom_conaffinity[g] &= ~2
                m.geom_contype[g] &= ~2
            elif g in set(self.human_geoms) or g in set(self.furniture_geoms):
                m.geom_conaffinity[g] |= 2
        # MuJoCo filters flex-geom pairs with both masks: flex (2, 1) meets geoms whose conaffinity has bit 2
        # (person, bed) and whose contype has bit 1; the robot's (1, 1) fails the first test
        m.flex_contype[self.flex_id] = 2
        m.flex_conaffinity[self.flex_id] = 1
        # triangles of the grid, for the coverage test
        nx, ny = COUNT
        idx = np.arange(nx * ny).reshape(nx, ny)
        tris = []
        for i in range(nx - 1):
            for j in range(ny - 1):
                a, b, c, d = idx[i, j], idx[i + 1, j], idx[i, j + 1], idx[i + 1, j + 1]
                tris += [(a, b, d), (a, d, c)]
        self.tris = np.array(tris)
        self._body_points()

    def _body_points(self):
        """Sample points on the person's geoms: centre and both capsule/cylinder ends (along local z)."""
        m = self.sim.model
        pts_geom, labels = [], []
        for g in self.human_geoms:
            body = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, m.geom_bodyid[g]) or ''
            part = body.split('/')[-1]
            if part in IGNORED_BODIES:
                continue
            half = m.geom_size[g][1] if int(m.geom_type[g]) in (int(mujoco.mjtGeom.mjGEOM_CAPSULE),
                                                                int(mujoco.mjtGeom.mjGEOM_CYLINDER)) else 0.0
            for s in (-0.8, -0.4, 0.0, 0.4, 0.8) if half > 0 else (0.0,):
                pts_geom.append((g, s * half))
                labels.append(part)
        self.point_geoms = np.array([p[0] for p in pts_geom])
        self.point_offsets = np.array([p[1] for p in pts_geom])
        self.point_parts = np.array(labels)
        self.point_is_target = np.isin(self.point_parts, TARGET_GEOM_BODIES)

    # ------------------------------------------------------------------ state
    def vertices(self) -> np.ndarray:
        return self.sim.data.flexvert_xpos[self.vert_slice]

    def body_points(self) -> np.ndarray:
        d = self.sim.data
        g = self.point_geoms
        axis = d.geom_xmat[g].reshape(-1, 3, 3)[:, :, 2]
        return d.geom_xpos[g] + axis * self.point_offsets[:, None]

    def covered(self) -> np.ndarray:
        """A point is covered when some blanket triangle lies over it (in x, y) at a height above the
        point minus COVER_TOL."""
        v = self.vertices()
        p = self.body_points()
        A, B, C = v[self.tris[:, 0]], v[self.tris[:, 1]], v[self.tris[:, 2]]
        out = np.zeros(len(p), dtype=bool)
        v0 = (C - A)[:, :2]
        v1 = (B - A)[:, :2]
        d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
        den = d00 * d11 - d01 * d01
        ok = np.abs(den) > 1e-12
        for k, pt in enumerate(p):
            v2 = pt[:2] - A[:, :2]
            d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
            with np.errstate(divide='ignore', invalid='ignore'):
                u = (d11 * d20 - d01 * d21) / den
                w = (d00 * d21 - d01 * d20) / den
            inside = ok & (u >= 0) & (w >= 0) & (u + w <= 1)
            if not inside.any():
                continue
            z = A[inside, 2] + u[inside] * (C - A)[inside, 2] + w[inside] * (B - A)[inside, 2]
            out[k] = bool((z > pt[2] - COVER_TOL).any())
        return out

    def tool_tip(self) -> np.ndarray:
        return self.sim.data.site_xpos[self.tool_tip_site].copy()

    def robot_person_force(self) -> float:
        return float(sum(f for _, _, _, f in self.sim.contacts(list(self.robot_geoms) + list(self.tool_geoms),
                                                                 self.human_geoms)))

    # ------------------------------------------------------------------ grasp
    def set_grasp(self, on: bool):
        m, d = self.sim.model, self.sim.data
        if on and self.grasped is None:
            tip = self.tool_tip()
            k = int(np.argmin(np.linalg.norm(self.vertices() - tip, axis=1)))
            eq = self.grasp_eq_ids[k]
            # anchor: the vertex's present position in the tool body's frame
            rel = self.vertices()[k] - d.xpos[self.tool_body_id]
            m.eq_data[eq, 0:3] = d.xmat[self.tool_body_id].reshape(3, 3).T @ rel
            m.eq_data[eq, 3:6] = 0.0
            d.eq_active[eq] = 1
            self.grasped = k
        elif not on and self.grasped is not None:
            d.eq_active[self.grasp_eq_ids[self.grasped]] = 0
            self.grasped = None

    # ------------------------------------------------------------------ gym API
    def reset(self, *, seed=None, options=None):
        obs, info = super().reset(seed=seed, options=options)
        d = self.sim.data
        d.eq_active[self.grasp_eq_ids] = 0
        self.grasped = None
        # drape: the robot holds its pose (zero action), the blanket falls
        hold = np.zeros(self.action_robot_len)
        for _ in range(int(round(DRAPE_SECONDS / self.control_dt))):
            self.take_step(hold)
        self.initially_covered = self.covered()
        self.sim_time0 = float(d.time)
        info = dict(info, initially_covered_target=int((self.initially_covered & self.point_is_target).sum()),
                    initially_covered_other=int((self.initially_covered & ~self.point_is_target).sum()))
        return self._get_obs(), info

    def exposure(self):
        """(target exposed fraction, unintended exposure fraction) relative to what the drape covered."""
        cov = self.covered()
        t0 = self.initially_covered & self.point_is_target
        o0 = self.initially_covered & ~self.point_is_target
        target = float((t0 & ~cov).sum() / max(t0.sum(), 1))
        other = float((o0 & ~cov).sum() / max(o0.sum(), 1))
        return target, other

    def blanket_step(self, action, grasp: bool):
        """One control step: the joint action and the grasp flag. Returns the step's log row."""
        self.set_grasp(bool(grasp))
        before = self.tool_tip()
        self.take_step(np.asarray(action, dtype=np.float64))
        after = self.tool_tip()
        target, other = self.exposure()
        return {'t': float(self.sim.data.time - self.sim_time0),
                'tip': after.round(4).tolist(),
                'tip_speed': float(np.linalg.norm(after - before) / self.control_dt),
                'grasp': self.grasped is not None,
                'target_exposed': target, 'unintended_exposed': other,
                'robot_person_force': self.robot_person_force()}

