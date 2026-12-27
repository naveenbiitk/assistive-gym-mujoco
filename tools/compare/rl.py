"""Learning by trial and error from zero, sleeve on (card 389): PPO.

    ASSISTIVE_FRICTION=true python -m tools.compare.rl --out DIR --steps 10000000 --workers 14
    python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --methods "script;rl=DIR/policy_10000000.npz" --people 441000-441149 --out rows.csv

Started again with the same --out it goes on from the last saved state. The workers still grow, about 2 GB an hour for 14 of them, so a long training is run in parts: --steps 500000, then --steps 1000000, ...

Card 417: --sizes real --slow 0.03 trains on bodies as thick as US adults have them, with the rule of card 428; it is told how thick the upper arm is and feels only the cloth.

Nobody shows it anything. It gets what every method gets (sleeve.py) and says where the robot's hand goes, up to 6 cm ahead, ten times a second; the script's own classical layer turns this
into the joints' speeds and keeps the links away from the person, so that one policy serves all five robots. Reward, in training only: the way the sleeve has come along the arm, less for more
than 5 N; over 10 N the run ends with a loss, with the sleeve up it ends with a gain. In use it stands still once the sleeve is up, as the script does.

Every process collects its 512 steps by itself with a copy of the policy. (Up to 700,000 steps all of them took every step together, and whenever one built its next person the others waited:
88 % of the processor was idle.)
"""
import argparse
import json
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import gymnasium as gym                                                                                  # noqa: E402
import numpy as np                                                                                       # noqa: E402

from tools.compare.sizes import once_more                                                                # noqa: E402
from tools.compare.sleeve import start                                                                   # noqa: E402
from tools.dressing_path.run import ROBOTS, SIX                                                          # noqa: E402
from tools.tuned_script.run import HAND, teacher_with                                                    # noqa: E402

FAR, UP, PEOPLE, AGAIN = 0.06, 0.65, 470000, 6


def real():
    """Real body sizes (card 417), chosen for this process and the ones it starts."""
    return os.environ.get('ASSISTIVE_SIZES') == 'real'


def strain(f):
    """What a force of f N costs in a step of the training; card 431: from ASSISTIVE_RL_GENTLE N on every newton costs much more, so that it keeps away from the 10 N at which a run is lost."""
    gentle = float(os.environ.get('ASSISTIVE_RL_GENTLE') or 0)
    return 0.02 * max(0.0, f - 5) + (0.5 * max(0.0, f - gentle) if gentle else 0.0)


def see():
    """How many numbers it gets."""
    return 63 if real() else 62


TWO = ('towel', 'blanket', 'bib')                                       # the tasks of two robots, card 416: rl_two.py


def scenes():
    """(scene, how many numbers it sees, how many it says) of the task that this process and the ones it starts learn."""
    if os.environ.get('ASSISTIVE_RL_TASK') == 'sleeve off':                # card 431
        from tools.compare.rl_off import DOES, SEES, SleeveOff
        return SleeveOff, SEES, DOES
    return SleeveOn, see(), 3


class Senses:
    """All from the robot's hand, in the room's directions: the arm as told, the sleeve, the hand's direction, how all this moved, the force, the time, which robot."""

    def __init__(self, u, robot, wrong, thick=False):
        self.thick = thick                                              # card 417: it is told how thick the upper arm is, as the script is
        self.u, self.wrong, self.robot, self.hang, self.last, self.act, self.force = u, wrong, [float(r == robot) for r in ROBOTS], None, None, np.zeros(3), 0.0

    def see(self):
        import mujoco

        from assistive_mujoco.envs.human_params import human_params
        from tools.dressing_path.ring import ring_up
        from tools.dressing_path.teacher import bend, up_the_arm
        from tools.tuned_script.run import arm_radius
        u, d = self.u, self.u.sim.data
        ee, q = u.sim.site_pose(u.ee_site)
        P = u.sleeve.positions()
        opening, middle = P[:u.sleeve.N_AROUND].mean(axis=0), np.concatenate(u.sleeve.triangle_points()).mean(axis=0)
        self.hang = ee - opening if self.hang is None else self.hang + 0.05 * (ee - opening - self.hang)
        arm = [d.xpos[i] + self.wrong for i in (u.shoulder_id, u.elbow_id, u.wrist_id)]
        R = np.zeros(9)
        mujoco.mju_quat2Mat(R, np.asarray(q, float))
        now = np.concatenate([*[a - ee for a in arm], opening - ee, middle - ee, self.hang, R.reshape(3, 3)[:, :2].T.ravel()])
        move = now - self.last if self.last is not None else np.zeros_like(now)
        self.last, self.ring = now, ring_up(u)[0]
        return np.concatenate([now, 10 * move, self.act, [human_params(u.gender).hand_radius, up_the_arm(u.sleeve_state), self.ring, min(self.force, 30.0) / 10, u.iteration / 300, bend(*arm) / 90], self.robot, [10 * arm_radius(u)] if self.thick else []]).astype(np.float32)


