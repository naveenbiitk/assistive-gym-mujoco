"""A depth camera with a real one's faults, and what a robot may take away from its picture (card 364).

Only depth, no colour: nobody's photo is taken. The picture is MuJoCo's own depth picture of the scene with

* noise as Intel gives it for its stereo cameras: distance^2 x 0.08 pixel / (focal length x 50 mm baseline), so
  1.3 mm at 60 cm; half of it is shared by neighbouring pixels, as stereo matching does;
* no reading where only one of the two lenses sees the point, on surfaces seen very flat, at most edges, and 1 %
  anywhere;
* a mounting error: the camera sits a few mm and a fraction of a degree from where the robot believes it sits.
"""
import mujoco
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial.transform import Rotation

WIDTH, HEIGHT, FOVY = 424, 240, 56.0           # half of an Intel D435's 848 x 480
FOCAL = 0.5 * HEIGHT / np.tan(np.radians(FOVY) / 2)
BASELINE = 0.05
SUBPIXEL = 0.08 * WIDTH / 848                  # Intel's 0.08 pixel is at the full width
MOUNT_MM, MOUNT_DEG = 3.0, 0.3                 # standard deviation per axis of the mounting error
NEAR, FAR = 0.17, 3.0

_u, _v = np.meshgrid(np.arange(WIDTH) + 0.5 - WIDTH / 2, np.arange(HEIGHT) + 0.5 - HEIGHT / 2)
RAYS = np.dstack([_u / FOCAL, -_v / FOCAL, -np.ones_like(_u)])       # MuJoCo's camera looks along its -z, y is up


def look_at(eye, target, up=(0, 0, 1)):
    """Axes (columns x right, y up, z backwards) of a camera at ``eye`` that looks at ``target``."""
    z = np.asarray(eye, float) - target
    z /= np.linalg.norm(z)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])


def mounting_error(rng, mm=MOUNT_MM, deg=MOUNT_DEG):
    return 0.001 * mm * rng.normal(size=3), Rotation.from_rotvec(np.radians(deg) * rng.normal(size=3)).as_matrix()


class DepthCamera:
    """A camera fixed to ``body`` (0: the world) at ``pos`` and ``axes`` in that body's frame, as the robot believes."""

    def __init__(self, model, body, pos, axes, rng, perfect=False, mount=None):
        self.model, self.body, self.pos, self.axes = model, body, np.asarray(pos, float), np.asarray(axes, float)
        self.rng, self.perfect = rng, perfect
        off, turn = mounting_error(rng) if mount is None else mount
        self.off, self.turn = (np.zeros(3), np.eye(3)) if perfect else (off, turn)
        model.vis.global_.offwidth = max(int(model.vis.global_.offwidth), WIDTH)
        model.vis.global_.offheight = max(int(model.vis.global_.offheight), HEIGHT)
        self.renderer = mujoco.Renderer(model, HEIGHT, WIDTH)
        self.renderer.enable_depth_rendering()
        for flag in ('SHADOW', 'REFLECTION', 'SKYBOX', 'HAZE', 'FOG'):
            self.renderer.scene.flags[getattr(mujoco.mjtRndFlag, 'mjRND_' + flag)] = 0
        self.option = mujoco.MjvOption()
        self.option.geomgroup[:] = [1, 1, 1, 0, 0, 0]
        self.cam = mujoco.MjvCamera()

    def believed(self, data):
        """(place, axes) of the camera in the world as the robot believes it."""
        R = data.xmat[self.body].reshape(3, 3)
        return data.xpos[self.body] + R @ self.pos, R @ self.axes

    def depth(self, data, place, axes):
        """MuJoCo's depth picture (m along the view) from there."""
        r = self.renderer
        r.update_scene(data, self.cam, self.option)
        for eye in r.scene.camera:
            eye.pos[:], eye.forward[:], eye.up[:] = place, -axes[:, 2], axes[:, 1]
            near = eye.frustum_near
            eye.frustum_top, eye.frustum_bottom = near * np.tan(np.radians(FOVY) / 2), -near * np.tan(np.radians(FOVY) / 2)
            eye.frustum_center, eye.frustum_width = 0, 0
        return r.render().astype(np.float64)

    def shoot(self, data):
        """What the camera measures: a depth picture, 0 where it has no reading."""
        place, axes = self.believed(data)
        z = self.depth(data, place + axes @ self.off, axes @ self.turn)
        if self.perfect:
            return np.where(z < FAR, z, 0.0)
        return self.spoil(z)

    def spoil(self, z):
        rng = self.rng
        z = np.clip(z, 1e-3, 50.0)
        disparity = FOCAL * BASELINE / z
        # where the second lens, to the right, does not see the point: something nearer lies over it there
        column = np.arange(WIDTH) - disparity
        beyond = np.minimum.accumulate(column[:, ::-1], axis=1)[:, ::-1]
        hidden = np.zeros_like(z, bool)
        hidden[:, :-1] = beyond[:, 1:] < column[:, :-1] - 1.0
        gx, gy = np.abs(np.diff(z, axis=1, prepend=z[:, :1])), np.abs(np.diff(z, axis=0, prepend=z[:1]))
        edge = np.maximum(gx, gy) > 0.02
        near_edge = gaussian_filter(edge.astype(float), 1.0) > 0.15
        flat = np.maximum(gx, gy) > z / FOCAL * np.tan(np.radians(78))
        lost = hidden | (near_edge & (rng.random(z.shape) < 0.7)) | flat | (rng.random(z.shape) < 0.01)
        lost |= (z < NEAR) | (z > FAR)
        shared = gaussian_filter(rng.normal(size=z.shape), 2.0) * (2 * np.sqrt(np.pi) * 2.0)
        noise = SUBPIXEL * np.sqrt(0.5) * (rng.normal(size=z.shape) + shared)
        out = FOCAL * BASELINE / np.maximum(disparity + noise, 1e-3)
        out[lost] = 0.0
        return out

    def points(self, picture, mask=None, step=1):
        """Points in the camera's frame of the pixels with a reading."""
        ok = picture > 0
        if mask is not None:
            ok &= mask
        if step > 1:
            grid = np.zeros_like(ok)
            grid[::step, ::step] = True
            ok &= grid
        return RAYS[ok] * picture[ok][:, None]

    def close(self):
        self.renderer.close()


class Known:
    """What the robot expects to see of itself, its cup and the wheelchair: the same picture without the person."""

    def __init__(self, env):
        m = env.sim.model
        gone = set(env.human.visual_geoms) | set(int(g) for g in env.particles.geoms)
        gone |= {g for g in range(m.ngeom) if m.body_mocapid[m.geom_bodyid[g]] == env.target_mocap}
        gone |= {g for g in range(m.ngeom) if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, m.geom_bodyid[g]) or '').startswith('particle')}
        self.m, self.gone = m, np.array(sorted(gone), dtype=int)

    def picture(self, camera, data, place, axes):
        alpha = self.m.geom_rgba[self.gone, 3].copy()
        self.m.geom_rgba[self.gone, 3] = 0.0
        try:
            return camera.depth(data, place, axes)
        finally:
            self.m.geom_rgba[self.gone, 3] = alpha
