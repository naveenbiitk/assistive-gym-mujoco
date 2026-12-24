"""Learning by trial and error from zero, sleeve on (card 389): PPO.

    ASSISTIVE_FRICTION=true python -m tools.compare.rl --out DIR --steps 10000000 --workers 14
    python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --methods "script;rl=DIR/policy_10000000.npz" --people 441000-441149 --out rows.csv

Started again with the same --out it goes on from the last saved state. The workers still grow, about 2 GB an hour for 14 of them, so a long training is run in parts: --steps 500000, then --steps 1000000, ...

Nobody shows it anything. It gets what every method gets (sleeve.py) and says where the robot's hand goes, up to 6 cm ahead, ten times a second; the script's own classical layer turns this
into the joints' speeds and keeps the links away from the person, so that one policy serves all five robots. Reward, in training only: the way the sleeve has come along the arm, less for more
than 5 N; over 10 N the run ends with a loss, with the sleeve up it ends with a gain. In use it stands still once the sleeve is up, as the script does.
"""
import argparse
import json
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import gymnasium as gym                                                                                  # noqa: E402
import numpy as np                                                                                       # noqa: E402

from tools.compare.sleeve import start                                                                   # noqa: E402
from tools.dressing_path.run import ROBOTS, SIX                                                          # noqa: E402
from tools.tuned_script.run import HAND, teacher_with                                                    # noqa: E402

FAR, UP, PEOPLE = 0.06, 0.65, 470000


class Senses:
    """All from the robot's hand, in the room's directions: the arm as told, the sleeve, the hand's direction, how all this moved, the force, the time, which robot."""

    def __init__(self, u, robot, wrong):
        self.u, self.wrong, self.robot, self.hang, self.last, self.act, self.force = u, wrong, [float(r == robot) for r in ROBOTS], None, None, np.zeros(3), 0.0

    def see(self):
        import mujoco

        from assistive_mujoco.envs.human_params import human_params
        from tools.dressing_path.ring import ring_up
        from tools.dressing_path.teacher import bend, up_the_arm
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
        return np.concatenate([now, 10 * move, self.act, [human_params(u.gender).hand_radius, up_the_arm(u.sleeve_state), self.ring, min(self.force, 30.0) / 10, u.iteration / 300, bend(*arm) / 90], self.robot]).astype(np.float32)


class Hand:
    """The classical layer: from where the hand shall go to the joints' speeds."""

    def __init__(self, u, person, way):
        self.u, self.t = u, teacher_with(u, HAND, way, person)

    def joints(self, a):
        return np.clip(self.t._move(FAR * np.clip(np.asarray(a, float), -1, 1), self.u.sim.data), -1, 1)


