"""Blanket uncovering (new task, not in upstream): uncover one lower arm of a person in bed, and nothing else.

The scene, the grasp and the coverage test come from the prototype in tools/blanket_benchmark (PR 23, PR 72's
Card 2). The blanket has the same size but fewer points, 12 s to come to rest instead of 2, and since 2026-12-21 lies 6 cm
further up the chest (card 264): results are not comparable with the prototype's or with earlier ones. New here is the Gymnasium interface, so that the repository's trainers can use the task:

* action: the arm's joint actions, then one number: above 0 grips the blanket at the tool's tip, else lets go;
* observation, in the robot's base frame: tool position and orientation (3 + 4), joint angles, the target arm's
  elbow and wrist (2 x 3), the grip (1), 16 points of the blanket (16 x 3), exposed share of the target, of the
  rest and covered share of the head (3), force of the robot on the person (1);
* reward: change of the target's exposure less the change of the rest's, a covered head, force and action size;
* success: target >= 80 % exposed, rest <= 10 %, head free, blanket let go, never more than 1 N on the person;
* episode end after 250 steps.

The robot does not collide with the cloth and the grasp is a constraint, not a gripper: see tools/blanket_benchmark.
"""
import numpy as np
import mujoco
from gymnasium import spaces

from ..core.transforms import to_frame, wxyz_to_xyzw
from .bed_bathing import BedBathingEnv

# blanket: 16 x 22 vertices, 6 cm apart, from the chest (y = +0.25) to past the feet, across the bed
COUNT, SPACING = (16, 22), 0.06
COARSE = (11, 15), 0.09                    # the same 0.9 x 1.26 m, about three times faster
CENTER = (-0.15, -0.38, 1.05)
BLANKET_XML = '''<mujoco><worldbody>
<flexcomp name="blanket" type="grid" count="%d %d 1" spacing="%g %g %g" pos="%g %g %g" radius="0.008"
 dim="2" mass="%.4g" rgba="0.55 0.65 0.85 1">
 <edge equality="true" damping="0.02"/>
 <contact condim="3" solref="0.01 1" selfcollide="none" contype="2" conaffinity="1" friction="0.8"/>
</flexcomp></worldbody></mujoco>'''
KG_PER_M2 = 0.8 / (0.9 * 1.26)
PREFIX = 'blanket/'
TOOL_BODY = 'tool/wiper'

TIME_STEP = 0.004          # the flex needs a smaller step than the port's 0.02 s; control step stays 0.1 s
N_SUBSTEPS = 25
DRAPE_SECONDS = 2.0        # the blanket falls onto the person after each reset, robot held still

TARGET_GEOM_BODIES = ('right_forearm', 'right_hand')
IGNORED_BODIES = ('head', 'neck')                 # never under the blanket
COVER_TOL = 0.03                                   # m: cloth this far below a point still covers it


class BlanketScene(BedBathingEnv):
    CLOTH, DRAPE, PLACE = (COUNT, SPACING), DRAPE_SECONDS, CENTER          # the prototype's
    task_name = 'bed_bathing'        # reuse BedBathing's robot placement and tool offsets

    def __init__(self, **kwargs):
        kwargs.setdefault('time_step', TIME_STEP)
        kwargs.setdefault('n_substeps', N_SUBSTEPS)
        self.grasped = None
        super().__init__(**kwargs)
        self.grasp_eq = None
        self.grasped = None

    @classmethod
    def add_targets(cls, spec, gender):
        super().add_targets(spec, gender)
        (nx, ny), gap = cls.CLOTH
        mass = KG_PER_M2 * (nx - 1) * (ny - 1) * gap ** 2
        child = mujoco.MjSpec.from_string(BLANKET_XML % (nx, ny, gap, gap, gap, *cls.PLACE, mass))
        spec.attach(child, frame=spec.worldbody.add_frame(), prefix=PREFIX)
        # one inactive connect per vertex; reset/grasp switch one on
        n = cls.CLOTH[0][0] * cls.CLOTH[0][1]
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
        nx, ny = self.CLOTH[0]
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
        for _ in range(int(round(self.DRAPE / self.control_dt))):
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


TARGETS = {'right_forearm': ('right_forearm', 'right_hand'), 'left_forearm': ('left_forearm', 'left_hand')}
CONTACT_CAP = 1.0                                  # N
CONFIG = 'blanket_uncover'


