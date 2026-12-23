"""Puts the brief on (card 356).

    python -m tools.brief.run --usual                                          # Dot's person, with and without lifting the leg
    python -m tools.brief.run --people 0-39 --ways "fixed;follow" --workers 8 --out rows.csv
    python -m tools.brief.run --summarize rows.csv

'fixed': the numbers of Dot's scene, whoever stands there. 'follow': the same path moved with the measured hips and a brief of the size that
fits. 'taped': the brief of taped.py with a real cut, elastic and tape tabs. 'still' after a bar: the leg is not lifted. Other numbers: 'follow|high=0.02'.
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

FIELDS = ('person', 'gender', 'height', 'thickness', 'lift', 'apart', 'way', 'size', 'good', 'stage', 'why', 'closed', 'kept_s', 'cloth_n', 'tab_n', 'tool_n', 'floor_n', 'lifted_mm', 'centre_z', 'hips_z', 'slid_mm', 'under_mm', 'time', 'seconds', 'error')
HIPS = dict(z=0.850, r=None, half=None)                                 # Dot's person, filled in by ``usual``
SIZES = (0.84, 0.92, 1.0, 1.08, 1.16, 1.24, 1.32)                       # the sizes the brief comes in, times the usual width


def usual():
    if HIPS['r'] is None:
        from tools.brief.scene import Scene
        s = Scene()
        HIPS.update(z=float(s.hips[2]), y=float(s.hips[1]), r=s.hips_r, half=s.hips_half)
    return HIPS


def round_of(r, half):
    return 2 * np.pi * r + 4 * half                                     # the way round a capsule


def put_on(s, d, more, watch=None):
    """The steps, for a scene ``s``. ``d``: how much this person's hips differ from the usual ones: x (half width), y, z, and r (thickness), m."""
    go, pads, off = (lambda *a, **k: s.move(*a, watch=watch, **k)), s.pads, s.offset
    here = lambda: s.d.mocap_pos.copy()                                                                  # noqa: E731
    z, x = 0.96 + d['z'] + more.get('high', 0.0), 0.17 + d['x'] + more.get('wide', 0.0)
    if not go('settle', here(), 1.5):
        return False
    s.taking = True
    ok = go('take', pads() + [0, 0, 0.028], 2.5)
    s.taking = False
    if not ok or not all(s.d.eq_active[s.hold]):
        s.why = getattr(s, 'why', 'a corner was not taken')
        return False
    if not go('lift', here() + [0, 0, 0.23], 1.25) or not go('carry', here() + [0.75, 0, 0], 3.5):
        return False
    t = here() + np.outer([-0.012, -0.012, 0.012, 0.012], [0, 1, 0])
    t[:, 2] = more.get('low', 0.165) + off[:, 2]
    if not go('lower beside the foot', t, 2.75) or not go('leg up', here(), 1.5, leg=(0, 1)):
        return False
    if not go('under the foot', here() + [0.70, 0, 0], 4.5):
        return False
    t = here()
    t[:, 2] = 0.74 + d['z'] + off[:, 2]
    if not go('up between the legs', t, 2.75):
        return False
    t = np.c_[np.array([-1, 1, -1, 1]) * (x + 0.06), np.array([-0.10 - d['r'], -0.10 - d['r'], 0.22 + d['r'], 0.22 + d['r']]) + d['y'], np.full(4, z + 0.025)] + off
    if 'arms' in more:                                                  # the two front corners stay so far (m) from the forearms that hold the bar: lower where they must
        for i in (0, 1):
            while room(s, t[i] - off[i], ('left_forearm', 'right_forearm', 'left_hand', 'right_hand')) < more['arms'] and t[i][2] > z - 0.15:
                t[i][2] -= 0.01
    if not go('unfold', t, 3.5) or not go('leg down', here(), 1.5, leg=(1, 0)):
        return False
    for k, (i, j) in enumerate(((0, 2), (1, 3))):
        t = here()
        t[[i, j]] = np.array([[(-1, 1)[k] * x, 0.016 + d['y'], z], [(-1, 1)[k] * x, 0.030 + d['y'], z]]) + off[[i, j]]
        s.active = k
        ok = go('close %s' % ('right', 'left')[k], t, 5.0)
        s.active = None
        if not ok or not s.d.eq_active[s.latch[k]]:
            s.why = getattr(s, 'why', 'the pads did not meet')
            return False
        if not go('hold', here(), 0.2):
            return False
    s.d.eq_active[s.hold] = False
    if not go('let go', away(s), 1.0):
        return False
    began = s.d.time
    ok = go('stay on', here(), 4.0)
    s.kept_s = s.d.time - began
    return ok


