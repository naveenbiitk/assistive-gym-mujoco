"""PPO pilot on task and robot pairs other than ScratchItchJaco: train, evaluate against untrained baselines, report.

    python tools/task_pilot.py train  --batch <new or existing dir> --pairs FeedingJaco DressingJaco ... [--seed 0] [--jobs 4]
    python tools/task_pilot.py eval   --batch <dir> [--episodes 100] [--jobs 4]      # trained, zero and random, every pair
    python tools/task_pilot.py report --batch <dir>                                  # summary.json, summary.md, curves.png

A pair is ``<Task><Robot>``, the env id without ``assistive_mujoco/`` and ``-v0``. Training is
``assistive_mujoco/train_sb3.py`` with ``configs/pilot_ppo_other_tasks.yaml`` (card #73's PPO settings at a tenth of
its steps); this file only fills in the env id, runs several pairs side by side, and adds the evaluation and the report.

Layout of a batch folder:
    configs/<Pair>.yaml                 the config each run was started with
    runs/<Pair>-s<seed>/                the trainer's run folder (model.zip, vecnormalize.pkl, progress.csv, monitor/, ...)
    logs/<Pair>-s<seed>.train.log       the trainer's output
    eval/<Pair>-s<seed>.<policy>.csv    one row per held-out episode; policy is trained, zero or random
    summary.json, summary.md, curves.png

Evaluation: the same held-out seeds (100000 upwards; training seeds are below 100000) for three policies.
    trained   the run's final policy, mean action, with the run's own observation statistics frozen
    zero      the zero action at every step (the robot's servos hold their targets)
    random    uniform actions, drawn from a generator seeded with the episode seed
A held-out scene for which the port finds no start pose (``InitialPoseError``) is replaced by the next scene of the same
random stream, as in training with the config's ``reset_retries``; ``reset_retries`` counts those per episode.
``task_progress`` is the env's own success counter at the end of the episode (food pieces eaten, scratches, metres of
sleeve, best arm distance): the quantity its success threshold is applied to.

The report's reading rule, written before any run of the first batch: a pair counts as "better than untrained" only if
the trained policy's mean return exceeds that of the better baseline with a paired 95 % bootstrap interval above zero.
With one training seed per pair this says nothing about other seeds.
"""
import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import time

import numpy as np
import yaml

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
BASE_CONFIG = os.path.join(ROOT, 'configs', 'pilot_ppo_other_tasks.yaml')
ENV_PREFIX, ENV_SUFFIX = 'assistive_mujoco/', '-v0'
FIRST_EVAL_SEED = 100000
POLICIES = ('trained', 'zero', 'random')
BASELINES = ('zero', 'random')
EVAL_COLUMNS = ['seed', 'return', 'steps', 'task_success', 'task_progress', 'mean_force', 'peak_force', 'reset_retries',
                'start_sha256']
RESET_RETRIES = 10   # as the config's reset_retries: a held-out scene with no start pose is replaced by the stream's next
BOOTSTRAP_DRAWS = 10000
BOOTSTRAP_SEED = 20261213


def env_id(pair):
    return ENV_PREFIX + pair + ENV_SUFFIX


def pair_config(pair, base=BASE_CONFIG, timesteps=None):
    """The base config with this pair's env id (and, for a trial, another step total)."""
    with open(base) as f:
        cfg = yaml.safe_load(f)
    cfg['env_id'] = env_id(pair)
    if timesteps:
        cfg['total_timesteps'] = int(timesteps)
    return cfg


