"""The larger blanket over people on their side, with today's cloth contact or one like a measured arm (card 510). Goes on where it stopped.

    export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real ASSISTIVE_CHEST=measured
    python -m tools.larger_blanket.side --jobs jobs.txt --scenes "today:0.01;arm:0.005" --out rows.csv       # jobs: lines "body way person"
    python -m tools.larger_blanket.side --table rows.csv

A scene is contact:step[:net]. The contact is 'today' or a kind of tools/skin_contact/skin.py ('arm', or 'arm, shared' of spots.py), for the person, the mattress keeps its own numbers; the robots do not touch the blanket at all. The net is the cloth's cell in m (0.1).
New columns: ``steady_n``: the largest mean force over 0.1 s; ``over10_s``, ``over15_s``: how long the cloth pressed with so much, over all steps of 0.1 s; ``when``, ``part``, ``spot_n``: phase of the hardest press, the part of the body that got most of it, and the largest force of one contact point; ``head_s``: how long more than
a tenth of the head was covered; ``sink_*``: how deep the cloth was in the person, mm.
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

MORE = ('scene', 'steady_n', 'pull_max', 'over10_s', 'over15_s', 'when', 'part', 'part_n', 'spot_n', 'head_s', 'head_when', 'sink_most_mm', 'sink_by_force_mm')


def prepare(scene_name):
    """Sets contact, step and net for this process; call it before the scene is built."""
    from tools.blanket_cover import scene
    from tools.skin_contact import skin
    from tools.skin_contact.meter import METER, install
    kind, step, *net = scene_name.split(':')
    scene.DT, scene.SUBSTEPS, scene.CELL = float(step), round(0.1 / float(step)), float(net[0]) if net else 0.1
    os.environ[skin.NAME] = '' if kind == 'today' else kind
    install()
    METER.of.clear()                                                     # it knows models by their address, which the next model may get again
    METER.clear()
    return METER


def parts(c):
    """The cloth's force on every part of the body now, N, and the largest of one contact."""
    f, m = c.forces, c.sim.model
    k = np.flatnonzero(f.flex)
    g = f.geom[k].max(axis=1, initial=-1) if len(k) else np.zeros(0, int)
    ok = np.isin(g, list(c.human.geoms))
    out = {}
    for i, q in zip(k[ok], g[ok]):
        name = m.body(int(m.geom_bodyid[q])).name.split('/')[-1]
        out[name] = out.get(name, 0.0) + float(f.size[i])
    return out, float(f.size[k[ok]].max(initial=0.0))


def episode(job):
    body, way, seed, name = job
    meter = prepare(name)
    from tools.larger_blanket import run
    seen, t = dict(over10=0, over15=0, peak=0.0, head=0, head_max=0.0, i=0, steady=0.0, pull=0.0), time.time()
    inner = run.thick.episode

    def with_more(j, watch):
        def also(c, phase):
            watch(c, phase)
            seen['c'] = c
            seen['over10'] += c.now > 10
            seen['over15'] += c.now > 15
            seen['pull'] = max(seen['pull'], c.pull)
            head = c.area.look(head_only=True)[1]
            seen['head'] += head > 0.1
            if head > seen['head_max']:
                seen.update(head_max=head, head_when=phase)
        return inner(j, also)

    from tools.blanket_cover.scene import Cover
    feel, init = Cover._feel, Cover.__init__

    def inits(self, *a, **k):
        init(self, *a, **k)
        if not name.startswith('today'):                                 # the harder contact needs up to 120 rounds of the solver; MuJoCo's 100 were not enough in 1 of 140 steps
            self.sim.model.opt.iterations = 400

    def feels(self):
        feel(self)
        n = len(ring)
        ring[seen['i'] % n] = self.now
        seen['i'] += 1
        seen['steady'] = max(seen['steady'], float(ring.mean()))
        if self.now > seen['peak']:
            seen['peak'] = self.now
            p, spot = parts(self)
            q = max(p, key=p.get)
            seen.update(part=q, part_n=p[q], spot=spot, at=self.sim.data.time)
    ring = np.zeros(round(0.1 / float(name.split(':')[1])))
    run.thick.episode, Cover._feel, Cover.__init__ = with_more, feels, inits
    try:
        r = run.episode((body, way, seed))
    finally:
        run.thick.episode, Cover._feel, Cover.__init__ = inner, feel, init
    r.update(scene=name, steady_n=seen['steady'], pull_max=seen['pull'], over10_s=seen['over10'] / 10, over15_s=seen['over15'] / 10, when=seen.get('at', ''), part=seen.get('part', ''), part_n=seen.get('part_n', ''), spot_n=seen.get('spot', ''), head_s=seen['head'] / 10, head_when=seen.get('head_when', ''), seconds=round(time.time() - t),
             **{k: v for k, v in meter.row().items() if k.startswith('sink')})
    return {k: round(float(v), 4) if isinstance(v, (float, np.floating)) else v for k, v in r.items()}


def fields():
    from tools.larger_blanket.run import FIELDS
    return (*FIELDS, *MORE)


def table(path, by=('scene', 'way', 'body')):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    n = lambda r, k: float(r[k] or 0)                                                                    # noqa: E731
    for key in sorted({tuple(r[k] for k in by) for r in rows}):
        v = [r for r in rows if tuple(r[k] for k in by) == key]
        print('%-60s %4d runs | good %d, 15 N %d | face miss %d, after %d, over a tenth %d | cloth middle %.1f, over 10: %d, over 15: %d, most %.1f | covered < 90 %%: %d | stopped %d | sink by force %.1f, most %.0f mm | %.0f s a run' % (
            ' '.join(key), len(v), sum(int(r['good']) for r in v), sum(int(r['good15']) for r in v), sum('face' in r['why'] for r in v), sum(n(r, 'face_after') > .02 for r in v), sum(n(r, 'face') > .1 for r in v),
            np.median([n(r, 'peak_n') for r in v]), sum(n(r, 'peak_n') > 10 for r in v), sum(n(r, 'peak_n') > 15 for r in v), max(n(r, 'peak_n') for r in v), sum(not r['error'] and n(r, 'share') < .9 for r in v), sum(bool(r['error']) for r in v),
            np.median([n(r, 'sink_by_force_mm') for r in v]), max(n(r, 'sink_most_mm') for r in v), np.median([n(r, 'seconds') for r in v])))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--jobs', help='a file of lines: body way person')
    a.add_argument('--scenes', default='today:0.01')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--table')
    a = a.parse_args()
    if a.table:
        return table(a.table)
    from tools.larger_blanket.run import LOCKED, NEW_530
    with open(a.jobs) as f:
        lines = [x.split(' ') for x in f.read().splitlines() if x]
    jobs = [(b, w, int(p), s) for b, w, p in lines for s in a.scenes.split(';')]
    assert not {j[2] for j in jobs} & {*LOCKED, *NEW_530}, 'locked, or new people for the one test'
    assert os.environ.get('ASSISTIVE_BODY') == 'real' and os.environ.get('ASSISTIVE_FRICTION') == 'true' and os.environ.get('ASSISTIVE_CHEST') == 'measured'
    done, new = set(), not os.path.exists(a.out)
    if not new:
        with open(a.out) as f:
            done = {(r['body'], r['way'], int(r['person']), r['scene']) for r in csv.DictReader(f)}
    jobs = [j for j in dict.fromkeys(jobs) if j not in done]
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.DictWriter(f, fields(), restval='', extrasaction='ignore')
        if new:
            w.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            w.writerow(r)
            f.flush()
    table(a.out)


if __name__ == '__main__':
    main()
