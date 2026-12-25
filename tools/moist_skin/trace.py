"""Where and when the cloth presses: one line for every second of a run, or one line a run with its worst moment (card 415).

    python -m tools.moist_skin.trace bib usual "|friction=0.65" 510003 [--short]
    python -m tools.moist_skin.trace towel:middle usual "|friction=0.65" 510003
"""
import os
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.thick_bodies.run import scene_of                                                              # noqa: E402


def trace(task, body, way, seed, short=False, target=''):
    run, s, p, _ = scene_of(task, target, body, way, seed)
    m, feel, now, log = s.sim.model, s.sim.on_substep, {}, []
    name = np.array([m.body(int(b)).name.split('/')[-1] for b in m.geom_bodyid] + [''])
    human = np.isin(np.arange(m.ngeom + 1), list(s.human.geoms))

    def look():
        feel()
        f = s.forces
        if f is None or s.now < now.get('n', 0.0):
            return
        g = f.geom.max(axis=1, initial=-1)
        who = f.flex & human[g]
        tabs = getattr(s, 'tab_geoms', [])
        if tabs:
            a = np.isin(f.geom, tabs)
            o = np.where(a[:, 0], f.geom[:, 1], f.geom[:, 0])
            k = a.any(axis=1) & human[o]
            g, who = np.where(k, o, g), who | k
        parts = {}
        for i in np.flatnonzero(who):
            parts[name[g[i]]] = parts.get(name[g[i]], 0.0) + float(f.size[i])
        now.update(n=s.now, parts=parts, normal=float(f.normal[who].sum()), t=float(s.sim.data.time), pull=[float(f.grip([e])) for e in s.grips])
    s.sim.on_substep = look

    def watch(q, phase):
        tips = np.array([b.tip() for b in q.bases])
        cover = q.view.look() if hasattr(q, 'view') else (0, 0)
        log.append(dict(now, phase=phase, tips=tips, cover=cover, caught=getattr(q, 'caught', None)))
        now.clear()
    try:
        r = dict(s.run(watch), error='')
        r['target_min'] = r['cover_min']
        end = 'good %d, covered %.2f, cloth %.1f N, neck %.1f, face %.2f, magnet %s' % (run.good(r, force=10.0), r['cover_min'], r['cloth_n'], r.get('neck_n', 0), r.get('face_max', r.get('head_max', 0)), r.get('magnet'))
    except RuntimeError as x:
        end = str(x)

    def line(i, e):
        parts = sorted(e.get('parts', {}).items(), key=lambda kv: -kv[1])
        return '%5.1f s %-9s %5.1f N (normal %.1f) hands x %s y %s z %s pull %s | %s' % (i / 10, e['phase'], e.get('n', 0), e.get('normal', 0), *(np.round(e['tips'][:, k], 2) for k in range(3)), np.round(e.get('pull', [0]), 1), ', '.join('%s %.1f' % kv for kv in parts if kv[1] > 0.3))
    print('== %s %s %s %d %s %s: %s' % (task, body, way, seed, getattr(p, 'posture', getattr(p, 'pose', '')), p.gender, end))
    if short:
        for ph in dict.fromkeys(e['phase'] for e in log):
            i, e = max(((i, e) for i, e in enumerate(log) if e['phase'] == ph), key=lambda x: x[1].get('n', 0))
            print(line(i, e))
    else:
        for i in range(0, len(log), 5):
            i, e = max(((k, log[k]) for k in range(i, min(i + 5, len(log)))), key=lambda x: x[1].get('n', 0))
            print(line(i, e))
    return log


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    for seed in map(int, a[3].split(',')):
        for way in a[2].split(';'):
            trace(a[0].split(':')[0], a[1], way, seed, '--short' in sys.argv, a[0].partition(':')[2])
