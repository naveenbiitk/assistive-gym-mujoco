"""A policy that is the same on both sides, by its build (card 448): what it orders in a scene seen in the mirror is the mirror image of what it orders in the scene itself. Card 416 taught this with mirrored
steps (``--mirror``); its policy still led one hand before the other. For tools/compare/rl.py, ``--twin``: needs torch, so only the training imports it."""
import numpy as np
import torch
from stable_baselines3.common.policies import ActorCriticPolicy


class Turned(torch.nn.Module):
    """One small network looks at the scene and at its mirror image; both answers go on side by side."""

    def __init__(self, net, places, signs):
        super().__init__()
        self.net = net
        self.register_buffer('places', torch.as_tensor(np.array(places)))
        self.register_buffer('signs', torch.as_tensor(np.array(signs), dtype=torch.float32))

    def forward(self, x):
        return torch.cat([self.net(x), self.net(x[:, self.places] * self.signs)], 1)


class Half(torch.nn.Module):
    """The mean of the first answer and of the second one turned back; ``order`` None: a single number, the same from both sides."""

    def __init__(self, layer, order=None):
        super().__init__()
        self.weight, self.bias, self.order = layer.weight, layer.bias, order is not None
        if order is not None:
            self.register_buffer('places', torch.as_tensor(np.array(order[0])))
            self.register_buffer('signs', torch.as_tensor(np.array(order[1]), dtype=torch.float32))

    def forward(self, x):
        n = self.weight.shape[1]
        a, b = (torch.nn.functional.linear(q, self.weight, self.bias) for q in (x[:, :n], x[:, n:]))
        return (a + (b[:, self.places] * self.signs if self.order else b)) / 2


class Twin(ActorCriticPolicy):
    """``mirror``: ((places, signs) of what is seen, (places, signs) of the orders), rl_two.mirrored. The scale of the senses has to be the same on both sides too: rl.py counts every step also mirrored for it."""

    def __init__(self, *a, mirror=None, **k):
        self.mirror = mirror
        super().__init__(*a, **k)

    def _build(self, rate):
        super()._build(rate)
        (i, s), order = self.mirror
        e = self.mlp_extractor
        e.policy_net, e.value_net = Turned(e.policy_net, i, s), Turned(e.value_net, i, s)
        self.action_net, self.value_net = Half(self.action_net, order), Half(self.value_net)
        self.optimizer = self.optimizer_class([dict(params=[self.log_std, *e.policy_net.parameters(), *self.action_net.parameters()]), dict(params=[*e.value_net.parameters(), *self.value_net.parameters()])], lr=rate(1), **self.optimizer_kwargs)

    def even_spread(self):
        with torch.no_grad():
            self.log_std.copy_((self.log_std + self.log_std[self.action_net.places]) / 2)


def plain(policy):
    """The policy as three ordinary layers, twice as wide: what the common command reads (rl.layers)."""
    net, act = policy.mlp_extractor.policy_net, policy.action_net
    w = {k: v.detach().cpu() for k, v in dict(w0=net.net[0].weight, b0=net.net[0].bias, w1=net.net[2].weight, b1=net.net[2].bias, w2=act.weight, b2=act.bias).items()}
    turned = torch.zeros_like(w['w0'])
    turned.index_add_(1, net.places, w['w0'] * net.signs)               # w0 @ (x[places] * signs) = turned @ x
    back = w['w2'][act.places] * act.signs[:, None]
    return {k: v.numpy() for k, v in dict(w0=torch.cat([w['w0'], turned]), b0=torch.cat([w['b0']] * 2), w1=torch.block_diag(w['w1'], w['w1']), b1=torch.cat([w['b1']] * 2), w2=torch.cat([w['w2'], back], 1) / 2,
                                          b2=(w['b2'] + w['b2'][act.places] * act.signs) / 2).items()}
