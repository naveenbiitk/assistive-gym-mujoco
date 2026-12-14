"""Card #207: the Jaco's start joint angles at reset, the port with ``ik_start`` 'random' (default) or 'chain'.

Reset only, no policy. One row per seed in the layout of card #189's ``initial_*.csv`` (so
``joint_stats.py`` of the hub's card #207 evidence reads it), plus the reset's IK numbers:

    PYTHONPATH=<this checkout> python tools/card207_start_range.py --ik-start chain \\
        --first-seed 100000 --episodes 100 --out <csv>

Columns: seed, dist0_m (tool tip to target), tool_x..z, target_x..z, q0..q6 (raw joint angles, as the env holds them),
ik_success, ik_restarts, human_clearance, reset_seconds.
"""
import argparse
import csv
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card189_diagnosis as d  # noqa: E402  (StepReader: the quantities card #189 read at reset)

COLUMNS = (['seed', 'dist0_m', 'tool_x', 'tool_y', 'tool_z', 'target_x', 'target_y', 'target_z']
           + ['q%d' % i for i in range(7)] + ['ik_success', 'ik_restarts', 'human_clearance', 'reset_seconds'])


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--ik-start', choices=('random', 'chain'), default='random')
    p.add_argument('--env-id', default='assistive_mujoco/ScratchItchJaco-v0')
    p.add_argument('--first-seed', type=int, default=d.FIRST_EVAL_SEED)
    p.add_argument('--episodes', type=int, default=100)
    p.add_argument('--out', required=True)
    args = p.parse_args(argv)
    if args.first_seed < d.FIRST_EVAL_SEED:
        sys.exit('Evaluation seeds must be >= %d.' % d.FIRST_EVAL_SEED)
    import gymnasium as gym
    import assistive_mujoco  # noqa: F401  (registers the ids)
    kwargs = {} if args.ik_start == 'random' else {'ik_start': args.ik_start}
    env = gym.make(args.env_id, **kwargs)
    reader = d.StepReader(env, 'mujoco')
    rows = []
    for i in range(args.episodes):
        seed = args.first_seed + i
        t0 = time.time()
        _, info = env.reset(seed=seed)
        dt = time.time() - t0
        s = reader.after_reset()
        rows.append([seed, '%.9g' % s['dist_m']] + ['%.9g' % x for x in s['tool_tip']] + ['%.9g' % x for x in s['target']]
                    + ['%.9g' % x for x in s['q']]
                    + [int(info['ik_success']), int(info['ik_restarts']), '%.6g' % info['human_clearance'], '%.3f' % dt])
    env.close()
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        w.writerows(rows)
    ok = np.array([r[-4] for r in rows])
    print('%s ik_start=%s: %d resets, ik_success %d, restarts median %d max %d, reset %.2f s on average'
          % (args.env_id, args.ik_start, len(rows), ok.sum(), np.median([r[-3] for r in rows]), max(r[-3] for r in rows),
             np.mean([float(r[-1]) for r in rows])))


if __name__ == '__main__':
    sys.exit(main())
