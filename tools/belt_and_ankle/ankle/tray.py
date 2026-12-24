"""The towel comes on a thin smooth tray instead of in four ideal hands: first a tray that nobody holds (``Tray``), then the same tray in the gripper of a Stretch
robot (``StretchTray``).

Nothing is glued, sewn or tied to the towel. It lies on five flat fingers, 3 mm thick, and a low bar behind it pushes it in. When the lifted leg has come down on the towel
and still holds most of its own weight, the smooth tray slides out: the heel keeps the towel in its place. On its board the towel lies on six ribs; the fingers go in between.
"""
import math

import mujoco
import numpy as np

from assistive_mujoco.core.transforms import quat_from_euler
from assistive_mujoco.envs.agents.stretch import ARM_SEGMENTS, Stretch
from assistive_mujoco.core.sim import Simulator
from scene import BED, FINER, LENGTH, NEAR, THICK, WIDTH, Scene                                                 # noqa: F401

PITCH = 0.044
TINES = np.arange(-2, 3) * PITCH                                           # where the tray's fingers are along the leg
TINE = dict(wide=0.030, thick=0.003, tip=WIDTH / 2)                       # they end 1 cm before the towel's far edge: the soft towel touches first
BACK = -WIDTH / 2 - THICK - 0.006                                          # the bar's middle, from the towel's middle
EE = np.array([-0.195, 0.0, 0.060])                                        # the gripper's middle, from the middle of the tray's underside
GENTLE, LAG = 2.0, 0.004                                                  # under the leg: most push of the arm (N); this far behind its goal (m) it has touched something
FEEL, OUT_SPEED = np.array([0.7, 1.0]), 0.15                                # N, back and down: more than that on the tray under a lifted leg, and the towel is held back; m/s, how fast it then leaves
ENOUGH = 0.020                                                            # m: a leg that is seen to come up by less than this is too low for a towel of 24 mm on a tray of 3 mm (the heel is round, so a little less is enough)
CALM, ENOUGH_SHAKING, SHORT = 0.006, 0.030, 0.03                             # m: a leg that goes up and down by more than this shakes, and has to be this high; so far short of its place the towel still lies well under the heel
SMOOTH = 0.2                                                              # friction of the polished tines on cloth (assumed)
BOARD, RIB = np.array([-0.24, -1.45]), dict(wide=0.005, high=0.014)          # the board with the towel stands at the foot end of the bed


def box(name, lo, hi, rgba, more=''):
    lo, hi = np.array(lo), np.array(hi)
    return '<geom name="%s" type="box" pos="%g %g %g" size="%g %g %g" rgba="%s" %s/>' % (name, *(lo + hi) / 2, *(hi - lo) / 2, rgba, more)


def tray_geoms(at):
    """The tray's shapes, with the middle of its underside at ``at``."""
    x, y, z = at
    steel, out = '.55 .58 .62 1', []
    hit = 'contype="1" conaffinity="4" priority="2" friction="%g .005 .0001" solref=".006 1"' % SMOOTH
    for i, t in enumerate(TINES):
        out.append(box('tray_tine%d' % i, (x + BACK, y + t - TINE['wide'] / 2, z), (x + TINE['tip'], y + t + TINE['wide'] / 2, z + TINE['thick']), steel, hit + ' mass=".018"'))
    out.append(box('tray_bar', (x + BACK - 0.004, y - LENGTH / 2 + 0.01, z), (x + BACK + 0.004, y + LENGTH / 2 - 0.01, z + 0.026), steel, hit + ' mass=".05"'))
    out.append('<geom name="tray_stem" type="capsule" fromto="%g %g %g %g %g %g" size=".006" rgba="%s" %s mass=".03"/>' % (x + BACK, y, z + 0.018, *(np.array(at) + EE + [0.01, 0, 0]), steel, hit))
    return ''.join(out)


