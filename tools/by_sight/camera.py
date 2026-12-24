"""One depth picture of the scene with the cloth's pixels marked, and what in it is the person (card 394).

The camera is card 364's (``tools/sight/camera.py``): Intel's noise, holes at edges, a mount that is a few mm off. New: it also has a colour picture, only to tell the
cloth, which has a colour of its own, from everything else. What the robot knows of the scene without looking (itself, wheelchair, bed) is drawn from its own joint
angles and taken out of the picture; what is left is the person.
"""
import mujoco
import numpy as np
from scipy.ndimage import minimum_filter

from tools.sight.camera import FOCAL, FOVY, HEIGHT, RAYS, WIDTH, DepthCamera, look_at

FLEX = int(mujoco.mjtObj.mjOBJ_FLEX)
__all__ = ('FOCAL', 'HEIGHT', 'WIDTH', 'Eye', 'look_at')


class Eye(DepthCamera):
    """``body`` 0: on a holder that stands in the room; else fixed to that body, ``place`` in the world, now, and looking at ``target``."""

    def __init__(self, model, data, rng, place, target, body=0, perfect=False):
        R = data.xmat[body].reshape(3, 3)
        self.person = np.array([g for g in range(model.ngeom) if model.body(model.geom_bodyid[g]).name.startswith('human/')])      # the robot does not expect to see these
        super().__init__(model, body, R.T @ (np.asarray(place, float) - data.xpos[body]), R.T @ look_at(place, np.asarray(target, float)), rng, perfect=perfect)

    def aim(self, data, target):
        """Turns to look at ``target`` (a head that pans and tilts). The mounting error stays."""
        R = data.xmat[self.body].reshape(3, 3)
        self.axes = R.T @ look_at(data.xpos[self.body] + R @ self.pos, np.asarray(target, float))

    def _seen(self, data, place, axes, what):
        r, o = self.renderer, self.option
        o.flags[mujoco.mjtVisFlag.mjVIS_FLEXFACE] = o.flags[mujoco.mjtVisFlag.mjVIS_FLEXSKIN] = what != 'known'
        if what == 'known':
            alpha = self.model.geom_rgba[self.person, 3].copy()
            self.model.geom_rgba[self.person, 3] = 0.0
        try:
            if what != 'cloth':
                return self.depth(data, place, axes)
            r.disable_depth_rendering()
            r.enable_segmentation_rendering()
            return self.depth(data, place, axes)[..., 1] == FLEX
        finally:
            if what == 'cloth':
                r.disable_segmentation_rendering()
                r.enable_depth_rendering()
            if what == 'known':
                self.model.geom_rgba[self.person, 3] = alpha

    def look(self, data, person=True):
        """(points of the person, points of the cloth), in the world as the robot believes it. ``person``: False if nobody asks for the first."""
        place, axes = self.believed(data)
        real = place + axes @ self.off, axes @ self.turn
        z = self._seen(data, *real, 'all')
        cloth = self._seen(data, *real, 'cloth')
        known = self._seen(data, place, axes, 'known') if person else np.zeros_like(z)
        z = np.where(z < 3.0, z, 0.0) if self.perfect else self.spoil(z)
        there = z > 0
        new = there & ~cloth & (z < minimum_filter(known, 5) - 0.02)
        self.picture = z, cloth, new
        self.at = place, axes
        world = lambda k: (RAYS[k] * z[k][:, None]) @ axes.T + place                                    # noqa: E731
        return world(new), world(there & cloth)

    def there(self, Q, slack=0.02):
        """Whether something can be at these points of a surface, by the last picture: 1 a surface is measured there, -1 the camera looks through the place, 0 something hides it or no reading."""
        z, far = self._reading(Q)
        return np.where(z == 0, 0, np.where(z > far + slack, -1, np.where(z < far - slack, 0, 1)))

    def nearer(self, Q, slack=0.02):
        """Whether something nearer to the camera is measured in front of these points."""
        z, far = self._reading(Q)
        return (z > 0) & (z < far - slack)

    def _reading(self, Q):
        place, axes = self.at
        c = (Q - place) @ axes
        far = np.maximum(-c[:, 2], 1e-6)
        u, v = np.floor(c[:, 0] / far * FOCAL + WIDTH / 2).astype(int), np.floor(-c[:, 1] / far * FOCAL + HEIGHT / 2).astype(int)
        ok = (u >= 0) & (u < WIDTH) & (v >= 0) & (v < HEIGHT) & (far > 0.01)
        z = np.zeros(len(Q))
        z[ok] = self.picture[0][v[ok], u[ok]]
        return z, far
