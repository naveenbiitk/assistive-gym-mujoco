"""A saved training of tools/compare/rl.py carried on in another way (card 416).

    python tools/ppo_two/states.py reopen FROM TO --shift 0.1 [--spread 0.2]        the seventh number moved towards opening the hands, the chance tries of the other six set again
    python tools/ppo_two/states.py carry TOWEL TO --senses BLANKET.npy --spread 0.1  the towel's policy as the start for the blanket: same senses, same orders
    python tools/ppo_two/states.py pass_on TOWEL TO --spread 0.2 --on-end 10         the same for a training with --twin (card 448), with nothing from elsewhere; under tools/friction/friction.py, as it runs the simulation
    python tools/ppo_two/states.py widen FROM TO [--spread 0.1]                     room for the numbers that only the guess of what is still to come gets (--knows)
    python tools/ppo_two/states.py sides FROM TO --task blanket [--spread 0.1]      the same on both sides: the mean of the policy and of its mirror image, as one wider network
    python tools/ppo_two/states.py export FROM OUT.npz --on-end 10                   the policy without torch, as tools.compare.run reads it (rl=OUT.npz)
"""
import argparse
import copy
import math
import os
import pickle
import shutil

import gymnasium as gym
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize


def scale(folder):
    with open(os.path.join(folder, 'last_norm.pkl'), 'rb') as f:
        return pickle.load(f)


class Blank(gym.Env):
    """Only the sizes of what is seen and done."""
    def __init__(self, n):
        self.observation_space, self.action_space = gym.spaces.Box(-np.inf, np.inf, (n,), np.float32), gym.spaces.Box(-1, 1, (7,), np.float32)

    def reset(self, **k):
        return np.zeros(self.observation_space.shape, np.float32), {}

    def step(self, x):
        return np.zeros(self.observation_space.shape, np.float32), 0.0, False, False, {}


def reopen(a):
    os.makedirs(a.to)
    shutil.copy(os.path.join(a.source, 'last_norm.pkl'), a.to)
    m = PPO.load(os.path.join(a.source, 'last.zip'), device='cpu')
    with open(os.path.join(a.source, 'progress.jsonl')) as f, open(os.path.join(a.to, 'progress.jsonl'), 'w') as g:
        g.writelines(x for x in f if int(x.split('"steps": ')[1].split(',')[0]) <= m.num_timesteps)
    with torch.no_grad():
        m.policy.action_net.bias[6] += a.shift
        if a.spread:
            m.policy.log_std[:6] = math.log(a.spread)
    m.save(os.path.join(a.to, 'last.zip'))


def carry(a):
    """What is constant for the blanket (its size) or lies far from the towel's range gets the blanket's own mean and spread; of the towel's three marks for the place only the chest's stays, as a part of the bias. The scale of
    the senses then stays as it is: when it moved to the blanket's own during the training, the policy got worse with every round."""
    old, norm, senses = PPO.load(os.path.join(a.source, 'last.zip'), device='cpu'), scale(a.source), np.load(a.senses)
    n, was = senses.shape[1], old.policy.state_dict()
    keep = [*range(n), *range(n + 3, len(norm.obs_rms.mean))]                                             # all but the three marks
    wide = was['mlp_extractor.policy_net.0.weight'].shape[0]
    env = VecNormalize(DummyVecEnv([lambda: Blank(len(keep))]), norm_reward=True, clip_obs=10.0, gamma=old.gamma)
    new = PPO('MlpPolicy', env, n_steps=2048, batch_size=256, gamma=old.gamma, gae_lambda=old.gae_lambda, ent_coef=0.0, device='cpu', policy_kwargs=dict(net_arch=dict(pi=[wide] * 2, vf=[wide] * 2)))
    mean, std = norm.obs_rms.mean, np.sqrt(norm.obs_rms.var + 1e-8)
    chest = torch.as_tensor((np.array([1.0, 0, 0]) - mean[n:n + 3]) / std[n:n + 3], dtype=torch.float32)
    now = new.policy.state_dict()
    for k in now:
        if k.endswith('_net.0.weight'):
            now[k] = was[k][:, keep].clone()
        elif k.endswith('_net.0.bias'):
            now[k] = was[k] + was[k.replace('bias', 'weight')][:, n:n + 3] @ chest
        else:
            now[k] = was[k].clone()
    now['action_net.bias'][6] += a.shift
    if a.spread:
        now['log_std'][:6] = math.log(a.spread)
    new.policy.load_state_dict(now)
    m, s = senses.mean(0), senses.std(0)
    far = (abs(m - mean[:n]) > 2.5 * std[:n]) | (s < 1e-6)
    print('own mean and spread for', far.sum(), 'of', n, 'senses')
    env.obs_rms.mean, env.obs_rms.var, env.obs_rms.count = mean[keep].astype(float), (std[keep] ** 2).astype(float), 1e8
    env.obs_rms.mean[:n][far], env.obs_rms.var[:n][far] = m[far], np.maximum(s[far], 0.02) ** 2
    env.ret_rms = copy.deepcopy(norm.ret_rms)
    os.makedirs(a.to)
    new.save(os.path.join(a.to, 'last.zip'))
    env.save(os.path.join(a.to, 'last_norm.pkl'))
    with open(os.path.join(a.to, 'progress.jsonl'), 'w') as f:
        f.write('{"steps": 0, "runs": 0, "hours": 0.0, "good": 0, "hard": 0, "at": 0, "spread": %g}\n' % (a.spread or 0))


