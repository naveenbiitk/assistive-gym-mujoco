"""A holder with weight, size and contacts for the sleeve's opening (hub card #420): a half hoop on a stem that a gripper takes by its handle.

    ASSISTIVE_SLEEVE=cotton,hoop=90,side,holder=wrist        # the hoop is fixed to the gripper; the robot's last joint, whose axis is the stem, turns it
    ...,holder=swivel                                        # the hoop turns freely about the stem
    ...,holder=motor                                         # a small servo turns it about the stem
    ...,holder=hand                                          # no robot: a body of the same weight and size, drawn by a hand that gives a little
    ...,clip                                                 # two thin rods, one on each finger of the gripper, pinch the edge between them; the gripper opens and the edge is free (card #421)

Card #408's bow had none of this: it was a rule that put the sleeve's edge where it should be. Here the edge is tied to a body, so the cloth pulls on the robot,
and rod, stem and servo touch the person, the chair and the robot. The cloth does not feel the holder's rod itself.

The holder's own frame: origin in the finger tips, x along the stem back to the gripper, y the way that the sleeve goes, towards the shoulder.
What is from a data sheet and what is assumed: tools/real_holder/HOLDER.md
"""
import mujoco
import numpy as np

STEM = 0.08                     # m from the finger tips to the hoop
ROD = 0.006                     # m: radius of the padded rod
HOOP_KG, STEM_KG = 0.090, 0.050  # hoop with padding and edge clip; stem with handle
SERVO_KG, SERVO_BOX = 0.0772, (0.017, 0.01425, 0.02325)      # one servo with its bracket; half sizes (m)
SERVO_NM, SERVO_RATE = 1.0, 4.0  # N m that it may give; 1/s
SWIVEL_NM, SWIVEL_DAMPING = 0.005, 0.002
PIECES = 8
CLOTH_BIT = 4                                   # as in sleeve.py
CLIP_ROD, CLIP_GAP, CLIP_OUT, CLIP_KG = 0.005, 0.006, 0.011, 0.110      # m: radius of each padded rod; its middle this far before and behind the edge; so far outside the edge, as thick as the gym's cloth asks for; kg for half a circle of both
CLIP_OPEN = 0.015               # m: before and behind the edge when the gripper has opened


def frame_in_site(robot_name):
    """The holder's axes (columns) in the frame of the robot's end effector: x against the way the fingers point, y as at the scene's usual start."""
    return np.array([[-1.0, 0, 0], [0, -1.0, 0], [0, 0, 1.0]]).T if robot_name == 'pr2' else np.array([[0, 0, -1.0], [0, 1.0, 0], [1.0, 0, 0]]).T


def _quat(R):
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, np.asarray(R, float).ravel())
    return q