def room(s, p, parts):
    """How far (m) a pad at ``p`` would be from these parts of the person."""
    from assistive_mujoco.envs.human_creation import PREFIX
    m, d, c = s.m, s.d, 9.0
    for g in (m.geom(PREFIX + k).id for k in parts):
        a, v = d.geom_xmat[g].reshape(3, 3)[:, 2], p - d.geom_xpos[g]
        along = np.clip(v @ a, -m.geom_size[g][1], m.geom_size[g][1]) if m.geom_type[g] == 3 else 0.0
        c = min(c, float(np.linalg.norm(v - along * a)) - m.geom_size[g][0] - 0.018)
    return c


def away(s):
    """Each gripper goes back the way that keeps it furthest from the body."""
    from tools.brief.scene import surface
    m, d, now, out = s.m, s.d, s.d.mocap_pos.copy(), []
    other = [surface(m, d, g)[::3] for g in s.human if m.geom_type[g] in (4, 7)] if s.who.get('body') == 'real' else []

    def clear(path):
        c = 9.0
        for g in s.human:
            if m.geom_type[g] in (2, 3):
                a, v = d.geom_xmat[g].reshape(3, 3)[:, 2], path - d.geom_xpos[g]
                along = np.clip(v @ a, -m.geom_size[g][1], m.geom_size[g][1]) if m.geom_type[g] == 3 else np.zeros(len(v))
                c = min(c, float((np.linalg.norm(v - along[:, None] * a, axis=1) - m.geom_size[g][0] - 0.018).min()))
        for p in other:
            c = min(c, float(np.linalg.norm(path[::5, None] - p[None], axis=2).min()) - 0.018)
        return c
    for p in now:
        V = [np.array([np.sign(p[0]) * 0.16, y, z]) for y in (-0.16, -0.10, -0.05, 0, 0.05, 0.10, 0.16) for z in (-0.14, -0.08, -0.03, 0, 0.04, 0.09, 0.14)]
        out.append(p + max(V, key=lambda v: (clear(p + np.linspace(0, 1, 51)[:, None] * v), -np.linalg.norm(v))))
    return np.array(out)