def run_name(pair, seed):
    return '%s-s%d' % (pair, seed)


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def run_pool(jobs, n_parallel):
    """Run (name, argv, log path) jobs, at most `n_parallel` at once, in the given order. Returns {name: (exit code,
    seconds)}. Each job is its own process: one simulator and one torch thread per core."""
    pending, running, done = list(jobs), {}, {}
    while pending or running:
        while pending and len(running) < n_parallel:
            name, argv, log = pending.pop(0)
            os.makedirs(os.path.dirname(log), exist_ok=True)
            running[name] = (subprocess.Popen(argv, stdout=open(log, 'w'), stderr=subprocess.STDOUT, cwd=ROOT), time.time())
            print('%s started %s' % (time.strftime('%H:%M:%S'), name), flush=True)
        time.sleep(2)
        for name, (proc, t0) in list(running.items()):
            code = proc.poll()
            if code is not None:
                done[name] = (code, time.time() - t0)
                del running[name]
                print('%s finished %s: exit %d after %.0f s' % (time.strftime('%H:%M:%S'), name, code, done[name][1]), flush=True)
    return done


def baseline_jobs(batch, pair, seed, episodes, first_seed):
    """Jobs for the pair's untrained baselines (zero and random actions) that are not on disk yet."""
    jobs = []
    for policy in BASELINES:
        out = eval_path(batch, pair, seed, policy)
        if not os.path.exists(out):
            jobs.append(('%s.%s' % (run_name(pair, seed), policy),
                         [sys.executable, os.path.abspath(__file__), 'eval-one', '--batch', batch, '--pair', pair,
                          '--seed', str(seed), '--policy', policy, '--episodes', str(episodes),
                          '--first-seed', str(first_seed), '--out', out],
                         os.path.join(batch, 'logs', '%s.%s.eval.log' % (run_name(pair, seed), policy))))
    return jobs


def reference_return(batch, pair, seed):
    """Mean held-out return of the better untrained baseline: the bar the stop rule's failing test uses."""
    return max(float(read_eval(eval_path(batch, pair, seed, policy))['return'].mean()) for policy in BASELINES)


def cmd_train(a):
    os.makedirs(os.path.join(a.batch, 'configs'), exist_ok=True)
    for pair in a.pairs:
        if os.path.exists(os.path.join(a.batch, 'runs', run_name(pair, a.seed))):
            sys.exit('%s exists: a run is never overwritten.' % os.path.join(a.batch, 'runs', run_name(pair, a.seed)))
    if a.stop_if_not_learning:   # the baselines first: their mean return is the rule's reference
        os.makedirs(os.path.join(a.batch, 'eval'), exist_ok=True)
        first = [j for pair in a.pairs for j in baseline_jobs(a.batch, pair, a.seed, a.episodes, a.first_seed)]
        if any(code for code, _ in run_pool(first, a.jobs).values()):
            sys.exit('A baseline evaluation failed; see logs/.')
    jobs = []
    for pair in a.pairs:
        cfg_path = os.path.join(a.batch, 'configs', pair + '.yaml')
        out = os.path.join(a.batch, 'runs', run_name(pair, a.seed))
        cfg = pair_config(pair, a.config, a.timesteps)
        if a.stop_if_not_learning:
            cfg['stop_if_not_learning'] = {'reference_return': round(reference_return(a.batch, pair, a.seed), 3)}
        with open(cfg_path, 'w') as f:
            yaml.safe_dump(cfg, f, sort_keys=False)
        jobs.append((run_name(pair, a.seed),
                     [sys.executable, '-m', 'assistive_mujoco.train_sb3', '--config', cfg_path, '--seed', str(a.seed), '--out', out],
                     os.path.join(a.batch, 'logs', run_name(pair, a.seed) + '.train.log')))
    done = run_pool(jobs, a.jobs)
    with open(os.path.join(a.batch, 'train_times.json'), 'a') as f:
        f.write(json.dumps({name: {'exit': code, 'seconds': round(sec, 1)} for name, (code, sec) in done.items()}) + '\n')
    if any(code for code, _ in done.values()):
        sys.exit('A training run failed; see logs/.')


