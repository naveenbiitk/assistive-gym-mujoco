"""The whole turn, step by step, for whoever carries rod and fork: ideal hands here, robot arms in ``robot.py`` (card #379).

1. (if needed) the fork moves the person's lower arm away from the trunk; 2. the rod in the turning sheet's edge is pulled up and over until the person lies turned far enough;
3. the fork pushes the wedge in behind the back; 4. the rod goes back until the person lies on the wedge; 5. both let go and leave."""
import math

import mujoco
import numpy as np

import wedge as W
from foam import MMHG, Foam
from hands import ROD, Spring, about_y, rotvec
from person import PREFIX
from scene import BED, DT, LONG, THICK, WIDE, Bed
from sheet import Sheet


def about_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def quat(R):
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, np.asarray(R, float).ravel())
    return q


STRONGEST = 290.0                                                      # N, what a UR30 is rated for
TABLE = (-1.02, 0.74)                                                  # the wedge waits on a table beside the bed: the place (x) of its back, and the table's height, m
SET = dict(far=0.75, back=0.42, least=0.36, aside=66.0, enough=44.0, lean=45, turn=62.0, rate=8.0, stop=45.0, most=80.0, toe=0.08, deeper=0.05, low=24.0, again=2, tie=True, tight=30.0, free=10.0, beside=0.17, fast=0.10, down=6.0, level=0.45, pitch=8.0, cover=W.COVER, grip=W.GRIP)
# far: how far the rod goes when it goes by no feeling (m, for a trunk 32 cm wide), and how far back (back); least: never further back than this, the wedge arm's hand is there (m); aside: so far from the trunk the lower arm is laid first (degrees; 0: not), and from here it lies far enough (enough); lean: the rod's way, degrees from upright to the person's left; turn: how far the person is turned (degrees), and how fast (rate, down: degrees/s); toe: how far the wedge goes beyond the
# middle of the trunk as told (m); stop: N, it may stop earlier when it meets this, and always at ``most``; level: where along the trunk rod and wedge are, 0 hips, 1 chest; low: chest or hips lying less
# turned than this (degrees) is not good enough: once more, the wedge ``deeper`` (m), at most ``again`` times


