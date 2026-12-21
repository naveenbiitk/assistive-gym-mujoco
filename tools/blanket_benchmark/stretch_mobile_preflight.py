"""Unloaded wheel-drive preflight in the parked Stretch blanket scene."""
import json
from pathlib import Path
import mujoco
import numpy as np
from stretch_scene_run import CloserParkedStretch

SEED = 171052
MAX_STEPS = 36
WHEEL_COMMAND = .30

def main():
    env = CloserParkedStretch()
    try:
        env.reset(seed=SEED)
        base, quat = env.robot_base_frame()
        heading = np.zeros(9)
        mujoco.mju_quat2Mat(heading, quat)
        m = env.sim.model
        floor = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, 'floor')
        robot = list(env.robot_geoms)+list(env.tool_geoms)
        furniture = [g for g in env.furniture_geoms if g != floor]
        rows = []
        action = np.zeros(env.action_robot_len)
        action[:2] = WHEEL_COMMAND
        abort = None
        for i in range(MAX_STEPS):
            r = env.blanket_step(action, False)
            pos, q = env.robot_base_frame()
            delta = pos-base
            human = env.sim.min_distance(robot, env.human_geoms, .10)
            bed = env.sim.min_distance(robot, furniture, .10) if furniture else .10
            rows.append(dict(step=i, delta_m=delta.tolist(), person_clearance_m=human,
                             furniture_clearance_m=bed, contact_n=r['robot_person_force']))
            if r['robot_person_force'] > 1. or human < .02 or bed < .02 or abs(delta[0]) > .015:
                abort = 'contact_or_clearance_or_cross_bed_drift'
                break
            if abs(delta[1])>=.07:
                break
        end = rows[-1]
        result = dict(seed=SEED, approach='unloaded_wheels_only', base_heading=heading.reshape(3,3)[:,0].tolist(),
                      rows=rows, abort=abort, pass_gate=abort is None and abs(end['delta_m'][1])>=.07)
        with Path('stretch-mobile-dev/preflight.json').open('x') as f:
            json.dump(result,f,indent=2,allow_nan=False)
        print(json.dumps({k:v for k,v in result.items() if k!='rows'}|{'final':end}),flush=True)
    finally:
        env.close()

if __name__ == '__main__':
    main()
