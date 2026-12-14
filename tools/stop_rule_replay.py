#!/usr/bin/env python3
"""Replay the trainer's stop rule (train_sb3.not_learning, config key stop_if_not_learning) on runs that already exist.

It reads only what a run folder holds: config.yaml (rollout size) and monitor/*.monitor.csv (one row per training
episode). No simulator and no model is loaded. For each run it says at which update the rule would have ended it, and
what the run went on to do after that point, so a setting can be judged on runs whose whole history is known.

    python tools/stop_rule_replay.py --out replay.json [--window-updates 10 --patience 3 --min-updates 20 --min-success 0.02]
        [--patience-when-succeeding N] [--reference-return R] RUN [RUN ...]

A RUN is a run folder, or NAME=FOLDER[,FOLDER...] for a run that was continued from checkpoints: the folders in the
order they ran (each later one holding resume.json). Episodes of an interrupted part beyond the step the next part
resumed from are dropped, as the trainer dropped them.
"""
import argparse, csv, json, os, sys

import numpy as np
import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from assistive_mujoco.train_sb3 import STOP_DEFAULTS, not_learning, stop_settings   # noqa: E402


def part_updates(folder):
    """(per update of this part: (returns, successes), steps per update) from the part's Monitor files. An episode
    belongs to the update in which it ended; each worker takes n_steps steps per update."""
    with open(os.path.join(folder, 'config.yaml')) as f:
        cfg = yaml.safe_load(f)
    n_steps, n_envs = int(cfg['algo_kwargs']['n_steps']), int(cfg.get('n_envs', 1))
    files = sorted(f for f in os.listdir(os.path.join(folder, 'monitor')) if f.endswith('.monitor.csv'))
    if len(files) != n_envs:
        raise SystemExit('%s: %d monitor files for n_envs %d' % (folder, len(files), n_envs))
    updates = {}
    for name in files:
        steps = 0
        with open(os.path.join(folder, 'monitor', name)) as f:
            f.readline()                     # the JSON header line
            for row in csv.DictReader(f):
                steps += int(row['l'])
                u = (steps - 1) // n_steps
                r, k = updates.setdefault(u, ([], []))
                r.append(float(row['r']))
                k.append(float(row.get('task_success') or 0.0))
    n = max(updates) + 1 if updates else 0
    return [updates.get(u, ([], [])) for u in range(n)], n_steps * n_envs


def run_updates(folders):
    """The whole run's updates from its parts, in order. Part k starts at the step in its resume.json; whatever the
    part before it collected beyond that step is dropped."""
    out, per_update = [], None
    for i, folder in enumerate(folders):
        ups, size = part_updates(folder)
        if per_update not in (None, size):
            raise SystemExit('%s: rollout size %d differs from the earlier parts (%d)' % (folder, size, per_update))
        per_update = size
        if i:
            with open(os.path.join(folder, 'resume.json')) as f:
                start = int(json.load(f)['steps'])
            if start % size or start // size > len(out):
                raise SystemExit('%s resumes at step %d, which the earlier parts do not reach' % (folder, start))
            out = out[:start // size]
        elif os.path.exists(os.path.join(folder, 'resume.json')):
            raise SystemExit('%s was continued from a checkpoint: give its earlier parts first (NAME=A,B,...)' % folder)
        out += ups
    return out, per_update


def window_mean(updates, lo, hi):
    r = np.concatenate([np.asarray(u[0], dtype=float) for u in updates[lo:hi]] or [np.zeros(0)])
    k = np.concatenate([np.asarray(u[1], dtype=float) for u in updates[lo:hi]] or [np.zeros(0)])
    return (float(r.mean()), float(k.mean()), int(len(r))) if len(r) else (None, None, 0)


def replay(updates, per_update, settings):
    d = not_learning(updates, **settings)
    w = settings['window_updates']
    total = len(updates)
    out = {'updates_in_run': total, 'steps_in_run': total * per_update, 'would_stop': d['stop'], 'reason': d['reason'],
           'checks': d['checks']}
    end = window_mean(updates, total - w, total)
    out['last_window'] = {'return_mean': end[0], 'success_rate': end[1], 'episodes': end[2]}
    best = max((window_mean(updates, i, i + w) + (i + w,) for i in range(0, total - w + 1, w)), key=lambda x: x[1:2] + x[0:1])
    out['best_window_by_success'] = {'return_mean': best[0], 'success_rate': best[1], 'updates': best[3]}
    if d['stop']:
        at = d['updates']
        here = window_mean(updates, at - w, at)
        out.update(stop_update=at, stop_steps=at * per_update, steps_saved=(total - at) * per_update,
                   share_of_run_saved=(total - at) / total,
                   at_stop={'return_mean': here[0], 'success_rate': here[1], 'episodes': here[2]},
                   return_gained_after_stop=end[0] - here[0], success_gained_after_stop=end[1] - here[1])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('runs', nargs='+')
    ap.add_argument('--out', required=True, help='JSON file to write (must not exist)')
    ap.add_argument('--window-updates', type=int, default=STOP_DEFAULTS['window_updates'])
    ap.add_argument('--patience', type=int, default=STOP_DEFAULTS['patience'])
    ap.add_argument('--min-updates', type=int, default=STOP_DEFAULTS['min_updates'])
    ap.add_argument('--min-gain', type=float, default=STOP_DEFAULTS['min_gain'])
    ap.add_argument('--min-success', type=float, default=STOP_DEFAULTS['min_success'])
    ap.add_argument('--patience-when-succeeding', type=int, default=None)
    ap.add_argument('--reference-return', type=float, default=None)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit('%s exists' % a.out)
    settings = stop_settings({'window_updates': a.window_updates, 'patience': a.patience, 'min_updates': a.min_updates,
                              'min_gain': a.min_gain, 'min_success': a.min_success,
                              'patience_when_succeeding': a.patience_when_succeeding,
                              'reference_return': a.reference_return})
    result = {'settings': settings, 'runs': {}}
    for spec in a.runs:
        name, _, folders = spec.rpartition('=')
        folders = folders.split(',')
        name = name or os.path.basename(os.path.normpath(folders[-1]))
        updates, per_update = run_updates(folders)
        r = result['runs'][name] = replay(updates, per_update, settings)
        r['folders'] = folders
        if r['would_stop']:
            print('%-24s stop at update %3d of %3d (%9d steps, %4.1f %% of the run saved): %s; return %.1f, success %.3f there; '
                  'after it the run gained %+.1f return, %+.3f success' % (
                      name, r['stop_update'], r['updates_in_run'], r['stop_steps'], 100 * r['share_of_run_saved'], r['reason'],
                      r['at_stop']['return_mean'], r['at_stop']['success_rate'], r['return_gained_after_stop'],
                      r['success_gained_after_stop']))
        else:
            print('%-24s no stop in %3d updates; last window return %.1f, success %.3f' % (
                name, r['updates_in_run'], r['last_window']['return_mean'], r['last_window']['success_rate']))
    with open(a.out, 'w') as f:
        json.dump(result, f, indent=1)
        f.write('\n')


if __name__ == '__main__':
    main()