class SleeveOn(gym.Env):
    def __init__(self, number, first=PEOPLE, n=0):
        self.robot, self.number, self.first, self.n, self.cond = ROBOTS[number % 5], number, first, n, None
        self.action_space, self.observation_space = gym.spaces.Box(-1, 1, (3,), np.float32), gym.spaces.Box(-np.inf, np.inf, (62,), np.float32)

    def reset(self, *, seed=None, options=None):
        for _ in range(20):
            person, cond = self.first + 1000 * self.number + self.n % 1000, SIX[(self.number // 5 + self.n // 12) % 6]      # another kind of arm after 12 people: building the scene takes a while
            self.n += 1
            if cond != self.cond:
                self.forget()
                self.cond = cond
            try:
                self.env, way, _ = start(self.robot, cond, person)
                break
            except Exception as x:                                                                       # noqa: BLE001  no starting posture for this person
                print('no start', self.robot, cond, person, str(x)[:80], flush=True)
        self.u = self.env.unwrapped
        o = self.u.sim.model.opt
        assert o.cone == 1 and o.impratio == 100, 'not the true friction'
        self.hand = Hand(self.u, person, way)
        self.senses = Senses(self.u, self.robot, self.hand.t.wrong)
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
        self.senses.act, self.senses.force = np.clip(np.asarray(a, float), -1, 1), float(info['total_force_on_human_newtons'])
        obs, f = self.senses.see(), self.senses.force
        at, self.peak = self.along(), max(self.peak, f)
        r = 10 * (at - self.at) - 0.02 * max(0.0, f - 5) - 0.005
        self.at, up, hard = at, self.senses.ring >= UP, f > 10 or not np.isfinite(obs).all()
        over = up or hard or term or trunc
        r += 5.0 * (up and not hard) - 3.0 * hard
        return np.nan_to_num(obs), float(r), bool(up or hard), bool((term or trunc) and not (up or hard)), dict(done=dict(good=int(up and not hard), hard=int(hard), at=at, robot=self.robot)) if over else {}


class Policy:
    """A trained policy without torch, so that it runs on every machine: the means of what it sees, and three layers."""
    _seen = {}

    def __init__(self, path, u, person, way, robot):
        if path not in self._seen:
            self._seen.clear()
            self._seen[path] = dict(np.load(path))
        self.w, self.hand, self.u = self._seen[path], Hand(u, person, way), u
        self.senses = Senses(u, robot, self.hand.t.wrong)

    def action(self):
        x, w = self.senses.see(), self.w
        if self.senses.ring >= UP:
            return np.zeros(self.u.action_robot_len, np.float32)
        x = np.clip((x - w['mean']) / w['std'], -10, 10)
        for k in ('0', '1'):
            x = np.tanh(w['w' + k] @ x + w['b' + k])
        self.senses.act = np.clip(w['w2'] @ x + w['b2'], -1, 1)
        return self.hand.joints(self.senses.act)

    def felt(self, info):
        self.senses.force = float(info['total_force_on_human_newtons'])


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--out', required=True)
    a.add_argument('--steps', type=int, default=10_000_000)
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--threads', type=int, default=4)
    a.add_argument('--seed', type=int, default=0)
    a.add_argument('--save', type=int, default=500_000)
    a = a.parse_args()
    import torch
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import BaseCallback
    from stable_baselines3.common.vec_env import SubprocVecEnv, VecNormalize
    torch.set_num_threads(a.threads)
    last, log = os.path.join(a.out, 'last.zip'), os.path.join(a.out, 'progress.jsonl')
    again = json.loads(open(log).readlines()[-1]) if os.path.exists(last) else None
    os.makedirs(a.out, exist_ok=again is not None)
    first = again['runs'] // a.workers + 1 if again else 0
    envs = SubprocVecEnv([lambda i=i: SleeveOn(i, n=first) for i in range(a.workers)], start_method='spawn')
    envs = VecNormalize.load(os.path.join(a.out, 'last_norm.pkl'), envs) if again else VecNormalize(envs, norm_reward=True, clip_obs=10.0, gamma=0.99)

    class Log(BaseCallback):
        def __init__(self):
            super().__init__()
            self.ends, self.saved, self.kept, self.t0, self.runs = [], 0, 0, time.time(), again['runs'] if again else 0
            if again:
                self.t0 -= 3600 * again['hours']

        def _on_training_start(self):
            self.kept, self.saved = self.num_timesteps, self.num_timesteps // a.save * a.save

        def _on_step(self):
            self.ends += [i['done'] for i in self.locals['infos'] if 'done' in i]
            return True

        def _on_rollout_end(self):
            last, n = self.ends[-300:], self.num_timesteps
            row = dict(steps=n, runs=self.runs + len(self.ends), hours=round((time.time() - self.t0) / 3600, 2), good=round(np.mean([e['good'] for e in last]), 3) if last else 0, hard=round(np.mean([e['hard'] for e in last]), 3) if last else 0,
                       at=round(np.mean([e['at'] for e in last]), 3) if last else 0, spread=round(float(self.model.policy.log_std.exp().mean()), 3))
            with open(log, 'a') as f:
                f.write(json.dumps(row) + '\n')
            if n >= self.saved + a.save or n + self.model.n_steps * a.workers > a.steps:
                self.saved = n
                save(self.model, envs, os.path.join(a.out, 'policy_%d.npz' % n))
            if n >= self.kept + min(a.save, 100_000) or n + self.model.n_steps * a.workers > a.steps:
                self.kept = n
                envs.save(os.path.join(a.out, 'last_norm.pkl'))
                self.model.save(os.path.join(a.out, 'last_new.zip'))
                os.replace(os.path.join(a.out, 'last_new.zip'), os.path.join(a.out, 'last.zip'))

    def save(model, envs, path):
        net, act = model.policy.mlp_extractor.policy_net, model.policy.action_net
        v = {n: x.detach().cpu().numpy() for n, x in (('w0', net[0].weight), ('b0', net[0].bias), ('w1', net[2].weight), ('b1', net[2].bias), ('w2', act.weight), ('b2', act.bias))}
        np.savez(path, mean=envs.obs_rms.mean, std=np.sqrt(envs.obs_rms.var + envs.epsilon), **v)
    model = PPO.load(last, envs, device='cpu') if again else PPO('MlpPolicy', envs, n_steps=512, batch_size=1024, n_epochs=8, learning_rate=3e-4, gamma=0.99, gae_lambda=0.95, clip_range=0.2, ent_coef=0.0, seed=a.seed, device='cpu',
                policy_kwargs=dict(net_arch=dict(pi=[256, 256], vf=[256, 256]), log_std_init=-0.7))
    model.learn(a.steps - model.num_timesteps, callback=Log(), reset_num_timesteps=not again)
    print('done', a.steps, flush=True)
    envs.close()


if __name__ == '__main__':
    main()
