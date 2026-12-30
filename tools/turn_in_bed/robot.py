"""Two UR30 arms beside the bed do what the ideal hands did (card #379).

Arm: rated for 30 kg; turning a person of 140 kg takes about 25 kg. It has a force sensor at the flange and takes torques from outside. Both stand on the same side of the bed, so the bed
can stand at a wall. *The turning arm* (at the person's hips) has a bar with two snap clips, 24 cm apart, that close round the rod in the sheet's edge; the rod can turn in them. *The wedge
arm* (at the head's end) has a fork with two padded prongs. Neither tool has a finger or touches the person with anything that could squeeze.

Control: every arm draws its tool to the wanted place like a soft spring (joint torques from the tool's force, limited to the motors' torques), and carries its own weight.
"""
import math

import mujoco
import numpy as np

import ur30
import wedge as W
from hands import about_y, rotvec
from person import PREFIX
from routine import Turn, about_z, quat
from scene import BED, DT

PLACE = dict(rod=(-0.61, -0.31, 0.80), fork=(-0.73, 0.98, 0.80))       # where the arms' feet stand, on pedestals; found by a search for places from which both reach everything and stay
CLIP, BAR, LOW = 0.12, 0.20, 0.030                                     # 10 cm apart. Half distance of the clips, distance from flange to rod, from the bar to the rod, m
LEAN = (math.radians(16), math.radians(33))                            # the flange looks down, and so much to the person's left: at the beginning and at the end of the rod's way
MOUNT = math.radians(50)                                               # the fork hangs under the flange, turned by this
OVER = np.array([-0.06, 0, 0.15])                                      # the flange's place seen from the fork
SOFT, TURN, DRAG, DRAG_TURN = 4000.0, 250.0, 420.0, 22.0               # N/m, Nm/rad, Ns/m, Nms/rad
STIFF, STEADY = np.array([4000, 4000, 2500, 300, 300, 200.]), np.array([450, 450, 250, 18, 18, 8.])                                # Nm/rad, Nms/rad: when the joints are led one by one
GUESS = {k: np.array(q) for k, q in dict(rod=(1.80, -2.16, -2.69, 0.07, 1.30, 3.38), fork=(0.85, -0.86, 1.66, -1.87, -1.07, -0.86), arm=(0.98, -1.82, -1.75, -0.97, 1.37, 2.43)).items()}


def fork_mount():
    """Turn (fork to flange) and place (seen from the flange) of the fork."""
    z, y = np.array([math.cos(MOUNT), 0, -math.sin(MOUNT)]), np.array([0, 1.0, 0])
    F = np.column_stack([np.cross(y, z), y, z])
    return F.T, -F.T @ OVER


class Arm:
    """One arm in the scene."""

    def __init__(self, m, n, tool):
        self.n, self.tool = n, m.body(tool).id
        self.j = np.array([m.joint(n + '/' + k).id for k in ur30.JOINTS])
        self.q, self.v = m.jnt_qposadr[self.j], m.jnt_dofadr[self.j]
        self.f, self.tau = np.zeros(3), np.zeros(6)
        self.load = self.fast = 0.0
        self.soft = 1.0
        self.hold = None                                               # when set: the joints go there instead
        self.Jp, self.Jr = np.zeros((3, m.nv)), np.zeros((3, m.nv))

    def act(self, m, d, x, R, carry=0.0):
        """Torques that draw the tool to ``x``, ``R``. ``carry``: N, the weight of what it holds."""
        mujoco.mj_jacBody(m, d, self.Jp, self.Jr, self.tool)
        J, G = self.Jp[:, self.v], self.Jr[:, self.v]
        v = d.qvel[self.v]
        self.f = self.soft * SOFT * (x - d.xpos[self.tool]) - math.sqrt(self.soft) * DRAG * (J @ v)
        t = TURN * rotvec(R @ d.xmat[self.tool].reshape(3, 3).T) - DRAG_TURN * (G @ v)
        if self.hold is None:
            self.tau = d.qfrc_bias[self.v] + J.T @ (self.f + [0, 0, carry]) + G.T @ t
        else:
            self.f = np.zeros(3)
            self.tau = d.qfrc_bias[self.v] + STIFF * (self.hold - d.qpos[self.q]) - STEADY * v
        self.load = float(np.max(np.abs(self.tau) / ur30.TOP))
        self.fast = float(np.max(np.abs(v) / ur30.FAST))
        d.qfrc_applied[self.v] += np.clip(self.tau, -ur30.TOP, ur30.TOP)


