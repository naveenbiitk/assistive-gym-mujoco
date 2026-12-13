"""Card #189: why PPO learns ScratchItchJaco in the original code and not in the MuJoCo port.

One file for both simulators, as ``ppo_compare_run.py``. The plan, its thresholds and its readings are in the research
hub, ``projects/hri-assistive-sim/experiments/2026-12-13-card189-ppo-diagnosis.md``; the command names follow it.

    # M0: the port's paired starts against card #84's recorded upstream starts (port only)
    python tools/card189_diagnosis.py starts --reference <card84 folder> --out <new>.csv

    # M1: cross-evaluation. --config picks the simulator the policy runs in; --model may come from either one,
    # and its own vecnormalize.pkl (beside model.zip) normalises the observations, frozen
    python tools/card189_diagnosis.py cross-eval --config configs/card73_ppo_scratchitch_jaco_<sim>.yaml \\
        --model <run>/model.zip --out <new>.csv [--policy deterministic|sampled] [--episodes 100] [--sha256-list <file>]

    # M2: per-step reward components from card #84's paired starts (seeds 0-19), one CSV row per step
    python tools/card189_diagnosis.py rollout --config <sim config> --reference <card84 folder> --out <new>.csv \\
        --source policy --model <run>/model.zip      # closed loop: records the policy's actions
        --source random                              # RandomState(seed).uniform(-1, 1, (200, 7)), card #84 forces.csv
        --source arm-response                        # card #84 arm_response.csv's three sequences, seed-0 start
        --source replay --actions <rollout>.csv      # open loop: the actions of another rollout, from the same starts
    python tools/card189_diagnosis.py first-diff <rollout in A>.csv <replay in B>.csv --out <new>.csv

<sim> is ``mujoco`` (port) or ``upstream`` (original code, Zackory's pybullet 2.4.8; run from outside the fork root,
as ``ppo_compare_run.py`` says). Every step's reward is split the same way in both simulators, from the state after
the step: ``distance = w_d * -|target - tool tip|``, ``action = w_a * -|action|``, ``scratch = w_s * 5`` per increase of
the env's scratch count, ``preferences = reward - (the other three)``. For the port the env's own ``reward_terms`` are
written beside them (``port_*``), so a difference between the two splits shows a code-path difference (difference D1).
"""
import argparse
import csv
import hashlib
import json
import os
import sys
import time

import numpy as np

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import ppo_compare_run  # noqa: E402  (setup: import paths for either simulator, the trainer)

FIRST_EVAL_SEED = ppo_compare_run.FIRST_EVAL_SEED
N_JOINTS = 7
EPISODE_STEPS = 200
COMPONENTS = ('distance', 'action', 'scratch', 'preferences')

# M2's first-difference thresholds, fixed in the plan before any run
THRESHOLDS = {'pos_m': 0.005, 'joint_rad': 0.01, 'distance': 0.005, 'preferences': 0.05}


# --------------------------------------------------------------------------- one step, either simulator
class StepReader:
    """Reads the same quantities from the port's or the original code's env after reset and after each step."""

    def __init__(self, env, sim):
        self.env, self.sim = env, sim
        self.u = env.unwrapped.env if sim == 'upstream' else env.unwrapped
        self.weights = {k: float(self.u.config(k)) for k in ('distance_weight', 'action_weight', 'scratch_reward_weight')}
        self.count = 0

    def scratch_count(self):
        return int(self.u.task_success)

    def tool_tip(self):
        if self.sim == 'upstream':
            return np.array(self.u.tool.get_pos_orient(1)[0], dtype=float)
        return self.u.sim.data.site_xpos[self.u.tool_tip_site].copy()

    def joints(self):
        if self.sim == 'upstream':
            return np.array(self.u.robot.get_joint_angles(self.u.robot.controllable_joint_indices), dtype=float)
        return self.u.sim.data.qpos[self.u.robot_qadr].copy()

    def state(self):
        tip, target = self.tool_tip(), np.array(self.u.target_pos, dtype=float)
        return {'tool_tip': tip, 'target': target, 'dist_m': float(np.linalg.norm(target - tip)),
                'force_on_human': float(self.u.total_force_on_human), 'tool_force': float(self.u.tool_force),
                'force_at_target': float(self.u.tool_force_at_target), 'q': self.joints()}

    def after_reset(self):
        self.count = self.scratch_count()
        return self.state()

    def after_step(self, action, reward, info):
        s = self.state()
        count = self.scratch_count()
        events = count - self.count
        self.count = count
        w = self.weights
        comp = {'distance': w['distance_weight'] * -s['dist_m'],
                'action': w['action_weight'] * -float(np.linalg.norm(action)),
                'scratch': w['scratch_reward_weight'] * 5.0 * events}
        comp['preferences'] = float(reward) - sum(comp.values())
        s.update(comp, scratch_event=events, reward=float(reward), scratches=count)
        if self.sim != 'upstream':
            for k, v in info['reward_terms'].items():
                s['port_' + k] = float(v)
        return s