class Hand:
    """The classical layer: from where the hand shall go to the joints' speeds."""

    def __init__(self, u, person, way):
        self.u, self.t = u, teacher_with(u, HAND, way, person)

    def joints(self, a):
        return np.clip(self.t._move(FAR * np.clip(np.asarray(a, float), -1, 1), self.u.sim.data), -1, 1)


class SleeveOn(gym.Env):
    def __init__(self, number, first=PEOPLE, n=0):
        self.robot, self.number, self.first, self.n, self.cond = ROBOTS[number % 5], number, first, n, None
        self.way = None
        if real():                                                      # where 30 tries find no posture 100 seldom do, and the other processes wait
            from assistive_mujoco.envs.dressing import DressingEnv
            DressingEnv.ik_max_restarts = 30
        self.action_space, self.observation_space = gym.spaces.Box(-1, 1, (3,), np.float32), gym.spaces.Box(-np.inf, np.inf, (see(),), np.float32)

    def reset(self, *, seed=None, options=None):
        for _ in range(60):
            person, cond, again = self.first + 1000 * self.number + self.n % 1000, SIX[(self.number // 5 + self.n // 12) % 6], 0      # another kind of arm after 12 people: building the scene takes a while
            if real():                                                  # 12 runs with one body: two people, each from the same start six times, with another measuring error each time
                again = self.n % AGAIN
                person -= again
            self.n += 1
            if cond != self.cond:
                self.forget()
                self.cond = cond
            if again:
                if self.way is None:                                    # no start was found for this person
                    continue
                once_more(self.env, person)
                break
            self.way = None
            try:
                self.env, self.way, _ = start(self.robot, cond, person, body_of=person - (self.n - 1) % 12)
                break
            except Exception as x:                                                                       # noqa: BLE001  no starting posture for this person
                print('no start', self.robot, cond, person, str(x)[:80], flush=True)
        self.u = self.env.unwrapped
        o = self.u.sim.model.opt
        assert o.cone == 1 and o.impratio == 100, 'not the true friction'
        self.hand = Hand(self.u, person, self.way)
        if again:
            e = np.random.default_rng([417, person, again]).normal(size=3)
            self.hand.t.wrong = np.linalg.norm(self.hand.t.wrong) * e / np.linalg.norm(e)
        self.senses = Senses(self.u, self.robot, self.hand.t.wrong, real())
        self.hand.t.slow, self.u.told_wrong = float(os.environ.get('ASSISTIVE_RL_SLOW') or 0) or None, self.hand.t.wrong if real() else None
        obs = self.senses.see()
        self.at, self.peak = self.along(), 0.0
        return obs, {}

    @staticmethod
    def forget():
        """Lets go of the scenes and compiled models so far. The gym keeps every model: 50 MB more with each kind of arm, which stopped the first training after 80 minutes."""
        import gc

        from assistive_mujoco.envs.env import _MODEL_CACHE
        from tools.tuned_script.run import _ENVS
        for e in _ENVS.values():
            e.close()
        _ENVS.clear()
        _MODEL_CACHE.clear()
        gc.collect()

    def along(self):
        """How far the sleeve has come along the arm: m from the finger tips to where the arm goes through its opening, plus the same for its middle ring; before that, minus how far the opening
        is away from the finger tips."""
        from assistive_mujoco.envs.human_params import human_params
        from tools.dressing_path.ring import through
        u, d = self.u, self.u.sim.data
        s, e, w = (d.xpos[i] for i in (u.shoulder_id, u.elbow_id, u.wrist_id))
        line = np.array([w + 2 * human_params(u.gender).hand_radius * (w - e) / np.linalg.norm(w - e), w, e, s])
        far, P, n = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]), u.sleeve.positions().reshape(-1, 3), u.sleeve.N_AROUND
        got = []
        for ring in (0, u.sleeve.RING):
            net, at = through(P[ring * n:(ring + 1) * n], line)
            got.append(float(np.mean([far[k] + t * (far[k + 1] - far[k]) for k, t in at])) if net else None)
        if got == [None, None]:
            return -float(np.linalg.norm(P[:n].mean(axis=0) - line[0]))
        return sum(g for g in got if g is not None)

    def step(self, a):
        _, _, term, trunc, info = self.env.step(self.hand.joints(a))
        f = float(info['total_force_on_human_newtons'])
        self.senses.act, self.senses.force = np.clip(np.asarray(a, float), -1, 1), float(info['cloth_force_on_human_newtons']) if real() else f      # it feels the cloth only; the reward counts everything
        obs = self.senses.see()
        at, self.peak = self.along(), max(self.peak, f)
        r = 10 * (at - self.at) - strain(f) - 0.005
        self.at, up, hard = at, self.senses.ring >= UP, f > 10 or not np.isfinite(obs).all()
        over = up or hard or term or trunc
        r += 5.0 * (up and not hard) - 3.0 * hard
        return np.nan_to_num(obs), float(r), bool(up or hard), bool((term or trunc) and not (up or hard)), dict(done=dict(good=int(up and not hard), hard=int(hard), at=at, robot=self.robot)) if over else {}


