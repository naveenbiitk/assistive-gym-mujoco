"""Train and evaluate Assistive Gym policies with Stable-Baselines3 (PyTorch).

One trainer for the MuJoCo port and the PyBullet reference. It replaces the RLlib path that used
to live in the reference's learn.py (card #30) and moved here from ``assistive_gym/`` when that
package went to ``legacy/`` (card #74); ``python -m assistive_gym.train_sb3`` still runs it.
Single-agent envs only (the robot-only tasks such as ScratchItchJaco); the reference's cooperative
*Human-v1 envs return per-agent dicts and need a multi-agent trainer, which SB3 does not provide.

Usage:
    python -m assistive_mujoco.train_sb3 --config configs/ppo_scratchitch_jaco_mujoco.yaml --seed 0 --out runs/<name>
    python -m assistive_mujoco.train_sb3 --evaluate --model runs/<name>/model.zip --config <same yaml> --episodes 10

All settings live in the YAML config; the command line only adds the seed and
the output folder. --seed is the run seed (default 0) when training, and the
first episode seed (default 100000, must be >= 100000) when evaluating. The
optional config key ``env_module`` names the package that registers ``env_id``
(default ``assistive_gym``; ``assistive_mujoco`` for the MuJoCo port, card #67);
it is imported in the trainer and in every worker.

The run folder must not exist yet (write log files next to it, not into it).
It gets: config.yaml (copy, with the seed), progress.csv (SB3 logger), monitor
CSVs (one per worker), model.zip (final checkpoint), checkpoints/ (periodic),
versions.txt. Worker env seeds are seed * 1000 + rank.

Optional config keys (card #73; all off by default):
    lr_schedule: linear        learning_rate falls linearly to 0; update j of N (0-based) uses (1 - j / N)
    normalize: {obs: true, reward: true, clip_obs: 10.0, clip_reward: 10.0}
                               VecNormalize; statistics saved as vecnormalize.pkl beside model.zip
                               (and beside each checkpoint); evaluation loads them
    time_limit_is_terminal: true   an episode cut at its step limit is reported as terminated, so PPO
                                   does not bootstrap from the last state
    log_episode_starts: true   starts/<rank>.csv: one row per training episode with a hash of its start
                               observation, to check from the run itself that workers differ
    torch_threads: 1           torch.set_num_threads in the training process
    reset_retries: N           a reset that raises InitialPoseError (the port found no start pose for the scene it drew)
                               is repeated with the next draws of the env's random stream, at most N times; each failed
                               reset is a line in reset_failures/<rank>.csv. Off (0), the error ends the run
    stop_if_not_learning: true, or {window_updates: 10, patience: 3, min_updates: 20, min_gain: 0.0, min_success: 0.02,
                           patience_when_succeeding: null, reference_return: null, steps_per_update: null}
                               end a run that is failing and has stopped improving (not_learning below). Training
                               episodes are grouped in windows of `window_updates` updates. A window improves when its
                               mean return or its success rate beats the best earlier window by more than two standard
                               errors (and by more than `min_gain` return). A window is failing when its success rate is
                               at most `min_success`, or its mean return is not above `reference_return` (the mean
                               return of an untrained baseline, when given). After `patience` windows in a row without
                               an improvement, the last of them failing, and at least `min_updates` updates, the run
                               ends at the next update boundary and model.zip is saved as usual. A run that does succeed
                               is only ended on a plateau when `patience_when_succeeding` is set. An update is one PPO
                               rollout and its update; SAC has none, so there `steps_per_update` must say how many
                               steps count as one. Each check is a line in learning_checks.csv; a stop writes
                               stopped_early.json
    checkpoint_every_steps: N  a checkpoint (policy, optimiser, and the VecNormalize statistics when normalising) at the
                               first update boundary at or after every N-th step, written after that update and
                               atomically, as checkpoints/ppo_<steps>_steps.zip and ppo_vecnormalize_<steps>_steps.pkl

Continuing an interrupted run (card #73; PPO only; ``train(..., resume_from=<checkpoint>, part=k)``, k >= 1):
    The checkpoint's policy, Adam state and VecNormalize statistics are restored, and the linear learning-rate schedule
    carries on over the config's total_timesteps. The step counter is set to the steps the policy was *trained* on
    (updates done x rollout size), which is below the checkpoint's own counter when it was written at the end of a
    rollout before that rollout's update (checkpoints of the earlier trainer). The new part writes its own run folder
    (progress.csv, monitor/, starts/, checkpoints/), plus resume.json with what was restored. Its worker envs start at
    seed * 1000 + 100 * k + rank, and torch is seeded with seed + 10000 * k: new scenes, never those of an earlier part.
    Not restorable: the envs' random streams and episodes in flight, the rollout buffer, SB3's episode-return window,
    and VecNormalize's running discounted return (starts at 0).
"""
import argparse, glob, hashlib, importlib, importlib.util, json, os, platform, re, shutil, sys, time

import numpy as np
import yaml
import gymnasium as gym

DEFAULT_ENV_MODULE = 'assistive_gym'   # configs without env_module are the PyBullet reference's
LEGACY_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'legacy')


def register_envs(module_name=None):
    """Import the package that registers the config's env ids (config key ``env_module``). The
    PyBullet reference (``assistive_gym``, no pybullet import until gym.make) is taken from
    ``legacy/`` when it is neither installed nor on the path. A spec with no origin is a bare
    folder of that name, such as a pull leaves behind with its ``__pycache__``: not the package."""
    name = module_name or DEFAULT_ENV_MODULE
    if name == DEFAULT_ENV_MODULE:
        spec = importlib.util.find_spec(name)
        if spec is None or spec.origin is None:
            sys.path.append(LEGACY_DIR)
    return importlib.import_module(name)

