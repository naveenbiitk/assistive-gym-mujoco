"""What the robot sees: where the head is, how the cup sits in its hand and what must not be touched (card 364).

One or more depth cameras (``camera.py``), the head finder (``find.py``) and two corrections that make a real camera
good enough for 1 cm:

* **The camera's own place.** Robot, cup and wheelchair have known shapes. Where they appear in the picture says how
  far the camera sits from where the robot believes it sits. The error is always the same, so it averages out.
* **The cup in the hand.** The fingers let the cup shift by up to 1 cm. The camera looks at the cup, too.
"""
import mujoco
import numpy as np
from scipy.ndimage import minimum_filter
from scipy.spatial.transform import Rotation

from tools.sight.camera import FAR, FOCAL, HEIGHT, RAYS, WIDTH, DepthCamera, Known, look_at
from tools.sight.find import HeadFinder, HeadModel, cross_rows

# Where a camera can sit. 'chair': on a bent holder at the left armrest, where people have their talker or tablet.
# It stands on its short side ('upright'), so that it sees from the forearms on the armrests to the top of the head.
CHAIR = dict(eye=(0.34, -0.60, 1.0), target=(-0.03, -0.12, 1.07), upright=True)
PLACES = {'chair': CHAIR}


def picture_normals(P, ok):
    """Normals of a picture of points (h, w, 3), towards the camera; and where they are reliable."""
    dx, dy = np.zeros_like(P), np.zeros_like(P)
    dx[:, 1:-1], dy[1:-1] = P[:, 2:] - P[:, :-2], P[2:] - P[:-2]
    n = np.cross(dx, dy)
    size = np.linalg.norm(n, axis=2)
    n /= np.maximum(size, 1e-12)[..., None]
    n *= -np.sign((n * P).sum(2))[..., None]
    good = ok & (size > 0) & (np.linalg.norm(dx, axis=2) < 0.03) & (np.linalg.norm(dy, axis=2) < 0.03)
    good[:, [0, -1]] = good[[0, -1]] = False
    return n, good & (-(n * P).sum(2) > 0.25 * np.linalg.norm(P, axis=2))


def clean(R):
    """The nearest proper rotation: rounding errors would otherwise grow from picture to picture."""
    U, _, Vt = np.linalg.svd(R)
    return U @ Vt


class Still:
    """A small shift and turn, estimated better and better from many pictures (a Kalman filter)."""
    SIGMA, SHARE = 0.003, 0.02         # m, and which share of the pixels counts as independent

    def __init__(self, turn, shift, drift_turn=0.0, drift_shift=0.0):
        three = lambda x: np.broadcast_to(x, 3)
        self.info = np.diag(1 / np.r_[three(turn), three(shift)] ** 2)
        self.drift = np.diag(np.r_[three(drift_turn), three(drift_shift)] ** 2)

    def update(self, J, r, cut=0.012):
        if self.drift.any():
            self.info = np.linalg.inv(np.linalg.inv(self.info) + self.drift)
        if len(r) < 50:
            return np.zeros(6)
        w = np.clip(1 - (r / cut) ** 2, 0, None) ** 2 * self.SHARE / self.SIGMA ** 2
        H = (J * w[:, None]).T @ J
        self.info = self.info + H
        return np.linalg.solve(self.info, (J * w[:, None]).T @ r)


class Eye:
    """One camera and what it says about itself."""

    def __init__(self, env, place, rng, calibrate=True, perfect=False):
        m = env.sim.model
        body = 0 if 'body' not in place else mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, env.robot.n(place['body']))
        axes = place['axes'] if 'axes' in place else look_at(place['eye'], np.array(place['target']))
        if place.get('upright'):
            axes = np.column_stack([axes[:, 1], -axes[:, 0], axes[:, 2]])
        self.camera = DepthCamera(m, body, place['eye'], axes, rng, perfect=perfect)
        self.calibrate, self.own = calibrate, Still(np.radians(0.5), 0.005)
        self.turn, self.shift = np.eye(3), np.zeros(3)

    def pose(self, data):
        place, axes = self.camera.believed(data)
        return place + axes @ self.shift, axes @ self.turn


