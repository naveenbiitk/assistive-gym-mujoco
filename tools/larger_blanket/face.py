"""When and how the blanket's front edge gets onto the face: every control step of one run, or one line a run (card 450).

    export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real ASSISTIVE_CHEST=measured
    python -m tools.larger_blanket.face real "|moist|softer|bath70" 587003,587012 [--short]

gap: from the front edge to the chin over the head's whole width, m, negative past it, with the camera's error left out; head: covered share of it; ahead: how far the edge's middle hangs before (+) or behind the line between the hands.
"""
import multiprocessing as mp
import os
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.larger_blanket.run import full                                                                # noqa: E402
from tools.thick_bodies.run import scene_of                                                              # noqa: E402


def trace(job):
    body, way, seed = job
    run, s, p, _ = scene_of('blanket', '', body, full(way), seed)
    log = []

    def watch(c, phase):
        a = c.area
        V = c.sim.data.flexvert_xpos[c.ny - 1::c.ny]
        k = np.argsort(V[:, 0])
        edge = np.interp(a.chin_x, V[k, 0], V[k, 1])
        tips = np.array([b.tip() for b in c.bases])
        held = c.sim.data.flexvert_xpos[c.corners]
        x = float(np.clip(a.chin_x.mean(), held[:, 0].min(), held[:, 0].max()))
        o = np.argsort(held[:, 0])
        line = float(np.interp(x, held[o, 0], held[o, 1]))
        log.append(dict(phase=phase, gap=float((a.chin - edge).min()), head=a.look(head_only=True)[1], y=float(tips[:, 1].mean()), z=float(tips[:, 2].mean()), ahead=float(np.interp(x, V[k, 0], V[k, 1])) - line,
                        z_edge=float(np.interp(x, V[k, 0], V[k, 2])), pull=float(c.pull), n=float(c.now)))
    try:
        r = dict(s.run(watch), error='')
        end = 'good %d, covered %.3f, cloth %.1f N, face on the way %.3f, after %.3f' % (run.good(r, force=10.0), r['cover_min'], r['cloth_n'], r['head_max'], r['head_after'])
    except RuntimeError as x:
        end = str(x)
    return body, way, seed, p.pose, p.gender, end, log, dict(chin=float(s.area.chin.min()), head_y=s.area.head_y, eye=float(s.eye[1]), off=float(s.off[1]), low=float(s.low))


def show(t, short):
    body, way, seed, pose, gender, end, log, at = t
    print('== %s %s %d %s %s: %s | %s' % (body, way, seed, pose, gender, end, ', '.join('%s %.3f' % kv for kv in at.items())))
    line = lambda i, e: '%5.1f s %-8s gap %+.3f head %.3f | hands y %+.3f z %.3f | edge %+.3f before them, z %.3f | pull %.1f N, on the person %.1f N' % (       # noqa: E731
        i / 10, e['phase'], e['gap'], e['head'], e['y'], e['z'], e['ahead'], e['z_edge'], e['pull'], e['n'])
    last = {ph: max(i for i, e in enumerate(log) if e['phase'] == ph) for ph in dict.fromkeys(e['phase'] for e in log)}
    begin = last.get('carry', 0) - 6
    for i, e in enumerate(log):
        if i in last.values() or not short and i >= begin and i % 2 == 0:
            print(line(i, e))


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    from tools.blanket_cover.run import people_of
    jobs = [(b, w, p) for p in people_of(a[2]) for b in a[0].split(';') for w in a[1].split(';')]
    with mp.get_context('spawn').Pool(4) as pool:
        for t in pool.imap(trace, jobs):
            show(t, '--short' in sys.argv)
            sys.stdout.flush()
