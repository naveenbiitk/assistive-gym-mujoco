"""The one test of card 410 (PLAN.md): ``python -m tools.keep_clear.run --part seated --out <folder>``; parts: seated, arms, broken.

Every row is written as soon as its run is over, so that a test that is stopped goes on where it was (never a second time for the same person and way)."""
import argparse
import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context

from tools.hard_bite.people import GROUPS
from tools.keep_clear.episode import NEW, one, table

FIRST = {'seated': 1240000, 'arms': 1242000, 'broken': 1244000}
FAULTS = {1: 'further in', 2: 'to one side', 3: 'to the other side', 4: 'up', 5: 'down', 6: 'out'}


def jobs(part, n, before):
    """(way, person, group, what the robot knows, ...). ``n`` people a group, the first ``before`` of them also with card 399's robot; in 'broken' ``n`` people a fault."""
    out, first = [], FIRST[part]
    if part == 'broken':                                      # told the mouth: the fault does not ask what the robot sees, and it is quicker
        for k, fault in enumerate(FAULTS):
            for i in range(n):
                who = first + 100 * k + i
                free = '|'.join(x for x in NEW.split('|') if x.split('=')[0] not in ('pull', 'push', 'across'))
                out += [(w + '|fault=%d' % fault, who, GROUPS[i % 4], 'told', {}) for w in (free, NEW)]
        return out
    more = '|arms=1' if part == 'arms' else ''
    for i in range(n):                                        # every group in turn, so that a test that is cut short still has all of them
        for k, group in enumerate(GROUPS):
            out += [(w + more, first + 500 * k + i, group, 'sight', {}) for w in (('before', NEW) if i < before else (NEW,))]
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--part', required=True); p.add_argument('--n', type=int, required=True); p.add_argument('--out', required=True); p.add_argument('--workers', type=int, default=4)
    p.add_argument('--first', type=int); p.add_argument('--before', type=int, default=0)
    a = p.parse_args()
    if a.first:
        FIRST[a.part] = a.first                              # a rehearsal on used people
    os.makedirs(a.out, exist_ok=True)
    file, rows = os.path.join(a.out, a.part + '.csv'), []
    if os.path.exists(file):
        rows = list(csv.DictReader(open(file)))
    done = {(r['who'], int(r['seed'])) for r in rows}
    todo = [j for j in jobs(a.part, a.n, a.before) if (j[0], j[1]) not in done]
    t = time.time()
    with ProcessPoolExecutor(a.workers, mp_context=get_context('spawn'), max_tasks_per_child=20) as pool:
        for k, f in enumerate(as_completed([pool.submit(one, j) for j in todo])):
            rows.append(f.result())
            if k % 20 == 19 or k == len(todo) - 1:
                keys = [k for k in dict.fromkeys(k for r in rows for k in r) if k != 'trace']
                with open(file + '.new', 'w', newline='') as g:
                    w = csv.DictWriter(g, keys, extrasaction='ignore', lineterminator='\n')
                    w.writeheader()
                    w.writerows(sorted(rows, key=lambda r: (str(r['who']), int(r['seed']))))
                os.replace(file + '.new', file)
                print('%d of %d, %.0f min' % (k + 1, len(todo), (time.time() - t) / 60), flush=True)
    for way in dict.fromkeys(r['who'] for r in rows):
        print(way, '\n   ', table([{k: v for k, v in r.items() if k != 'error' or v} for r in rows if r['who'] == way]))


if __name__ == '__main__':
    main()