def pass_on(a):
    """Card 448: a towel training with ``--twin --knows`` as the start for the blanket, alone: no script and no numbers from elsewhere. The towel's policy is tried on ``--people`` of the blanket's training people; the senses that
    lie far from the towel's range there, or hardly change, get their own mean and spread from these runs, the same on both sides."""
    from multiprocessing import get_context
    from tools.compare.rl_two import KNOWS, SENSES, mirrored
    from tools.ppo_two.twin import Twin, plain
    old, norm, n = PPO.load(os.path.join(a.source, 'last.zip'), device='cpu'), scale(a.source), SENSES['blanket']
    mean, std = norm.obs_rms.mean, np.sqrt(norm.obs_rms.var + norm.epsilon)
    assert len(mean) == n + 3 + KNOWS, 'not a towel training with --knows'
    keep, chest = [*range(n), *range(n + 3, n + 3 + KNOWS)], (np.array([1.0, 0, 0]) - mean[n:n + 3]) / std[n:n + 3]
    w = plain(old.policy)
    start = dict(w, w0=w['w0'][:, :n], b0=w['b0'] + w['w0'][:, n:n + 3] @ chest.astype(np.float32), mean=mean[:n], std=std[:n], on_end=a.on_end)
    mirror, ((i, sign), _) = mirrored('blanket', len(keep)), mirrored('blanket', n)
    with get_context('spawn').Pool(a.workers) as p:
        for part in range(2):                                            # the second time with what the first one found: until then the hands may go anywhere
            senses = np.concatenate(p.map(tried, [(start, part * a.people + k) for k in range(a.people)], chunksize=1))
            both = np.concatenate([senses, senses[:, i] * sign])
            m, s = both.mean(0), both.std(0)
            far = (abs(m - mean[:n]) > 2.5 * std[:n]) | (s < 1e-6)
            start.update(mean=np.where(far, m, mean[:n]), std=np.where(far, np.maximum(s, 0.02), std[:n]))
            print('steps', len(senses), 'own mean and spread for senses', np.flatnonzero(far).tolist())
    env = VecNormalize(DummyVecEnv([lambda: Blank(len(keep))]), norm_reward=True, clip_obs=10.0, gamma=old.gamma)
    new = PPO(Twin, env, n_steps=2048, batch_size=256, gamma=old.gamma, gae_lambda=old.gae_lambda, ent_coef=0.0, device='cpu', policy_kwargs=dict(net_arch=dict(pi=[256, 256], vf=[256, 256]), mirror=mirror))
    was, now = old.policy.state_dict(), new.policy.state_dict()
    for k in now:
        if k.endswith(('.places', '.signs')):
            continue
        if k.endswith('_net.net.0.weight'):
            now[k] = was[k][:, keep].clone()
        elif k.endswith('_net.net.0.bias'):
            now[k] = was[k] + was[k.replace('bias', 'weight')][:, n:n + 3] @ torch.as_tensor(chest, dtype=torch.float32)
        else:
            now[k] = was[k].clone()
    if a.spread:
        now['log_std'][:6] = math.log(a.spread)
    new.policy.load_state_dict(now)
    env.obs_rms.mean, env.obs_rms.var, env.obs_rms.count = mean[keep].astype(float), (std[keep] ** 2).astype(float), 1e8      # stays: a scale that moves on breaks the policy (card 416)
    env.obs_rms.mean[:n], env.obs_rms.var[:n] = start['mean'], start['std'] ** 2
    env.ret_rms = copy.deepcopy(norm.ret_rms)
    os.makedirs(a.to)
    new.save(os.path.join(a.to, 'last.zip'))
    env.save(os.path.join(a.to, 'last_norm.pkl'))
    with open(os.path.join(a.to, 'progress.jsonl'), 'w') as f:
        f.write('{"steps": 0, "runs": 0, "hours": 0.0, "good": 0, "hard": 0, "at": 0, "spread": %g}\n' % (a.spread or 0))