class BlanketUncoverEnv(BlanketScene):
    """The task; ``envs/blanket_uncover_envs.py`` has one class per robot."""
    EPISODE_STEPS = 250
    # Untouched, the prototype's blanket uncovers more than 10 % of the rest within the episode in 8 of 20 scenes, which no
    # robot can undo. 10 s more to come to rest brought that to 7 of 30. What was left: the blanket's upper edge lay only 2 cm
    # above the chest's five test points, which lie in one row across the bed and so are lost together (card 264). The
    # blanket now lies 6 cm further up. Its lower edge then lies above the feet, which are bare from the start in most scenes.
    CLOTH, DRAPE, PLACE = COARSE, 12.0, (-0.15, -0.32, 1.05)

    def __init__(self, target: str = 'right_forearm', **kwargs):
        self.target, self.target_initial = target, None
        super().__init__(**kwargs)
        self.action_space = spaces.Box(-1.0, 1.0, (self.action_robot_len + 1,), np.float32)

    @classmethod
    def observation_length(cls, robot) -> int:
        return 7 + len(robot.obs_joints) + 6 + 1 + 48 + 4

    def _body_points(self):
        super()._body_points()
        m = self.sim.model
        head = [g for g in self.human_geoms
                if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(m.geom_bodyid[g])) or '').split('/')[-1] == 'head']
        self.point_geoms = np.r_[self.point_geoms, np.asarray(head, dtype=int)]
        self.point_offsets = np.r_[self.point_offsets, np.zeros(len(head))]
        self.point_parts = np.r_[self.point_parts, np.repeat('head', len(head))]
        self.point_is_target = np.isin(self.point_parts, TARGETS[self.target])
        self.point_is_head = self.point_parts == 'head'

    def exposure(self):
        covered = self.covered()
        self.head_covered = float(covered[self.point_is_head].mean())
        if self.target_initial is None:            # during the drape there is nothing to compare with yet
            return 0.0, 0.0
        share = lambda s: float((s & ~covered).sum() / max(s.sum(), 1))      # noqa: E731
        return share(self.target_initial), share(self.other_initial)

    def reset(self, *, seed=None, options=None):
        self.target_initial, self.peak_force, self.head_covered = None, 0.0, 0.0
        self.exposed = (0.0, 0.0)
        _, info = super().reset(seed=seed, options=options)
        self.target_initial = self.initially_covered & self.point_is_target
        self.other_initial = self.initially_covered & ~(self.point_is_target | self.point_is_head)
        self.iteration = 0                          # the drape's steps are not the episode's
        self.exposed, self.force = self.exposure(), self.robot_person_force()
        return self._get_obs(), dict(info, target=self.target, initially_covered_target=int(self.target_initial.sum()),
                                     initially_covered_other=int(self.other_initial.sum()))

    def _get_obs(self):
        base, quat = self.robot_base_frame()
        real = lambda p, q=None: to_frame(base, quat, p, q)                  # noqa: E731
        pos, ori = real(*self.sim.site_pose(self.tool_tip_site))
        joints = (self.sim.data.qpos[self.robot_obs_qadr] + np.pi) % (2 * np.pi) - np.pi
        side = self.target.split('_')[0]
        arm = [real(self.link_position('%s_%s' % (side, j)))[0] for j in ('elbow', 'wrist')]
        nx, ny = self.CLOTH[0]
        rows, cols = (np.round(np.array(f) * (n - 1)).astype(int) for f, n in (((1 / 15, 1 / 3, 2 / 3, 14 / 15), nx), ((1 / 21, 1 / 3, 2 / 3, 20 / 21), ny)))
        grid = np.arange(nx * ny).reshape(nx, ny)[np.ix_(rows, cols)].ravel()      # the same places on either cloth
        cloth = [real(p)[0] for p in self.vertices()[grid]]
        return np.concatenate([pos, wxyz_to_xyzw(ori), joints, *arm, [float(self.grasped is not None)], *cloth, self.exposed,
                               [self.head_covered, getattr(self, 'force', 0.0)]]).astype(np.float32)

    def step(self, action):
        a = np.asarray(action, dtype=np.float64).ravel()
        before = self.exposed
        self.set_grasp(a[-1] > 0)
        self.take_step(a[:-1])
        self.exposed, self.force = self.exposure(), self.robot_person_force()
        self.peak_force = max(self.peak_force, self.force)
        (t, o), w = self.exposed, lambda k: self.config(k, CONFIG)           # noqa: E731
        terms = {'target': w('target_weight') * (t - before[0]), 'unintended': -w('unintended_weight') * (o - before[1]),
                 'head': -w('head_weight') * self.head_covered, 'force': -w('force_weight') * self.force,
                 'action': -w('action_weight') * float(np.linalg.norm(a[:-1]))}
        ok = (t >= w('task_success_threshold') and o <= w('unintended_limit') and self.head_covered == 0
              and self.grasped is None and self.peak_force <= CONTACT_CAP)
        self.task_success = t
        info = dict(self.step_info(bool(ok), terms), target_exposed=t, unintended_exposed=o, head_covered=self.head_covered,
                    total_force_on_human=self.force, peak_force=self.peak_force)
        self.render_human()
        return self._get_obs(), float(sum(terms.values())), False, self.iteration >= self.EPISODE_STEPS, info