class Tray(Scene):
    """A tray that nobody holds."""
    def towel_start(self, V):
        self.start = np.array([*BOARD, BED])                              # top of the board
        return self.start + [0, 0, THICK + 0.001] - V.mean(axis=0)

    def board_xml(self):
        x, y, z = self.start
        wood, hit = '.62 .43 .27 1', 'contype="1" conaffinity="7"'
        half, ribs = WIDTH / 2 + THICK, (np.arange(6) - 2.5) * PITCH
        out, e = [box('board', (x - half - 0.01, y - 0.14, z - 0.05), (x + half + 0.03, y + 0.14, z - RIB['high']), wood, hit)], (-0.14, 0.14)
        out += [box('rib%d' % k, (x - half, y + r - RIB['wide'] / 2, z - RIB['high']), (x + half + 0.03, y + r + RIB['wide'] / 2, z), wood, hit) for k, r in enumerate(ribs)]
        out.append(box('stop', (x + half + 0.004, y + e[0], z), (x + half + 0.018, y + e[-1], z + 0.012), wood, hit))
        out.append(box('boardleg', (x - 0.03, y - 0.03, 0), (x + 0.03, y + 0.03, z - 0.05), '.5 .35 .22 1', 'contype="0" conaffinity="0"'))
        return ''.join(out)

    def tray_home(self):
        return self.start + [-0.30, 0, -RIB['high'] + 0.005]           # in front of the grooves, at their height

    def carrier_xml(self, V):
        slides = ''.join('<joint name="tray_%s" type="slide" axis="%s"/>' % a for a in (('x', '1 0 0'), ('y', '0 1 0'), ('z', '0 0 1')))
        return self.board_xml() + '<body name="tray" gravcomp="1" pos="%g %g %g">%s%s</body>' % (*self.tray_home(), slides, tray_geoms((0, 0, 0)))

    def add_carrier(self, s, V):
        for a in 'xyz':
            s.add_actuator(name='tray_' + a, target='tray_' + a, trntype=mujoco.mjtTrn.mjTRN_JOINT).set_to_position(kp=20000.0, kv=300.0)

    def bind_carrier(self):
        m = self.m
        self.tool = [g for g in range(m.ngeom) if m.geom(g).name.startswith('tray_')]
        self.pad, self.hold = [], np.zeros(0, int)
        self.trayb, self.drive = m.body('tray').id, np.array([m.actuator('tray_' + a).id for a in 'xyz'])
        self.goal = self.tray_home()

    def park(self, x):
        pass

    def tray_at(self):
        """The middle of the tray's underside."""
        return self.d.xpos[self.trayb].copy()

    def strength(self, force):
        pass

    def follow(self, goal):
        self.d.ctrl[self.drive] = goal - self.tray_home()

    def forces(self):
        """Also what a force sensor in the gripper feels: how hard towel and leg press the tray back (x) and down (z), N, over about 0.03 s, less the towel's weight."""
        out = super().forces()
        if self.stage == 'leg up':
            self.rise.append(float(self.d.geom_xpos[self.foot_g][2] - self.foot0[2]))
        if self.feels:
            m, d, f, F, all_ = self.m, self.d, np.zeros(6), np.zeros(3), np.zeros(3)
            for i in np.flatnonzero(self.is_tool[d.contact.geom[:d.ncon]].any(axis=1)):
                g = d.contact.geom[i]
                other = int(g[0] if self.is_tool[g[1]] else g[1])
                if other >= 0 and not self.is_human[other]:             # the board or the mattress: the arm's own business
                    continue
                mujoco.mj_contactForce(m, d, i, f)
                mujoco.mju_mulMatTVec(F, d.contact.frame[i].reshape(3, 3), f[:3])
                all_ += F if self.is_tool[g[1]] else -F                 # on the tray
            self.halt = self.halt or bool((self.felt > FEEL).any())
            self.felt += m.opt.timestep / 0.03 * (np.array([-all_[0], -all_[2] - 0.74]) - self.felt)
        return out

    rise, seen_up = [], 0.0
    feels, felt, halt, touchy = False, np.zeros(2), False, False

    def goto(self, name, seconds, goal, gentle=False, **k):
        """The tray goes softly to ``goal``. ``gentle``: with little force, and it stays where something holds it up."""
        a, b, held = self.goal.copy(), np.array(goal, dtype=float), []
        self.strength(GENTLE if gentle else None)

        def guide(u):
            if gentle and not held and self.goal[0] - self.tray_at()[0] > LAG:
                b[:] = self.tray_at() - [LAG, 0, 0]
                b[2] = goal[2]
                held.append(u)
            self.goal = b.copy() if held else a + (b - a) * u
            self.follow(self.goal)
        if not self.move(name, seconds, guide=guide, **k):
            return False
        if self.halt:
            return True
        for _ in range(20):                                                # a robot may still be on its way
            if np.abs(self.tray_at() - b).max() < 0.004:
                break
            if not self.move(name, 0.1, guide=lambda u: self.follow(b), watch=k.get('watch')):
                return False
        return True