# --------------------------------------------------------------------------- shared set-up
def make_env(cfg, trainer):
    import gymnasium as gym
    trainer.register_envs(cfg['env_module'])
    return gym.make(cfg['env_id'])


def sim_of(cfg):
    return 'upstream' if cfg['env_module'] == ppo_compare_run.UPSTREAM_MODULE else 'mujoco'


def load_policy(cfg, trainer, model_path):
    """The PPO policy and its own run's frozen observation normaliser (vecnormalize.pkl beside model.zip)."""
    import torch
    from stable_baselines3 import PPO
    torch.set_num_threads(1)
    model = PPO.load(model_path, device='cpu')
    # model.zip: vecnormalize.pkl beside it; a checkpoint ppo_<n>_steps.zip: ppo_vecnormalize_<n>_steps.pkl
    normalize = trainer.obs_normalizer({'normalize': {'obs': True}}, model_path)
    return model, normalize


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def check_hashes(model_path, listing):
    """Compare model.zip and vecnormalize.pkl with card #73's final_model_sha256.txt (lines '<sha>  <run>/<file>')."""
    folder = os.path.dirname(os.path.abspath(model_path))
    run = os.path.basename(folder)
    want = {}
    with open(listing) as f:
        for line in f:
            if line.strip():
                digest, name = line.split()
                want[name] = digest
    for name in ('model.zip', 'vecnormalize.pkl'):
        key = '%s/%s' % (run, name)
        if key not in want:
            sys.exit('%s is not in %s' % (key, listing))
        got = sha256(os.path.join(folder, name))
        if got != want[key]:
            sys.exit('%s: SHA-256 %s, expected %s' % (key, got, want[key]))
    return run


def run_label(model_path):
    """<run> for <run>/model.zip, <run>/<checkpoint> for <run>/checkpoints/<checkpoint>.zip."""
    folder, name = os.path.split(os.path.abspath(model_path))
    if os.path.basename(folder) == 'checkpoints':
        return '%s/%s' % (os.path.basename(os.path.dirname(folder)), name[:-len('.zip')])
    return os.path.basename(folder)


def write_csv(path, header, rows):
    """Published whole or not at all, as ppo_compare_run's evaluation files."""
    if os.path.exists(path):
        sys.exit('%s exists; pick a new --out.' % path)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def fmt(x):
    return '%.9g' % x


# --------------------------------------------------------------------------- M1: cross-evaluation
CROSS_COLUMNS = ['seed', 'return', 'steps', 'mean_force_N', 'peak_force_N', 'task_success', 'scratches',
                 'sum_distance', 'sum_action', 'sum_scratch', 'sum_preferences', 'mean_dist_m', 'min_dist_m',
                 'final_dist_m', 'steps_force_at_target', 'start_sha256']


