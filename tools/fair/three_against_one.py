"""Three trainings of a network against one run of a script, 300 persons, no true difference (card 414): how often does a test find one all the same? The random signs of tools/compare/analysis.py beside a paired t-test. Needs scipy.

    python tools/fair/three_against_one.py
"""
import functools
from math import sqrt

import numpy as np
from scipy.stats import t as T

rng = np.random.default_rng(5)
N, S = 300, 20000
CASES = ('same for all, 90 %', 'some people hard, 90 %', 'script always the same way, 90 %', 'real sizes, 74 %', '3 of 4 a third ahead, 1 of 4 one behind')


@functools.lru_cache(None)
def sums(one, two, three):
    """Every sum of so many differences of 1, 2 and 3 thirds with random signs, and its probability."""
    p = np.array([1.0])
    for n, size in ((one, 1), (two, 2), (three, 3)):
        q = np.zeros(2 * n * size + 1)
        c = np.array([1.0])
        for _ in range(n):
            c = np.convolve(c, [0.5, 0.5])
        q[::2 * size] = c
        p = np.convolve(p, q)
    return p, np.arange(len(p)) - (len(p) - 1) // 2


def flip(d):
    a = np.abs(d)
    p, s = sums(*(int((a == k).sum()) for k in (1, 2, 3)))
    return min(1.0, p[np.abs(s) >= abs(d.sum())].sum())


def student(d):
    return 2 * T.sf(abs(d.mean()) / (d.std(ddof=1) / sqrt(len(d))), len(d) - 1)


def differences(case):
    """In thirds, one number a person: good trainings minus three times the script."""
    if case == CASES[4]:
        return np.where(rng.random(N) < 0.75, 1, -3)
    net = script = {CASES[0]: lambda: np.full(N, 0.9), CASES[1]: lambda: np.where(rng.random(N) < 0.12, 0.25, 0.99), CASES[2]: lambda: np.full(N, 0.9), CASES[3]: lambda: rng.beta(1.5, 0.53, N)}[case]()
    if case == CASES[2]:                                                # it fails for sure on a tenth, the networks by chance on everybody
        script = np.where(rng.random(N) < 0.1, 0.0, 1.0)
    return rng.binomial(3, net) - 3 * rng.binomial(1, script)


if __name__ == '__main__':
    print('| no true difference | random signs, at 5 % | at 0.71 % | t-test, at 5 % | at 0.71 % |\n|---|---|---|---|---|')
    for case in CASES:
        found = np.zeros(4)
        for _ in range(S):
            d = differences(case)
            x, y = flip(d), student(d)
            found += [x < 0.05, x < 0.05 / 7, y < 0.05, y < 0.05 / 7]
        print('| %s | %.1f %% | %.2f %% | %.1f %% | %.2f %% |' % (case, *(100 * found / S)))