class Turn(Bed):
    """``way``: 'feel' (goes by the tilt sensor and by what the hands feel) or 'set' (the same movement for everybody of this size)."""
    CARRIER = 'ideal'

    def __init__(self, who=None, way='feel', told=None, **settings):
        self.way = way
        self.set = {**SET, **settings}
        self.told_error = told or {}
        super().__init__(who)

    # ------------------------------------------------------------- the things in the scene
    def tools(self, s):
        G = mujoco.mjtGeom
        r = s.worldbody.add_body(name='rod', pos=[-0.40, 0.3, BED + 0.02], gravcomp=1.0)
        r.add_freejoint()
        r.explicitinertial, r.mass, r.ipos, r.inertia = True, 1.2, [0, 0, 0], [0.05, 0.01, 0.05]
        r.add_geom(name='rod', type=G.mjGEOM_CAPSULE, size=[0.010, 0, 0], fromto=[0, -ROD, 0, 0, ROD, 0], contype=1, conaffinity=1, rgba=[0.85, 0.35, 0.15, 1], solref=[0.03, 1], friction=[0.3, 0.005, 0.0001])
        W.add_wedge(s, [-1.0, 0, BED + 0.2])
        x, z = TABLE
        s.worldbody.add_geom(name='table', type=G.mjGEOM_BOX, size=[W.DEEP / 2 + 0.02, W.HALF, 0.012], pos=[x + W.DEEP / 2, 0.25, z - 0.012], contype=4, conaffinity=4, rgba=[0.75, 0.70, 0.62, 1])
        s.worldbody.add_geom(name='table_leg', type=G.mjGEOM_BOX, size=[0.03, 0.05, z / 2 - 0.012], pos=[x + 0.03, 0.25, z / 2 - 0.012], contype=4, conaffinity=4, rgba=[0.75, 0.70, 0.62, 1])
        self.carriers(s)
        e = s.add_equality(name='carry', type=mujoco.mjtEq.mjEQ_WELD, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='fork', name2='wedge', active=False)
        e.data[:11] = [0, 0, 0, W.DEEP, 0, -W.UP, 1, 0, 0, 0, 1]          # the wedge's place seen from the fork
        e.solref, e.solimp = [0.01, 1], [0.95, 0.99, 0.001, 0.5, 2]
        s.add_equality(name='tape', type=mujoco.mjtEq.mjEQ_WELD, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='wedge', name2='rod', active=False).solref = [0.01, 1]
        s.add_exclude(bodyname1='fork', bodyname2='wedge')

    def carriers(self, s):
        f = s.worldbody.add_body(name='fork', pos=[-1.0 - W.DEEP, 0, BED + 0.2 + W.UP], gravcomp=1.0)
        f.add_freejoint()
        W.add_fork(f)
        f.explicitinertial, f.mass, f.ipos, f.inertia = True, 2.5, [0, 0, 0], [0.04, 0.04, 0.04]

    def bind(self):
        m = self.m
        self.slope, self.sole = W.bind(m, self.set['cover'])
        self.under = Foam('flat', [WIDE, LONG, BED], self.who['mattress'], self.set['grip'], THICK, lag=1.0)
        self.b = {n: m.body(n).id for n in ('rod', 'fork', 'wedge')}
        self.carry = m.equality('carry').id
        self.sheet = None
        self.bind_carriers()
        self.pull, self.push = np.zeros(3), np.zeros(3)
        self.f_rod = self.f_fork = 0.0
        self.log, self.when = {}, {}
        self.hips_felt, self.even = 0.0, np.zeros(2)

    def bind_carriers(self):
        m = self.m
        self.rod, self.fork = Spring(m, 'rod'), Spring(m, 'fork')
        self.rod.k[:] = 4000
        self.rod.c = 100
        self.fork.k[:] = 2500
        self.fork.c = 110
        self.held = False

    def start(self):
        self.told = t = self.look()
        self.lay_rod()
        self.rack = np.array([TABLE[0] + W.DEEP, t['mid'], TABLE[1] + 0.001])          # the wedge on the table: the place of its toe
        self.on_table = True
        self.fork_at, self.fork_R = np.array([-1.0, t['mid'], 1.12]), np.eye(3)
        self.jump('fork', self.fork_at, self.fork_R)
        self.jump('wedge', self.rack, np.eye(3))

    def lay_rod(self):
        """How it is found: the sheet lies under the person, its rod beside them, outside the arm on this side."""
        t = self.told
        self.skin.move(self.d)
        y = self.skin.x[np.char.startswith(self.skin.part, 'right_') & (np.abs(self.skin.x[:, 1] - t['mid']) < ROD + 0.05)]
        x = np.array([min(t['x'] - t['half'] - self.set['beside'], y[:, 0].min() - 0.04), t['mid'], BED + 0.012])
        self.lies_at = x.copy()
        self.jump('rod', x, np.eye(3))
        v = self.m.jnt_dofadr[self.m.body_jntadr[self.b['rod']]]
        self.d.qvel[v:v + 6] = 0
        self.rod_at, self.rod_R = x, np.eye(3)

    def jump(self, n, x, R):
        q = self.m.jnt_qposadr[self.m.body_jntadr[self.b[n]]]
        self.d.qpos[q:q + 3], self.d.qpos[q + 3:q + 7] = x, quat(R)

    # ------------------------------------------------------------- what the robot is told, and what it senses
    def look(self):
        """Told once, before it starts, as a camera above the bed might say it: where chest and hips are, how wide and thick the trunk is. ``told_error``: how wrong."""
        d, m, e = self.d, self.m, self.told_error
        chest, hips = d.xpos[self.root].copy(), d.geom_xpos[m.geom(PREFIX + 'hips').id].copy()
        w = self.who
        t = dict(chest=chest[:2] + e.get('chest', 0), hips=hips[:2] + e.get('hips', 0), half=0.16 * w['trunk'] * (1 + e.get('size', 0)), thick=0.25 * w['trunk'] * (1 + e.get('size', 0)))
        k = self.set['level']
        for n, part in (('shoulder', 'upperarm'), ('elbow', 'forearm'), ('wrist', 'hand')):
            t[n] = d.xpos[m.body(PREFIX + 'left_' + part).id][:2] + e.get(n, 0)       # of the arm that will be underneath
        t['mid'] = float((1 - k) * t['hips'][1] + k * t['chest'][1])
        t['x'] = float((1 - k) * t['hips'][0] + k * t['chest'][0])
        return t

    def feel_tilt(self):
        """The tilt sensor on the chest: a small patch like those worn in hospitals. Off by a fixed error, and it trembles a little. A second one is on the hips."""
        e = self.told_error
        self.hips_felt += (self.tilt_hips + e.get('tilt2', 0.0) + e.get('noise', 0.0) * self.noise.normal() - self.hips_felt) * DT / 0.05
        return self.tilt + e.get('tilt', 0.0) + e.get('noise', 0.0) * self.noise.normal()

    # ------------------------------------------------------------- every step
    def control(self):
        m, d = self.m, self.d
        self.touch(self.slope)
        if self.on_table:
            self.jump('wedge', self.rack, np.eye(3))
            v = m.jnt_dofadr[m.body_jntadr[self.b['wedge']]]
            d.qvel[v:v + 6] = 0
        else:
            self.sole.move(d)
            self.under.act(m, d, self.sole)
        if self.sheet is not None:
            self.pull = self.sheet.act(d, self.press).copy()
        self.move_carriers()
        self.feel_forces()
        self.watch_now()

    def rod_lies(self):
        """The rod on the bed: held there by its friction, at most 5 N."""
        d, b = self.d, self.b['rod']
        v = self.m.jnt_dofadr[self.m.body_jntadr[b]]
        e = self.lies_at - d.xpos[b]
        self.lies_at[:2] -= e[:2] - np.clip(e[:2], -0.005, 0.005)      # pushed harder it slides along
        d.xfrc_applied[b, :3] += np.clip(1000 * e, -5, 5) * [1, 1, 4] - 40 * d.qvel[v:v + 3]
        d.xfrc_applied[b, 3:] += 10 * rotvec(d.xmat[b].reshape(3, 3).T) - 0.5 * d.cvel[b, :3]

    def press_on_tape(self):
        """The rod is pressed on the hook tape where it is now: from here on it is one with the wedge."""
        d, m = self.d, self.m
        w, b, k = self.b['wedge'], self.b['rod'], m.equality('tape').id
        R = d.xmat[w].reshape(3, 3)
        m.eq_data[k, :11] = [0, 0, 0, *(R.T @ (d.xpos[b] - d.xpos[w])), *quat(R.T @ d.xmat[b].reshape(3, 3)), 1]
        d.eq_active[k] = 1

    def move_carriers(self):
        for n, s, x, R in (('rod', self.rod, self.rod_at, self.rod_R), ('fork', self.fork, self.fork_at, self.fork_R)):
            if n == 'rod' and not self.held:
                if not (self.sheet is not None and self.sheet.tied):
                    self.rod_lies()
                continue
            s.x, s.R = x, R
            s.act(self.m, self.d)

    def feel_forces(self):
        """What a force sensor in the wrist says: N on the rod's hand, and how hard the fork has to push towards the person. ``force``: how wrong the sensors are (N)."""
        e = self.told_error.get('force', (0.0, 0.0))
        self.f_rod += ((np.linalg.norm(self.rod.f) if self.held else 0.0) + e[0] - self.f_rod) * DT / 0.05
        self.f_fork += (float(self.fork.f[0]) + e[1] - self.f_fork) * DT / 0.05

    def worst(self, k, v):
        if v > self.log.get(k, 0.0):
            self.log[k], self.when[k] = float(v), (round(self.d.time, 1), self.stage)

    def watch_now(self):
        """The worst of everything, at every step. Pull and press of the sheet: averaged over 50 ms, because a strip that finds a new way round the body can jump for a step or two."""
        L, d = self.log, self.d
        self.even += (np.array([np.linalg.norm(self.pull), self.sheet.hardest() if self.sheet is not None else 0.0]) - self.even) * DT / 0.05
        if 'pull' not in L:
            L.update(pull=0.0, fork=0.0, wrap=0.0, twist=0.0, bend=0.0, neck=0.0, speed=0.0, strip=0.0, arm_worst=0.0, slid=0.0)
        for k, v in (('pull', self.even[0]), ('fork', abs(self.f_fork)), ('twist', abs(self.angle('j_waist_z'))), ('bend', abs(self.angle('j_waist_y'))),
                     ('neck', abs(self.angle('j_head_z'))), ('speed', abs(math.degrees(d.cvel[self.root, 1])))):
            self.worst(k, v)
        if self.steps % 10 == 0:
            self.worst('arm_worst', max(self.arm_load(), 0.0))
        if self.sheet is not None:
            self.worst('strip', self.sheet.T.max())
            self.worst('slid', self.sheet.slid.max())
            self.worst('wrap', self.even[1])

    # ------------------------------------------------------------- the parts of the routine
    def go(self, watch=None, **rest):
        self.tries, self.extra = 0, 0.0
        if not (self.settle(watch) and self.arm_aside(watch) and self.fetch(watch) and self.take(watch)):
            return False
        while True:
            if not (self.turn_over(watch) and self.wedge_in(watch) and self.lay_back(watch)):
                return False
            if self.way == 'set':
                break
            ok = self.holds(watch)
            if ok is None:
                return False
            if ok or self.tries >= self.set['again']:
                break
            self.tries += 1
            self.extra += self.set['deeper']
        return self.leave(watch) and self.rest(watch, **rest)

    def holds(self, watch=None):
        """The test before letting go: the fork stops holding the wedge for three seconds. Do chest and hips stay turned?"""
        def each():
            self.sense()
            self.fork_at = self.d.xpos[self.b['fork']].copy()
        a, least = self.tilt_felt, [90.0]

        def felt():
            each()
            least[0] = min(least[0], self.tilt_felt, self.hips_felt)
        if not self.until('does it hold?', lambda: False, 3.0, felt, watch):
            return None
        return least[0] > self.set['low'] and a - self.tilt_felt < 4

    def sense(self):
        t = self.feel_tilt()
        self.tilt_felt += (t - self.tilt_felt) * DT / 0.05
        self.rate_felt += ((self.tilt_felt - self.tilt_old) / DT - self.rate_felt) * DT / 0.15
        self.tilt_old = self.tilt_felt

    def until(self, name, done, most, each=None, watch=None):
        self.stage, t0 = name, self.d.time
        while self.d.time - t0 < most:
            if each is not None:
                each()
            if not self.step():
                return False
            if watch is not None and int(round(self.d.time / DT)) % 50 == 0:
                watch(self)
            if done():
                break
        return True

    def glide(self, name, n, x1, R1=None, v=0.15, watch=None):
        """Moves rod or fork ('rod', 'fork') evenly to a place."""
        x0, R0 = getattr(self, n + '_at').copy(), getattr(self, n + '_R').copy()
        R1 = R0 if R1 is None else R1
        turn = rotvec(R1 @ R0.T)
        T = max(np.linalg.norm(x1 - x0) / v * 1.5, np.linalg.norm(turn) / 0.8 * 1.5, 0.1)
        t0 = self.d.time

        def each():
            u = min(1.0, (self.d.time + DT - t0) / T)
            u = u * u * (3 - 2 * u)
            q, A = np.zeros(4), np.zeros(9)
            a = np.linalg.norm(turn)
            mujoco.mju_axisAngle2Quat(q, turn / a if a > 1e-9 else np.array([1.0, 0, 0]), a * u)
            mujoco.mju_quat2Mat(A, q)
            setattr(self, n + '_at', x0 + u * (x1 - x0))
            setattr(self, n + '_R', A.reshape(3, 3) @ R0)
        return self.until(name, lambda: self.d.time - t0 >= T, T + 1, each, watch)

    def settle(self, watch=None):
        ok = self.until('the person lies on the back', lambda: False, 1.5, None, watch)
        self.before = self.pressures()
        self.told = self.look()
        self.lay_rod()                                                 # only now, when the arms have come to rest
        mujoco.mj_forward(self.m, self.d)
        self.log.clear(), self.when.clear()                            # what counts begins here: before, the person only sank into the mattress
        d, t = self.d, self.told
        low, top = d.geom_xpos[self.m.geom(PREFIX + 'hips').id][1] - 0.10, d.xpos[self.root][1] + 0.17 * self.who['height']
        self.sheet = Sheet(self.m, self.skin, self.b['rod'], ROD, low, top, mu=0.5 * (self.who['mu'] + self.who.get('cloth', self.who['mu'])))      # held by skin and by mattress; ``cloth``: friction on the mattress, a check
        self.sheet.lay(d, self.press, 0.05)
        return ok

    def fly(self, name, n, x, R, watch=None, guess=None):
        """An empty hand goes somewhere else, high above the person."""
        at = getattr(self, n + '_at')
        return (self.glide(name, n, np.array([at[0], at[1], 1.2]), None, 0.4, watch) and
                self.glide(name, n, np.array([x[0], x[1], 1.2]), R, 0.4, watch) and self.glide(name, n, x, None, 0.4, watch))

    def arm_out(self, t):
        """How far the lower arm is from the trunk, degrees, as told or true."""
        a = t['elbow'] - t['shoulder']
        return math.degrees(math.atan2(a[0], -a[1]))

    def arm_aside(self, watch=None):
        """A hand (the fork's two prongs, pointing down; the robot takes its bar) goes between trunk and lower arm, a little below the elbow, and draws the arm away from the trunk along a circle round the shoulder. It looks
        again, and does it once more if the arm did not come along."""
        c, name = self.set, 'the lower arm is laid aside'
        self.arms = [self.arm_out(self.truth())]
        seen = -90.0
        for k in range(3):
            t = self.look()
            a0, a1 = math.radians(self.arm_out(t)), math.radians(c['aside'])
            if math.degrees(a0) > c['enough'] or not c['aside'] or abs(math.degrees(a0) - seen) < 4 and math.degrees(a0) > c['enough'] - 10:
                break                                                  # far enough, or it does not come further
            seen = math.degrees(a0)
            S, L = t['shoulder'], float(np.linalg.norm(t['elbow'] - t['shoulder']))
            f = t['wrist'] - t['elbow']
            b0 = math.atan2(f[0], -f[1])                               # the way the forearm points

            def place(a, b, gap, z):                                   # ``gap``: from the forearm's middle line towards the trunk
                e, f, n = S + L * np.array([math.sin(a), -math.cos(a)]), np.array([math.sin(b), -math.cos(b)]), np.array([math.cos(b), math.sin(b)])
                return self.aside_tool(np.r_[e + 0.07 * f - gap * n, z], b)
            gap = 0.075 - 0.01 * k
            n, (x, R) = self.ASIDE, place(a0, b0, gap, BED + 0.36)
            if not self.fly(name, n, x, R, watch, 'arm'):
                if k and 'reach' in self.why:                          # it has been there once: go on with the arm as it lies now
                    break
                return False
            self.gently(True)
            if not self.feel_down(name, n, place(a0, b0, gap, BED + 0.02)[0], np.array([math.cos(b0), math.sin(b0), 0]), watch):
                return False
            aside = getattr(self, n + '_at') - place(a0, b0, gap, BED + 0.02)[0]
            if aside[2] > 0.03:                                        # it did not get down between them: up, and another try
                if not self.glide(name, n, getattr(self, n + '_at') + [0, 0, 0.30], None, 0.25, watch):
                    return False
                self.gently(False)
                self.arms.append(self.arm_out(self.truth()))
                seen = -90.0
                continue
            T, t0 = L * (a1 - a0) / 0.10 * 1.5, self.d.time
            for_wrist = 0.35                                           # the forearm turns less than the arm, so that the hand stays on the bed

            def each():
                u = min(1.0, (self.d.time + DT - t0) / T)
                u = u * u * (3 - 2 * u)
                x, R = place(a0 + u * (a1 - a0), b0 + for_wrist * u * (a1 - a0), gap - 0.03 * u, BED + 0.02)
                setattr(self, n + '_at', x + (1 - u) * aside)
                setattr(self, n + '_R', R)
            if not (self.until(name, lambda: self.d.time - t0 >= T, T + 1, each, watch) and self.glide(name, n, getattr(self, n + '_at') + [0, 0, 0.34], None, 0.25, watch)):
                return False
            self.gently(False)
            self.arms.append(self.arm_out(self.truth()))
        if c['aside'] and self.arm_out(self.look()) < c['enough'] - 14:
            self.why = 'the lower arm could not be laid aside'         # better to call somebody than to turn the person onto their arm
            return False
        return True

    def feel_down(self, name, n, x, across, watch):
        """Down into the gap between trunk and arm. When it meets something (20 N) it waits there and gives way sideways until it is free: outwards when it is higher than an arm on a bed can
        be, so on the trunk or the hips; otherwise to where it is pushed."""
        at, d = getattr(self, n + '_at').copy(), self.d
        hand, z0 = getattr(self, dict(bar='rod').get(n, n)), x[2]
        out = [0.0]

        def each():
            f = hand.f
            if np.linalg.norm(f) > 20:
                way = 1.0 if at[2] - z0 > 0.10 else -math.copysign(1.0, f @ across)
                out[0] = float(np.clip(out[0] + 0.04 * DT * way, -0.04, 0.08))
            else:
                at[2] = max(z0, at[2] - (0.15 if at[2] - z0 > 0.24 else 0.07) * DT)
            setattr(self, n + '_at', at + out[0] * across)
        return self.until(name, lambda: at[2] <= z0 + 1e-6, 7.0, each, watch)

    ASIDE = 'fork'                                                     # what lays the arm aside

    def aside_tool(self, x, b):
        """Place and turn of the fork whose tips, pointing down, are at ``x`` on both sides, in line with a forearm that points to ``b``."""
        R = about_z(b) @ about_y(math.radians(80))
        return x - R @ [W.PRONG, 0, 0], R

    def gently(self, yes):
        """The fork gives way easily (a third as stiff) while it is near the person's arm."""
        self.fork.k[:] = 800 if yes else 2500
        self.fork.c = 70 if yes else 110

    def truth(self):
        d, m = self.d, self.m
        return {n: d.xpos[m.body(PREFIX + 'left_' + k).id][:2] for n, k in (('shoulder', 'upperarm'), ('elbow', 'forearm'), ('wrist', 'hand'))}

    def fetch(self, watch=None):
        """The fork takes the wedge from the table: its prongs slide into the pockets."""
        name, x = 'the fork takes the wedge', self.rack + [-W.DEEP, 0, W.UP]
        if not (self.fly(name, 'fork', x + [-0.19, 0, 0], np.eye(3), watch, 'fork') and self.glide(name, 'fork', x, None, 0.2, watch)):
            return False
        miss = np.linalg.norm(self.d.xpos[self.b['fork']] - x)
        if miss > 0.01:
            self.why = 'the fork missed the wedge by %.0f mm' % (1000 * miss)
            return False
        self.d.eq_active[self.carry] = 1
        self.on_table = False
        return self.glide(name, 'fork', x + [0, 0, 0.03], None, 0.2, watch)

    def take(self, watch=None):
        """The rod is taken in the hand."""
        self.rod_at = self.d.xpos[self.b['rod']].copy()
        self.held = True
        return True

    UP = 0.12                                                          # m, first straight up, past the arm on this side

    def along(self):
        a = math.radians(self.set['lean'])
        return np.array([math.sin(a), 0, math.cos(a)])

    def way_to(self, s):
        """Where the rod is after ``s`` metres of its way."""
        return self.rod_from + np.array([0, 0, min(s, self.UP)]) + max(0.0, s - self.UP) * self.along()

    def pitched(self, u):
        """The rod's end at the hips goes ahead a little: the pelvis with the legs is heavier to turn than the chest."""
        a = math.radians(self.set['pitch']) * min(1.0, self.way_s / 0.3)
        y = np.array([0, 1.0, 0]) * math.cos(a) - u * math.sin(a)
        x = np.cross(y, [0, 0, 1.0])
        x /= np.linalg.norm(x)
        return np.column_stack([x, y, np.cross(x, y)])

    def turn_over(self, watch=None):
        """The rod goes up and over. By feel: slower when the person comes over faster than wanted, further when they do not come."""
        c, u = self.set, self.along()
        if not self.tries:
            self.rod_from, self.way_s = self.rod_at.copy(), 0.0
            self.tilt_felt = self.tilt_old = self.tilt_start = self.feel_tilt()
            self.rate_felt = 0.0

        def each():
            self.sense()
            if self.way == 'set':
                v = c['fast'] * 0.6 if self.way_s < c['far'] * self.told['half'] / 0.16 else 0.0
            elif self.f_rod > STRONGEST:                               # the arm is not made for more
                v = -0.02
            elif self.f_rod < 20 and self.tilt_felt - self.tilt_start < 5:              # the sheet is still loose
                v = c['fast']
            else:
                want = min(c['rate'], 1.5 * (c['turn'] - self.tilt_felt))
                v = np.clip((want + 1.2 * (want - self.rate_felt)) / 170, -0.05, 0.08)
            self.way_s += v * DT
            self.rod_at, self.rod_R = self.way_to(self.way_s), self.pitched(u)
        self.hold_on = each
        far = c['far'] * self.told['half'] / 0.16
        done = (lambda: self.way_s >= far - 1e-4) if self.way == 'set' else (lambda: self.tilt_felt > c['turn'] - 1.5 and self.rate_felt < 1.5)
        return self.until('the sheet turns the person', done, 25, each, watch)

    def wedge_in(self, watch=None):
        """The wedge comes along the bed until it meets the back."""
        c, t = self.set, self.told
        keep = self.hold_on
        z = BED + W.UP - 0.004
        side = np.array([-WIDE - 0.10 - W.DEEP, t['mid'], z + 0.05])
        steps = [side, np.array([side[0] + 0.06, t['mid'], z])]                       # over the edge of the bed, down
        for x in steps if not self.tries else []:
            if not self.glide2('the wedge comes', x, 0.25, keep, watch):
                return False
        x0, s, end = self.fork_at.copy(), [0.0, 0.0], c['toe'] + t['x'] + self.extra

        def each():
            keep()
            if self.f_fork < c['most']:
                s[0] += 0.08 * DT
            s[1] = s[1] + DT if self.f_fork > c['stop'] and self.way == 'feel' else 0.0          # how long it has met something
            self.fork_at = x0 + [s[0], 0, 0]
        ok = self.until('the wedge goes behind the back', lambda: (s[1] > 0.3 and self.fork_at[0] + W.DEEP > end - 0.08) or self.fork_at[0] + W.DEEP >= end, 14, each, watch)
        self.wedge_met = self.f_fork
        return ok

    def glide2(self, name, x1, v, keep, watch):
        x0 = self.fork_at.copy()
        T, t0 = max(0.1, np.linalg.norm(x1 - x0) / v * 1.5), self.d.time

        def each():
            keep()
            u = min(1.0, (self.d.time + DT - t0) / T)
            self.fork_at = x0 + u * u * (3 - 2 * u) * (x1 - x0)
        return self.until(name, lambda: self.d.time - t0 >= T, T + 1, each, watch)

    def lay_back(self, watch=None):
        """The rod goes back, evenly, until nothing hangs on it any more. The fork holds the wedge where it is."""
        c, u, t0 = self.set, self.along(), self.d.time

        def each():
            self.sense()
            if self.way == 'set':
                v = -0.04
            else:
                v = np.clip((-c['down'] + 1.2 * (-c['down'] - self.rate_felt)) / 170, -0.07, 0.0)
                if self.d.time - t0 > 1 and self.rate_felt > -1:
                    v = -0.05
            self.way_s = max(0.0, self.way_s + v * DT)
            self.rod_at, self.rod_R = self.way_to(self.way_s), self.pitched(u)
        done = (lambda: self.way_s <= c['back']) if self.way == 'set' else (lambda: self.d.time - t0 > 1.5 and (self.f_rod < c['free'] or self.way_s <= c['least']))
        return self.until('the person comes to lie on the wedge', done, 25, each, watch)

    def leave(self, watch=None):
        """The fork slides out of the wedge; the sheet is drawn over the wedge and its rod pressed on the hook tape behind it; both hands go away."""
        c = self.set
        self.d.eq_active[self.carry] = 0
        w = self.d.xpos[self.b['fork']] + [W.DEEP, 0, -W.UP]           # where the wedge is, as the fork feels it
        if not (self.glide('the fork slides out', 'fork', self.fork_at - [0.22, 0, 0], None, 0.15, watch) and
                self.glide('the fork goes away', 'fork', self.fork_at + [-0.05, 0.10, 0.25], None, 0.25, watch) and
                self.glide('the fork goes away', 'fork', np.array([-1.0, self.told['mid'], 1.12]), None, 0.35, watch)):
            return False
        back = w + [-W.DEEP - 0.012, 0, 0]
        if self.set['tie']:
            name = 'the sheet is drawn over the wedge'
            if not self.glide(name, 'rod', back + [-0.03, 0, W.HIGH + 0.08], np.eye(3), 0.25, watch):
                return False
            self.sheet.over(self.d, self.press, self.b['wedge'], ([-W.DEEP + 0.01, -ROD, W.HIGH], [-W.DEEP + 0.01, ROD, W.HIGH]))
            x0, s = self.rod_at.copy(), [0.0, 0.0]
            fall, far = W.HIGH + 0.05, W.TAIL - 0.04

            def each():                                                # down behind the wedge, then along the tail, until the sheet is tight
                if self.f_rod < c['tight']:
                    s[0] += 0.10 * DT
                s[1] = s[1] + DT if self.f_rod > c['tight'] else 0.0
                self.rod_at = x0 - [max(0.0, s[0] - fall), 0, min(s[0], fall)]
            if not self.until(name, lambda: s[1] > 0.2 or s[0] > fall + far, 10, each, watch):
                return False
            self.down, self.loose = s[0], float(np.maximum(self.sheet.spare(self.d), 0).mean())
            self.press_on_tape()
        else:
            if not self.glide('the rod is laid down', 'rod', np.array([-WIDE - 0.02, self.told['mid'], BED + 0.20]), np.eye(3), 0.3, watch):
                return False
            self.sheet = None
            self.pull = np.zeros(3)
        return self.let_go(watch)

    def let_go(self, watch=None):
        self.held = False
        return True

    def rest(self, watch=None, long=15.0, stir=4.0, rounds=1):
        """Nobody touches the person: they lie, are shaken a little, and lie again. ``rounds``: how often."""
        self.course = []
        for k in range(rounds):
            if not self.until('left alone', lambda: False, long, None, watch):
                return False
            if not k:
                self.after, self.lies = self.pressures(), dict(chest=self.tilt, hips=self.tilt_hips)
            self.course.append(round(min(self.tilt, self.tilt_hips), 1))
            self.stir = 0.6
            if not self.until('the person stirs', lambda: False, stir, None, watch):
                return False
            self.stir = 0.0
        ok = self.until('left alone again', lambda: False, 5.0, None, watch)
        self.stays = dict(chest=self.tilt, hips=self.tilt_hips)
        self.final = self.pressures()
        x = self.skin.x[np.isin(self.skin.part, ('chest', 'waist', 'hips', 'left_pecs', 'head'))]
        self.edge = WIDE - float(x[:, 0].max())                        # m, from trunk and head to the far edge of the bed
        self.hand = WIDE - float(self.truth()['wrist'][0])             # m, from the lower wrist to that edge
        return ok

    # ------------------------------------------------------------- what the skin feels
    def pressures(self):
        """mmHg on the skin: the sacrum (mean of its patches), the hardest place anywhere on the trunk, and what the lower arm and the trunk do to each other (N)."""
        p, s = self.press / MMHG, self.skin
        trunk = np.isin(s.part, ('chest', 'waist', 'hips', 'right_pecs', 'left_pecs'))
        area = lambda k: float(s.area[k].sum() * 1e4)                                # noqa: E731
        return dict(sacrum=float(p[self.sacrum].mean()), trunk=float(p[trunk].max()), all=float(p.max()), over32=area(p > 32), touch=area(p > 1), arm=self.arm_load(), arm2=self.arm_carries('right'),
                    left_arm=float(p[np.isin(s.part, ('left_upperarm', 'left_forearm', 'left_hand'))].max()))

    def arm_carries(self, side):
        """N: how much of the body's weight rests on an arm: what all foams hold it up with, less its own weight."""
        arm = [side + '_' + k for k in ('upperarm', 'forearm', 'hand')]
        mass = sum(self.m.body_mass[self.m.body(PREFIX + k).id] for k in arm)
        return max(0.0, sum(self.load(f, arm) for f in (self.mattress, self.pillow, self.slope)) - 9.81 * mass)

    def arm_load(self, side='left'):
        """N: how hard the person's own body presses on the arm under it."""
        m, d, f, out = self.m, self.d, np.zeros(6), 0.0
        arm = {m.body(PREFIX + side + '_' + k).id for k in ('forearm', 'hand', 'upperarm')}
        for c in range(d.ncon):
            a, b = (m.geom_bodyid[g] for g in d.contact.geom[c])
            if (a in arm) != (b in arm) and all(m.body(x).name.startswith(PREFIX) for x in (a, b)):
                mujoco.mj_contactForce(m, d, c, f)
                out += float(np.linalg.norm(f[:3]))
        return out