def cross_eval(args):
    cfg, trainer = ppo_compare_run.setup(args.config)
    if args.first_seed < FIRST_EVAL_SEED:
        sys.exit('Evaluation seeds must be >= %d.' % FIRST_EVAL_SEED)
    run = check_hashes(args.model, args.sha256_list) if args.sha256_list else run_label(args.model)
    env = make_env(cfg, trainer)
    model, normalize = load_policy(cfg, trainer, args.model)
    reader = StepReader(env, sim_of(cfg))
    rows, t0 = [], time.time()
    for episode in range(args.episodes):
        seed = args.first_seed + episode
        obs, info = env.reset(seed=seed)
        reader.after_reset()
        if args.policy == 'sampled':
            import torch
            torch.manual_seed(seed)
        start = hashlib.sha256(np.asarray(obs, dtype=np.float64).tobytes()).hexdigest()
        steps, done = [], False
        while not done:
            action, _ = model.predict(normalize(obs), deterministic=args.policy == 'deterministic')
            obs, reward, terminated, truncated, info = env.step(action)
            steps.append(reader.after_step(action, reward, info))
            done = terminated or truncated
        g = lambda k: np.array([s[k] for s in steps], dtype=float)  # noqa: E731
        rows.append([seed, fmt(g('reward').sum()), len(steps), fmt(g('force_on_human').mean()),
                     fmt(g('force_on_human').max()), int(info['task_success']), steps[-1]['scratches']]
                    + [fmt(g(k).sum()) for k in COMPONENTS]
                    + [fmt(g('dist_m').mean()), fmt(g('dist_m').min()), fmt(steps[-1]['dist_m']),
                       int((g('force_at_target') > 0).sum()), start])
    env.close()
    write_csv(args.out, CROSS_COLUMNS, rows)
    ret = np.array([float(r[1]) for r in rows])
    print('%s in %s (%s): %d episodes, return %.2f (sd %.2f), success %.0f %%, scratches %.2f, mean dist %.3f m, %.0f s'
          % (run, sim_of(cfg), args.policy, len(rows), ret.mean(), ret.std(), 100 * np.mean([r[5] for r in rows]),
             np.mean([r[6] for r in rows]), np.mean([float(r[11]) for r in rows]), time.time() - t0))


# --------------------------------------------------------------------------- M0 / M2: paired starts
def reference_resets(folder):
    with open(os.path.join(folder, 'resets.jsonl')) as f:
        return {r['seed']: r for r in (json.loads(line) for line in f)}


def read_starts(path):
    with open(path) as f:
        return {r['seed']: r for r in (json.loads(line) for line in f)}


def upstream_start_record(env, seed):
    """The original code's start after its seeded reset, in card #84's ``resets.jsonl`` fields
    (``make_reference.py``), so that the port can be put in the same start (``contact_checks.reset_like_upstream``)."""
    import pybullet as p
    e = env.unwrapped.env
    h = e.human
    lst = lambda v: [float(x) for x in v]  # noqa: E731
    return {'seed': seed, 'gender': h.gender, 'impairment': h.impairment, 'limit_scale': float(h.limit_scale),
            'strength': float(h.strength), 'tremors_rad': lst(h.tremors),
            'plane_lateral_friction': float(p.getDynamicsInfo(e.plane.body, -1, physicsClientId=e.id)[1]),
            'robot_joint_angles_raw': lst(e.robot.get_joint_angles(e.robot.controllable_joint_indices)),
            'target_limb': 'right_shoulder(upper arm)' if e.limb == h.right_shoulder else 'right_elbow(forearm)',
            'target_on_arm_local': lst(e.target_on_arm), 'target_pos': lst(e.target_pos)}


def paired_reset(env, sim, seed, starts):
    """One start in both simulators. The original code: its own seeded reset (``set_seed(s); reset()``); returns its
    start record too. The port: its reset, then set to the original code's recorded draws, robot joint angles and
    target (``contact_checks.reset_like_upstream``) from `starts` (card #84's ``resets.jsonl``, or the start file an
    original-code rollout wrote). Returns (observation, start record)."""
    if sim == 'upstream':
        obs, _ = env.reset(seed=seed)
        return np.asarray(obs, dtype=np.float32), upstream_start_record(env, seed)
    import contact_checks
    if seed not in starts:
        sys.exit('no recorded original-code start for seed %d' % seed)
    env.reset(seed=seed)   # through gymnasium's wrappers, which refuse a step before their own reset
    u = env.unwrapped
    contact_checks.reset_like_upstream(u, starts[seed])
    return u._get_obs(), starts[seed]