class Holder:
    def __init__(self, sleeve, kind):
        assert kind in ('wrist', 'swivel', 'motor', 'hand'), kind
        self.sleeve, self.kind = sleeve, kind
        self.ends = [np.radians(float(sleeve.more.get(k, sleeve.more['hoop']))) for k in ('hoop', 'front')]      # below and above the stem at the start; the upper end comes to the chest
        self.clip = 'clip' in sleeve.more
        self.points = sleeve.vertices[list(sleeve.held)] - sleeve.top + np.array(sleeve.HOLD_OFFSET)      # where the edge is tied
        self.radius = sleeve.BASE_RADIUS + CLIP_OUT * self.clip
        self.points[:, 0] -= CLIP_OUT * self.clip
        self.out = np.array([STEM + self.radius, 0, 0])            # from the hoop's middle to the finger tips

    # ------------------------------------------------------------------ model
    def add_to_scene(self, spec):
        s = self.sleeve
        if self.kind == 'hand':
            hand = spec.worldbody.add_body(name=s.n('hand'), mocap=True, pos=list(s.REFERENCE))
            body = spec.worldbody.add_body(name=s.n('holder'), pos=list(s.REFERENCE))
            body.add_freejoint(name=s.n('holder_free'))
            weld = spec.add_equality(name=s.n('holder_weld'), type=mujoco.mjtEq.mjEQ_WELD, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=hand.name, name2=body.name)
            weld.data = np.array([0.0] * 10 + [1.0, 0.0])                   # held at the holder's own origin; the default is a point 1 m beside it
            weld.solref, bits = [0.02, 1.0], (1, 1)
            self._parts(body, bits, hoop=True, stem=True)
            return
        site = next(x for x in spec.sites if x.name == 'robot/end_effector')
        grip, name = site.parent, spec.modelname.split('_')[-2]
        some = next(g for b in spec.bodies if b.name.startswith('robot/') for g in b.geoms if g.contype)
        bits = (int(some.contype), int(some.conaffinity))
        R = np.zeros(9)
        mujoco.mju_quat2Mat(R, np.asarray(site.quat, float))
        body = grip.add_body(name=s.n('holder_base' if self.kind != 'wrist' else 'holder'), pos=list(site.pos), quat=list(_quat(R.reshape(3, 3) @ frame_in_site(name))))
        if self.kind == 'wrist':
            return self._parts(body, bits, hoop=True, stem=True)
        self._parts(body, bits, hoop=False, stem=True, servo=self.kind == 'motor')
        hoop = body.add_body(name=s.n('holder'))
        j = hoop.add_joint(name=s.n('holder_turn'), type=mujoco.mjtJoint.mjJNT_HINGE, axis=[1.0, 0, 0])
        if self.kind == 'swivel':
            j.damping, j.frictionloss, j.armature = [SWIVEL_DAMPING, 0, 0], SWIVEL_NM, 1e-5
        else:
            j.armature = 1e-3
            act = spec.add_actuator(name=s.n('servo'), target=j.name, trntype=mujoco.mjtTrn.mjTRN_JOINT)
            act.set_to_position(kp=1.0, kv=1.0)
            act.forcelimited, act.forcerange = mujoco.mjtLimited.mjLIMITED_TRUE, [-1.0, 1.0]
        self._parts(hoop, bits, hoop=True, stem=False)

    def _parts(self, body, bits, hoop, stem, servo=False):
        body.gravcomp = 1.0                                              # the robot knows the weight in its hand and carries it, as with every tool of the gym
        look = dict(contype=bits[0], conaffinity=bits[1], rgba=[0.15, 0.15, 0.17, 1.0])
        if stem:
            body.add_geom(name=self.sleeve.n('stem'), type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[0, 0, 0, -STEM, 0, 0], size=[ROD, 0, 0], mass=STEM_KG, **look)
        if servo:
            body.add_geom(name=self.sleeve.n('servo_box'), type=mujoco.mjtGeom.mjGEOM_BOX, pos=[-0.03, 0, 0], size=list(SERVO_BOX), mass=SERVO_KG, **look)
        if hoop:
            a = np.linspace(-self.ends[0], self.ends[1], PIECES + 1)
            r = self.radius
            P = np.array([-STEM - r + r * np.cos(a), 0 * a, r * np.sin(a)]).T
            if self.clip:
                look['contype'] |= CLOTH_BIT                             # the cloth feels these rods
                for side, y in (('front', CLIP_GAP), ('rear', -CLIP_GAP)):
                    finger = body.add_body(name=self.sleeve.n('holder_' + side), pos=[0, y, 0], gravcomp=1.0)
                    for k in range(PIECES):
                        finger.add_geom(name=self.sleeve.n('%s%d' % (side, k)), type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[*P[k], *P[k + 1]], size=[CLIP_ROD, 0, 0], mass=CLIP_KG * sum(self.ends) / np.pi / PIECES / 2, **look)
                return
            for k in range(PIECES):
                body.add_geom(name=self.sleeve.n('hoop%d' % k), type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[*P[k], *P[k + 1]], size=[ROD, 0, 0], mass=HOOP_KG * sum(self.ends) / np.pi / PIECES, **look)

    # ------------------------------------------------------------------ state
    def bind(self, sim):
        m, s = sim.model, self.sleeve
        self.sim = sim
        ident = lambda t, n: mujoco.mj_name2id(m, t, s.n(n))             # noqa: E731
        self.body = ident(mujoco.mjtObj.mjOBJ_BODY, 'holder')
        self.geoms = [g for g in range(m.ngeom) if m.body(m.geom_bodyid[g]).name in [s.n('holder' + k) for k in ('', '_base', '_front', '_rear')]]
        for k, p in zip(s.held, self.points):                            # tied to the hoop's own places, wherever the parts stood when the model was made
            e = ident(mujoco.mjtObj.mjOBJ_EQUALITY, 'hold%d' % k)
            m.eq_data[e, :3], m.eq_data[e, 3:6] = 0.0, p
        self.joint = ident(mujoco.mjtObj.mjOBJ_JOINT, 'holder_turn')
        self.servo = ident(mujoco.mjtObj.mjOBJ_ACTUATOR, 'servo')
        if self.kind == 'hand':
            self.mocap = int(m.body_mocapid[ident(mujoco.mjtObj.mjOBJ_BODY, 'hand')])
            self.free = int(m.jnt_qposadr[ident(mujoco.mjtObj.mjOBJ_JOINT, 'holder_free')])

    def open(self, share):
        """The two rods of the clip are apart by this share (0 to 1) of the gripper's way."""
        for side, way in ('front', 1), ('rear', -1):
            self.sim.model.body(self.sleeve.n('holder_' + side)).pos[1] = way * (CLIP_GAP + share * (CLIP_OPEN - CLIP_GAP))

    def pose(self):
        d = self.sim.data
        return d.xpos[self.body].copy(), d.xmat[self.body].reshape(3, 3).copy()

    def put(self, p, R):
        """The hand without a robot: the holder is there now."""
        d = self.sim.data
        d.mocap_pos[self.mocap], d.mocap_quat[self.mocap] = p, _quat(R)
        d.qpos[self.free:self.free + 7] = np.concatenate([p, _quat(R)])

    def start(self):
        """Before the sleeve settles: the servo holds the angle that the holder has."""
        if self.servo >= 0:
            self.sim.data.ctrl[self.servo] = self.angle()
            self.sim.set_servos([self.servo], SERVO_RATE, SERVO_NM)

    def turn_to(self, look):
        """Before the start: the hoop on its joint looks as nearly as it can this way."""
        R = self.pose()[1]
        self.sim.data.qpos[self.sim.model.jnt_qposadr[self.joint]] += np.arctan2(look @ R[:, 2], look @ R[:, 1])

    def angle(self):
        return float(self.sim.data.qpos[self.sim.model.jnt_qposadr[self.joint]])
