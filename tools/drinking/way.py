"""How the cup goes to the mouth: places and tilts of the cup, the same for the ideal hand and for every robot."""
import numpy as np
from scipy.spatial.transform import Rotation

from tools.drinking.cups import RIM_HEIGHT, RIM_RADIUS

Z = np.array([0.0, 0.0, 1.0])


def cup_axes(heading, tilt):
    """(axis from bottom to rim, direction from the rim's middle to its pouring lip) at ``tilt`` rad from upright,
    leaning towards ``heading`` (horizontal unit vector)."""
    return np.cos(tilt) * Z + np.sin(tilt) * heading, -np.sin(tilt) * Z + np.cos(tilt) * heading


def cup_pose(lip, heading, tilt):
    """Pose (position, quaternion wxyz) of the cup's frame that puts the pouring lip of its rim at ``lip``."""
    axis, out = cup_axes(heading, tilt)
    pos = np.asarray(lip) - RIM_RADIUS * out - RIM_HEIGHT * axis
    # the cup's own axis is its y; its x is the axle it tilts about
    x = np.cross(axis, out)
    return pos, Rotation.from_matrix(np.column_stack([x, axis, np.cross(x, axis)])).as_quat(scalar_first=True)


def face(env):
    """(mouth, outward normal of the face, up direction of the face) in the world."""
    R = env.sim.data.xmat[env.head_id].reshape(3, 3)
    return env.target_pos.copy(), -R[:, 1], R[:, 2]


def flat(v):
    v = np.array([v[0], v[1], 0.0])
    return v / np.linalg.norm(v)