def starts(args):
    """M0, port side: each paired start's observation against card #84's ``resets_obs.csv``."""
    sys.path.insert(0, ROOT)
    import gymnasium as gym
    import assistive_mujoco  # noqa: F401
    env = gym.make('assistive_mujoco/ScratchItchJaco-v0')
    refs = reference_resets(args.reference)
    with open(os.path.join(args.reference, 'resets_obs.csv'), newline='') as f:
        ref_obs = {int(r['seed']): r for r in csv.DictReader(f)}
    names = [k for k in next(iter(ref_obs.values())) if k not in ('seed', 'repeat_max_abs_diff')]
    rows = []
    for seed in sorted(ref_obs):
        obs, _ = paired_reset(env, 'mujoco', seed, refs)
        want = np.array([float(ref_obs[seed][k]) for k in names])
        diff = np.abs(obs.astype(float) - want)
        joints = [i for i, k in enumerate(names) if k.startswith('robot_joint_')]
        # wrapped joint angles: compare on the circle
        diff[joints] = np.abs((obs[joints] - want[joints] + np.pi) % (2 * np.pi) - np.pi)
        worst = int(np.argmax(diff))
        rows.append([seed, names[worst], fmt(diff[worst])] + [fmt(d) for d in diff])
    env.close()
    write_csv(args.out, ['seed', 'worst_entry', 'worst_abs_diff'] + ['absdiff_' + k for k in names], rows)
    print('\n'.join('seed %s: largest difference %s in %s' % (r[0], r[2], r[1]) for r in rows))


# --------------------------------------------------------------------------- M2: rollouts
STEP_COLUMNS = (['stream', 'seed', 'step'] + ['a%d' % i for i in range(N_JOINTS)]
                + ['reward'] + list(COMPONENTS)
                + ['tool_x', 'tool_y', 'tool_z', 'target_x', 'target_y', 'target_z', 'dist_m', 'force_on_human',
                   'tool_force', 'force_at_target', 'scratch_event', 'scratches']
                + ['q%d' % i for i in range(N_JOINTS)]
                + ['port_' + k for k in COMPONENTS])


def step_row(stream, seed, k, action, s):
    port = [fmt(s['port_' + c]) if 'port_' + c in s else '' for c in COMPONENTS]
    return ([stream, seed, k] + [fmt(a) for a in action] + [fmt(s['reward'])] + [fmt(s[c]) for c in COMPONENTS]
            + [fmt(x) for x in s['tool_tip']] + [fmt(x) for x in s['target']]
            + [fmt(s[c]) for c in ('dist_m', 'force_on_human', 'tool_force', 'force_at_target')]
            + [s['scratch_event'], s['scratches']] + [fmt(x) for x in s['q']] + port)


def action_streams(args, refs):
    """[(stream name, seed, actions or None for closed loop)] for the chosen source."""
    seeds = parse_seeds(args.seeds)
    if args.source == 'policy':
        return [('policy', s, None) for s in seeds]
    if args.source == 'random':
        return [('random', s, np.random.RandomState(s).uniform(-1, 1, (EPISODE_STEPS, N_JOINTS))) for s in seeds]
    if args.source == 'arm-response':
        with open(os.path.join(args.reference, 'arm_response.csv'), newline='') as f:
            rows = list(csv.DictReader(f))
        out = {}
        for r in rows:   # step 0 is the start, not an action
            if int(r['step']) > 0:
                out.setdefault(r['sequence'], []).append([float(r['action_%d' % i]) for i in range(N_JOINTS)])
        return [(name, 0, np.array(a)) for name, a in out.items()]
    if args.source == 'replay':
        with open(args.actions, newline='') as f:
            rows = list(csv.DictReader(f))
        out = {}
        for r in rows:
            if int(r['step']) == 0:   # the start row carries no action
                continue
            out.setdefault((r['stream'], int(r['seed'])), []).append(
                (int(r['step']), [float(r['a%d' % i]) for i in range(N_JOINTS)]))
        streams = []
        for (name, seed), steps in out.items():
            steps.sort()
            if [k for k, _ in steps] != list(range(1, len(steps) + 1)):
                sys.exit('%s: stream %s seed %d does not have steps 1..%d' % (args.actions, name, seed, len(steps)))
            streams.append((name, seed, np.array([a for _, a in steps])))
        return streams
    raise ValueError(args.source)


def parse_seeds(text):
    seeds = []
    for part in text.split(','):
        lo, _, hi = part.partition('-')
        seeds.extend(range(int(lo), int(hi or lo) + 1))
    return seeds


