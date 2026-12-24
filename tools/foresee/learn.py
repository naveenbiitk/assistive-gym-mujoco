"""Learns the network from the runs of look.py, and asks the card's first question: does it foretell pressing better than "it stays as it is now"? (card 391)

    python -m tools.foresee.learn --learn DIR,DIR --unseen DIR --out net.npz
"""
import argparse
import glob
import os

import numpy as np

from tools.foresee.net import QUANTILES, Many, Net, goals

CLOTH, MOST, ROBOT, PLACE = 7, 14, 16, -19                             # columns of the senses: cloth N / 5 now, its largest in the last second, the robot's own arm N / 5, place * 5


class Tried:
    """What was tried, one line for every move that was followed: senses, move, what came of it, which choice, which person."""

    def __init__(self, folders):
        X, Q, F, who = [], [], [], []
        for f in sorted(p for d in folders.split(',') for p in glob.glob(os.path.join(d, '*.npz'))):
            z = np.load(f)
            if len(z['X']):
                X.append(z['X']), Q.append(z['Q']), F.append(z['F']), who.append(np.full(len(z['X']), int(f.split('_')[-1][:-4])))
        self.X, Q, F, who = np.concatenate(X), np.concatenate(Q), np.concatenate(F), np.concatenate(who)
        self.choice, self.move = np.nonzero(np.isfinite(F[:, :, 0, 0]))
        self.Q, self.F, self.who, self.n = Q[self.choice, self.move], F[self.choice, self.move], who[self.choice], F.shape[1]
        self.goal = goals(self.F, self.X[self.choice, PLACE] / 5)
        self.peak, self.way = np.expm1(self.goal[:, 0]), self.goal[:, -1] / 10

    def rows(self, k=slice(None)):
        return np.concatenate([self.X[self.choice[k]], np.eye(self.n, dtype=np.float32)[self.move[k]], 10 * self.Q[k]], 1)

    def few(self, some):
        import copy
        o = copy.copy(self)
        for k in ('choice', 'move', 'Q', 'F', 'who', 'goal', 'peak', 'way'):
            setattr(o, k, getattr(self, k)[some])
        return o


def average_precision(score, yes):
    o = np.argsort(-score, kind='stable')
    y = yes[o]
    return float((np.cumsum(y) / np.arange(1, len(y) + 1))[y > 0].mean()) if y.any() else float('nan')


def found_at(score, yes, alarms):
    """Share of the pressing moments found when the score raises as many alarms as asked."""
    o = np.argsort(-score, kind='stable')[:alarms]
    return float(yes[o].sum() / max(yes.sum(), 1))


def judge(net, T, say=print):
    says, now = net(T.rows()), T.X[T.choice, CLOTH] * 5 + T.X[T.choice, ROBOT] * 5
    most, out = T.X[T.choice, MOST] * 5, {}
    say('%d people, %d choices, %d moves tried; over 8 N follows in %.1f %%, over 10 N in %.1f %%' % (len(set(T.who)), len(set(T.choice)), len(T.peak), 100 * (T.peak > 8).mean(), 100 * (T.peak > 10).mean()))
    for title, W in (('all', now > -1), ('8 N or less now', now <= 8), ("the script's own move", T.move == 0), ('the other moves', T.move > 0)):
        for o, s in ((8, says['over'][:, 0]), (10, says['over'][:, 1])):
            y = (T.peak > o)[W]
            k = int(y.sum())
            if k:
                r = [f(v[W]) for f in (lambda v: average_precision(v, y), lambda v: 100 * found_at(v, y, k)) for v in (s, now, most)]
                out[title, o] = r
                say('  %-22s over %2d N (%4d of %5d) | average precision: network %.2f, as now %.2f, largest of the last second %.2f | found with as many alarms as cases: %.0f %%, %.0f %%, %.0f %%' % (title, o, k, W.sum(), *r))
    q = says['force']
    say('  under the foretold quantile: ' + ', '.join('%g: %.1f %%' % (p, 100 * (T.peak <= q[:, i]).mean()) for i, p in enumerate(QUANTILES)))
    say('  way of the sleeve: wrong by %.1f mm in the mean (if one says none: %.1f)' % (1000 * np.abs(says['way'] - T.way).mean(), 1000 * np.abs(T.way).mean()))
    return out


def decide(net, T, risks=(0.05, 0.1, 0.2, 0.3, 0.5), say=print):
    """At the choices where all moves were tried: what the network's choice would have led to, against the script's own move and against perfect foresight."""
    from tools.foresee.look import choose
    full = np.bincount(T.choice, minlength=len(T.X)) == T.n
    at = full[T.choice]
    if not at.any():
        return
    G = T.few(at)
    P, W, says = G.peak.reshape(-1, T.n), G.way.reshape(-1, T.n), net(G.rows())
    R, V = says['over'][:, 1].reshape(-1, T.n), says['way'].reshape(-1, T.n)
    i = np.arange(len(P))
    show = lambda name, m: say('  %-24s over 10 N %4d of %d, way %4.1f mm, other than the script %.0f %%' % (name, (P[i, m] > 10).sum(), len(P), 1000 * W[i, m].mean(), 100 * (m > 0).mean()))      # noqa: E731
    show('script', np.zeros(len(P), int))
    show('perfect foresight', np.array([choose(P[k], W[k], 9.5, True) for k in i]))
    for r in risks:
        show('network, risk %g' % r, np.array([choose(R[k], V[k], r, True) for k in i]))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--learn', required=True)
    a.add_argument('--unseen', required=True, help='folders, comma between; each is judged by itself')
    a.add_argument('--nets', type=int, default=4)
    a.add_argument('--width', type=int, default=128)
    a.add_argument('--steps', type=int, default=4000)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    T, U = Tried(a.learn), [(d, Tried(d)) for d in a.unseen.split(',')]
    assert not set(T.who) & {p for _, u in U for p in u.who}, 'the same person on both sides'
    print('learns from %d people, %d choices, %d moves tried, over 10 N %d' % (len(set(T.who)), len(set(T.choice)), len(T.peak), (T.peak > 10).sum()))
    I = T.rows()
    epochs = max(1, round(a.steps * 512 / len(I)))
    net = Many([Net(I.shape[1], a.width, s).fit(I, T.goal, epochs, seed=s) for s in range(a.nets)])
    net.save(a.out)
    for d, u in U:
        print(d)
        judge(net, u)
        if (np.bincount(u.choice) == u.n).any():
            decide(net, u)


if __name__ == '__main__':
    main()
