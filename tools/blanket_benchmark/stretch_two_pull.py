"""CPU comparison of one long pull and two shorter pulls, parked Stretch."""

import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from stretch_feedback import FeedbackRelease
from stretch_scene_run import CloserParkedStretch

SEEDS = (171048, 171049, 171050, 171051)
HORIZON = 360
FIRST_M = .20
SECOND_M = .25
SETTLE_BETWEEN = 10


def digest(x):
    return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()


def run_episode(seed, two):
    env = CloserParkedStretch()
    try:
        env.reset(seed=seed)
        fingerprint = digest(np.r_[env.sim.data.qpos, env.sim.data.qvel, env.initially_covered])
        zero = np.zeros(env.action_robot_len)
        arm = 'two_shorter' if two else 'one_long'
        rows, starts, releases = [], [], []
        controller = None
        pull = 0
        restart_at = 0
        abort = None
        for i in range(HORIZON):
            if i == restart_at:
                controller = FeedbackRelease()
                controller.reset(env)
                pull += 1
                possible = controller.points is not None
                if possible and two:
                    distance = FIRST_M if pull == 1 else SECOND_M
                    points = list(controller.points)
                    points[3] = points[3].copy()
                    points[3][0] = controller.initial_grasp_vertex[0]+distance
                    possible = controller.ik.solve(points[3])[1] <= .018
                    controller.points = tuple(points) if possible else None
                starts.append(dict(step=i, pull=pull, reachable=possible))
            if controller is None:
                command, grasp = zero, False
            else:
                command, grasp = controller.act(env)
            if not np.isfinite(command).all():
                raise ValueError('nonfinite action')
            row = env.blanket_step(command, grasp)
            row['pull'] = pull
            row['phase'] = controller.index if controller is not None else None
            rows.append(row)
            if row['robot_person_force'] > 1.:
                abort = f'contact_above_1N_pull_{pull}'
                break
            if controller is not None and controller.deliberate_release:
                assert not row['grasp']
                releases.append(dict(step=i, pull=pull, target=row['target_exposed'],
                                     other=row['unintended_exposed']))
                controller = None
                if two and pull == 1:
                    restart_at = i + SETTLE_BETWEEN + 1
        final = rows[-1]
        peak = max(row['robot_person_force'] for row in rows)
        head = max(row['head_covered'] for row in rows)
        passed = (abort is None and len(rows) == HORIZON and len(releases) == (2 if two else 1)
                  and final['target_exposed'] >= .8 and final['unintended_exposed'] <= .1
                  and head == 0 and peak <= 1.)
        results = dict(seed=seed, controller=arm, reset_sha256=fingerprint, steps=len(rows), starts=starts,
                       releases=releases, abort=abort, target_exposed=final['target_exposed'],
                       unintended_exposed=final['unintended_exposed'], max_sampled_contact_n=peak,
                       max_head_coverage=head, coverage_gate=passed)
        return {'result': results, 'trace': rows}
    finally:
        env.close()


def run_pair(args):
    seed, folder = args
    out = []
    for two in (False, True):
        e = run_episode(seed, two)
        r = e['result']
        path = folder / f"{seed}-{r['controller']}.json"
        payload = (json.dumps(e, allow_nan=False, indent=2)+'\n').encode()
        tmp = path.with_suffix('.tmp')
        with tmp.open('xb') as f:
            f.write(payload)
        tmp.rename(path)
        out.append(dict(trace_sha256=hashlib.sha256(payload).hexdigest(), **r))
    assert out[0]['reset_sha256'] == out[1]['reset_sha256'], seed
    print(json.dumps(out, allow_nan=False), flush=True)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=2) as pool:
        pairs = list(pool.map(run_pair, [(s, args.out) for s in SEEDS]))
    n = len(pairs)
    flags = [sum(p[i]['coverage_gate'] for p in pairs) for i in range(2)]
    target_gain = sum(p[1]['target_exposed']-p[0]['target_exposed'] for p in pairs)/n
    other_gain = sum(p[1]['unintended_exposed']-p[0]['unintended_exposed'] for p in pairs)/n
    no_contact_abort = all(p[1]['max_sampled_contact_n'] <= 1. for p in pairs)
    advance = flags[1] >= 3 and flags[1] > flags[0] and target_gain >= .05 and other_gain <= .01 and no_contact_abort
    with (args.out/'summary.json').open('x') as f:
        json.dump(dict(pairs=pairs, matched_resets=True, passed=flags, target_gain=target_gain,
                       other_gain=other_gain, advance=advance), f, indent=2, allow_nan=False)


if __name__ == '__main__':
    main()