def rollout(args):
    cfg, trainer = ppo_compare_run.setup(args.config)
    sim = sim_of(cfg)
    refs = reference_resets(args.reference)
    starts = read_starts(args.starts) if args.starts else refs
    env = make_env(cfg, trainer)
    model = normalize = None
    if args.source == 'policy':
        if not args.model:
            sys.exit('--source policy needs --model')
        model, normalize = load_policy(cfg, trainer, args.model)
    if args.source == 'replay' and not args.actions:
        sys.exit('--source replay needs --actions')
    reader = StepReader(env, sim)
    rows, records, notes = [], {}, []
    for stream, seed, actions in action_streams(args, refs):
        obs, record = paired_reset(env, sim, seed, starts)
        records[seed] = record
        if sim == 'upstream' and seed in refs:   # card #84 recorded this start on the jetson (aarch64)
            dq = np.max(np.abs(np.array(record['robot_joint_angles_raw']) - refs[seed]['robot_joint_angles_raw']))
            if dq > 1e-6:
                notes.append('seed %d: start differs from card #84 resets.jsonl by %.3g rad (robot joints)' % (seed, dq))
        s0 = reader.after_reset()
        rows.append(step_row(stream, seed, 0, np.zeros(N_JOINTS),
                             dict(s0, reward=0.0, scratch_event=0, scratches=reader.count,
                                  **{c: 0.0 for c in COMPONENTS})))
        n = EPISODE_STEPS if actions is None else len(actions)
        for k in range(n):
            if actions is None:
                action, _ = model.predict(normalize(obs), deterministic=True)
            else:
                action = actions[k]
            action = np.asarray(action, dtype=np.float32)
            try:
                obs, reward, terminated, truncated, info = env.step(action)
            except Exception as exc:   # the port's SimulationUnstable: this stream ends here, the others still run
                if type(exc).__name__ != 'SimulationUnstable':
                    raise
                notes.append('%s seed %d: simulation unstable at step %d, stream ends there' % (stream, seed, k + 1))
                break
            rows.append(step_row(stream, seed, k + 1, action, reader.after_step(action, reward, info)))
            if terminated or truncated:
                break
    env.close()
    write_csv(args.out, STEP_COLUMNS, rows)
    if sim == 'upstream':   # the starts the port is put in when it replays these streams
        with open(args.out + '.starts.jsonl', 'w') as f:
            for seed in sorted(records):
                f.write(json.dumps(records[seed]) + '\n')
    for n in sorted(set(notes)):
        print('NOTE', n)
    print('%s: %d steps over %d streams in %s' % (args.out, len(rows), len({(r[0], r[1]) for r in rows}), sim))


# --------------------------------------------------------------------------- M2: first difference
FIRST_DIFF_COLUMNS = ['stream', 'seed', 'steps_compared', 'first_diff_step', 'what', 'a_value', 'b_value',
                      'contact_a', 'contact_b', 'first_contact_a', 'first_contact_b', 'scratches_a', 'scratches_b',
                      'return_a', 'return_b']


def read_steps(path):
    with open(path, newline='') as f:
        out = {}
        for r in csv.DictReader(f):
            out.setdefault((r['stream'], int(r['seed'])), []).append(r)
    for v in out.values():
        v.sort(key=lambda r: int(r['step']))
    return out


