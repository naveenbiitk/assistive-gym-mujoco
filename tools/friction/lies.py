"""How far does a towel creep that nobody touches? It is laid, the robots let go and stand still for 20 s. One line per person, body part and setting."""
import sys, os, multiprocessing as mp, numpy as np
sys.path.insert(0, os.getcwd())
NAMES = dict(noslip='noslip_iterations', cone='cone', impratio='impratio')
def one(job):
    from tools.towel.cycle import Cycle, Moves
    from tools.towel.scene import Lay, Way
    seed, target, setting = job
    c = Cycle(seed, target, Way(), Moves(noslip=0)); c.watch = None; o = c.sim.model.opt
    for s in filter(None, setting.split(',')):
        n, v = s.split('='); setattr(o, NAMES[n], float(v) if n == 'impratio' else int(v))
    try:
        Lay.run(c)
        c.wait(3.0, 'x'); a = c.towel().copy(); c.wait(20.0, 'x'); b = c.towel()
        return seed, target, setting, 1000*float(np.linalg.norm(b - a, axis=2).mean()), 1000*float(np.linalg.norm(b - a, axis=2).max())
    except Exception as x: return seed, target, setting, float('nan'), str(x)[:80]
if __name__ == '__main__':
    jobs = [(p, t, s) for p, t in ((5000,'chest'),(5001,'middle'),(5002,'lower legs'),(5003,'middle'),(5004,'lower legs'),(5005,'chest')) for s in ('','noslip=10','cone=1','cone=1,impratio=10','cone=1,impratio=100')]
    with mp.get_context('spawn').Pool(8) as pool: R = list(pool.imap_unordered(one, jobs))
    for s in dict.fromkeys(j[2] for j in jobs): print('%-22s mean way of the towel, mm:' % (s or 'as before'), ' '.join('%5.0f' % r[3] for r in sorted(R) if r[2] == s), [r[4] for r in R if r[2]==s and isinstance(r[4], str)], flush=True)
