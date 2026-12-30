"""python -m tools.classic.means: the mean person of each task, from used people, for the fixed path (card 390). Writes mean_person.json."""
import json
import multiprocessing as mp
import os

import numpy as np

HERE = os.path.dirname(__file__)


def one(job):
    task, k = job
    if task == 'sleeve on':
        from tools.compare.sleeve import start
        from tools.dressing_path.run import ROBOTS, SIX
        u = start(ROBOTS[k % 5], SIX[k // 5 % 6], 446000 + k)[0].unwrapped
        return {n: u.sim.data.xpos[i].copy() for n, i in (('shoulder', u.shoulder_id), ('elbow', u.elbow_id), ('wrist', u.wrist_id))}
    if task == 'sleeve off':
        from tools.dressing_path.run import ROBOTS
        from tools.sleeve_off import run as off
        out, own = {}, off.undress

        def look(u, t, go, **kw):
            p, (s, e, w, _) = u.sleeve.positions(), off.arm_line(u)
            out.update(shoulder=s, elbow=e, wrist=w, cuff=p[u.sleeve.points('cuff', (0, 0, 1))[1]], top=p[u.sleeve.points('top', (0, 0, 1))[1]])
            raise RuntimeError('seen')
        off.undress = look
        r = off.episode((ROBOTS[k % 5], 'nominal', list(off.ARMS)[k % 4], 'ours', 421000 + k))
        off.undress = own
        return out if out and off.was_on(r) else {}
    if task == 'bib':
        from tools.bib_place.scene import Bib
        return dict(neck=Bib(2000 + k).view.neck)
    if task == 'blanket':
        from tools.blanket_cover.scene import Cover
        a = Cover(3100 + k).area
        return dict(head_y=a.head_y, middle=a.middle, highest=a.highest(a.head_y))
    from tools.towel.scene import Lay
    a = Lay(4000 + k, task).area
    return dict(low=a.low, high=a.top_end, chin=float(a.face[1].min()), middle=a.middle, highest=a.highest(a.head_y))


def main():
    os.environ.setdefault('ASSISTIVE_BODY', 'tubes')
    tasks = ('sleeve on', 'sleeve off') if os.environ['ASSISTIVE_BODY'] == 'tubes' else ('blanket', 'bib', 'chest', 'middle', 'lower legs')
    N = {'sleeve on': 60, 'sleeve off': 40, 'bib': 72}
    path = os.path.join(HERE, 'mean_person.json')
    M = json.load(open(path)) if os.path.exists(path) else {}
    with mp.get_context('spawn').Pool(4) as pool:
        for t in tasks:
            R = [r for r in pool.map(one, [(t, k) for k in range(N.get(t, 70))]) if r]
            m = {k: np.round(np.mean([r[k] for r in R], axis=0), 4).tolist() for k in R[0]}
            print(t, len(R), m, 'spread', {k: np.round(np.std([r[k] for r in R], axis=0), 3).tolist() for k in R[0]}, flush=True)
            (M.setdefault('towel', {}) if t in ('chest', 'middle', 'lower legs') else M)[t] = m
    json.dump(M, open(path, 'w'), indent=1)


if __name__ == '__main__':
    main()