def first_difference(a_rows, b_rows):
    """(step, what, a value, b value) of the first step where the two runs differ by more than the plan's thresholds,
    or None. Step 0 (the start) is compared too: positions and joints only."""
    f = lambda r, k: float(r[k])  # noqa: E731
    for ra, rb in zip(a_rows, b_rows):
        k = int(ra['step'])
        if int(rb['step']) != k:
            raise ValueError('steps out of line: %s against %s' % (ra['step'], rb['step']))
        if k > 0:
            aa = np.array([f(ra, 'a%d' % i) for i in range(N_JOINTS)])
            ab = np.array([f(rb, 'a%d' % i) for i in range(N_JOINTS)])
            if np.max(np.abs(aa - ab)) > 1e-6:
                raise ValueError('step %d: the two runs were given different actions' % k)
        for name, cols, limit in (('tool tip', ('tool_x', 'tool_y', 'tool_z'), THRESHOLDS['pos_m']),
                                  ('target', ('target_x', 'target_y', 'target_z'), THRESHOLDS['pos_m'])):
            pa, pb = np.array([f(ra, c) for c in cols]), np.array([f(rb, c) for c in cols])
            if np.linalg.norm(pa - pb) > limit:
                return k, name, 'apart by', '%.4f m' % np.linalg.norm(pa - pb)
        qa = np.array([f(ra, 'q%d' % i) for i in range(N_JOINTS)])
        qb = np.array([f(rb, 'q%d' % i) for i in range(N_JOINTS)])
        dq = np.abs((qa - qb + np.pi) % (2 * np.pi) - np.pi)
        if dq.max() > THRESHOLDS['joint_rad']:
            j = int(np.argmax(dq))
            return k, 'joint %d' % j, fmt(qa[j]), fmt(qb[j])
        if k == 0:
            continue
        for comp in ('distance', 'preferences'):
            if abs(f(ra, comp) - f(rb, comp)) > THRESHOLDS[comp]:
                return k, comp, ra[comp], rb[comp]
        if int(ra['scratch_event']) != int(rb['scratch_event']):
            return k, 'scratch event', ra['scratch_event'], rb['scratch_event']
    return None


def first_contact(rows):
    for r in rows:
        if float(r['force_on_human']) > 0:
            return int(r['step'])
    return ''


def first_diff(args):
    a, b = read_steps(args.a), read_steps(args.b)
    rows = []
    for key in sorted(set(a) & set(b)):
        ra, rb = a[key], b[key]
        n = min(len(ra), len(rb))
        hit = first_difference(ra[:n], rb[:n])
        if hit is None:
            step, what, va, vb = '', 'none', '', ''
            ca = cb = ''
        else:
            step, what, va, vb = hit
            ca, cb = (int(float(x[step]['force_on_human']) > 0) for x in (ra, rb))
        rows.append(list(key) + [n, step, what, va, vb, ca, cb, first_contact(ra), first_contact(rb),
                                 ra[n - 1]['scratches'], rb[n - 1]['scratches'],
                                 fmt(sum(float(r['reward']) for r in ra[:n])),
                                 fmt(sum(float(r['reward']) for r in rb[:n]))])
    missing = sorted(set(a) ^ set(b))
    if missing:
        print('streams in one file only: %s' % missing)
    write_csv(args.out, FIRST_DIFF_COLUMNS, rows)
    for r in rows:
        print('%s seed %s: first difference at step %s (%s), first contact %s / %s' % (r[0], r[1], r[3], r[4], r[9], r[10]))


# --------------------------------------------------------------------------- command line
def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = p.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('starts')
    s.add_argument('--reference', required=True)
    s.add_argument('--out', required=True)
    c = sub.add_parser('cross-eval')
    c.add_argument('--config', required=True)
    c.add_argument('--model', required=True)
    c.add_argument('--out', required=True)
    c.add_argument('--policy', choices=('deterministic', 'sampled'), default='deterministic')
    c.add_argument('--episodes', type=int, default=100)
    c.add_argument('--first-seed', type=int, default=FIRST_EVAL_SEED)
    c.add_argument('--sha256-list', default=None, help="card #73's results/final_model_sha256.txt")
    r = sub.add_parser('rollout')
    r.add_argument('--config', required=True)
    r.add_argument('--reference', required=True, help="card #84's folder: resets.jsonl, arm_response.csv")
    r.add_argument('--out', required=True)
    r.add_argument('--source', choices=('policy', 'random', 'arm-response', 'replay'), required=True)
    r.add_argument('--model', default=None)
    r.add_argument('--actions', default=None)
    r.add_argument('--seeds', default='0-19')
    r.add_argument('--starts', default=None, help='port only: start file an original-code rollout wrote '
                   '(<rollout>.csv.starts.jsonl); default: --reference resets.jsonl')
    d = sub.add_parser('first-diff')
    d.add_argument('a')
    d.add_argument('b')
    d.add_argument('--out', required=True)
    args = p.parse_args(argv)
    {'starts': starts, 'cross-eval': cross_eval, 'rollout': rollout, 'first-diff': first_diff}[args.cmd](args)


if __name__ == '__main__':
    main()