def rollout(pair, policy, seeds, model_path=None, cfg=None):
    """One row of EVAL_COLUMNS per seed. `policy` is one of POLICIES; trained needs `model_path` and its config."""
    import gymnasium as gym
    from assistive_mujoco import train_sb3
    train_sb3.register_envs('assistive_mujoco')
    env = train_sb3.RetryFailedReset(gym.make(env_id(pair)), RESET_RETRIES)
    if policy == 'trained':
        import torch
        # as in training: several evaluations side by side must not each take every core (SAC's 256-wide networks do)
        torch.set_num_threads(int(cfg.get('torch_threads') or 1))
        model = train_sb3._algo_class(cfg['algo'].lower()).load(model_path, device='cpu')
        normalise = train_sb3.obs_normalizer(cfg, model_path)
    rows = []
    try:
        for seed in seeds:
            obs, info = env.reset(seed=seed)
            retries = int(info['reset_retries'])
            start = hashlib.sha256(np.asarray(obs, dtype=np.float64).tobytes()).hexdigest()
            rng = np.random.default_rng(seed)
            low, high = env.action_space.low, env.action_space.high
            ret, steps, forces, done = 0.0, 0, [], False
            while not done:
                if policy == 'trained':
                    action, _ = model.predict(normalise(obs), deterministic=True)
                elif policy == 'zero':
                    action = np.zeros(env.action_space.shape, dtype=np.float32)
                else:
                    action = rng.uniform(low, high).astype(np.float32)
                obs, reward, terminated, truncated, info = env.step(action)
                ret += float(reward)
                steps += 1
                forces.append(float(info['total_force_on_human']))
                done = terminated or truncated
            rows.append([seed, '%.6f' % ret, steps, int(info['task_success']), '%.6f' % float(env.unwrapped.task_success),
                         '%.6f' % float(np.mean(forces)), '%.6f' % float(np.max(forces)), retries, start])
    finally:
        env.close()
    return rows