class Sips:
    """The whole way of giving a drink, as places and tilts of the cup (used by the ideal hand and by the robots).

    1. Bring the cup, tilted by ``wait`` degrees so that nothing runs out yet, to ``reach`` m in front of the mouth.
    2. Lay the rim against the lower lip: ``low`` m below the mouth and ``out`` m in front of the face.
       With ``seek``: go on for at most that many m until the rim is felt on the lip, then ``off`` m back.
    3. From ``ready`` degrees on, tilt at ``rate`` degrees per second. When ``sip`` grams have left the cup, tilt
       ``back`` degrees back, wait ``swallow`` seconds, return to ``under`` degrees below where the water ran and go
       on. ``sip`` = 0: one pull, no pauses.
    4. When no more than ``rest`` grams are left or the tilt has been at ``end`` for ``hold`` s: tilt back and take the cup away.

    What it needs to know: the mouth's place and which way the face looks, the cup's place in the hand, and how much
    water is left in the cup (a hand can weigh that).
    """
    KEYS = dict(out=0.01, low=0.01, reach=0.05, wait=75.0, ready=92.0, rate=6.0, rate_full=4.0, end=107.0, sip=5, back=12.0,
                swallow=1.4, under=4.0, hold=3.0, speed=0.15, near=0.03, look=1.0, stiff=2000.0, rest=6, error=0.0, seek=0.0,
                off=0.005)

    def __init__(self, env, lip, heading, **kw):
        self.__dict__.update(self.KEYS)
        self.__dict__.update(kw)
        self.env, self.dt = env, env.control_dt
        self.lip, self.heading, self.tilt = np.array(lip), flat(heading), 0.0
        self.stage, self.timer = 'bring', 0.0
        self.real_tilt = None         # a robot writes the cup's real tilt (degrees) here; the ideal hand need not
        self.before_sip = env.PARTICLE_COUNT
        self.seen = []
        self.wrong = np.zeros(3)      # m: how far the mouth is from where the robot is told it is
        if self.error:
            v = np.random.default_rng([360, env.sim_seed]).normal(size=3)
            self.wrong = self.error * v / np.linalg.norm(v)
        self.yaw = 0.0                # degrees: the cup comes this much from the side of where the face looks
        self.ahead, self.felt = 0.0, 0.0
        self.give = np.zeros(3)       # m: how far the cup has given way to a push

    def in_cup(self):
        env = self.env
        env.sim.kinematics()
        held = env.in_tool(env.particles.positions())
        return int(sum(held[k] for k in env.particles_in_play))

    def turn(self, towards, rate):
        d = np.clip(towards - self.tilt, -rate * self.dt, rate * self.dt)
        self.tilt += d
        return abs(towards - self.tilt) < 1e-6

    def watch(self):
        """Look at the face. The way uses the mean of the last second: a head that shakes is met in the middle."""
        mouth, normal, up = face(self.env)
        self.seen = (self.seen + [np.concatenate([mouth + self.wrong, normal, up])])[-int(round(self.look / self.dt)):]

    def come_from(self, normal):
        return Rotation.from_euler('z', self.yaw, degrees=True).apply(-flat(normal))

    def feel(self, push):
        """Give way to a push on the cup (N, world), as a soft hand does; without a push come back within a second."""
        self.felt = float(np.linalg.norm(push))
        self.give = 0.9 * self.give + np.asarray(push) / self.stiff
        self.give *= min(1.0, 0.02 / max(np.linalg.norm(self.give), 1e-9))

    def stations(self):
        """Where the cup will be: in front of the mouth, at the lips, half and fully tilted (lip, heading, rad)."""
        mouth, normal, up = face(self.env)
        mouth = mouth + self.wrong
        heading = self.come_from(normal)
        lip = mouth + self.out * normal - self.low * up
        return [(lip - self.reach * heading, heading, np.radians(self.wait))] + [
            (lip, heading, np.radians(t)) for t in (self.ready, 0.5 * (self.ready + self.end), self.end)]

    def arrived(self, lip, heading, tilt):
        """A robot has brought the cup in front of the mouth by its own way."""
        self.lip, self.heading, self.tilt, self.stage = np.array(lip), flat(heading), float(tilt), 'touch'

    def next(self):
        """(place of the pouring lip, heading, tilt in rad) for the next control step."""
        self.watch()
        mouth, normal, up = np.mean(self.seen, axis=0).reshape(3, 3)
        normal, up = normal / np.linalg.norm(normal), up / np.linalg.norm(up)
        heading = self.come_from(normal)
        goal = mouth + self.out * normal - self.low * up + self.give + self.ahead * heading
        if self.stage in ('bring', 'leave'):
            goal = goal - self.reach * heading
        self.heading = flat(self.heading + 0.15 * (heading - self.heading))
        step = goal - self.lip
        n = float(np.linalg.norm(step))
        speed = self.near if self.stage in ('touch', 'seek', 'leave') else self.speed
        self.lip = self.lip + step * min(1.0, speed * self.dt / max(n, 1e-9))
        there = n < 0.004
        if self.stage == 'bring':
            if self.turn(self.wait, 40.0) and there:
                self.stage = 'touch'
        elif self.stage == 'touch':
            if self.turn(self.ready, 40.0) and there:
                self.stage = 'seek' if self.seek else 'tilt'
                self.before_sip = self.in_cup()
        elif self.stage == 'seek':
            # go on slowly until the rim is felt on the lip, then back a little: the mouth may be further away than told
            if self.felt > 0.3:
                self.ahead -= self.off
                self.stage = 'tilt'
            elif self.ahead >= self.seek:
                self.ahead, self.stage = 0.0, 'tilt'
            else:
                self.ahead += self.near * self.dt
        elif self.stage == 'tilt':
            full = self.turn(self.end, self.rate if self.before_sip < 48 else self.rate_full)
            self.timer = self.timer + self.dt if full else 0.0
            left = self.in_cup()
            if left <= self.rest or self.timer > self.hold:
                self.stage = 'done'
            elif self.sip and self.before_sip - left >= self.sip:
                self.stage, self.timer = 'back', 0.0
                self.sip_tilt = self.tilt = self.tilt if self.real_tilt is None else self.real_tilt
        elif self.stage == 'back':
            self.timer += self.dt
            self.turn(self.sip_tilt - self.back, 60.0)
            if self.timer > self.swallow:
                self.stage = 'again'
        elif self.stage == 'again':
            if self.turn(self.sip_tilt - self.under, 60.0):
                self.stage, self.timer, self.before_sip = 'tilt', 0.0, self.in_cup()
        elif self.stage == 'done':
            if self.turn(self.wait, 40.0):
                self.stage = 'leave'
        return self.lip, self.heading, np.radians(self.tilt)