def layers(w, seen):
    """The policy without torch: what it sees, made even, then three layers."""
    x = np.clip((seen[:len(w['mean'])] - w['mean']) / w['std'], -10, 10)
    for k in ('0', '1'):
        x = np.tanh(w['w' + k] @ x + w['b' + k])
    return w['w2'] @ x + w['b2']


def make(task, number, workers, n=0, **pay):
    if task not in TWO:
        return scenes()[0](number, n=n)
    from tools.compare.rl_two import TwoHands
    return TwoHands(task, number, workers, n, **pay)


def runner(pipe, number, first, task, workers, keep, keep_open, tame, pay):
    """One process with its own simulation. Gets (steps, policy, seed), gives back what it saw, did and got."""
    import mujoco
    assert mujoco.__version__ == '4.2.0', 'the simulation runs on MuJoCo ' + mujoco.__version__
    from tools.compare import sizes
    sizes.finer(os.environ.get('ASSISTIVE_STEP'))                       # before any scene is built
    env = make(task, number, workers, first, **pay)
    sees, does = env.observation_space.shape[0], env.action_space.shape[0]
    seen, new, chance, k = env.reset()[0], True, np.zeros(does), np.where(np.arange(does) < 6, keep, keep_open)
    pipe.send(seen)
    while (job := pipe.recv()) is not None:
        n, w, seed = job
        rng, S, A, R, N, ends, cut = np.random.default_rng(seed), np.zeros((n, sees), np.float32), np.zeros((n, does), np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32), [], []
        for i in range(n):
            chance = rng.standard_normal(does) if new else k * chance + np.sqrt(1 - k ** 2) * rng.standard_normal(does)
            S[i], N[i], A[i] = seen, new, layers(w, seen) + w['noise'] * chance
            seen, R[i], over, out, info = env.step(np.clip(A[i], -1, 1))
            R[i] -= tame * np.maximum(0, abs(A[i][:6]) - 1).sum()
            new = over or out
            if info:
                ends.append(info['done'])
            if out:
                cut.append((i, seen))
            if new:
                seen = env.reset()[0]
        pipe.send((S, A, R, N, ends, cut, seen, new))


