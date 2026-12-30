"""Where does a sleeve get stuck? The realistic robot of card 312 on practice people, with how far the hand and the arm got into the sleeve (card 308).

    python -m tools.ask_pose.where --people 305000-305159 --sleeves usual,narrow,long --workers 6 --out ~/research/data/card308/where.csv
"""
import argparse
import csv
import multiprocessing as mp

from tools.ask_pose import whole
from tools.dressing_path.teacher import PATHS

FIELDS = ('bend', 'sleeve', 'path', 'person', 'robot', 'elbow', 'raised', 'peak_n', 'limit_n', 'up_max', 'up_end', 'steps', 'forearm_first', 'forearm_steps', 'forearm_last', 'forearm_far', 'upper_first', 'upper_last', 'outcome', 'error')


def one(job):
    p, sleeve, path, bend = job
    seen, real, person = [], whole.up_the_arm, whole.person

    def spy(state):
        seen.append((state['forearm_in_sleeve'], state['upperarm_in_sleeve'], float(state['distance_along_forearm']) / float(state['forearm_length'])))
        return real(state)
    whole.up_the_arm = spy
    if bend:                                                   # the same person with the elbow bent by at most this much
        whole.person = lambda *a: (lambda robot, size, elbow, raised: (robot, size, min(elbow, bend), raised))(*person(*a))
    name = whole.NEW + ', joints apart'
    keep = whole.JOINTS[name]
    whole.JOINTS[name] = (path, *keep[1:])
    try:
        r = dict(zip(whole.FIELDS, whole.scene((p, [name], sleeve))[0]))
    finally:
        whole.up_the_arm, whole.JOINTS[name], whole.person = real, keep, person
    f, u = [i for i, x in enumerate(seen) if x[0]], [i for i, x in enumerate(seen) if x[1]]
    far = max((seen[i][2] for i in f), default=0.0)
    over = r['error'] == '' and float(r['peak_n']) > float(r['limit_n'])
    out = 'error' if r['error'] else 'over the limit' if over else 'goal' if r['up_end'] >= 0.6 else 'slipped off or low' if u else 'stuck on the forearm' if f else 'hand never in'
    return [bend, sleeve, path, p, r['robot'], r['elbow'], r['raised'], r['peak_n'], r['limit_n'], r['up_max'], r['up_end'], r['steps'], f[0] if f else '', len(f), f[-1] if f else '', round(far, 2), u[0] if u else '', u[-1] if u else '', out, r['error']]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people', required=True)
    a.add_argument('--sleeves', default='usual,narrow,long')
    a.add_argument('--paths', default='ML up fit 0.7', help='names of PATHS, separated by ";"')
    a.add_argument('--bend', type=float, nargs='*', default=[0], help='bend the elbow by at most this many degrees; 0: as it is. People it does not change are left out')
    a.add_argument('--workers', type=int, default=6)
    a.add_argument('--out', required=True)
    a = a.parse_args()
    lo, hi = map(int, a.people.split('-'))
    assert all(x in PATHS for x in a.paths.split(';'))
    jobs = [(p, z, x, b) for p in range(lo, hi + 1) for z in a.sleeves.split(',') for x in a.paths.split(';') for b in a.bend if not b or whole.person(p, *whole.KIND)[2] > b]
    print(len(jobs), 'runs', flush=True)
    with open(a.out, 'x', newline='') as f, mp.Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for row in pool.imap_unordered(one, jobs):
            w.writerow(row)
            f.flush()


if __name__ == '__main__':
    main()
