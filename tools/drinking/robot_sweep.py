"""Practice people: the way of the cup with real arms."""
import argparse, itertools, json
from tools.drinking.episode import in_parallel, run
from tools.drinking.robot import Arm, env_class

ENV = {}


def one(job):
    seed, kw = job
    way = dict(kw)
    robot, cup = way.pop('robot'), way.pop('cup', 'slanted')
    if (robot, cup) not in ENV:
        ENV[robot, cup] = env_class(robot, cup)()
    return dict(**kw, **run(ENV[robot, cup], seed, lambda e: Arm(e, **way)))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--grid', required=True, help='JSON: {"robot": [..], ...}')
    p.add_argument('--first', type=int, default=600000); p.add_argument('--n', type=int, default=6)
    p.add_argument('--out', required=True)
    a = p.parse_args()
    grid = json.loads(a.grid)
    jobs = [(s, dict(zip(grid, v))) for v in itertools.product(*grid.values()) for s in range(a.first, a.first + a.n)]
    in_parallel(one, jobs, a.out)
