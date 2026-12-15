"""Continuous all-day RL experiment planner, evaluator, GIF generator, and leaderboard updater.

Usage:
    MUJOCO_GL=egl python tools/rl_planner.py --batch runs/all_day_rl --workers 4
    python tools/rl_planner.py --batch runs/all_day_rl --status
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parent.parent
PYTHON = sys.executable

WAVE0_CORE_SEVEN = [
    'FeedingPR2',
    'FeedingJaco',
    'FeedingSawyer',
    'DressingJaco',
    'ScratchItchPanda',
    'ScratchItchSawyer',
    'ArmManipulationJaco',
]

WAVE1_OTHER_FAMILIES = [
    'DrinkingJaco', 'DrinkingPR2',
    'BedBathingJaco', 'BedBathingPR2',
    'ScratchItchJaco', 'DressingPR2',
    'ArmManipulationPR2',
]

WAVE2_REMAINING = [
    'FeedingBaxter', 'FeedingPanda', 'FeedingStretch',
    'DrinkingBaxter', 'DrinkingSawyer', 'DrinkingPanda', 'DrinkingStretch',
    'BedBathingBaxter', 'BedBathingSawyer', 'BedBathingPanda', 'BedBathingStretch',
    'DressingBaxter', 'DressingSawyer', 'DressingPanda', 'DressingStretch',
    'ScratchItchPR2', 'ScratchItchBaxter', 'ScratchItchStretch',
    'ArmManipulationBaxter', 'ArmManipulationSawyer', 'ArmManipulationPanda',
]


def _job_id(pair, method, seed, penalty, tag):
    return f'{pair}__{tag}__s{seed}'


def build_initial_queue():
    jobs = []
    # Wave 0: priority 7 pairs interleaved by method (all 7 get bc_ppo first, then demo_sac, then bc_ppo_soft)
    for method, penalty, tag, steps in (
        ('bc_ppo', 0.0, 'bc_ppo', 72000),
        ('demo_sac', 0.0, 'demo_sac', 72000),
        ('bc_ppo', 0.25, 'bc_ppo_soft', 72000),
    ):
        for pair in WAVE0_CORE_SEVEN:
            jobs.append({
                'id': _job_id(pair, method, 0, penalty, tag),
                'wave': 0,
                'pair': pair,
                'method': method,
                'tag': tag,
                'steps': steps,
                'penalty': penalty,
                'seed': 0,
                'eval_count': 50,
                'status': 'pending',
            })
    # Wave 1: baseline PPO on core 7 + cross-family expansion (Drinking, BedBathing, etc.)
    for pair in WAVE0_CORE_SEVEN:
        jobs.append({
            'id': _job_id(pair, 'ppo', 0, 0.0, 'ppo_base'),
            'wave': 1,
            'pair': pair,
            'method': 'ppo',
            'tag': 'ppo_base',
            'steps': 72000,
            'penalty': 0.0,
            'seed': 0,
            'eval_count': 50,
            'status': 'pending',
        })
    for pair in WAVE1_OTHER_FAMILIES:
        for method, penalty, tag in (('bc_ppo', 0.0, 'bc_ppo'), ('demo_sac', 0.0, 'demo_sac')):
            jobs.append({
                'id': _job_id(pair, method, 0, penalty, tag),
                'wave': 1,
                'pair': pair,
                'method': method,
                'tag': tag,
                'steps': 72000,
                'penalty': penalty,
                'seed': 0,
                'eval_count': 50,
                'status': 'pending',
            })
    for pair in WAVE2_REMAINING:
        for method, penalty, tag in (('bc_ppo', 0.0, 'bc_ppo'), ('demo_sac', 0.0, 'demo_sac')):
            jobs.append({
                'id': _job_id(pair, method, 0, penalty, tag),
                'wave': 2,
                'pair': pair,
                'method': method,
                'tag': tag,
                'steps': 72000,
                'penalty': penalty,
                'seed': 0,
                'eval_count': 50,
                'status': 'pending',
            })
    return jobs


def _atomic_write(path: Path, text: str):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(text)
    tmp.replace(path)


def _load_or_init_state(batch_dir: Path):
    state_path = batch_dir / 'state.json'
    if state_path.exists():
        state = json.loads(state_path.read_text())
        # Any job left 'running' from an interrupted run returns to 'pending' unless summary.json exists
        for job in state['jobs']:
            run_dir = batch_dir / 'runs' / job['id']
            if (run_dir / 'summary.json').exists():
                job['status'] = 'done'
                job['summary'] = json.loads((run_dir / 'summary.json').read_text())
            elif job['status'] == 'running':
                job['status'] = 'pending'
        return state
    return {
        'created_at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'adaptive_round': 0,
        'jobs': build_initial_queue(),
    }


def _render_gif_for_job(batch_dir: Path, job: dict):
    run_dir = batch_dir / 'runs' / job['id']
    summary = job.get('summary') or json.loads((run_dir / 'summary.json').read_text())
    chosen = summary['chosen_checkpoint']
    ev = summary['chosen_eval']
    succ_txt = f"{ev['successes']}/{ev['count']} ({100.0 * ev['success_rate']:.0f}%)"
    eval_csv = run_dir / ('eval_best.csv' if chosen == 'best' else 'eval_final.csv')
    gif_dir = REPO / 'docs' / 'experiments' / '2026-12-14-all-day-rl' / 'gifs'
    gif_dir.mkdir(parents=True, exist_ok=True)
    gif_path = gif_dir / f"{job['pair']}_{job['tag']}_s{job['seed']}.gif"
    env = dict(os.environ, MUJOCO_GL='egl', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
    argv = [
        PYTHON, str(REPO / 'tools' / 'record_rl_gif.py'),
        '--pair', job['pair'],
        '--model', str(run_dir / chosen),
        '--algo', summary['algo'],
        '--method', job['tag'],
        '--success-rate', succ_txt,
        '--eval-csv', str(eval_csv),
        '--out', str(gif_path),
    ]
    res = subprocess.run(argv, cwd=str(REPO), env=env, capture_output=True, text=True)
    if res.returncode == 0:
        job['gif'] = str(gif_path.relative_to(REPO))
    else:
        job['gif_error'] = res.stderr[-400:] if res.stderr else res.stdout[-400:]


def _update_leaderboard(batch_dir: Path, state: dict):
    done_jobs = [j for j in state['jobs'] if j['status'] == 'done' and 'summary' in j]
    best_by_pair = {}
    for j in done_jobs:
        ev = j['summary']['chosen_eval']
        key = j['pair']
        cur = best_by_pair.get(key)
        score = (ev['successes'], ev['mean_return'], -ev['mean_peak_n'])
        if cur is None or score > (cur['summary']['chosen_eval']['successes'],
                                    cur['summary']['chosen_eval']['mean_return'],
                                    -cur['summary']['chosen_eval']['mean_peak_n']):
            best_by_pair[key] = j

    counts = {s: sum(1 for j in state['jobs'] if j['status'] == s)
              for s in ('pending', 'running', 'done', 'failed')}
    lines = [
        '# All-Day RL Improvement Leaderboard',
        '',
        f"Updated: `{time.strftime('%Y-%m-%d %H:%M:%S')}` | "
        f"Done: **{counts['done']}** | Running: **{counts['running']}** | "
        f"Pending: **{counts['pending']}** | Failed: **{counts['failed']}**",
        '',
        '## Best RL Policy per Task/Robot Pair',
        '',
        '| Pair | Best Method | Success Rate | Mean Progress | Mean Return | Peak Force mean / p95 (N) | GIF |',
        '|---|---|---:|---:|---:|---:|---|',
    ]
    for pair in sorted(best_by_pair):
        j = best_by_pair[pair]
        ev = j['summary']['chosen_eval']
        sr = f"{ev['successes']}/{ev['count']} ({100 * ev['success_rate']:.1f}%)"
        gif_rel = j.get('gif', '')
        gif_md = f"[GIF](../../../{gif_rel})" if gif_rel else '—'
        lines.append(
            f"| {pair} | `{j['tag']}` (s{j['seed']}, {j['steps']//1000}k) | **{sr}** | "
            f"{ev['mean_progress']:.2f} | {ev['mean_return']:.1f} | "
            f"{ev['mean_peak_n']:.1f} / {ev['p95_peak_n']:.1f} | {gif_md} |"
        )

    lines += [
        '',
        '## All Completed Runs',
        '',
        '| Job | Wave | Method | Steps | Penalty | Success Rate | Mean Return | Mean Peak (N) | Wall (s) |',
        '|---|---:|---|---:|---:|---:|---:|---:|---:|',
    ]
    for j in done_jobs:
        ev = j['summary']['chosen_eval']
        sr = f"{ev['successes']}/{ev['count']} ({100 * ev['success_rate']:.1f}%)"
        lines.append(
            f"| {j['id']} | {j['wave']} | `{j['method']}` | {j['steps']} | {j['penalty']:.2f} | "
            f"{sr} | {ev['mean_return']:.1f} | {ev['mean_peak_n']:.1f} | {j['summary']['wall_seconds']:.0f} |"
        )

    md_text = '\n'.join(lines) + '\n'
    _atomic_write(batch_dir / 'LEADERBOARD.md', md_text)
    docs_dir = REPO / 'docs' / 'experiments' / '2026-12-14-all-day-rl'
    docs_dir.mkdir(parents=True, exist_ok=True)
    _atomic_write(docs_dir / 'RESULTS.md', md_text)


def _maybe_enqueue_adaptive_round(state: dict):
    """When all pending jobs finish, generate an adaptive follow-up round on weak or high-force tasks."""
    if any(j['status'] in ('pending', 'running') for j in state['jobs']):
        return False
    rnd = state.get('adaptive_round', 0) + 1
    if rnd > 6:
        return False
    done_jobs = [j for j in state['jobs'] if j['status'] == 'done' and 'summary' in j]
    if not done_jobs:
        return False

    best_by_pair = {}
    for j in done_jobs:
        ev = j['summary']['chosen_eval']
        score = (ev['successes'], ev['mean_return'])
        cur = best_by_pair.get(j['pair'])
        if cur is None or score > (cur['summary']['chosen_eval']['successes'], cur['summary']['chosen_eval']['mean_return']):
            best_by_pair[j['pair']] = j

    added = 0
    existing_ids = {j['id'] for j in state['jobs']}
    for pair, best_j in sorted(best_by_pair.items()):
        ev = best_j['summary']['chosen_eval']
        sr = ev['success_rate']
        if sr < 0.85:
            # Try deeper budget + alternate seed or soft contact penalty
            next_method = 'demo_sac' if best_j['method'] == 'bc_ppo' and sr < 0.25 else best_j['method']
            if next_method == 'ppo':
                next_method = 'bc_ppo'
            next_steps = min(best_j['steps'] + 144000, 504000)
            next_pen = 0.5 if ev['mean_peak_n'] > 12.0 and best_j['penalty'] == 0.0 else best_j['penalty']
            tag = f'{next_method}_r{rnd}' + ('_soft' if next_pen > 0 else '')
            jid = _job_id(pair, next_method, rnd, next_pen, tag)
            if jid not in existing_ids:
                state['jobs'].append({
                    'id': jid,
                    'wave': 2 + rnd,
                    'pair': pair,
                    'method': next_method,
                    'tag': tag,
                    'steps': next_steps,
                    'penalty': next_pen,
                    'seed': rnd,
                    'eval_count': 100 if next_steps >= 288000 else 50,
                    'status': 'pending',
                })
                existing_ids.add(jid)
                added += 1
        elif ev['count'] < 100:
            # Promote strong policies to full 100-episode replication with seed=rnd
            jid = _job_id(pair, best_j['method'], rnd, best_j['penalty'], f"{best_j['tag']}_rep{rnd}")
            if jid not in existing_ids:
                state['jobs'].append({
                    'id': jid,
                    'wave': 2 + rnd,
                    'pair': pair,
                    'method': best_j['method'],
                    'tag': f"{best_j['tag']}_rep{rnd}",
                    'steps': best_j['steps'],
                    'penalty': best_j['penalty'],
                    'seed': rnd,
                    'eval_count': 100,
                    'status': 'pending',
                })
                existing_ids.add(jid)
                added += 1

    if added > 0:
        state['adaptive_round'] = rnd
        print(f'[planner] Enqueued adaptive round {rnd}: {added} jobs', flush=True)
        return True
    return False


def run_planner(batch_dir: Path, max_workers: int, max_hours: float, once: bool):
    batch_dir.mkdir(parents=True, exist_ok=True)
    state = _load_or_init_state(batch_dir)
    _atomic_write(batch_dir / 'state.json', json.dumps(state, indent=2) + '\n')
    _update_leaderboard(batch_dir, state)

    deadline = time.monotonic() + max_hours * 3600.0
    running = {}  # job_id -> (Popen, log_file, job_dict, start_time)
    env = dict(os.environ, MUJOCO_GL='egl', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')

    try:
        while time.monotonic() < deadline:
            # Reap finished processes
            for jid in list(running):
                proc, lf, job, t0 = running[jid]
                code = proc.poll()
                if code is not None:
                    lf.close()
                    del running[jid]
                    run_dir = batch_dir / 'runs' / jid
                    if code == 0 and (run_dir / 'summary.json').exists():
                        job['status'] = 'done'
                        job['summary'] = json.loads((run_dir / 'summary.json').read_text())
                        _render_gif_for_job(batch_dir, job)
                        print(f"[planner] DONE {jid} ({time.monotonic() - t0:.0f}s) "
                              f"succ={job['summary']['chosen_eval']['successes']}/{job['summary']['chosen_eval']['count']}",
                              flush=True)
                    else:
                        job['status'] = 'failed'
                        job['exit_code'] = code
                        print(f"[planner] FAILED {jid} code={code}", flush=True)
                    _atomic_write(batch_dir / 'state.json', json.dumps(state, indent=2) + '\n')
                    _update_leaderboard(batch_dir, state)

            if once and not running and any(j['status'] == 'done' for j in state['jobs']):
                break

            # Launch pending jobs up to max_workers
            while len(running) < max_workers and time.monotonic() < deadline:
                pending = [j for j in state['jobs'] if j['status'] == 'pending']
                if not pending:
                    if not running and _maybe_enqueue_adaptive_round(state):
                        _atomic_write(batch_dir / 'state.json', json.dumps(state, indent=2) + '\n')
                        pending = [j for j in state['jobs'] if j['status'] == 'pending']
                    if not pending:
                        break
                pending.sort(key=lambda j: j['wave'])
                job = pending[0]
                jid = job['id']
                run_dir = batch_dir / 'runs' / jid
                log_path = batch_dir / 'logs' / f'{jid}.log'
                log_path.parent.mkdir(parents=True, exist_ok=True)
                lf = log_path.open('w')
                argv = [
                    PYTHON, str(REPO / 'tools' / 'rl_improve.py'),
                    '--pair', job['pair'],
                    '--method', job['method'],
                    '--steps', str(job['steps']),
                    '--seed', str(job['seed']),
                    '--penalty', str(job['penalty']),
                    '--eval-count', str(job['eval_count']),
                    '--eval-every', str(max(18000, job['steps'] // 4)),
                    '--out', str(run_dir),
                ]
                proc = subprocess.Popen(argv, stdout=lf, stderr=subprocess.STDOUT, cwd=str(REPO), env=env)
                job['status'] = 'running'
                running[jid] = (proc, lf, job, time.monotonic())
                print(f"[planner] START {jid} (wave {job['wave']}, pid={proc.pid})", flush=True)
                _atomic_write(batch_dir / 'state.json', json.dumps(state, indent=2) + '\n')
                if once:
                    break

            if not running and not any(j['status'] == 'pending' for j in state['jobs']):
                break
            time.sleep(5)
    finally:
        for jid, (proc, lf, _, _) in running.items():
            if proc.poll() is None:
                proc.terminate()
            lf.close()


def print_status(batch_dir: Path):
    state_path = batch_dir / 'state.json'
    if not state_path.exists():
        print('No planner state yet at', state_path)
        return
    state = json.loads(state_path.read_text())
    jobs = state['jobs']
    for s in ('done', 'running', 'pending', 'failed'):
        cnt = sum(1 for j in jobs if j['status'] == s)
        print(f'{s:8s}: {cnt}')
    running = [j['id'] for j in jobs if j['status'] == 'running']
    if running:
        print('running :', ', '.join(running))
    lb = batch_dir / 'LEADERBOARD.md'
    if lb.exists():
        print('\n' + lb.read_text())


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--batch', type=Path, default=REPO / 'runs' / 'all_day_rl')
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--max-hours', type=float, default=24.0)
    p.add_argument('--once', action='store_true')
    p.add_argument('--status', action='store_true')
    a = p.parse_args()
    if a.status:
        print_status(a.batch)
    else:
        run_planner(a.batch, a.workers, a.max_hours, a.once)


if __name__ == '__main__':
    main()