class Policy:
    """A trained policy without torch, so that it runs on every machine: the means of what it sees, and three layers."""
    _seen = {}

    def __init__(self, path, u, person, way, robot):
        path, _, slow = path.partition('|slow=')                        # card 428: the rule of the scripts, a part of the robot that is close comes closer only slowly
        if path not in self._seen:
            self._seen.clear()
            self._seen[path] = dict(np.load(path))
        self.w, self.hand, self.u = self._seen[path], Hand(u, person, way), u
        self.hand.t.slow = float(slow) if slow else None
        self.senses = Senses(u, robot, self.hand.t.wrong, len(self.w['mean']) == 63)

    def action(self):
        x = self.senses.see()
        if self.senses.ring >= UP:
            return np.zeros(self.u.action_robot_len, np.float32)
        self.senses.act = np.clip(layers(self.w, x), -1, 1)
        return self.hand.joints(self.senses.act)

    def felt(self, info):
        self.senses.force = float(info['cloth_force_on_human_newtons'])      # it learned with the force of the robot's arm added; the script does not get that, so neither does the network


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--out', required=True)
    a.add_argument('--steps', type=int, default=10_000_000)
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--threads', type=int, default=4)
    a.add_argument('--seed', type=int, default=0)
    a.add_argument('--save', type=int, default=500_000)
    a.add_argument('--task', default='sleeve on', choices=('sleeve on', 'sleeve off', 'towel', 'blanket', 'bib'), help='towel, blanket and bib: rl_two.py')
    a.add_argument('--python', help='the Python of the processes with the simulation, where torch and MuJoCo 4.2.0 are not in the same one; needs PYTHONPATH=.')
    a.add_argument('--sizes', default='usual', choices=('usual', 'real'), help='card 417: bodies as thick as US adults have them')
    a.add_argument('--step', default='', help='the physics step in seconds, in place of 0.01; card 423: arms of real size need 0.005')
    a.add_argument('--gentle', default='', help='N; card 431: from here on every newton costs 0.5 more in a step')
    a.add_argument('--slow', default='', help='m; card 428: a part of the robot that is close to the person comes closer only slowly, and not closer than this')
    a.add_argument('--scene', default='', choices=('', 'final'), help='blanket and towel: the bed of the final test (others.py, FINAL)')
    a.add_argument('--rollout', type=int, help='steps of all processes together before the policy changes; not given: 512 each')
    a.add_argument('--gamma', type=float, default=0.99)
    a.add_argument('--keep', type=float, default=0.0, help='how much of the last chance try (0 to 1) the next one keeps, so that the hands try longer moves; the opening of the hands stays white noise')
    a.add_argument('--keep-open', type=float, default=0.0, help='two robots: the same for the opening of the hands; with --on-end it takes many orders in a row, which white noise hardly ever gives')
    a.add_argument('--gain', type=float, default=5.0, help='two robots: reward for a good end')
    a.add_argument('--loss', type=float, default=3.0, help='two robots: what a run over 10 N costs')
    a.add_argument('--ahead', type=float, default=0.0, help='two robots: this share of the practice runs begins with the hands part of the way along the script\'s path; the log counts only the others as good')
    a.add_argument('--knows', action='store_true', help='two robots: in training the guess of what is still to come also gets forces and distances that the policy never sees')
    a.add_argument('--press', type=float, default=0.02, help='two robots: cost of each N over --free on the person, each step')
    a.add_argument('--free', type=float, default=5.0, help='two robots: so many N on the person cost nothing. A blanket at rest already presses with about 7 N')
    a.add_argument('--hurry', type=float, default=0.005, help='two robots: cost of each step')
    a.add_argument('--mirror', action='store_true', help='two robots: every step also counts with left and right exchanged')
    a.add_argument('--twin', action='store_true', help='two robots: a policy that is the same on both sides by its build (tools/ppo_two/twin.py), in place of --mirror')
    a.add_argument('--limit', type=float, default=10.0, help='two robots: over this force (N) a practice run ends; under the 10 N of the rule it teaches some distance from them')
    a.add_argument('--firm', action='store_true', help='two robots: opening the hands too soon costs as much as pressing')
    a.add_argument('--soft', action='store_true', help='two robots, blanket and towel: the reward for the end also counts how near the run came to a good one')
    a.add_argument('--strict', action='store_true', help='two robots: firm, and whatever the rule of the task forbids ends the run, not only 10 N')
    a.add_argument('--brake', type=float, help='no further learning from a round once the policy has moved this far (KL divergence)')
    a.add_argument('--rate', type=float, default=3e-4, help='learning rate')
    a.add_argument('--adapt', action='store_true', help='with --twin: the policy\'s learning rate (at most --rate) follows how soon the brake stops it, and the guess of what is still to come learns by itself, at --rate-guess')
    a.add_argument('--rate-guess', type=float, default=5e-4)
    a.add_argument('--least', type=float, default=0.0, help='the chance tries never get smaller than this')
    a.add_argument('--most', type=float, help='two robots: the chance tries of the hands\' moves never get larger than this')
    a.add_argument('--spread', type=float, help='two robots: size of the chance tries of the hands\' moves at the start (not given: 0.5)')
    a.add_argument('--on-end', type=int, default=1, help='two robots: the hands open when so many orders on end say so; then a single chance try does not end the run; 0, for the bib: when the straps have caught')
    a.add_argument('--tame', type=float, default=0.0, help='cost of each order beyond what the hands can do (-1 to 1): without it the orders grow to where chance tries change nothing any more')
    a.add_argument('--batch', type=int, default=1024)
    a.add_argument('--epochs', type=int, default=8)
    a.add_argument('--warm', type=int, default=0, help='so many steps the policy stays as it is and only the guess of what is still to come learns: for a policy that comes from another task or another reward')
    a.add_argument('--open', type=float, default=-1.25, help='two robots: how far the seventh number starts from opening the hands')
    a = a.parse_args()
    from tools.compare import sizes
    sizes.choose(a.task, a.sizes)
    os.environ['ASSISTIVE_RL_SLOW'], os.environ['ASSISTIVE_RL_TASK'], os.environ['ASSISTIVE_RL_GENTLE'], os.environ['ASSISTIVE_STEP'] = a.slow, a.task, a.gentle, a.step
    assert not a.scene or a.task in ('towel', 'blanket'), 'only blanket and towel have another bed in the final test'
    os.environ['ASSISTIVE_SCENE'] = a.scene
    assert a.task == 'sleeve on' or a.sizes == 'usual', 'sleeve off: not made for real sizes yet'
    import multiprocessing as mp
    if a.python:
        from multiprocessing import spawn
        spawn.set_executable(a.python)
        usual = spawn.get_preparation_data
        spawn.get_preparation_data = lambda name: {k: v for k, v in usual(name).items() if k != 'sys_path'}      # it finds its own packages

    import torch
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import BaseCallback
    from stable_baselines3.common.vec_env import VecEnv, VecNormalize
    torch.set_num_threads(a.threads)
    extra = 0
    if a.knows:
        from tools.compare.rl_two import KNOWS as extra
    last, log = os.path.join(a.out, 'last.zip'), os.path.join(a.out, 'progress.jsonl')
    again = json.loads(open(log).readlines()[-1]) if os.path.exists(last) else None
    os.makedirs(a.out, exist_ok=again is not None)
    first = again['runs'] // a.workers + 1 if again else 0

    class Processes(VecEnv):
        """Holds the processes for the library; it never steps them itself."""
        def __init__(self):
            pay = dict(gain=a.gain, loss=a.loss, strict=a.strict, firm=a.firm or a.strict, on_end=a.on_end, ahead=a.ahead, knows=a.knows, press=a.press, hurry=a.hurry, limit=a.limit, soft=a.soft, free=a.free) if a.task in TWO else {}
            space, self.pipes = make(a.task, 0, a.workers, **pay), []
            for i in range(a.workers):
                here, there = mp.get_context('spawn').Pipe()
                mp.get_context('spawn').Process(target=runner, args=(there, i, first, a.task, a.workers, a.keep, a.keep_open, a.tame, pay), daemon=True).start()
                there.close()
                self.pipes.append(here)
            super().__init__(a.workers, space.observation_space, space.action_space)

        def reset(self):
            return np.stack([p.recv() for p in self.pipes])

        def get_attr(self, name, indices=None):
            return [None] * a.workers

        def env_is_wrapped(self, wrapper, indices=None):
            return [False] * a.workers

        def step_async(self, actions):
            raise NotImplementedError

        step_wait = set_attr = env_method = step_async

        def close(self):
            for p in self.pipes:
                p.send(None)

    class Apart(PPO):
        def collect_rollouts(self, env, callback, rollout_buffer, n_rollout_steps):
            buffer, n = rollout_buffer, n_rollout_steps
            self.policy.set_training_mode(False)
            buffer.reset()
            callback.on_rollout_start()
            w = dict(weights(self, env), noise=self.policy.log_std.exp().detach().numpy())
            for k, p in enumerate(env.venv.pipes):
                p.send((n, w, [a.seed, self.num_timesteps, k]))
            S, A, R, N, ends, cut, seen, new = zip(*[p.recv() for p in env.venv.pipes])
            S, A, R, N, new = np.stack(S, 1), np.stack(A, 1), np.stack(R, 1), np.stack(N, 1), np.array(new)
            even = lambda x: torch.as_tensor(env.normalize_obs(np.asarray(x, np.float32)), dtype=torch.float32)                       # noqa: E731  the same means as the processes used
            for t in range(n):
                env._update_reward(R[t])
                R[t] = env.normalize_reward(R[t])
                env.returns[(N[t + 1] if t + 1 < n else new).astype(bool)] = 0
            if a.mirror:
                (i, s), (j, z) = mirror
                S, A, seen = np.concatenate([S, S[..., i] * s], 1), np.concatenate([A, A[..., j] * z], 1), [*seen, *(np.asarray(seen)[:, i] * s)]
                R, N, new, cut = np.concatenate([R, R], 1), np.concatenate([N, N], 1), np.concatenate([new, new]), [*cut, *[[(t, x[i] * s) for t, x in c] for c in cut]]
            with torch.no_grad():
                O = even(S)
                V, L, _ = self.policy.evaluate_actions(O.reshape(-1, O.shape[-1]), torch.as_tensor(A.reshape(-1, A.shape[-1])))
                V, L, last = V.reshape(n, -1), L.reshape(n, -1), self.policy.predict_values(even(np.stack(seen)))
                for k, c in enumerate(cut):                                                               # the time was out: what would still have come
                    for t, x in c:
                        R[t, k] += self.gamma * float(self.policy.predict_values(even(x[None])))
            for t in range(n):
                buffer.add(O[t].numpy(), A[t], R[t], N[t], V[t], L[t])
            buffer.compute_returns_and_advantage(last_values=last, dones=new)
            env.obs_rms.update(S.reshape(-1, S.shape[-1]) if not a.twin else np.concatenate([S.reshape(-1, S.shape[-1]), S.reshape(-1, S.shape[-1])[:, mirror[0][0]] * mirror[0][1]]))
            self._last_obs, self._last_episode_starts = even(np.stack(seen[:a.workers])).numpy(), new[:a.workers]
            self.num_timesteps += n * a.workers
            callback.num_timesteps = self.num_timesteps
            callback.ends += [e for x in ends for e in x]
            callback.on_rollout_end()
            return True

        def train(self):
            """With --adapt: the policy and the guess of what is still to come learn one after the other. The policy stops after the epoch in which it has moved as far as the brake allows, and its rate follows that; the guess
            always learns all its epochs at its own rate. In the library's way the brake stops both, and with a small rate the guess stays behind."""
            if not a.adapt:
                return super().train()
            p, b, rng = self.policy, self.rollout_buffer, np.random.default_rng([a.seed, self.num_timesteps, 7])
            flat = lambda x: torch.as_tensor(np.asarray(x).swapaxes(0, 1).reshape(b.buffer_size * b.n_envs, *np.asarray(x).shape[2:]), dtype=torch.float32)      # noqa: E731
            O, A, L, G, R, V = (flat(x) for x in (b.observations, b.actions, b.log_probs, b.advantages, b.returns, b.values))
            G, many = (G - G.mean()) / (G.std() + 1e-8), len(O)
            p.set_training_mode(True)
            self.rate = getattr(self, 'rate', None) or (again or {}).get('rate') or a.rate
            hands, guess = p.optimizer.param_groups
            hands['lr'], guess['lr'], done, moved, brake = self.rate, a.rate_guess, 0, 0.0, a.brake or 0.02

            def learn(loss, group):
                p.optimizer.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(group['params'], self.max_grad_norm)
                p.optimizer.step()                                       # what has no gradient stays as it is

            say = lambda k: p.action_dist.proba_distribution(p.action_net(p.mlp_extractor.forward_actor(O[k])), p.log_std).log_prob(A[k])      # noqa: E731
            while self.num_timesteps >= a.warm and done < a.epochs and moved < brake:
                for k in np.array_split(rng.permutation(many), max(1, many // a.batch)):
                    ratio = torch.exp(say(k) - L[k])
                    learn(-torch.min(G[k] * ratio, G[k] * ratio.clamp(0.8, 1.2)).mean(), hands)
                done += 1
                with torch.no_grad():
                    x = say(slice(None)) - L
                    moved = float((x.exp() - 1 - x).mean())
            for _ in range(a.epochs):
                for k in np.array_split(rng.permutation(many), max(1, many // a.batch)):
                    learn(((p.value_net(p.mlp_extractor.forward_critic(O[k])).flatten() - R[k]) ** 2).mean(), guess)
            if done:                                                     # the brake should be reached in about the last epoch
                self.rate = float(np.clip(self.rate * (1 / 1.5 if done < a.epochs / 2 else 1.3 if moved < brake / 2 else 1.0), 1e-6, a.rate))
            self.how = dict(moved=round(moved, 4), epochs=done, knows=round(float(1 - (R - V).var() / R.var()), 2))

    envs = Processes()
    envs = VecNormalize.load(os.path.join(a.out, 'last_norm.pkl'), envs) if again else VecNormalize(envs, norm_reward=True, clip_obs=10.0, gamma=a.gamma)
    envs.gamma = a.gamma

    class Log(BaseCallback):
        def __init__(self):
            super().__init__()
            self.ends, self.saved, self.kept, self.t0, self.runs = [], 0, 0, time.time(), again['runs'] if again else 0
            if again:
                self.t0 -= 3600 * again['hours']

        def _on_training_start(self):
            self.kept, self.saved = self.num_timesteps, self.num_timesteps // a.save * a.save

        def _on_step(self):
            return True

        def _on_rollout_start(self):
            p = self.model.policy
            for x in [*p.mlp_extractor.policy_net.parameters(), *p.action_net.parameters(), p.log_std]:
                x.requires_grad_(a.adapt or self.num_timesteps >= a.warm)
            if a.twin:
                p.even_spread()
            if a.most:
                with torch.no_grad():
                    p.log_std[:6].clamp_(max=float(np.log(a.most)))

        def _on_rollout_end(self):
            if a.least:
                with torch.no_grad():
                    self.model.policy.log_std.clamp_(min=float(np.log(a.least)))
            last, n = [e for e in self.ends[-3000:] if not e.get('helped')][-300:], self.num_timesteps
            row = dict(steps=n, runs=self.runs + len(self.ends), hours=round((time.time() - self.t0) / 3600, 2), good=round(np.mean([e['good'] for e in last]), 3) if last else 0, hard=round(np.mean([e['hard'] for e in last]), 3) if last else 0,
                       at=round(np.mean([e['at'] for e in last]), 3) if last else 0, spread=round(float(self.model.policy.log_std.exp().mean()), 3), touch=round(np.mean([e.get('touch', 0) for e in last]), 3) if last else 0,
                       now=round(np.mean([e['good'] for e in last[-60:]]), 3) if last else 0, at_now=round(np.mean([e['at'] for e in last[-60:]]), 3) if last else 0,
                       each={k: round(np.mean(v), 2) for k in sorted({e['robot'] for e in self.ends[-1200:]}) if (v := [e['good'] for e in self.ends[-1200:] if e['robot'] == k][-100:])},
                       poses=[round(np.mean(v), 2) if (v := [e['good'] for e in self.ends[-1500:] if e.get('pose') == k][-60:]) else 0 for k in range(7)],
                       learned=learned(self.model), rate=getattr(self.model, 'rate', a.rate), **getattr(self.model, 'how', {}), length=round(np.mean([e.get('steps', 0) for e in last])) if last else 0)
            with open(log, 'a') as f:
                f.write(json.dumps(row) + '\n')
            if n >= self.saved + a.save or n + self.model.n_steps * a.workers > a.steps:
                self.saved = n
                np.savez(os.path.join(a.out, 'policy_%d.npz' % n), **weights(self.model, envs))
            if n >= self.kept + min(a.save, 100_000) or n + self.model.n_steps * a.workers > a.steps:
                self.kept = n
                envs.save(os.path.join(a.out, 'last_norm.pkl'))
                self.model.save(os.path.join(a.out, 'last_new.zip'))
                os.replace(os.path.join(a.out, 'last_new.zip'), os.path.join(a.out, 'last.zip'))

    if a.mirror or a.twin:
        from tools.compare.rl_two import mirrored
        mirror = mirrored(a.task, envs.observation_space.shape[0])
    if a.twin:
        from tools.ppo_two.twin import Twin, plain

    def learned(model):
        got = list(model.policy.optimizer.state.values())
        return int(got[0]['step']) if got else 0

    def weights(model, envs):
        net, act = model.policy.mlp_extractor.policy_net, model.policy.action_net
        v = plain(model.policy) if a.twin else {n: x.detach().cpu().numpy() for n, x in (('w0', net[0].weight), ('b0', net[0].bias), ('w1', net[2].weight), ('b1', net[2].bias), ('w2', act.weight), ('b2', act.bias))}
        n = len(envs.obs_rms.mean) - extra
        return dict(v, w0=v['w0'][:, :n], on_end=a.on_end, mean=envs.obs_rms.mean[:n].copy(), std=np.sqrt(envs.obs_rms.var + envs.epsilon)[:n])

    model = Apart.load(last, envs, device='cpu', n_steps=a.rollout // a.workers if a.rollout else 512, batch_size=a.batch, n_epochs=a.epochs, learning_rate=a.rate, gamma=a.gamma) if again else Apart(Twin if a.twin else 'MlpPolicy', envs, n_steps=a.rollout // a.workers if a.rollout else 512, batch_size=a.batch, n_epochs=a.epochs, learning_rate=a.rate, gamma=a.gamma, gae_lambda=0.95, clip_range=0.2, ent_coef=0.0, seed=a.seed, device='cpu',
                policy_kwargs=dict(net_arch=dict(pi=[256, 256], vf=[256, 256]), log_std_init=-0.7, **(dict(mirror=mirror) if a.twin else {})))
    model.target_kl = a.brake
    if a.mirror:
        from stable_baselines3.common.buffers import RolloutBuffer
        model.rollout_buffer = RolloutBuffer(model.n_steps, model.observation_space, model.action_space, device='cpu', gamma=model.gamma, gae_lambda=model.gae_lambda, n_envs=2 * a.workers)
    if extra:                                                                                             # the policy never uses them
        first_layer = model.policy.mlp_extractor.policy_net.net[0].weight if a.twin else model.policy.mlp_extractor.policy_net[0].weight
        with torch.no_grad():
            first_layer[:, -extra:] = 0
        first_layer.register_hook(lambda g: torch.cat([g[:, :-extra], torch.zeros_like(g[:, -extra:])], 1))
    if a.task in TWO and not again:                                                               # the seventh number opens the hands: at the start only by chance
        with torch.no_grad():
            model.policy.action_net.bias[6] = a.open
            if a.spread:
                model.policy.log_std[:6] = float(np.log(a.spread))
    model.learn(a.steps - model.num_timesteps, callback=Log(), reset_num_timesteps=not again)
    print('done', a.steps, flush=True)
    envs.close()


if __name__ == '__main__':
    main()