def tried(job):
    """What the policy sees in the first 10 s of one practice run with the blanket, with some chance tries; the hands stay closed."""
    from tools.compare.rl import layers
    from tools.compare.rl_two import PEOPLE, TwoHands
    w, k = job
    env, rng, seen = TwoHands('blanket', 0, 1, on_end=int(w['on_end'])), np.random.default_rng([448, k]), []
    x, over = env.reset(person=PEOPLE['blanket'][0] + k)[0], False
    while not over and len(seen) < 100:
        seen.append(x)
        x, _, over, _, _ = env.step(np.r_[np.clip(layers(w, x) + 0.15 * rng.standard_normal(7), -1, 1)[:6], -1.0])
    return np.array(seen)


def widen(a):
    from tools.compare.rl_two import KNOWS
    old, norm = PPO.load(os.path.join(a.source, 'last.zip'), device='cpu'), scale(a.source)
    n = len(norm.obs_rms.mean)
    env = VecNormalize(DummyVecEnv([lambda: Blank(n + KNOWS)]), norm_reward=True, clip_obs=10.0, gamma=old.gamma)
    new = PPO('MlpPolicy', env, n_steps=2048, batch_size=256, gamma=old.gamma, gae_lambda=old.gae_lambda, ent_coef=0.0, device='cpu', policy_kwargs=dict(net_arch=dict(pi=[256, 256], vf=[256, 256])))
    now = {k: torch.cat([v, torch.zeros(len(v), KNOWS)], 1) if k.endswith('_net.0.weight') else v.clone() for k, v in old.policy.state_dict().items()}
    now['action_net.bias'][6] += a.shift
    if a.spread:
        now['log_std'][:6] = math.log(a.spread)
    new.policy.load_state_dict(now)
    new.num_timesteps = old.num_timesteps
    env.obs_rms.mean, env.obs_rms.var, env.obs_rms.count = np.r_[norm.obs_rms.mean, np.zeros(KNOWS)], np.r_[norm.obs_rms.var, np.ones(KNOWS)], max(norm.obs_rms.count, 1e6)
    env.ret_rms = copy.deepcopy(norm.ret_rms)
    os.makedirs(a.to)
    new.save(os.path.join(a.to, 'last.zip'))
    env.save(os.path.join(a.to, 'last_norm.pkl'))
    with open(os.path.join(a.source, 'progress.jsonl')) as f, open(os.path.join(a.to, 'progress.jsonl'), 'w') as g:
        g.writelines(x for x in f if int(x.split('"steps": ')[1].split(',')[0]) <= old.num_timesteps)


