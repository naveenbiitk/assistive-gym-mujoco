"""Pictures of a drink: ``MUJOCO_GL=egl python tools/drinking/film.py --robot Jaco --seed 600002 --stills out.png``"""
import argparse

import mujoco
import numpy as np
from PIL import Image

from tools.drinking.episode import run


def light_up(model):
    """Brighter light and lighter colours; the physics does not read them."""
    model.vis.headlight.ambient[:] = 0.45
    model.vis.headlight.diffuse[:] = 0.55
    model.vis.headlight.specular[:] = 0.1
    model.vis.global_.offwidth, model.vis.global_.offheight = 1280, 960


class Camera:
    def __init__(self, env, size=(640, 480), azimuth=150.0, elevation=-12.0, distance=0.75, shift=(0, -0.08, -0.02)):
        light_up(env.sim.model)
        self.env, self.shots = env, []
        self.renderer = mujoco.Renderer(env.sim.model, size[1], size[0])
        self.cam = mujoco.MjvCamera()
        self.cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        self.cam.azimuth, self.cam.elevation, self.cam.distance = azimuth, elevation, distance
        self.cam.lookat[:] = env.target_pos + np.array(shift)
        self.option = mujoco.MjvOption()
        self.option.geomgroup[:] = [1, 1, 1, 0, 0, 0]

    def shoot(self):
        self.renderer.update_scene(self.env.sim.data, self.cam, self.option)
        self.shots.append(self.renderer.render().copy())

    def close(self):
        self.renderer.close()


def film(env, seed, make, every=4, views=({},), **kw):
    cams = []

    def start(e):
        for v in views:
            cams.append(Camera(e, **{**kw, **v}))
        return make(e)

    def on(e, k):
        if k % every == 0:
            for c in cams:
                c.shoot()
    row = run(env, seed, start, on_step=on)
    for c in cams:
        c.close()
    return row, [c.shots for c in cams]


if __name__ == '__main__':
    from tools.drinking.ideal import Hand, IdealHandEnv, IdealHandSlantedCupEnv
    from tools.drinking.robot import Arm, env_class
    p = argparse.ArgumentParser()
    p.add_argument('--robot', default='Jaco'); p.add_argument('--cup', default='slanted')
    p.add_argument('--seed', type=int, default=600002); p.add_argument('--stills', required=True)
    p.add_argument('--steps', default='0,40,70,110,150,180')
    p.add_argument('--azimuth', type=float, default=150); p.add_argument('--elevation', type=float, default=-12)
    p.add_argument('--distance', type=float, default=0.75)
    a = p.parse_args()
    if a.robot == 'ideal':
        env, make = (IdealHandEnv if a.cup == 'round' else IdealHandSlantedCupEnv)(), Hand
    else:
        env, make = env_class(a.robot, a.cup)(), Arm
    row, (shots,) = film(env, a.seed, make, every=1, azimuth=a.azimuth, elevation=a.elevation, distance=a.distance)
    print(row)
    pick = [shots[int(k)] for k in a.steps.split(',')]
    rows = [np.hstack(pick[i:i + 3]) for i in range(0, len(pick), 3)]
    Image.fromarray(np.vstack(rows)).save(a.stills)