class RobotTurn(Turn):
    CARRIER = 'robots'

    def carriers(self, s):
        G = mujoco.mjtGeom
        for n, (kind, aff) in dict(rod=(2, 1), fork=(4, 3)).items():   # solid for the person and for each other
            a = ur30.spec()
            for g in a.geoms:
                g.contype, g.conaffinity = kind, aff
            f = s.worldbody.add_frame(pos=PLACE[n])
            s.attach(a, prefix=n + '_arm/', frame=f)
            x, y, z = PLACE[n]
            s.worldbody.add_geom(name=n + '_stand', type=G.mjGEOM_CYLINDER, size=[0.10, z / 2, 0], pos=[x, y, z / 2], contype=0, conaffinity=0, rgba=[0.62, 0.66, 0.72, 1])
        w = s.body('rod_arm/wrist_3')
        kw = dict(contype=2, conaffinity=1, rgba=[0.25, 0.27, 0.30, 1])
        w.add_geom(name='clip_stem', type=G.mjGEOM_CAPSULE, size=[0.018, 0, 0], fromto=[0, 0, 0.01, 0, 0, BAR - LOW], mass=0.3, **kw)
        w.add_geom(name='clip_bar', type=G.mjGEOM_CAPSULE, size=[0.012, 0, 0], fromto=[0, -CLIP, BAR - LOW, 0, CLIP, BAR - LOW], mass=0.4, **kw)
        b = w.add_body(name='clips', pos=[0, 0, BAR])
        for k, y in enumerate((-CLIP, CLIP)):
            b.add_geom(name='clip%d' % k, type=G.mjGEOM_BOX, size=[0.016, 0.012, 0.016], pos=[0, y, -0.012], mass=0.1, contype=0, conaffinity=0, rgba=[0.85, 0.65, 0.15, 1])
            e = s.add_equality(name='clip%d' % k, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='clips', name2='rod', active=False)
            e.data[:6] = [0, y, 0, 0, y, 0]
            e.solref = [0.01, 1]
        turn, at = fork_mount()
        b = s.body('fork_arm/wrist_3').add_body(name='fork', pos=at, quat=quat(turn))
        W.add_fork(b)
        p = turn.T @ -at                                               # from the fork's plate up to the flange
        b.add_geom(name='fork_stem', type=G.mjGEOM_CAPSULE, size=[0.016, 0, 0], fromto=[-0.02, 0, 0.02, *(p * 0.95)], mass=0.3, contype=4, conaffinity=3, rgba=[0.25, 0.27, 0.30, 1])
        for x in ('fork_arm/wrist_3', 'fork_arm/wrist_2', 'fork_arm/wrist_1'):
            s.add_exclude(bodyname1=x, bodyname2='wedge')
        s.add_exclude(bodyname1='rod_arm/wrist_3', bodyname2='rod')

    def gently(self, yes):
        self.rod.soft = 0.25 if yes else 1.0

    def fly(self, name, n, x, R, watch=None, guess=None, over=False):
        """The empty bar or fork goes somewhere else: all joints of the arm at once, each evenly, until the tool is at ``x``, ``R``. ``over``: high over the person on the way."""
        which = 'rod' if n == 'bar' else 'fork'
        a, d = getattr(self, which), self.d
        q = [d.qpos[a.q].copy()]
        for y, S in ([(np.array([0.0, x[1], 1.30]), R)] if over else []) + [(x, R)]:
            r, g = np.random.default_rng(0), GUESS[guess or which]
            for k in range(12):                                        # the first try starts at the guess, the others near it
                q1, miss = self.own[which].solve(g + (0.3 * r.normal(size=6) if k else 0), y, S, tries=200)
                if miss < 2e-3 and np.abs(q1 - g).max() < 1.8:
                    break
            else:
                self.why = 'the %s arm cannot reach this' % which
                return False
            q.append(q1)
        for q0, q1 in zip(q, q[1:]):
            T, t0 = float(np.max(np.abs(q1 - q0))) / 1.2 * 1.5, d.time

            def each():
                u = min(1.0, (d.time + DT - t0) / T)
                a.hold = q0 + u * u * (3 - 2 * u) * (q1 - q0)
            if not self.until(name, lambda: d.time - t0 >= T, T + 1, each, watch):
                return False
        a.hold = None
        setattr(self, n + '_at', np.asarray(x, float))
        setattr(self, n + '_R', R)
        return True

    ASIDE = 'bar'

    def aside_tool(self, x, b):
        """The turning arm lays the lower arm aside with its bar, in line with the forearm; the flange leans away from the trunk."""
        return x + [0, 0, 0.01 - LOW], about_z(b) @ about_y(math.pi + math.radians(15))

    def bind_carriers(self):
        m = self.m
        self.rod, self.fork = Arm(m, 'rod_arm', 'clips'), Arm(m, 'fork_arm', 'fork')
        self.clips = [m.equality('clip%d' % k).id for k in range(2)]
        for k, y in zip(self.clips, (-CLIP, CLIP)):
            m.eq_data[k, :6] = [0, y, 0, 0, y, 0]
        self.held = False
        self.lean = LEAN[0]
        turn, at = fork_mount()
        self.own = dict(rod=ur30.Arm(PLACE['rod'], (0, 0, BAR), np.eye(3)), fork=ur30.Arm(PLACE['fork'], at, turn))
        names = [m.body(b).name for b in range(m.nbody)]
        self.robot = np.array([names[b].startswith(('rod_arm/', 'fork_arm/', 'clips')) or names[b] == 'fork' for b in m.geom_bodyid])
        self.links = np.array([names[b].startswith(('rod_arm/', 'fork_arm/', 'clips')) for b in m.geom_bodyid])
        self.lower = np.array([names[b].startswith(PREFIX + 'left_') and names[b].endswith(('arm', 'hand')) for b in m.geom_bodyid])
        self.human = np.array([names[b].startswith(PREFIX) for b in m.geom_bodyid])

    def clip_R(self, rod=np.eye(3)):
        return rod @ about_y(math.pi - self.lean)

    def jump(self, n, x, R):
        if n != 'fork':
            return super().jump(n, x, R)
        self.bar_at, self.bar_R = np.array([-0.45, self.told['mid'], 1.12]), self.clip_R()
        for k, a, x, R in (('fork', self.fork, x, R), ('rod', self.rod, self.bar_at, self.bar_R)):
            q, miss = self.own[k].solve(GUESS[k], x, R, tries=300)
            assert miss < 1e-3, (k, miss)
            self.d.qpos[a.q] = q

    def move_carriers(self):
        d, m = self.d, self.m
        u = min(1.0, getattr(self, 'way_s', 0.0) / 0.7)
        self.lean = LEAN[0] + (LEAN[1] - LEAN[0]) * u
        if self.held:
            self.bar_at, self.bar_R = self.rod_at, self.clip_R(self.rod_R)
        elif self.sheet is None or not self.sheet.tied:
            self.rod_lies()
        self.rod.act(m, d, self.bar_at, self.bar_R)
        self.fork.act(m, d, self.fork_at, self.fork_R, 1.5 * 9.81 if d.eq_active[self.carry] else 0.0)
        L = self.log
        for k in ('load', 'fast', 'links', 'bump', 'aside'):
            L.setdefault(k, 0.0)
        self.worst('load', max(self.rod.load, self.fork.load))
        self.worst('fast', max(self.rod.fast, self.fork.fast))
        f, links, bump, aside = np.zeros(6), 0.0, 0.0, 0.0
        for c in range(d.ncon):
            a, b = d.contact.geom[c]
            if self.robot[a] or self.robot[b]:
                mujoco.mj_contactForce(m, d, c, f)
                p = float(np.linalg.norm(f[:3]))
                if self.lower[a] or self.lower[b]:                     # on purpose
                    aside += p
                elif self.human[a] or self.human[b]:
                    links += p
                else:
                    bump += p
        self.worst('links', links)
        self.worst('aside', aside)
        self.worst('bump', bump)

    # ------------------------------------------------------------- taking the rod and letting it go
    def take(self, watch=None):
        """The clips go over the rod and down onto it; their mouths are 5 cm wide, so they close when both are nearer than 2.5 cm."""
        rod = self.rod_place()
        if not self.fly('the arm takes the rod', 'bar', rod + [0, 0, 0.12], self.clip_R(), watch, 'rod', over=len(self.arms) > 1):
            return False
        rod = self.rod_place()                                         # it looks again: the person may have pushed it
        if not self.glide('the arm takes the rod', 'bar', rod + [0, 0, 0.003], None, 0.10, watch):
            return False
        d, b = self.d, self.b['rod']
        R, C = d.xmat[b].reshape(3, 3), d.xmat[self.rod.tool].reshape(3, 3)
        self.missed = max(np.linalg.norm(d.xpos[b] + R @ [0, y, 0] - d.xpos[self.rod.tool] - C @ [0, y, 0]) for y in (-CLIP, CLIP))
        if self.missed > 0.025:
            self.why = 'the clips missed the rod by %.0f mm' % (1000 * self.missed)
            return False
        d.eq_active[self.clips] = 1
        self.rod_at = rod + [0, 0, 0.003]
        self.held = True
        return True

    def rod_place(self):
        """Where the rod lies, as told."""
        return self.d.xpos[self.b['rod']] + self.told_error.get('rod', 0.0)

    def let_go(self, watch=None):
        self.d.eq_active[self.clips] = 0
        self.held = False
        return self.glide('the arm goes away', 'bar', self.bar_at + [-0.05, 0, 0.30], None, 0.25, watch)