def episode(job, watch=None):
    from tools.brief.scene import BRIEF, NX, NY, Scene, draw
    person, way = job
    t0, (base, *more) = time.time(), way.split('|')
    who = draw(person) if person >= 0 else {}
    row = dict(person=person, way=way, good=0, error='')
    if base == 'taped':
        return taped(row, who, [x for x in more if x], watch, t0)
    try:
        u, still = usual(), 'still' in more
        more = dict((k, float(v)) for k, v in (x.split('=') for x in more if '=' in x))
        s, size = Scene(who, leg=not still), 1.0
        d = dict(x=0.0, y=0.0, z=0.0, r=0.0)
        if base == 'follow':
            need = round_of(s.hips_r, s.hips_half) / round_of(u['r'], u['half']) * more.get('ease', 1.0)
            size = min(SIZES, key=lambda k: abs(k - need))
            if size != 1.0:
                s = Scene(who, dict(BRIEF, front=BRIEF['front'] * size, rear=BRIEF['rear'] * size, length=BRIEF['length'] * (1 + more.get('long', 0.5) * (size - 1))), leg=not still)
            d = dict(x=s.hips_half + s.hips_r - u['half'] - u['r'], y=s.hips[1] - u['y'], z=s.hips[2] - u['z'], r=s.hips_r - u['r'])
        row.update({k: v if isinstance(v, str) else round(v, 3) for k, v in s.who.items()}, size=size)
        s.kept_s = 0.0
        ok = put_on(s, d, more, watch)
        row.update(good=int(ok), stage='' if ok else s.stage, why='' if ok else s.why, closed=int(sum(s.d.eq_active[s.latch])), kept_s=round(s.kept_s, 1), lifted_mm=round(1000 * s.lifted), hips_z=round(float(s.hips[2]), 3),
                   centre_z=round(float(s.d.flexvert_xpos[NY // 2 * NX + NX // 2][2]), 3), time=round(float(s.d.time), 1), **{k + '_n': round(v, 2) for k, v in s.peak.items()})
    except Exception as x:                                                                               # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:120])
    row['seconds'] = round(time.time() - t0)
    return row


def taped(row, who, more, watch, t0):
    """The brief of ``taped.py``: real cut, elastic, tape tabs. Good: on and still on 4 s after the last hand let go, at least 3 of 6 patches at each side, not more than 3 cm lower than when it was let go,
    never above 10 N."""
    from tools.brief.taped import Outline, Taped, feel, put_on as put_taped, size_for
    try:
        if 'real' in more:                                              # the body of card #375
            who = dict(who, body='real')
        still, more = 'still' in more, dict((x.split('=') + [1])[:2] for x in more)
        more = {k: float(v) for k, v in more.items()}
        if who and not more.get('together'):                            # the person is asked to stand with the feet a little apart, 3 to 6 degrees for each leg
            who = dict(who, apart=3 + more.get('wider', 0.0) + 0.6 * who['apart'])
        wrong = np.random.default_rng([356, max(row['person'], 0), 9]).uniform(-1, 1, 3) * more.get('err', 0)      # the robot's measures of this person are off by up to so many m
        s = Taped(who, leg=not still)
        s.wrong, felt = wrong, 0.0
        if 'feel' in more:                                              # the robot touches the person in front and behind before it chooses the brief
            wrong = feel(s, max(row['person'], 0), watch=watch)
            felt = float(s.d.time)
            if wrong is None:
                row.update(good=0, stage='feel', why=getattr(s, 'why', 'nothing felt'), size=0, time=round(felt, 1))
                raise StopIteration
            s.wrong = wrong
        size = size_for(Outline(s, s.hips[2] + wrong[2] + 0.07).long / 2, more.get('room', 0.045))
        s = Taped(who, size, leg=not still, long=more.get('long', 1.6), every=int(more.get('every', 1)), shape=dict(length=more['strip'], straight=0.12 * more['strip'] / 0.72) if 'strip' in more else None)
        s.reach = more.get('reach', s.reach)
        s.wrong = wrong
        row.update({k: v if isinstance(v, str) else round(v, 3) for k, v in s.who.items()}, size=size)
        s.kept_s = 0.0
        ok = put_taped(s, more, watch)
        mid = int(np.argmin(np.linalg.norm(s.flat, axis=1)))
        row.update(good=int(ok), stage='' if ok else s.stage, why='' if ok else s.why, closed='%d+%d' % (s.closed(0), s.closed(1)), slid_mm=round(1000 * getattr(s, 'slid', 0)), under_mm=' '.join('%.0f' % (1000 * x) for x in getattr(s, 'sag', [])), kept_s=round(s.kept_s, 1), lifted_mm=round(1000 * s.lifted), hips_z=round(float(s.hips[2]), 3),
                   centre_z=round(float(s.d.flexvert_xpos[mid][2]), 3), time=round(float(s.d.time) + felt, 1), **{k + '_n': round(v, 2) for k, v in s.peak.items()})
    except StopIteration:
        pass
    except Exception as x:                                                                               # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:120])
    row['seconds'] = round(time.time() - t0)
    return row


def summarize(path):
    from collections import Counter
    with open(path) as f:
        R = list(csv.DictReader(f))
    first = R[0]['way']
    D = {(r['way'], r['person']): int(r['good']) for r in R}
    for w in dict.fromkeys(r['way'] for r in R):
        S = [r for r in R if r['way'] == w]
        P = [r['person'] for r in S if (first, r['person']) in D]
        n = sum(int(r['good']) for r in S)
        print('%s: good %.0f %% (%d of %d); better %d, worse %d than %s; stopped: %s' % (w, 100 * n / len(S), n, len(S), sum(D[w, p] > D[first, p] for p in P), sum(D[w, p] < D[first, p] for p in P), first,
              ', '.join('%s, %s %d' % (*k, v) for k, v in Counter((r['stage'] or r['error'][:40], r['why']) for r in S if not int(r['good'])).most_common())))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--usual', action='store_true')
    a.add_argument('--people')
    a.add_argument('--thick', type=float, default=0.0, help='only people at least this thick, times the usual')
    a.add_argument('--ways', default='fixed;follow')
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    if a.usual:
        for w in ('fixed', 'fixed|still', 'follow'):
            print(episode((-1, w)), flush=True)
        return
    lo, hi = map(int, a.people.split('-'))
    from tools.brief.scene import draw
    jobs = [(p, w) for p in range(lo, hi + 1) if draw(p)['thickness'] >= a.thick for w in a.ways.split(';')]
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=10) as pool:
        w = csv.DictWriter(f, FIELDS, extrasaction='ignore')
        w.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
