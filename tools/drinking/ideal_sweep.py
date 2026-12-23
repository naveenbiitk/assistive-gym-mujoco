"""Practice people, ideal hand: which place of the rim and which tilt get the water into the mouth?"""
import argparse, itertools, json
from tools.drinking.episode import in_parallel, run
from tools.drinking.ideal import Hand, IdealHandSlantedCupEnv, IdealHandEnv

ENV = {}


def one(job):
    seed, kw = job
    way = dict(kw)
    cup = way.pop('cup', 'round')
    if cup not in ENV:
        ENV[cup] = {'round': IdealHandEnv, 'slanted': IdealHandSlantedCupEnv}[cup]()
    return dict(**kw, **run(ENV[cup], seed, lambda e: Hand(e, **way)))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--grid', required=True, help='JSON: {"out": [..], ...}')
    p.add_argument('--first', type=int, default=600000); p.add_argument('--n', type=int, default=6)
    p.add_argument('--out', required=True)
    a = p.parse_args()
    grid = json.loads(a.grid)
    jobs = [(s, dict(zip(grid, v))) for v in itertools.product(*grid.values()) for s in range(a.first, a.first + a.n)]
    in_parallel(one, jobs, a.out)