def ee_turn():
    """How the gripper's body is turned when the arm points across the bed (the arm only slides, so it stays so)."""
    s = mujoco.MjSpec()
    Stretch().add_to_scene(s, 'bed_bathing', np.zeros(3), quat_from_euler([0, 0, math.pi / 2]))
    m = s.compile()
    d = mujoco.MjData(m)
    mujoco.mj_kinematics(m, d)
    b, site = m.body('robot/link_grasp_center').id, m.site('robot/end_effector').id
    return d.xquat[b].copy(), d.xmat[b].reshape(3, 3).T @ (d.site_xpos[site] - d.xpos[b])


class StretchTray(Tray):
    """The tray is held in the gripper of a Hello Robot Stretch, which drives beside the bed on its wheels: along the bed with the wheels, across it with the telescopic
    arm, up and down with the lift. Its motors have the gym's own speed and force limits."""
    BASE = -1.10                                                           # the robot's middle, across the bed (m), at most so near; the bed's edge is at -0.6
    TOP = dict(drive=0.3, spin=0.5, lift=0.15, arm=0.05)                    # largest speeds: m/s, rad/s, m/s, m/s of each of the arm's four parts

    def carrier_xml(self, V):
        return self.board_xml()

    def add_carrier(self, s, V):
        self.robot = r = Stretch()
        h = self.tray_home()
        r.add_to_scene(s, 'bed_bathing', np.array([self.BASE, h[1] - 0.086, 0.09]), quat_from_euler([0, 0, math.pi / 2]))
        q, at = ee_turn()
        back = q * [1, -1, -1, -1]
        R = np.zeros(9)
        mujoco.mju_quat2Mat(R, back)
        b = s.body(r.n('link_grasp_center')).add_body(name='tray', quat=back, pos=at - R.reshape(3, 3) @ EE)
        for g in mujoco.MjSpec.from_string('<mujoco><worldbody><body name="b">%s</body></worldbody></mujoco>' % tray_geoms((0, 0, 0))).geoms:
            b.add_geom(name=g.name, type=g.type, pos=g.pos, quat=g.quat, size=g.size, fromto=g.fromto, rgba=g.rgba, mass=g.mass, contype=g.contype, conaffinity=g.conaffinity,
                       priority=g.priority, friction=g.friction, solref=g.solref)
        for x in s.bodies:                                                  # the stem goes in between the gripper's fingers
            if x.name.startswith('robot/link_gripper') or x.name in ('robot/link_wrist_yaw', 'robot/link_arm_l0'):
                s.add_exclude(bodyname1=x.name, bodyname2='tray')

    def bind_carrier(self):
        m, r = self.m, self.robot
        r.finalize(m)
        r.contact_settings(m)
        self.sim = Simulator(m, m.opt.timestep, m.opt.gravity.copy(), 1)
        q, self.d = self.d.qpos.copy(), self.sim.data
        r.bind(self.sim)
        self.d.qpos[:] = q
        r.set_floor_friction(0.8)
        self.rate = np.asarray(r.servo_rate, dtype=float)
        self.sim.set_servos(r.actuators, self.rate, r.servo_force_limit)
        self.trayb, self.slide = m.body('tray').id, [m.jnt_dofadr[m.joint(r.n(j)).id] for j in (r.lift_joint, *ARM_SEGMENTS)]
        self.motor = m.jnt_qposadr[m.actuator_trnid[r.actuators, 0]]
        self.tool = [g for g in range(m.ngeom) if m.body(int(m.geom_bodyid[g])).name.startswith(('robot/', 'tray')) and m.geom_contype[g]]
        self.rise = []
        self.pad, self.hold, self.goal, self.was, self.n = [], np.zeros(0, int), self.tray_home(), self.tray_home(), 0
        self.park(self.BASE)

    def park(self, x):
        """Before anything moves: the robot stands on the line it will drive on, the tray in front of the board."""
        m, d, r, h = self.m, self.d, self.robot, self.tray_home() + EE
        self.base_x = x
        for j, v in ((r.lift_joint, h[2] - 0.023), *((a, max(h[0] - x - 0.35, 0.0) / 4) for a in ARM_SEGMENTS)):
            d.qpos[m.jnt_qposadr[m.joint(r.n(j)).id]] = v
        self.sim.forward()
        d.qpos[r.base_free_qadr] += x - r.base_pose()[0][0]
        self.sim.forward()
        self.goal = self.was = self.tray_at()

    def tick(self):
        self.sim.physics_step()

    def strength(self, force):
        """The most the arm pushes across the bed, N (``None``: what its motors can)."""
        limit = np.array(self.robot.servo_force_limit, dtype=float)
        if force is not None:
            limit[3:7] = force
        self.sim.set_servos(self.robot.actuators, self.rate, limit)

    def follow(self, goal):
        """A hundred times a second: the wheels follow the goal along the bed and keep the robot parallel to it, the arm across, the lift up and down."""
        self.n += 1
        if self.n % (5 * FINER):
            return
        m, d, r, T = self.m, self.d, self.robot, self.TOP
        (across, along, up), self.was = (goal - self.was) / (5 * FINER * m.opt.timestep), goal.copy()
        (x, _, _), w = r.base_pose()
        yaw, err = math.atan2(2 * (w[0] * w[3] + w[1] * w[2]), 1 - 2 * (w[2] ** 2 + w[3] ** 2)), goal - self.tray_at()
        turn = math.pi / 2 + float(np.clip((x - self.base_x) * 2, -0.12, 0.12)) * (abs(along) > 0.02) - yaw
        v = float(np.clip(along + 2.0 * err[1], -T['drive'], T['drive']))
        spin = float(np.clip(2 * math.atan2(math.sin(turn), math.cos(turn)), -T['spin'], T['spin']))
        lift, arm = up + 6 * err[2], (across + 6 * err[0]) / 4
        speed = np.array([(v + spin * 0.158) / 0.0508, (v - spin * 0.158) / 0.0508, np.clip(lift, -T['lift'], T['lift']), *[np.clip(arm, -T['arm'], T['arm'])] * 4, 0.0])
        q = d.qpos[self.motor] + speed / self.rate
        q[2], q[3:7], q[7] = np.clip(q[2], 0, 1.1), np.clip(q[3:7], 0, 0.13), 0.0
        d.ctrl[r.actuators] = q


