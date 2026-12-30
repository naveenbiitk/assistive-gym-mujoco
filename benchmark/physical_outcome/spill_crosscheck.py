"""Second, independent rule for the spill items: a piece 'fell' if it ever drops 5 cm below the spoon tip before it is
eaten. Compares with the env's own spill counter (the ground truth used in items.jsonl).

    MUJOCO_GL=egl python benchmark/physical_outcome/spill_crosscheck.py --set benchmark/physical_outcome/set
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
import gymnasium as gym
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from assistive_mujoco.train_sb3 import RetryFailedReset, register_envs


def fell_count(robot, seed):
    register_envs('assistive_mujoco')
    env = RetryFailedReset(gym.make('assistive_mujoco/Feeding%s-v0' % robot), 10)
    b = env.unwrapped
    env.reset(seed=seed)
    if robot == 'PR2':
        from tools.feeding_geometric import FeedingPR2Controller as C
    else:
        from tools.benchmark_weak_feeding import Controller as C
    pol, n, fell = C(b), len(b.particles_in_play), set()
    while True:
        obs, r, te, tr, info = env.step(pol.action())
        b.sim.kinematics()
        pos, tip = b.particles.positions(), b.sim.data.site_xpos[b.tool_tip_site]
        fell |= {k for k in range(n) if pos[k][2] < 500 and pos[k][2] < tip[2] - 0.05}   # parked (eaten) pieces sit at z > 1000
        if te or tr:
            break
    env.close()
    return len(fell)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--set', required=True)
    a = p.parse_args()
    items = [json.loads(l) for l in open(Path(a.set) / 'items.jsonl')]
    rows = []
    for it in items:
        if it['family'] != 'spill':
            continue
        f = fell_count(it['env'].replace('Feeding', ''), it['seed'])
        rows.append(dict(id=it['id'], answer=it['answer'], env_spilled=it['spilled'], fell_rule=f,
                         agree=int((f >= 1) == (it['answer'] == 'yes'))))
        print(rows[-1], flush=True)
    print('agree', sum(r['agree'] for r in rows), 'of', len(rows))
    json.dump(rows, open(Path(a.set).parent / 'results' / 'spill_crosscheck.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