def sides(a):
    """f(x) becomes the mean of f(x) and the mirror image of f(mirrored x); the guess of what is still to come likewise. Then the mirrored steps of the training (--mirror) fit the policy that made them."""
    from tools.compare.rl_two import mirrored
    old, norm = PPO.load(os.path.join(a.source, 'last.zip'), device='cpu'), scale(a.source)
    n = len(norm.obs_rms.mean)
    (i, s), (j, z) = mirrored(a.task, n)
    mean, std = norm.obs_rms.mean, np.sqrt(norm.obs_rms.var + 1e-8)
    turn = np.zeros((n, n))
    turn[np.arange(n), i] = s * std[i] / std                                                              # mirrored and made even = turn @ made even + move
    turn, move = torch.as_tensor(turn, dtype=torch.float32), torch.as_tensor((s * mean[i] - mean) / std, dtype=torch.float32)
    was = old.policy.state_dict()
    wide = was['mlp_extractor.policy_net.0.weight'].shape[0]
    new = PPO('MlpPolicy', DummyVecEnv([lambda: Blank(n)]), n_steps=2048, batch_size=256, gamma=old.gamma, gae_lambda=old.gae_lambda, ent_coef=0.0, device='cpu', policy_kwargs=dict(net_arch=dict(pi=[2 * wide] * 2, vf=[2 * wide] * 2)))
    now = new.policy.state_dict()
    for net, last, back in (('mlp_extractor.policy_net', 'action_net', True), ('mlp_extractor.value_net', 'value_net', False)):
        w, b = was[net + '.0.weight'], was[net + '.0.bias']
        now[net + '.0.weight'], now[net + '.0.bias'] = torch.cat([w, w @ turn]), torch.cat([b, b + w @ move])
        now[net + '.2.weight'], now[net + '.2.bias'] = torch.block_diag(*[was[net + '.2.weight']] * 2), torch.cat([was[net + '.2.bias']] * 2)
        w, b = was[last + '.weight'], was[last + '.bias']
        k = torch.as_tensor(z)
        now[last + '.weight'], now[last + '.bias'] = torch.cat([w, w[j] * k[:, None] if back else w], 1) / 2, (b + (b[j] * k if back else b)) / 2
    now['log_std'] = was['log_std'].clone()
    now['log_std'][:6] = math.log(a.spread) if a.spread else (was['log_std'][:6] + was['log_std'][j[:6]]) / 2
    now['action_net.bias'][6] += a.shift
    new.policy.load_state_dict(now)
    new.num_timesteps = old.num_timesteps
    os.makedirs(a.to)
    new.save(os.path.join(a.to, 'last.zip'))
    shutil.copy(os.path.join(a.source, 'last_norm.pkl'), a.to)
    with open(os.path.join(a.source, 'progress.jsonl')) as f, open(os.path.join(a.to, 'progress.jsonl'), 'w') as g:
        g.writelines(x for x in f if int(x.split('"steps": ')[1].split(',')[0]) <= old.num_timesteps)


def export(a):
    m, v = PPO.load(os.path.join(a.source, 'last.zip'), device='cpu'), scale(a.source)
    net, act = m.policy.mlp_extractor.policy_net, m.policy.action_net
    w = {n: x.detach().numpy() for n, x in (('w0', net[0].weight), ('b0', net[0].bias), ('w1', net[2].weight), ('b1', net[2].bias), ('w2', act.weight), ('b2', act.bias))}
    n = {71: 56, 123: 108, 126: 111}.get(len(v.obs_rms.mean), len(v.obs_rms.mean))                       # without what only the guess gets
    np.savez(a.to, **dict(w, w0=w['w0'][:, :n]), on_end=a.on_end, mean=v.obs_rms.mean[:n], std=np.sqrt(v.obs_rms.var + v.epsilon)[:n])
    print('steps', m.num_timesteps, 'chance tries', m.policy.log_std.exp().detach().numpy().round(3))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('what', choices=('reopen', 'carry', 'pass_on', 'widen', 'sides', 'export'))
    a.add_argument('source')
    a.add_argument('to')
    a.add_argument('--shift', type=float, default=0.0)
    a.add_argument('--spread', type=float, default=None)
    a.add_argument('--senses')
    a.add_argument('--people', type=int, default=24)
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--task')
    a.add_argument('--on-end', type=int, default=1)
    a = a.parse_args()
    dict(reopen=reopen, carry=carry, pass_on=pass_on, widen=widen, sides=sides, export=export)[a.what](a)


if __name__ == '__main__':
    main()