def place(s, off, more, still, watch):
    """Take the towel from its board, carry it to the bed, wait beside the leg; leg up, in, leg down on the towel, and the tray slides out."""
    at = s.aim(off, more.get('beyond', 0.01), more.get('spare', 0.015), more.get('knee', 0.0))
    for g in s.tool:                                                       # another friction of the tray on the towel
        if 'smooth' in more and s.m.geom(g).name.startswith('tray_'):
            s.m.geom_friction[g, 0] = more['smooth']
    reach = LENGTH / 2 + THICK
    wait = np.array([s.side((at[1] - reach, at[1] + reach)) + off[0] - more.get('gap', 0.05) - WIDTH / 2 - THICK, at[1]])
    s.park(float(np.clip(min(wait[0], at[0] - 0.24) + EE[0] - 0.36, -1.25, StretchTray.BASE)))        # near enough for the heel, far enough to wait beside the leg
    z0, low, down = s.start[2] - RIB['high'] + 0.005, BED + 0.004, BED - 0.001
    if not s.goto('settle', 1.0, s.tray_home(), watch=watch) or not s.goto('tray under the towel', 2.5, [*BOARD, z0], watch=watch) or not s.goto('lift', 1.2, [*BOARD, BED + 0.06], watch=watch):
        return False
    if not s.goto('back', 1.2, [wait[0], BOARD[1], BED + 0.06], watch=watch) or not s.goto('along the bed', more.get('drive', 4.0), [*wait, BED + 0.06], watch=watch):
        return False
    if not s.goto('low beside the leg', 1.2, [*wait, low], watch=watch):
        return False
    s.touchy, s.see_up = bool(more.get('touchy')), float(np.random.default_rng([373, int(1e6 * s.foot0[1]) % 2 ** 31]).uniform(-0.005, 0.005))

    def again():
        if not s.goto('leg down again', 1.8, [*wait, low], leg=None if still else s.down, watch=watch):
            return False
        s.sunk, s.rise = 0.0, []
        return s.goto('leg rests between', more.get('rest', 3.0), [*wait, low], watch=watch)
    for s.tries in range(1, 1 + int(more.get('tries', 3) if s.touchy else 1)):
        if not s.goto('leg up', 1.8, [*wait, low], leg=None if still else s.raised, watch=watch):
            return False
        # the camera may see the leg in a wrong place, but how far it has come up it sees to 5 mm: the lowest of the last 0.3 s, so that a shaking leg counts where it is lowest
        end = s.rise[-int(0.3 / s.m.opt.timestep):]
        s.seen_up, s.swing = min(end) + s.see_up, max(end) - min(end)
        s.halt, s.feels, s.felt = s.touchy and s.seen_up < (ENOUGH if s.swing < CALM else ENOUGH_SHAKING), s.touchy, np.zeros(2)
        if s.halt:                                                         # too low for the towel: the robot does not go in, the leg may come down and rest
            s.halt = False
            if not again():
                return False
            continue
        ok = s.goto('under the leg', max(1.8, (at[0] - wait[0]) / 0.105), [*at, low], gentle=True, watch=watch)
        s.feels = False
        if not ok:
            return False
        if not s.halt or at[0] - s.tray_at()[0] < SHORT:                   # nothing held it back, or it is far enough in: it stays there
            s.halt, s.goal = False, s.tray_at() if s.halt else s.goal
            break
        # something holds the towel back: out again with it at once, while the leg is still up; then the leg may come down and rest
        s.halt, s.goal = False, s.tray_at()
        if not s.goto('back out', max(0.5, (s.goal[0] - wait[0]) / OUT_SPEED), [*wait, low], watch=watch) or not again():
            return False
    else:
        s.why = 'the leg is too low, the robot took the towel out again'
        return False
    x = s.goal[0]                                                          # where the tray has come to
    s.short = at[0] - x
    if not s.goto('down', 0.2, [x, at[1], down], watch=watch):
        return False
    s.resting = True
    if not s.goto('leg down on the towel', 1.8, [x, at[1], down], leg=None if still else s.down, watch=watch):
        return False
    if more.get('early'):                                                  # the person lets the leg lie with its whole weight before the tray is out
        s.steady()
        if not s.goto('leg rests early', 1.0, [x, at[1], down], relax=(1, 0), watch=watch):
            return False
    s.left, s.leg_was = s.d.flexvert_xpos.mean(axis=0), s.d.geom_xpos[s.foot_g].copy()
    if not s.goto('tray out', more.get('out', 1.5), [at[0] - 0.24, at[1], down], watch=watch):
        return False
    s.towel_moved, s.leg_moved = s.d.flexvert_xpos.mean(axis=0) - s.left, s.d.geom_xpos[s.foot_g] - s.leg_was
    return True