def write_eval(path, rows):
    """Whole or not at all: written beside `path` and renamed."""
    tmp = path + '.tmp'
    with open(tmp, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(EVAL_COLUMNS)
        w.writerows(rows)
    os.replace(tmp, path)


def read_eval(path):
    """{column: array} of an evaluation file; raises unless the header and the seed sequence are as written."""
    with open(path, newline='') as f:
        rows = list(csv.reader(f))
    if not rows or rows[0] != EVAL_COLUMNS:
        raise ValueError('%s: header is not %s' % (path, ','.join(EVAL_COLUMNS)))
    body = rows[1:]
    seeds = [int(r[0]) for r in body]
    if not body or seeds != list(range(seeds[0], seeds[0] + len(seeds))):
        raise ValueError('%s: seeds are not consecutive' % path)
    out = {'seed': np.array(seeds), 'start_sha256': [r[-1] for r in body]}
    for i, name in enumerate(EVAL_COLUMNS[1:-1], start=1):
        out[name] = np.array([float(r[i]) for r in body])
    return out


def cmd_eval_one(a):
    seeds = range(a.first_seed, a.first_seed + a.episodes)
    cfg = model = None
    if a.policy == 'trained':
        run = os.path.join(a.batch, 'runs', run_name(a.pair, a.seed))
        model = os.path.join(run, 'model.zip')
        with open(os.path.join(run, 'config.yaml')) as f:
            cfg = yaml.safe_load(f)
    write_eval(a.out, rollout(a.pair, a.policy, seeds, model, cfg))


def batch_runs(batch):
    """[(pair, seed)] of the batch's finished runs (those with a model.zip), sorted."""
    found = []
    for name in sorted(os.listdir(os.path.join(batch, 'runs'))):
        if os.path.isfile(os.path.join(batch, 'runs', name, 'model.zip')):
            pair, seed = name.rsplit('-s', 1)
            found.append((pair, int(seed)))
    return found


def eval_path(batch, pair, seed, policy):
    return os.path.join(batch, 'eval', '%s.%s.csv' % (run_name(pair, seed), policy))


def cmd_eval(a):
    os.makedirs(os.path.join(a.batch, 'eval'), exist_ok=True)
    jobs = []
    for pair, seed in batch_runs(a.batch):
        for policy in POLICIES:
            out = eval_path(a.batch, pair, seed, policy)
            if os.path.exists(out):
                continue
            jobs.append(('%s.%s' % (run_name(pair, seed), policy),
                         [sys.executable, os.path.abspath(__file__), 'eval-one', '--batch', a.batch, '--pair', pair,
                          '--seed', str(seed), '--policy', policy, '--episodes', str(a.episodes),
                          '--first-seed', str(a.first_seed), '--out', out],
                         os.path.join(a.batch, 'logs', '%s.%s.eval.log' % (run_name(pair, seed), policy))))
    done = run_pool(jobs, a.jobs)
    if any(code for code, _ in done.values()):
        sys.exit('An evaluation failed; see logs/.')


def paired_interval(diff, draws=BOOTSTRAP_DRAWS, seed=BOOTSTRAP_SEED):
    """Mean of the per-episode differences and its 95 % percentile bootstrap interval (episodes resampled)."""
    diff = np.asarray(diff, dtype=float)
    rng = np.random.default_rng(seed)
    means = diff[rng.integers(0, len(diff), size=(draws, len(diff)))].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(diff.mean()), float(lo), float(hi)


def describe(ev):
    return {'episodes': int(len(ev['seed'])), 'successes': int(ev['task_success'].sum()),
            'return_mean': float(ev['return'].mean()), 'return_sd': float(ev['return'].std(ddof=1)),
            'task_progress_mean': float(ev['task_progress'].mean()),
            'mean_force_mean': float(ev['mean_force'].mean()), 'peak_force_mean': float(ev['peak_force'].mean()),
            'peak_force_max': float(ev['peak_force'].max()),
            'episodes_after_a_failed_reset': int((ev['reset_retries'] > 0).sum())}


def summarise(evals):
    """Summary of one run from its {policy: read_eval(...)}: per-policy figures, the better baseline by mean return,
    the paired return difference to it, and the verdict of the reading rule in the module docstring."""
    for policy in POLICIES[1:]:
        if list(evals[policy]['seed']) != list(evals['trained']['seed']) or \
                evals[policy]['start_sha256'] != evals['trained']['start_sha256']:
            raise ValueError('%s and trained did not see the same episodes' % policy)
    out = {policy: describe(evals[policy]) for policy in POLICIES}
    best = max(POLICIES[1:], key=lambda p: out[p]['return_mean'])
    mean, lo, hi = paired_interval(evals['trained']['return'] - evals[best]['return'])
    out['better_baseline'] = best
    out['return_gain_over_better_baseline'] = {'mean': mean, 'ci95_low': lo, 'ci95_high': hi}
    out['better_than_untrained'] = bool(lo > 0)
    gained = int(((evals['trained']['task_success'] == 1) & (evals[best]['task_success'] == 0)).sum())
    lost = int(((evals['trained']['task_success'] == 0) & (evals[best]['task_success'] == 1)).sum())
    out['successes_gained_lost_vs_better_baseline'] = [gained, lost]
    return out


def run_parts(run):
    """The run's folders in the order they ran: `run` itself, preceded by the parts it was continued from. A continued
    part's config.yaml names the checkpoint it started from (the trainer writes `resumed_from_checkpoint`), and that
    checkpoint lies in the part before it."""
    parts = [run]
    while True:
        with open(os.path.join(parts[0], 'config.yaml')) as f:
            checkpoint = yaml.safe_load(f).get('resumed_from_checkpoint')
        if not checkpoint:
            return parts
        parts.insert(0, os.path.dirname(os.path.dirname(checkpoint)))


def training_curve(run):
    """(steps, mean training episode return per update, success rate per update) from the run's Monitor file: 36
    episodes of 200 steps per update. A run that was continued from a checkpoint is read across its parts, each from
    the step it resumed at (as the stop rule's replay does)."""
    import pandas as pd
    parts = run_parts(run)
    if len(parts) > 1:
        sys.path.insert(0, TOOLS)
        import stop_rule_replay
        updates, per_update = stop_rule_replay.run_updates(parts)
        xs = [u for u, (r, _) in enumerate(updates) if len(r)]
        return (np.array([(u + 1) * per_update for u in xs]), np.array([np.mean(updates[u][0]) for u in xs]),
                np.array([np.mean(updates[u][1]) for u in xs]))
    files = sorted(f for f in os.listdir(os.path.join(run, 'monitor')) if f.endswith('.monitor.csv'))
    ep = pd.concat([pd.read_csv(os.path.join(run, 'monitor', f), skiprows=1) for f in files])
    with open(os.path.join(run, 'config.yaml')) as f:
        cfg = yaml.safe_load(f)
    # SAC has no rollouts: its curve is drawn in blocks of the PPO pilot's 7,200 steps
    per_update = int(cfg['algo_kwargs'].get('n_steps', 7200)) * int(cfg['n_envs'])
    steps = ep['l'].cumsum().to_numpy()
    update = (steps - 1) // per_update
    returns = ep['r'].to_numpy()
    xs = sorted(set(update.tolist()))
    return (np.array([(u + 1) * per_update for u in xs]), np.array([returns[update == u].mean() for u in xs]),
            np.array([ep['task_success'].to_numpy()[update == u].mean() for u in xs]))


def cmd_report(a):
    runs = batch_runs(a.batch)
    summary = {'first_eval_seed': None, 'runs': {}}
    for pair, seed in runs:
        evals = {p: read_eval(eval_path(a.batch, pair, seed, p)) for p in POLICIES}
        run = os.path.join(a.batch, 'runs', run_name(pair, seed))
        s = summarise(evals)
        steps, ret, succ = training_curve(run)
        k = max(1, len(ret) // 10)
        s['training'] = {'steps': int(steps[-1]), 'first_updates_return_mean': float(ret[:k].mean()),
                         'last_updates_return_mean': float(ret[-k:].mean()), 'updates_averaged': k,
                         'last_updates_success_rate': float(succ[-k:].mean())}
        parts = run_parts(run)
        if len(parts) > 1:   # a run that was interrupted and continued: where each later part picked up
            s['training']['continued_at_steps'] = []
            for part in parts[1:]:
                with open(os.path.join(part, 'resume.json')) as f:
                    s['training']['continued_at_steps'].append(int(json.load(f)['steps']))
        stopped = os.path.join(run, 'stopped_early.json')
        if os.path.exists(stopped):
            with open(stopped) as f:
                st = json.load(f)
            s['training']['stopped_early'] = {'reason': st['reason'], 'updates': st['updates'], 'steps': st['steps'],
                                              'planned_steps': st['planned_steps']}
        with open(os.path.join(run, 'config.yaml')) as f:
            s['algo'] = yaml.safe_load(f)['algo']
        s['model_sha256'] = sha256(os.path.join(run, 'model.zip'))
        s['vecnormalize_sha256'] = sha256(os.path.join(run, 'vecnormalize.pkl'))
        summary['runs'][run_name(pair, seed)] = s
        summary['first_eval_seed'] = int(evals['trained']['seed'][0])
    with open(os.path.join(a.batch, 'summary.json'), 'w') as f:
        json.dump(summary, f, indent=1, sort_keys=True)
        f.write('\n')

    lines = ['| Pair | Policy | Successes | Mean return (SD) | Task progress | Mean / peak force | ',
             '| --- | --- | ---: | ---: | ---: | ---: |']
    for name, s in summary['runs'].items():
        for policy in POLICIES:
            d = s[policy]
            lines.append('| %s | %s | %d/%d | %.1f (%.1f) | %.2f | %.1f / %.1f |' % (
                name if policy == 'trained' else '', policy, d['successes'], d['episodes'], d['return_mean'],
                d['return_sd'], d['task_progress_mean'], d['mean_force_mean'], d['peak_force_mean']))
    lines += ['', '| Pair | Better baseline | Return gain over it (95 % interval) | Better than untrained | Training return, first to last tenth of updates |',
              '| --- | --- | ---: | --- | ---: |']
    for name, s in summary['runs'].items():
        g, t = s['return_gain_over_better_baseline'], s['training']
        lines.append('| %s | %s | %+.1f (%+.1f to %+.1f) | %s | %.1f to %.1f |' % (
            name, s['better_baseline'], g['mean'], g['ci95_low'], g['ci95_high'],
            'yes' if s['better_than_untrained'] else 'no', t['first_updates_return_mean'], t['last_updates_return_mean']))
    with open(os.path.join(a.batch, 'summary.md'), 'w') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.style.use(os.path.join(ROOT, 'figstyle.mplstyle'))
    n = len(runs)
    cols = min(4, n)
    rows_n = (n + cols - 1) // cols
    fig, axes = plt.subplots(rows_n, cols, figsize=(1.9 * cols, 1.6 * rows_n), squeeze=False)
    for ax in axes.ravel()[n:]:
        ax.set_visible(False)
    for ax, (pair, seed) in zip(axes.ravel(), runs):
        name = run_name(pair, seed)
        steps, ret, _ = training_curve(os.path.join(a.batch, 'runs', name))
        ax.plot(steps / 1e3, ret, label='%s, training episodes' % summary['runs'][name]['algo'].upper())
        for policy, style in (('zero', '--'), ('random', ':')):
            ax.axhline(summary['runs'][name][policy]['return_mean'], linestyle=style, color='0.4', linewidth=0.8,
                       label='%s action, held-out' % policy)
        ax.set_title(pair)
    for ax in axes[-1]:
        ax.set_xlabel('environment steps (thousands)')
    for row in axes:
        row[0].set_ylabel('episode return')
    axes[0][0].legend(loc='best', fontsize=5)
    fig.tight_layout()
    fig.savefig(os.path.join(a.batch, 'curves.png'))


def cmd_compare(a):
    """One table over several batches' summary.json files (the arms of an experiment): per run its steps, held-out
    return, successes and forces, and per arm the mean over its runs. Written as <out>.md and <out>.json."""
    table, lines = {}, ['| Arm | Run | Steps | Successes | Mean return (SD) | Gain over better baseline (95 % interval) | Mean / peak force |',
                        '| --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for spec in a.arms:
        arm, _, batch = spec.partition('=')
        with open(os.path.join(batch, 'summary.json')) as f:
            runs = json.load(f)['runs']
        table[arm] = {'batch': os.path.abspath(batch), 'runs': {}}
        for name, s in runs.items():
            t, g = s['trained'], s['return_gain_over_better_baseline']
            table[arm]['runs'][name] = {'steps': s['training']['steps'], 'successes': t['successes'], 'episodes': t['episodes'],
                                        'return_mean': t['return_mean'], 'return_sd': t['return_sd'], 'gain': g,
                                        'better_baseline': s['better_baseline'],
                                        'baseline_return_mean': s[s['better_baseline']]['return_mean'],
                                        'mean_force_mean': t['mean_force_mean'], 'peak_force_mean': t['peak_force_mean']}
            lines.append('| %s | %s | %d | %d/%d | %.1f (%.1f) | %+.1f (%+.1f to %+.1f) | %.1f / %.1f |' % (
                arm, name, s['training']['steps'], t['successes'], t['episodes'], t['return_mean'], t['return_sd'],
                g['mean'], g['ci95_low'], g['ci95_high'], t['mean_force_mean'], t['peak_force_mean']))
        means = [r['return_mean'] for r in table[arm]['runs'].values()]
        table[arm]['return_mean_over_runs'] = float(np.mean(means))
        table[arm]['return_min_over_runs'], table[arm]['return_max_over_runs'] = float(min(means)), float(max(means))
        table[arm]['successes_total'] = int(sum(r['successes'] for r in table[arm]['runs'].values()))
    ref = a.arms[0].partition('=')[0]
    lines += ['', '| Arm | Mean held-out return over its runs (lowest to highest run) | Successes, all runs | Every run above every %s run |' % ref,
              '| --- | ---: | ---: | --- |']
    for arm, d in table.items():
        d['every_run_above_every_%s_run' % ref] = None if arm == ref else bool(d['return_min_over_runs'] > table[ref]['return_max_over_runs'])
        lines.append('| %s | %.1f (%.1f to %.1f) | %d | %s |' % (
            arm, d['return_mean_over_runs'], d['return_min_over_runs'], d['return_max_over_runs'], d['successes_total'],
            '' if arm == ref else 'yes' if d['every_run_above_every_%s_run' % ref] else 'no'))
    for ext, text in (('.md', '\n'.join(lines) + '\n'), ('.json', json.dumps(table, indent=1, sort_keys=True) + '\n')):
        with open(a.out + ext, 'w') as f:
            f.write(text)
    print('\n'.join(lines))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='command', required=True)
    t = sub.add_parser('train')
    t.add_argument('--batch', required=True)
    t.add_argument('--pairs', nargs='+', required=True, help='in start order: put the slowest first')
    t.add_argument('--seed', type=int, default=0)
    t.add_argument('--jobs', type=int, default=4)
    t.add_argument('--config', default=BASE_CONFIG)
    t.add_argument('--timesteps', type=int, default=None, help='for a trial; the batch uses the config\'s total')
    t.add_argument('--stop-if-not-learning', action='store_true',
                   help='train with the trainer\'s stop rule on; the pair\'s untrained baselines are evaluated first '
                        'and the better one\'s mean return is the rule\'s reference_return')
    t.add_argument('--episodes', type=int, default=100, help='baseline episodes (with --stop-if-not-learning)')
    t.add_argument('--first-seed', type=int, default=FIRST_EVAL_SEED)
    t.set_defaults(fn=cmd_train)
    e = sub.add_parser('eval')
    e.add_argument('--batch', required=True)
    e.add_argument('--episodes', type=int, default=100)
    e.add_argument('--first-seed', type=int, default=FIRST_EVAL_SEED)
    e.add_argument('--jobs', type=int, default=4)
    e.set_defaults(fn=cmd_eval)
    o = sub.add_parser('eval-one')
    o.add_argument('--batch', required=True)
    o.add_argument('--pair', required=True)
    o.add_argument('--seed', type=int, default=0)
    o.add_argument('--policy', choices=POLICIES, required=True)
    o.add_argument('--episodes', type=int, default=100)
    o.add_argument('--first-seed', type=int, default=FIRST_EVAL_SEED)
    o.add_argument('--out', required=True)
    o.set_defaults(fn=cmd_eval_one)
    r = sub.add_parser('report')
    r.add_argument('--batch', required=True)
    r.set_defaults(fn=cmd_report)
    c = sub.add_parser('compare', help='one table over several reported batches (the arms of an experiment)')
    c.add_argument('--arms', nargs='+', required=True, help='NAME=BATCH, the reference arm first')
    c.add_argument('--out', required=True, help='path without extension: .md and .json are written')
    c.set_defaults(fn=cmd_compare)
    a = p.parse_args(argv)
    if hasattr(a, 'batch'):
        a.batch = os.path.abspath(a.batch)   # the jobs run from the repo root
    if getattr(a, 'first_seed', FIRST_EVAL_SEED) < FIRST_EVAL_SEED:
        p.error('evaluation seeds start at %d: training seeds are below it' % FIRST_EVAL_SEED)
    a.fn(a)


if __name__ == '__main__':
    main()