class Eyes:
    # The cup in the hand, in the cup's axes (y: from bottom to rim). A round cup looks the same when it turns about its
    # own axis, so there the robot goes on believing its grasp.
    SLIP = dict(turn=np.radians([4, 0.1, 4]), shift=0.005, drift_turn=np.radians([0.4, 0.01, 0.4]), drift_shift=0.0005)
    SETTLED = 5                                # pictures after which its own place is known well enough to judge the cup

    def __init__(self, env, seed, places=('chair',), calibrate=True, watch_cup=True, perfect=False):
        self.env, m = env, env.sim.model
        rng = np.random.default_rng([364, 1, seed])
        self.eyes = [Eye(env, PLACES[p] if isinstance(p, str) else p, rng, calibrate, perfect) for p in places]
        self.known, self.d = Known(env), mujoco.MjData(m)
        self.finder = HeadFinder(HeadModel())
        self.hand = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, env.robot.n(env.robot.tool_body))
        self.site = env.tool_tip_site
        self.cup_body = int(m.site_bodyid[self.site])
        joint = m.body_jntadr[self.cup_body]
        self.cup_q = int(m.jnt_qposadr[joint]) if joint >= 0 and m.jnt_type[joint] == mujoco.mjtJoint.mjJNT_FREE else None
        self.watch_cup, self.slip = watch_cup and self.cup_q is not None, Still(**self.SLIP)
        self.site_pos = m.site_pos[self.site].copy()
        q = np.zeros(9)
        mujoco.mju_quat2Mat(q, m.site_quat[self.site])
        self.site_axes = q.reshape(3, 3).copy()
        self.held = None                       # (place, axes) of the cup in the hand
        self.robot_seen = len(env.robot_geoms) > 0                 # an ideal hand has no robot
        self.cloud = []                        # points of the person
        self.pictures = self.tries = self.wait_until = 0

    # ------------------------------------------------------------------ what the robot knows without looking
    def expect(self):
        """Robot, cup and wheelchair as the robot believes they are now, in ``self.d``."""
        env, d = self.env, self.d
        d.qpos[:] = env.sim.data.qpos
        d.mocap_pos[:], d.mocap_quat[:] = env.sim.data.mocap_pos, env.sim.data.mocap_quat
        mujoco.mj_kinematics(env.sim.model, d)
        if self.held is None:
            self.held = self.in_hand(env.sim.data)
        if self.cup_q is not None and self.robot_seen:
            self.put_cup(d, *self.cup(d))

    def put_cup(self, d, pos, R):
        body = R @ self.site_axes.T
        d.qpos[self.cup_q:self.cup_q + 3] = pos - body @ self.site_pos
        d.qpos[self.cup_q + 3:self.cup_q + 7] = Rotation.from_matrix(body).as_quat(scalar_first=True)
        mujoco.mj_kinematics(self.env.sim.model, d)

    def in_hand(self, d):
        """How the cup sits in the hand when the fingers have just closed: the robot knows its own grasp."""
        H = d.xmat[self.hand].reshape(3, 3)
        return H.T @ (d.site_xpos[self.site] - d.xpos[self.hand]), H.T @ d.site_xmat[self.site].reshape(3, 3)

    def cup(self, d):
        H = d.xmat[self.hand].reshape(3, 3)
        return d.xpos[self.hand] + H @ self.held[0], H @ self.held[1]

    # ------------------------------------------------------------------ one look with every camera
    def look(self, learn=True):
        self.expect()
        self.pictures += 1
        clouds, views = [], []
        for eye in self.eyes:
            z = eye.camera.shoot(self.env.sim.data)
            place, axes = eye.pose(self.d)
            expected = self.known.picture(eye.camera, self.d, place, axes)
            if eye.calibrate or self.watch_cup:
                self.compare(eye, z, expected, place, axes)
                place, axes = eye.pose(self.d)
            person = (z > 0) & (z < minimum_filter(expected, size=5) - 0.015) & (z < 1.6)
            clouds.append(eye.camera.points(z, person) @ axes.T + place)
            views.append((z, place, axes, FOCAL))
        self.points = np.vstack(clouds)
        self.views = views
        # first it finds out where its camera is, then it looks for the head
        self.found = self.pictures >= self.SETTLED and self.finder.see(self.points, views, learn=learn)
        return self.found

    AGAIN, TRIES = 10, 6                       # control steps until it tries anew when it is not sure of the head; how often

    def find_head(self, pictures):
        """Before anything moves: True when the head has been found, surely, and seen in that many pictures. When it is not
        sure it tries again a second later, and after some tries it leaves it: then nothing moves at all."""
        now, f = self.env.iteration, self.finder
        if self.tries >= self.TRIES or now < self.wait_until:
            return False
        self.look()
        if self.pictures < self.SETTLED:
            return False
        if f.R is None or f.merit < f.SURE:
            f.forget()
            self.tries, self.wait_until = self.tries + 1, now + self.AGAIN
        return f.seen >= pictures

    def compare(self, eye, z, expected, place, axes):
        """Known things in the picture: move the camera's believed place, and the cup in the hand, so that they fit."""
        K = RAYS * expected[..., None]
        n, good = picture_normals(K, expected < FAR)
        good &= (z > 0) & (np.abs(z - expected) < 0.025)
        P, K, n = (RAYS * z[..., None])[good], K[good], n[good]
        r = ((K - P) * n).sum(1)
        pos, R = self.cup(self.d)
        c = (K @ axes.T + place - pos) @ R
        cup = (np.hypot(c[:, 0], c[:, 2]) < 0.0505) & (c[:, 1] > -0.005) & (c[:, 1] < 0.13) if self.robot_seen else np.zeros(len(r), bool)
        if eye.calibrate:
            some = ~cup & (-K[:, 2] < 1.4)
            d = eye.own.update(np.column_stack([cross_rows(P[some], n[some]), n[some]]), r[some])
            eye.shift = eye.shift + eye.turn @ d[3:]
            eye.turn = clean(eye.turn @ Rotation.from_rotvec(d[:3]).as_matrix())
        if self.watch_cup and self.pictures > self.SETTLED:
            C = axes.T @ R                                       # the cup's axes in the camera's
            middle = pos + 0.06 * R[:, 1]
            k, m = K[cup], n[cup]
            d = self.slip.update(np.column_stack([cross_rows(k - (middle - place) @ axes, m) @ C, m @ C]), -r[cup])
            H = self.d.xmat[self.hand].reshape(3, 3)
            turn = R @ Rotation.from_rotvec(d[:3]).as_matrix() @ R.T
            pos = middle + turn @ (pos - middle) + R @ d[3:]
            self.held = H.T @ (pos - self.d.xpos[self.hand]), clean(H.T @ turn @ R)

    def in_sight(self, d):
        """How much of the face the first camera would see if robot and cup were as in ``d``: 0 to 1."""
        eye, f = self.eyes[0], self.finder
        place, axes = eye.pose(d)
        known = self.known.picture(eye.camera, d, place, axes)
        v, n = f.v[f.bare] @ f.R.T + f.t, f.n[f.bare] @ f.R.T
        c = (v - place) @ axes
        z = -c[:, 2]
        col, row = (c[:, 0] / z * FOCAL + WIDTH / 2).astype(int), (-c[:, 1] / z * FOCAL + HEIGHT / 2).astype(int)
        ok = (((place - v) * n).sum(1) > 0) & (col >= 0) & (col < WIDTH) & (row >= 0) & (row < HEIGHT)
        return float((known[row[ok], col[ok]] > z[ok] - 0.01).sum() / max(ok.sum(), 1))

    def face(self):
        return self.finder.face()

    def close(self):
        for eye in self.eyes:
            eye.camera.close()
