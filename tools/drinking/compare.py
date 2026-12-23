"""The ways of giving a drink on the same people (card 360, PLAN.md).

``python tools/drinking/compare.py --first 610000 --n 300 --out tools/drinking/results/test``
"""
import argparse
import json
import os
import platform
import subprocess
import time

import mujoco

from assistive_mujoco.envs import mouth_task
from tools.drinking.episode import in_parallel, run

# name: (kind, robot, cup, settings of the way); ``mouth``: a drop counts within this many metres of the mouth
# (the gym: 0.03); ``env``: another value of a setting of the env's class
WAYS = {
    'old': ('teacher', 'Jaco', 'round', {}),
    'ideal-round': ('ideal', None, 'round', {}),
    'ideal-slanted': ('ideal', None, 'slanted', {}),
    'jaco-round': ('arm', 'Jaco', 'round', {}),
    'jaco-slanted': ('arm', 'Jaco', 'slanted', {}),
    'jaco-fingers': ('arm', 'Jaco', 'fingers', {}),
    'jaco-fingers-1cm': ('arm', 'Jaco', 'fingers', {'error': 0.01}),
    'jaco-fingers-2cm': ('arm', 'Jaco', 'fingers', {'error': 0.02}),
    'jaco-fingers-3cm': ('arm', 'Jaco', 'fingers', {'error': 0.03}),
    'jaco-fingers-mouth2cm': ('arm', 'Jaco', 'fingers', {'mouth': 0.02}),
    'jaco-fingers-fine': ('arm', 'Jaco', 'fingers', {'env': {'TIME_STEP': 0.0025, 'N_SUBSTEPS': 40}}),
    'jaco-fingers-onepull': ('arm', 'Jaco', 'fingers', {'sip': 0}),
    'jaco-fingers-friction0.1': ('arm', 'Jaco', 'fingers', {'env': {'FRICTION': 0.1}}),
    'jaco-fingers-friction0.8': ('arm', 'Jaco', 'fingers', {'env': {'FRICTION': 0.8}}),
    'jaco-fingers-300g': ('arm', 'Jaco', 'fingers', {'env': {'KG': 0.3}}),
    'sawyer-slanted': ('arm', 'Sawyer', 'slanted', {}),
    'panda-slanted': ('arm', 'Panda', 'slanted', {}),
    'pr2-slanted': ('arm', 'PR2', 'slanted', {}),
    'baxter-slanted': ('arm', 'Baxter', 'slanted', {}),
}
ENV = {}
GYM_MOUTH = mouth_task.MOUTH_RADIUS


def one(job):
    name, seed = job
    kind, robot, cup, settings = WAYS[name]
    settings = dict(settings)
    mouth_task.MOUTH_RADIUS = settings.pop('mouth', GYM_MOUTH)
    other = settings.pop('env', None)
    if kind == 'ideal':
        from tools.drinking.ideal import Hand, IdealHandEnv, IdealHandSlantedCupEnv
        make = {'round': IdealHandEnv, 'slanted': IdealHandSlantedCupEnv}[cup]
        controller = lambda e: Hand(e, **settings)
    else:
        from tools.drinking.robot import Arm, env_class
        make = env_class(robot, cup)
        if other:
            make = type(make.__name__ + name, (make,), other)
        if kind == 'teacher':
            from tools.rl_teachers import DrinkingTeacher
            controller = lambda e: DrinkingTeacher(e).action
        else:
            controller = lambda e: Arm(e, **settings)
    env = ENV.get(make.__name__) or ENV.setdefault(make.__name__, make())
    row = run(env, seed, controller)
    empty = dict(slip_mm='', slip_deg='', dropped='', planned_clear='', yaw='')
    return dict(way=name, **row, **{k: v for k, v in empty.items() if k not in row})


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--ways', default=','.join(WAYS)); p.add_argument('--first', type=int, required=True)
    p.add_argument('--n', type=int, required=True); p.add_argument('--out', required=True)
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    git = lambda *x: subprocess.run(('git',) + x, capture_output=True, text=True).stdout.strip()
    for way in a.ways.split(','):
        t = time.time()
        rows = in_parallel(one, [(way, s) for s in range(a.first, a.first + a.n)], os.path.join(a.out, way + '.csv'))
        info = dict(way=way, first=a.first, n=a.n, mujoco=mujoco.__version__, python=platform.python_version(),
                    commit=git('rev-parse', 'HEAD'), changed_files=git('status', '--short', '--', 'tools/drinking/*.py', 'assistive_mujoco'),
                    minutes=round((time.time() - t) / 60, 1))
        with open(os.path.join(a.out, way + '.json'), 'w') as f:
            json.dump(info, f, indent=1)
        print(way, info['minutes'], 'min, drank', sum(r['success'] for r in rows), 'of', len(rows), flush=True)