ALGOS = ('ppo', 'sac')


def load_config(path):
    with open(path) as f:
        return yaml.safe_load(f)


def _algo_class(name):
    from stable_baselines3 import PPO, SAC
    return {'ppo': PPO, 'sac': SAC}[name]


WORKER_SEED_STRIDE = 1000
PART_SEED_STRIDE = 100      # part k >= 1 of a continued run: workers at seed * 1000 + 100 * k + rank
RESUME_RNG_STRIDE = 10000   # torch / numpy seed of part k: seed + 10000 * k
EVAL_SEED_OFFSET = 100000


def worker_seed(seed, rank, part=0):
    """Env seed of worker `rank` in part `part` of the run with base seed `seed`. Part 0 (a run from the start) uses
    seed * 1000 + rank; a continued run's part k (1..9, at most 100 workers) uses seed * 1000 + 100 * k + rank, so
    all seeds of all parts of all runs stay distinct while seed < 100, and below the evaluation seeds."""
    if part and not (0 <= rank < PART_SEED_STRIDE and 0 < part < WORKER_SEED_STRIDE // PART_SEED_STRIDE):
        raise ValueError('part %d, rank %d: need 0 < part < %d and rank < %d'
                         % (part, rank, WORKER_SEED_STRIDE // PART_SEED_STRIDE, PART_SEED_STRIDE))
    return seed * WORKER_SEED_STRIDE + part * PART_SEED_STRIDE + rank


def seed_workers(model, seed, part=0):
    """Queue the disjoint worker seeds for the first reset of learn().

    SB3 calls VecEnv.seed(model.seed) when it builds or loads a model
    (_setup_model -> set_random_seed), which queues seeds model.seed + idx for
    the next reset and so overrides the factory reset in make_env. Call this
    after creating or loading the model. worker_seed(seed, rank, part) is consecutive
    in rank, so VecEnv.seed(worker_seed(seed, 0, part)) queues exactly
    worker_seed(seed, 0..n_envs-1, part)."""
    return model.get_env().seed(worker_seed(seed, 0, part))


class TimeLimitIsTerminal(gym.Wrapper):
    """Report a truncated episode as terminated (config key time_limit_is_terminal)."""

    def step(self, action):
        obs, reward, terminated, truncated, info = self.env.step(action)
        return obs, reward, terminated or truncated, False, info


class RetryFailedReset(gym.Wrapper):
    """Repeat a reset that raises ``InitialPoseError`` (config key reset_retries).

    The port's resets draw a scene and search a start pose for the robot; when none keeps clear of the person and the
    furniture they raise instead of starting in contact. In a training run that is one episode in several hundred for
    some pairs, and it would end the run. The repeat passes no seed, so it draws the next scene of the stream the
    failed reset left (seeded by ``reset(seed=s)``: the scene after a failure is still a function of s alone).
    ``info['reset_retries']`` is the number of failed resets before the one that returned; `log_path` gets a line each.
    The error is matched by name, so the trainer still imports without the MuJoCo package."""

    ERROR_NAME = 'InitialPoseError'

    def __init__(self, env, retries, log_path=None):
        super().__init__(env)
        self.retries, self.log_path, self.resets, self.failures = int(retries), log_path, 0, 0
        if log_path is not None:
            with open(log_path, 'w') as f:
                f.write('reset,attempt,seed,error\n')

    def reset(self, *, seed=None, options=None):
        self.resets += 1
        for attempt in range(self.retries + 1):
            try:
                obs, info = self.env.reset(seed=seed if attempt == 0 else None, options=options)
            except RuntimeError as e:
                if type(e).__name__ != self.ERROR_NAME or attempt == self.retries:
                    raise
                self.failures += 1
                self._let_checker_see_the_repeat()
                if self.log_path is not None:
                    with open(self.log_path, 'a') as f:
                        f.write('%d,%d,%s,"%s"\n' % (self.resets, attempt, '' if seed is None else seed,
                                                    str(e).replace('"', "'")))
                continue
            info = dict(info, reset_retries=attempt)
            return obs, info

    def _let_checker_see_the_repeat(self):
        """gymnasium's PassiveEnvChecker (inside gym.make's env) marks its first reset as checked before it runs it and
        keeps that reset's result for its first step: when the first reset raises, the first step fails on the missing
        result. Unmark it, so that the repeat is the checked first reset. Later resets are not affected."""
        env = self.env
        while env is not None:
            if type(env).__name__ == 'PassiveEnvChecker' and getattr(env, '_previous_data', 0) is None \
                    and not getattr(env, 'checked_step', True):
                env.checked_reset = False
            env = getattr(env, 'env', None)


class EpisodeStartLog(gym.Wrapper):
    """One CSV row per episode that is stepped: the SHA-256 and values of its start observation (config key
    log_episode_starts). A row is written at the first step, so a reset nothing follows (the factory's reset, which
    SB3 repeats with the same seed when training starts) is not an episode."""

    def __init__(self, env, path, env_module=None):
        super().__init__(env)
        self.path = path
        self.episode = 0
        self.pending = None
        module = sys.modules.get(env_module or DEFAULT_ENV_MODULE)
        with open(path, 'w') as f:
            f.write('# env_module %s from %s\n' % (env_module or DEFAULT_ENV_MODULE, getattr(module, '__file__', '?')))
            f.write('# assistive_gym from %s\n' % getattr(sys.modules.get('assistive_gym'), '__file__', 'not imported'))
            f.write('episode,seed,sha256,obs\n')

    def reset(self, *, seed=None, options=None):
        obs, info = self.env.reset(seed=seed, options=options)
        values = np.asarray(obs, dtype=np.float64)
        self.pending = ('' if seed is None else seed, hashlib.sha256(values.tobytes()).hexdigest(),
                        ' '.join('%.9g' % v for v in values))
        return obs, info

    def step(self, action):
        if self.pending is not None:
            with open(self.path, 'a') as f:
                f.write('%d,%s,%s,%s\n' % ((self.episode,) + self.pending))
            self.episode += 1
            self.pending = None
        return self.env.step(action)


def make_env(env_id, rank=0, seed=0, monitor_dir=None, env_module=None, terminal_time_limit=False, start_log_dir=None,
             part=0, reset_retries=0, reset_failure_dir=None):
    """Factory for one env, wrapped in Monitor so episode returns are logged.
    `seed` is the run seed; the worker's env seed is worker_seed(seed, rank, part).
    `env_module` is imported in the worker so `env_id` is registered there."""
    from stable_baselines3.common.monitor import Monitor

    def _init():
        register_envs(env_module)
        env = gym.make(env_id)
        if reset_retries:
            env = RetryFailedReset(env, reset_retries, None if reset_failure_dir is None
                                   else os.path.join(reset_failure_dir, '%d.csv' % rank))
        if terminal_time_limit:
            env = TimeLimitIsTerminal(env)
        if start_log_dir is not None:
            env = EpisodeStartLog(env, os.path.join(start_log_dir, '%d.csv' % rank), env_module)
        if monitor_dir is not None:
            env = Monitor(env, os.path.join(monitor_dir, str(rank)), info_keywords=('task_success',))
        env.reset(seed=worker_seed(seed, rank, part))
        env.action_space.seed(worker_seed(seed, rank, part))
        return env
    return _init


def write_versions(path, env_module=None):
    import torch, stable_baselines3  # noqa: F401
    lines = [
        'python %s' % platform.python_version(),
        'platform %s' % platform.platform(),
        'numpy %s' % np.__version__,
        'gymnasium %s' % gym.__version__,
        'stable_baselines3 %s' % stable_baselines3.__version__,
        'torch %s (cuda available: %s)' % (torch.__version__, torch.cuda.is_available()),
        'env_module %s' % (env_module or DEFAULT_ENV_MODULE),
    ]
    try:  # the PyBullet reference
        import pybullet
        lines.append('pybullet API %s' % pybullet.getAPIVersion())
    except ImportError:
        lines.append('pybullet not installed')
    try:  # the MuJoCo port (card #67)
        import mujoco
        lines.append('mujoco %s' % mujoco.__version__)
    except ImportError:
        lines.append('mujoco not installed')
    try:
        import keras
        lines.append('keras %s (backend %s)' % (keras.__version__, keras.backend.backend()))
    except Exception as e:  # keras is only needed by the human arm-limit model
        lines.append('keras unavailable: %r' % e)
    with open(path, 'w') as f:
        f.write('\n'.join(lines) + '\n')


def build_model(cfg, seed, venv, resume_from=None, part=0):
    """New model on venv with run seed `seed`, or one loaded from `resume_from`; worker env seeds queued last.

    part 0 with `resume_from`: a plain continuation of a model.zip (weights and optimiser state; total_timesteps more
    steps are run). part >= 1: a checkpoint of an interrupted run, continued as described in the module docstring."""
    algo = cfg['algo'].lower()
    if resume_from and part:
        if algo != 'ppo':
            sys.exit('Continuing an interrupted run is implemented for PPO only.')
        kwargs = dict(cfg.get('algo_kwargs') or {})
        custom = {'learning_rate': kwargs['learning_rate']} if 'learning_rate' in kwargs else None
        model = _algo_class(algo).load(resume_from, env=venv, device=cfg.get('device', 'auto'), custom_objects=custom)
        rng_seed = seed + RESUME_RNG_STRIDE * part
        model.seed = rng_seed
        model.set_random_seed(rng_seed)
        rollout = model.n_steps * model.n_envs
        trained = (model._n_updates // model.n_epochs) * rollout   # steps the policy was trained on
        if model.num_timesteps != trained:
            print('Checkpoint step counter %d is not updates x rollout (%d x %d = %d): the last rollout was collected '
                  'but not trained on. The counter is set to %d.' % (model.num_timesteps, trained // rollout, rollout,
                                                                    trained, trained), flush=True)
            model.num_timesteps = trained
    elif resume_from:
        # Continue from a checkpoint: weights and optimiser state are restored; total_timesteps more steps are run.
        # load() seeds torch and the envs with the checkpoint's seed; reseed with this run's seed.
        model = _algo_class(algo).load(resume_from, env=venv, device=cfg.get('device', 'auto'))
        if model.seed == seed:
            print('Warning: resuming with seed %d, the seed of the checkpoint\'s run, replays that run\'s training scenes.' % seed)
        model.seed = seed
        model.set_random_seed(seed)
    else:
        model = _algo_class(algo)(cfg.get('policy', 'MlpPolicy'), venv, seed=seed, device=cfg.get('device', 'auto'),
                                  policy_kwargs=dict(cfg.get('policy_kwargs') or {}), verbose=1,
                                  **dict(cfg.get('algo_kwargs') or {}))
    print('Worker env seeds for the first reset: %s' % list(seed_workers(model, seed, part)), flush=True)
    return model


VECNORMALIZE_FILE = 'vecnormalize.pkl'


def wrap_normalize(cfg, venv, stats_path=None):
    """VecNormalize as the config's ``normalize`` key asks, or venv unchanged. With `stats_path` (a checkpoint's
    ppo_vecnormalize_<steps>_steps.pkl) the saved running statistics are restored instead of starting empty."""
    norm = cfg.get('normalize')
    if not norm:
        return venv
    from stable_baselines3.common.vec_env import VecNormalize
    flags = dict(norm_obs=bool(norm.get('obs', True)), norm_reward=bool(norm.get('reward', True)),
                 clip_obs=float(norm.get('clip_obs', 10.0)), clip_reward=float(norm.get('clip_reward', 10.0)),
                 gamma=float(dict(cfg.get('algo_kwargs') or {}).get('gamma', 0.99)))
    if stats_path is None:
        return VecNormalize(venv, **flags)
    vec = VecNormalize.load(stats_path, venv)
    for key, want in flags.items():
        if getattr(vec, key) != want:
            sys.exit('%s was saved with %s=%r but the config says %r.' % (stats_path, key, getattr(vec, key), want))
    vec.training = True
    return vec


def linear_schedule(initial, rollout_fraction):
    """initial * (1 - j / N) at PPO update j of N. SB3 calls it after rollout j is collected, when
    progress_remaining is already 1 - (j + 1) / N, hence the added rollout_fraction = 1 / N."""
    def schedule(progress_remaining):
        return initial * min(1.0, max(0.0, progress_remaining + rollout_fraction))
    return schedule


def load_policy_for_eval(cfg, model_path, device=None):
    """Load trusted SB3 weights without restoring training-only LR callables.

    Cloudpickle stores a Python function's bytecode, so a checkpoint made by
    another Python minor version can crash when SB3 calls its old schedule.
    Inference uses neither the schedule nor the optimizer's learning rate.
    This deliberately does not change training/resume semantics.
    """
    algo = cfg['algo'].lower()
    return _algo_class(algo).load(
        model_path, device=device or cfg.get('device', 'auto'),
        custom_objects={'learning_rate': 0., 'lr_schedule': None},
    )


def obs_normalizer(cfg, model_path):
    """Function applying the training run's saved observation statistics (frozen) to one observation."""
    norm = cfg.get('normalize')
    if not norm or not norm.get('obs', True):
        return lambda obs: obs
    folder, name = os.path.split(os.path.abspath(model_path))
    if name == 'model.zip':
        stats = os.path.join(folder, VECNORMALIZE_FILE)
    else:  # a checkpoint <prefix>_<steps>_steps.zip: CheckpointCallback saves <prefix>_vecnormalize_<steps>_steps.pkl
        prefix, steps = name[:-len('_steps.zip')].rsplit('_', 1)
        stats = os.path.join(folder, '%s_vecnormalize_%s_steps.pkl' % (prefix, steps))
    if not os.path.isfile(stats):
        sys.exit('The config normalises observations, but %s is missing.' % stats)
    import pickle
    with open(stats, 'rb') as f:
        vec = pickle.load(f)
    vec.training = False
    return vec.normalize_obs


CHECKPOINT_RE = re.compile(r'^ppo_(\d+)_steps\.zip$')


def checkpoint_stats_path(checkpoint):
    """The VecNormalize file saved beside checkpoint ppo_<steps>_steps.zip."""
    folder, name = os.path.split(os.path.abspath(checkpoint))
    prefix, steps = name[:-len('_steps.zip')].rsplit('_', 1)
    return os.path.join(folder, '%s_vecnormalize_%s_steps.pkl' % (prefix, steps))


def latest_checkpoint(run_folders, normalised=True):
    """The newest usable checkpoint (most steps) in the ``checkpoints/`` of the given run folders, or None. Usable: the
    zip passes its CRC test and, if `normalised`, the statistics file beside it unpickles."""
    import pickle
    import zipfile
    found = []
    for folder in run_folders:
        for path in glob.glob(os.path.join(folder, 'checkpoints', 'ppo_*_steps.zip')):
            m = CHECKPOINT_RE.match(os.path.basename(path))
            if m:
                found.append((int(m.group(1)), path))
    for steps, path in sorted(found, reverse=True):
        try:
            with zipfile.ZipFile(path) as z:
                if z.testzip() is not None:
                    continue
            if normalised:
                with open(checkpoint_stats_path(path), 'rb') as f:
                    pickle.load(f)
        except Exception:  # half-written by a power cut, or missing: try the one before
            continue
        return path
    return None


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _atomic(path, write):
    """Write through `write(tmp_path)` and rename, so a power cut never leaves a half-written `path`: the data is flushed
    to disk before the rename, and the folder entry after it."""
    tmp = path[:-len('.zip')] + '.tmp.zip' if path.endswith('.zip') else path + '.tmp'
    write(tmp)
    fd = os.open(tmp, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp, path)
    dir_fd = os.open(os.path.dirname(os.path.abspath(path)), os.O_RDONLY)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)


STOP_DEFAULTS = {'window_updates': 10, 'patience': 3, 'min_updates': 20, 'min_gain': 0.0, 'min_success': 0.02,
                 'patience_when_succeeding': None, 'reference_return': None, 'steps_per_update': None}
CHECK_COLUMNS = ['updates', 'episodes', 'return_mean', 'return_se', 'success_rate', 'best_return', 'best_success',
                 'improved', 'windows_without_gain', 'failing', 'stop']


def stop_settings(value):
    """The stop_if_not_learning config value (true, or a mapping) as a full settings dict; None when it is off."""
    if not value:
        return None
    given = {} if value is True else dict(value)
    unknown = sorted(set(given) - set(STOP_DEFAULTS))
    if unknown:
        raise ValueError('stop_if_not_learning: unknown keys %s (known: %s)' % (unknown, sorted(STOP_DEFAULTS)))
    s = dict(STOP_DEFAULTS, **given)
    for key in ('window_updates', 'patience', 'min_updates'):
        s[key] = int(s[key])
    for key in ('min_gain', 'min_success'):
        s[key] = float(s[key])
    for key in ('patience_when_succeeding', 'steps_per_update'):
        if s[key] is not None:
            s[key] = int(s[key])
    if s['reference_return'] is not None:
        s['reference_return'] = float(s['reference_return'])
    if min(s['window_updates'], s['patience'], s['patience_when_succeeding'] or 1, s['steps_per_update'] or 1) < 1:
        raise ValueError('stop_if_not_learning: window_updates, the patience values and steps_per_update must be at least 1')
    return s


def not_learning(updates, window_updates=10, patience=3, min_updates=20, min_gain=0.0, min_success=0.02,
                 patience_when_succeeding=None, reference_return=None, steps_per_update=None):
    """Should this run be ended because it is not learning? `updates`: per finished update, oldest first, a pair
    (episode returns, episode successes) of the training episodes that ended in it. No simulator and no SB3: the
    trainer's callback and the replay of saved runs (tools/stop_rule_replay.py) both call this, so a replay says what
    the trainer would have done.

    The updates are cut into consecutive windows of `window_updates` (a last incomplete one is ignored). The first
    window is the starting point. A later window improves when
      * its mean return is above the best so far by more than max(min_gain, 2 standard errors of the difference), or
      * its success rate is above the best so far by more than 2 standard errors of the difference (pooled rate).
    An improvement makes that window's value the new best and clears the count; any other window adds one to it.
    Because the bar is the best window and not the previous one, a slow steady climb passes as soon as it adds up to
    more than the noise.

    A window is failing when its success rate is at most `min_success`, or `reference_return` is given and its mean
    return is not above it. The run should stop once at least `min_updates` updates are done and the count has reached
    `patience` in a failing window, or `patience_when_succeeding` (None: never) in a window that is not failing. The
    two are apart on purpose: return that creeps up under a shaped reward while the task itself is never done is the
    failure this rule is for (card #73's port runs), and a run that does the task keeps gaining slowly for a long time.
    `steps_per_update` is not used here: it tells the trainer's callback what an update is when the algorithm has none.

    Returns {'stop', 'reason', 'updates' (updates used), 'checks': one dict per window (CHECK_COLUMNS)}. `reason`:
    'no better than the untrained baseline', 'no task success and no further gain', or 'plateau'."""
    checks, best_r, best_s, strikes, stop, below = [], None, None, 0, False, False
    for w in range(len(updates) // window_updates):
        group = updates[w * window_updates:(w + 1) * window_updates]
        r = np.concatenate([np.asarray(u[0], dtype=float).ravel() for u in group])
        k = np.concatenate([np.asarray(u[1], dtype=float).ravel() for u in group])
        n = len(r)
        if n == 0:   # no episode ended in the whole window: nothing to judge, and nothing against the run
            continue
        mean, se = float(r.mean()), float(r.std(ddof=1) / np.sqrt(n)) if n > 1 else float('inf')
        rate = float(k.mean())
        improved = False
        if best_r is None:
            best_r, best_s, improved = (mean, se), (rate, n), None
        else:
            if mean - best_r[0] > max(min_gain, 2.0 * float(np.hypot(se, best_r[1]))):
                best_r, improved = (mean, se), True
            pooled = (rate * n + best_s[0] * best_s[1]) / (n + best_s[1])
            if rate > best_s[0] and rate - best_s[0] > 2.0 * float(np.sqrt(pooled * (1.0 - pooled) * (1.0 / n + 1.0 / best_s[1]))):
                best_s, improved = (rate, n), True
            strikes = 0 if improved else strikes + 1
        below = reference_return is not None and mean <= reference_return
        failing = bool(below or rate <= min_success)
        limit = patience if failing else patience_when_succeeding
        done = (w + 1) * window_updates
        stop = bool(limit is not None and strikes >= limit and done >= min_updates)
        checks.append({'updates': done, 'episodes': n, 'return_mean': mean, 'return_se': se, 'success_rate': rate,
                       'best_return': best_r[0], 'best_success': best_s[0], 'improved': improved,
                       'windows_without_gain': strikes, 'failing': failing, 'stop': stop})
        if stop:
            break
    reason = None
    if stop:
        reason = ('no better than the untrained baseline' if below else
                  'no task success and no further gain' if checks[-1]['failing'] else 'plateau')
    return {'stop': stop, 'reason': reason, 'updates': checks[-1]['updates'] if checks else 0, 'checks': checks}


def _stop_rule_callback(settings, out_dir):
    """The SB3 callback that applies not_learning during training (its own factory: SB3 is imported lazily)."""
    from stable_baselines3.common.callbacks import BaseCallback

    class StopIfNotLearning(BaseCallback):
        """End the run when not_learning says so (config key stop_if_not_learning). Episodes are read from the Monitor
        records in `infos` (raw, un-normalised returns, and task_success), grouped by the update they ended in, and
        judged at the rollout start after every `window_updates`-th update: the policy that is saved has had every
        update whose data was collected. Counts from the start of this part: a continued run starts a fresh history.
        An update is n_steps x n_envs steps for PPO, and the setting steps_per_update for an algorithm without rollouts
        (SAC collects a step or a few at a time)."""

        def __init__(self, settings, out_dir):
            super().__init__()
            self.settings, self.out_dir = dict(settings), out_dir
            self.updates, self.current, self.stop, self.written = [], ([], []), False, 0
            self.per_update = self.origin = None

        def _on_training_start(self):
            self.origin = self.num_timesteps
            from stable_baselines3.common.on_policy_algorithm import OnPolicyAlgorithm
            if isinstance(self.model, OnPolicyAlgorithm):
                self.per_update = self.model.n_steps * self.model.n_envs
            else:
                self.per_update = self.settings.get('steps_per_update')
            if not self.per_update:
                sys.exit('stop_if_not_learning needs steps_per_update for %s: it has no rollouts to count.'
                         % type(self.model).__name__)

        def _on_rollout_start(self):
            if (self.num_timesteps - self.origin) // self.per_update <= len(self.updates):
                return   # the first rollout, or (SAC) still inside the current update
            self.updates.append(self.current)
            self.current = ([], [])
            if len(self.updates) % self.settings['window_updates']:
                return
            decision = not_learning(self.updates, **self.settings)
            path = os.path.join(self.out_dir, 'learning_checks.csv')
            with open(path, 'a') as f:
                if not self.written:
                    f.write(','.join(CHECK_COLUMNS) + '\n')
                for c in decision['checks'][self.written:]:
                    f.write(','.join(str(c[k]) for k in CHECK_COLUMNS) + '\n')
            self.written = len(decision['checks'])
            if decision['stop']:
                self.stop = True
                info = {'reason': decision['reason'], 'updates': decision['updates'], 'steps': int(self.num_timesteps),
                        'planned_steps': int(self.model._total_timesteps), 'settings': self.settings,
                        'last_check': decision['checks'][-1]}
                def write(tmp):
                    with open(tmp, 'w') as f:
                        f.write(json.dumps(info, indent=1) + '\n')
                _atomic(os.path.join(self.out_dir, 'stopped_early.json'), write)
                print('Stopping early after %d updates (%d of %d steps): %s' % (
                    info['updates'], info['steps'], info['planned_steps'], info['reason']), flush=True)

        def _on_step(self):
            for info in self.locals.get('infos') or ():
                ep = info.get('episode')
                if ep is not None:
                    self.current[0].append(float(ep['r']))
                    self.current[1].append(float(ep.get('task_success', info.get('task_success', 0.0)) or 0.0))
            return not self.stop

    return StopIfNotLearning(settings, out_dir)


def _callbacks():
    """The trainer's two small SB3 callbacks (SB3 is imported lazily elsewhere in this module)."""
    from stable_baselines3.common.callbacks import BaseCallback

    class CheckpointAfterUpdate(BaseCallback):
        """Save a checkpoint at the first rollout start (that is, right after an update) at or beyond each multiple of
        `every` steps. Policy, optimiser and, when normalising, the statistics: at that moment they all belong to
        exactly num_timesteps steps. SB3's CheckpointCallback saves in the last step of a rollout, before its update."""

        def __init__(self, every, folder, name_prefix='ppo', save_stats=False):
            super().__init__()
            self.every, self.folder, self.prefix, self.save_stats = int(every), folder, name_prefix, save_stats
            self.last = 0

        def _on_training_start(self):
            self.last = self.num_timesteps // self.every   # nothing is saved at the start of a part

        def _on_rollout_start(self):
            k = self.num_timesteps // self.every
            if k <= self.last:
                return
            self.last = k
            os.makedirs(self.folder, exist_ok=True)
            if self.save_stats:  # statistics first: a zip with no statistics file is never offered for resuming
                _atomic(os.path.join(self.folder, '%s_vecnormalize_%d_steps.pkl' % (self.prefix, self.num_timesteps)),
                        self.model.get_vec_normalize_env().save)
            _atomic(os.path.join(self.folder, '%s_%d_steps.zip' % (self.prefix, self.num_timesteps)), self.model.save)

        def _on_step(self):
            return True

    class StopAfterUpdates(BaseCallback):
        """Stop `n` complete updates after training starts (a trial of a resume): at the first step of the next rollout."""

        def __init__(self, n):
            super().__init__()
            self.n, self.start = int(n), None

        def _on_training_start(self):
            self.start = self.num_timesteps

        def _on_step(self):
            rollout = self.model.n_steps * self.model.n_envs
            return self.num_timesteps <= self.start + self.n * rollout

    class EarlyStop(BaseCallback):
        """Stop a run that is plainly not learning (config key ``early_stop``, card #189): a list of gates
        ``{steps: S, min_return: R}``. At the end of the first rollout at or past S steps, if the mean training return
        of the last 100 finished episodes (SB3's ``rollout/ep_rew_mean``, the raw environment reward) is below R, the
        run stops there; the gate's verdict goes to ``early_stop.json`` in the run folder either way."""

        def __init__(self, gates, out_dir):
            super().__init__()
            self.gates = sorted(({'steps': int(g['steps']), 'min_return': float(g['min_return'])} for g in gates),
                                key=lambda g: g['steps'])
            self.path = os.path.join(out_dir, 'early_stop.json')
            self.log, self.stop = [], False

        def _on_step(self):
            return not self.stop

        def _on_rollout_end(self):
            while self.gates and self.num_timesteps >= self.gates[0]['steps']:
                gate = self.gates.pop(0)
                buf = [e['r'] for e in self.model.ep_info_buffer]
                ret = float(sum(buf) / len(buf)) if buf else float('nan')
                passed = bool(buf) and ret >= gate['min_return']
                self.log.append(dict(gate, at_steps=int(self.num_timesteps), ep_rew_mean=ret, episodes=len(buf),
                                     passed=passed))
                with open(self.path, 'w') as f:
                    json.dump(self.log, f, indent=1)
                print('Early-stop gate at %d steps: training return %.1f, needs %.1f: %s' % (
                    self.num_timesteps, ret, gate['min_return'], 'go on' if passed else 'STOP'), flush=True)
                if not passed:
                    self.stop = True
                    self.gates = []

    return CheckpointAfterUpdate, StopAfterUpdates, EarlyStop


def describe_resume(model, venv, checkpoint, stats_path, part, saved_steps, cfg):
    """What was restored from the checkpoint, as plain numbers (written to resume.json)."""
    rollout = model.n_steps * model.n_envs
    opt = model.policy.optimizer
    adam_steps = sorted({float(v['step']) for v in opt.state_dict()['state'].values()})
    total = float(cfg['total_timesteps'])
    info = {'checkpoint': os.path.abspath(checkpoint), 'checkpoint_sha256': _sha256(checkpoint),
            'vecnormalize_file': stats_path, 'vecnormalize_sha256': _sha256(stats_path) if stats_path else None,
            'part': part, 'saved_num_timesteps': saved_steps, 'steps': int(model.num_timesteps),
            'updates_done': int(model._n_updates // model.n_epochs), 'rollout_steps': rollout,
            'adam_step_counts': adam_steps, 'optimizer_lr_last_update': [g['lr'] for g in opt.param_groups],
            'lr_of_next_update': float(model.lr_schedule(1.0 - (model.num_timesteps + rollout) / total)),
            'worker_seeds': [worker_seed(cfg['seed'], r, part) for r in range(model.n_envs)],
            'torch_seed': cfg['seed'] + RESUME_RNG_STRIDE * part}
    vec = model.get_vec_normalize_env()
    if vec is not None:
        info.update({'obs_rms_count': float(vec.obs_rms.count), 'ret_rms_count': float(vec.ret_rms.count),
                     'obs_rms_mean_first4': [float(x) for x in vec.obs_rms.mean[:4]],
                     'ret_rms_var': float(vec.ret_rms.var), 'running_return_accumulator_restarts_at_zero': True})
    return info


def train(cfg, seed, out_dir, resume_from=None, part=0, stop_after_updates=None):
    """Train into the new folder `out_dir`; returns the path of model.zip. `resume_from` with part 0: continue a
    model.zip for cfg['total_timesteps'] more steps. With part >= 1: continue a checkpoint of an interrupted PPO run up
    to cfg['total_timesteps'] in all (module docstring). `stop_after_updates`: stop after that many updates (a trial)."""
    from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv
    from stable_baselines3.common.logger import configure

    algo = cfg['algo'].lower()
    assert algo in ALGOS, 'algo must be one of %s' % (ALGOS,)
    env_id = cfg['env_id']
    env_module = cfg.get('env_module')
    register_envs(env_module)
    if 'Human' in env_id:
        sys.exit('%s is a cooperative (multi-agent) env; SB3 trains single-agent envs only.' % env_id)

    n_envs = int(cfg.get('n_envs', 1))
    if n_envs > WORKER_SEED_STRIDE or not 0 <= seed < EVAL_SEED_OFFSET // WORKER_SEED_STRIDE:
        sys.exit('Need n_envs <= %d and 0 <= seed < %d so training seeds stay disjoint and below the evaluation seeds.'
                 % (WORKER_SEED_STRIDE, EVAL_SEED_OFFSET // WORKER_SEED_STRIDE))
    continuing = bool(resume_from and part)
    try:
        stop_rule = stop_settings(cfg.get('stop_if_not_learning'))
    except ValueError as e:
        sys.exit(str(e))
    stats_path = None
    if continuing:
        if algo != 'ppo':
            sys.exit('Continuing an interrupted run is implemented for PPO only.')
        if n_envs > PART_SEED_STRIDE or not 0 < part < WORKER_SEED_STRIDE // PART_SEED_STRIDE:
            sys.exit('Need n_envs <= %d and 0 < part < %d to continue a run.' % (PART_SEED_STRIDE, WORKER_SEED_STRIDE // PART_SEED_STRIDE))
        if cfg.get('normalize'):
            stats_path = checkpoint_stats_path(resume_from)
            if not os.path.isfile(stats_path):
                sys.exit('The config normalises, but %s is missing.' % stats_path)
        resume_from = os.path.abspath(resume_from)
    elif part:
        sys.exit('part %d needs resume_from.' % part)
    if resume_from and not continuing and (cfg.get('normalize') or cfg.get('lr_schedule')):
        sys.exit('Resuming a model.zip is not supported with normalize or lr_schedule; use a checkpoint and a part number.')
    try:
        # Exclusive: an existing folder (even empty) or a concurrent run on the same path is refused
        os.makedirs(out_dir)
    except FileExistsError:
        sys.exit('Run folder %s already exists; pick a new --out (stale Monitor files would mix into plots).' % out_dir)
    cfg = dict(cfg, seed=seed)
    if continuing:
        cfg['part'] = part
        cfg['resumed_from_checkpoint'] = resume_from
    with open(os.path.join(out_dir, 'config.yaml'), 'w') as f:
        yaml.safe_dump(cfg, f, sort_keys=False)
    write_versions(os.path.join(out_dir, 'versions.txt'), env_module)
    monitor_dir = os.path.join(out_dir, 'monitor')
    os.makedirs(monitor_dir, exist_ok=True)

    start_log_dir = None
    if cfg.get('log_episode_starts'):
        start_log_dir = os.path.join(out_dir, 'starts')
        os.makedirs(start_log_dir)
    if cfg.get('torch_threads'):
        import torch
        torch.set_num_threads(int(cfg['torch_threads']))
    reset_retries, reset_failure_dir = int(cfg.get('reset_retries') or 0), None
    if reset_retries:
        reset_failure_dir = os.path.join(out_dir, 'reset_failures')
        os.makedirs(reset_failure_dir)
    fns = [make_env(env_id, rank=i, seed=seed, monitor_dir=monitor_dir, env_module=env_module,
                    terminal_time_limit=bool(cfg.get('time_limit_is_terminal')), start_log_dir=start_log_dir, part=part,
                    reset_retries=reset_retries, reset_failure_dir=reset_failure_dir)
           for i in range(n_envs)]
    venv = SubprocVecEnv(fns, start_method='forkserver') if n_envs > 1 else DummyVecEnv(fns)
    venv = wrap_normalize(cfg, venv, stats_path)

    if cfg.get('lr_schedule'):
        if cfg['lr_schedule'] != 'linear':
            sys.exit('lr_schedule must be linear, got %r' % cfg['lr_schedule'])
        kwargs = dict(cfg.get('algo_kwargs') or {})
        rollout = int(kwargs.get('n_steps', 2048)) * n_envs
        kwargs['learning_rate'] = linear_schedule(float(kwargs.get('learning_rate', 3e-4)),
                                                  rollout / float(cfg['total_timesteps']))
        model_cfg = dict(cfg, algo_kwargs=kwargs)
    else:
        model_cfg = cfg
    saved_steps = None
    if continuing:  # the counter as saved; build_model may lower it
        from stable_baselines3.common.save_util import load_from_zip_file
        saved_steps = int(load_from_zip_file(resume_from, device='cpu', custom_objects={'learning_rate': 0.0})[0]['num_timesteps'])
    model = build_model(model_cfg, seed, venv, resume_from, part)
    if continuing:
        info = describe_resume(model, venv, resume_from, stats_path, part, saved_steps, model_cfg)
        with open(os.path.join(out_dir, 'resume.json'), 'w') as f:
            json.dump(info, f, indent=1)
        print('Resumed: %s' % json.dumps(info), flush=True)
    model.set_logger(configure(out_dir, ['stdout', 'csv']))

    ckpt_every = int(cfg.get('checkpoint_every_steps', 0))
    CheckpointAfterUpdate, StopAfterUpdates, EarlyStop = _callbacks()
    callbacks = []
    if ckpt_every > 0:
        callbacks.append(CheckpointAfterUpdate(ckpt_every, os.path.join(out_dir, 'checkpoints'), algo,
                                               save_stats=bool(cfg.get('normalize'))))
    if stop_after_updates:
        callbacks.append(StopAfterUpdates(stop_after_updates))
    if cfg.get('early_stop'):
        callbacks.append(EarlyStop(cfg['early_stop'], out_dir))
    steps = int(cfg['total_timesteps'])
    if continuing:  # learn() counts `steps` from the restored counter
        steps -= int(model.num_timesteps)
        if steps <= 0:
            sys.exit('The checkpoint is already at %d of %d steps.' % (model.num_timesteps, cfg['total_timesteps']))
    if stop_rule:
        callbacks.append(_stop_rule_callback(stop_rule, out_dir))
    t0 = time.time()
    model.learn(total_timesteps=steps, callback=callbacks or None, progress_bar=False,
                reset_num_timesteps=not resume_from)
    # Both are published whole or not at all (a cut during the save leaves no model.zip, so the driver continues the run
    # from its last checkpoint). The statistics go first: model.zip's presence marks a finished run.
    if cfg.get('normalize'):
        _atomic(os.path.join(out_dir, VECNORMALIZE_FILE), venv.save)
    _atomic(os.path.join(out_dir, 'model.zip'), model.save)
    venv.close()
    print('Saved %s after %.1f s' % (os.path.join(out_dir, 'model.zip'), time.time() - t0))
    return os.path.join(out_dir, 'model.zip')


def evaluate(cfg, model_path, n_episodes, seed, out_csv=None):
    """Roll out the deterministic policy; print and optionally save per-episode results."""
    if seed < EVAL_SEED_OFFSET:
        sys.exit('Evaluation seed %d may replay training scenes (training uses seeds run_seed*%d+rank, below %d). Use --seed >= %d.'
                 % (seed, WORKER_SEED_STRIDE, EVAL_SEED_OFFSET, EVAL_SEED_OFFSET))
    model = load_policy_for_eval(cfg, model_path)
    normalize = obs_normalizer(cfg, model_path)
    register_envs(cfg.get('env_module'))
    env = gym.make(cfg['env_id'])
    rows = []
    for ep in range(n_episodes):
        obs, info = env.reset(seed=seed + ep)
        done, ret, forces = False, 0.0, []
        while not done:
            action, _ = model.predict(normalize(obs), deterministic=True)
            obs, reward, terminated, truncated, info = env.step(action)
            ret += float(reward)
            forces.append(info['total_force_on_human'])
            done = terminated or truncated
        rows.append((ep, seed + ep, ret, float(np.mean(forces)), int(info['task_success'])))
        print('episode %d (seed %d): return %.2f, mean force %.2f, task success %d' % rows[-1])
    env.close()
    rets = np.array([r[2] for r in rows])
    print('return mean %.2f std %.2f over %d episodes' % (rets.mean(), rets.std(), n_episodes))
    if out_csv:
        with open(out_csv, 'w') as f:
            f.write('episode,seed,return,mean_force_on_human,task_success\n')
            for r in rows:
                f.write('%d,%d,%.4f,%.4f,%d\n' % r)
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description='Stable-Baselines3 training for Assistive Gym')
    p.add_argument('--config', required=True, help='YAML config (env_id, algo, total_timesteps, ...)')
    p.add_argument('--seed', type=int, default=None,
                   help='Training: run seed (default 0). Evaluation: first episode seed (default and minimum %d)' % EVAL_SEED_OFFSET)
    p.add_argument('--out', default=None, help='Run folder (default runs/<date>-<env>-<algo>-s<seed>)')
    p.add_argument('--evaluate', action='store_true', help='Evaluate --model instead of training')
    p.add_argument('--model', default=None, help='Path to a saved model.zip (for --evaluate)')
    p.add_argument('--episodes', type=int, default=10)
    p.add_argument('--eval-csv', default=None)
    args = p.parse_args(argv)
    cfg = load_config(args.config)
    if args.evaluate:
        if not args.model:
            p.error('--evaluate needs --model')
        evaluate(cfg, args.model, args.episodes, EVAL_SEED_OFFSET if args.seed is None else args.seed, args.eval_csv)
        return
    seed = 0 if args.seed is None else args.seed
    out = args.out or os.path.join('runs', '%s-%s-%s-s%d' % (time.strftime('%Y-%m-%d'), cfg['env_id'], cfg['algo'], seed))
    train(cfg, seed, out)


if __name__ == '__main__':
    main()
