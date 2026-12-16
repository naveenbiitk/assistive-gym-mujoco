"""CMA-ES in a box (Hansen, "The CMA Evolution Strategy: A Tutorial", arXiv 1604.00772), in NumPy.

Variables live in [0, 1]. A sample outside is evaluated at the nearest point of the box and ranked with a
penalty for the distance to it, so every evaluated pose respects the joint limits (in the fork the bounds
passed to the optimiser are commented out).
"""
from typing import Callable, Optional, Tuple

import numpy as np

OUTSIDE = 10.0     # cost per squared unit outside the box


class CMAES:
    def __init__(self, x0, sigma: float, rng: np.random.Generator, popsize: Optional[int] = None):
        self.mean = np.clip(np.asarray(x0, dtype=np.float64), 0.0, 1.0)
        n = self.n = len(self.mean)
        self.sigma, self.rng = float(sigma), rng
        self.popsize = popsize or 4 + int(3 * np.log(n))
        mu = self.popsize // 2
        w = np.log((self.popsize + 1) / 2.0) - np.log(np.arange(1, mu + 1))
        self.w = w / w.sum()
        self.mueff = 1.0 / np.sum(self.w ** 2)
        self.cc = (4 + self.mueff / n) / (n + 4 + 2 * self.mueff / n)
        self.cs = (self.mueff + 2) / (n + self.mueff + 5)
        self.c1 = 2 / ((n + 1.3) ** 2 + self.mueff)
        self.cmu = min(1 - self.c1, 2 * (self.mueff - 2 + 1 / self.mueff) / ((n + 2) ** 2 + self.mueff))
        self.damps = 1 + 2 * max(0.0, np.sqrt((self.mueff - 1) / (n + 1)) - 1) + self.cs
        self.chi = np.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n ** 2))
        self.pc, self.ps, self.C = np.zeros(n), np.zeros(n), np.eye(n)
        self.generation = 0

    def ask(self) -> Tuple[np.ndarray, np.ndarray]:
        """(samples, the points of the box to evaluate)."""
        vals, self.B = np.linalg.eigh(self.C)
        self.D = np.sqrt(np.maximum(vals, 1e-20))
        z = self.rng.standard_normal((self.popsize, self.n))
        x = self.mean + self.sigma * (z * self.D) @ self.B.T
        return x, np.clip(x, 0.0, 1.0)

    def tell(self, x: np.ndarray, costs, feasible=None):
        """``feasible``: the samples that rank before all others, whatever their cost."""
        costs = np.asarray(costs, dtype=np.float64) + OUTSIDE * np.sum((x - np.clip(x, 0.0, 1.0)) ** 2, axis=1)
        late = np.zeros(len(costs), dtype=bool) if feasible is None else ~np.asarray(feasible, dtype=bool)
        y = (x[np.lexsort((costs, late))[:len(self.w)]] - self.mean) / self.sigma
        step = self.w @ y
        self.generation += 1
        self.mean = self.mean + self.sigma * step
        self.ps = ((1 - self.cs) * self.ps
                   + np.sqrt(self.cs * (2 - self.cs) * self.mueff) * self.B @ ((self.B.T @ step) / self.D))
        norm = np.linalg.norm(self.ps)
        hs = norm / np.sqrt(1 - (1 - self.cs) ** (2 * self.generation)) < (1.4 + 2 / (self.n + 1)) * self.chi
        self.pc = (1 - self.cc) * self.pc + hs * np.sqrt(self.cc * (2 - self.cc) * self.mueff) * step
        self.C = ((1 - self.c1 - self.cmu) * self.C
                  + self.c1 * (np.outer(self.pc, self.pc) + (not hs) * self.cc * (2 - self.cc) * self.C)
                  + self.cmu * (y.T * self.w) @ y)
        self.sigma *= np.exp(min(1.0, (self.cs / self.damps) * (norm / self.chi - 1)))

    def converged(self, tol: float) -> bool:
        return self.sigma * np.sqrt(np.max(np.diag(self.C))) < tol


def minimise(cost: Callable[[np.ndarray], float], x0, rng, sigma: float = 0.3, generations: int = 80,
             tol: float = 1e-3) -> Tuple[np.ndarray, float]:
    es = CMAES(x0, sigma, rng)
    best_x, best = es.mean.copy(), cost(es.mean)
    for _ in range(generations):
        x, inside = es.ask()
        costs = [cost(p) for p in inside]
        k = int(np.argmin(costs))
        if costs[k] < best:
            best_x, best = inside[k].copy(), costs[k]
        es.tell(x, costs)
        if es.converged(tol):
            break
    return best_x, float(best)
