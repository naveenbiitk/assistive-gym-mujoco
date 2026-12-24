"""Puts the towel under the ankle of many people.

    python run.py --usual                                                       # Dot's person
    python run.py --people 0-59 --ways "fixed;ours;stretch" --workers 4 --out rows.csv
    python run.py --summarize rows.csv

Four ideal hands: 'fixed', the numbers of Dot's scene, whoever lies there; 'look', the same path, but moved to where this person's foot is; 'ours', see ``ours`` below.
'stretch': a Stretch robot with a thin smooth tray (``tray.py``); 'tray': the same tray with no robot. After a bar: 'wrong=0.03', the legs seem to be 3 cm from the real
place (another direction for each person); 'lift=0.03', the foot comes up only 3 cm; 'still=1', it is not lifted; 'smooth=0.35', friction of the tray; 'early=1', the leg
rests with its whole weight before the tray is out.
Card 372 (../PLAN.md): 'rules=1', friction and counting as in our cloth tasks, no run is stopped for a force; 'touchy=1', the robot looks whether the leg is high enough, feels when the
towel is held back, and goes out again.
"""
import argparse
import csv
import multiprocessing as mp
import os
import sys
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np                                                                                       # noqa: E402

FIELDS = ('person', 'way', 'group', 'gender', 'height', 'thickness', 'lift', 'shake', 'tired', 'good', 'placed', 'stage', 'why', 'edge_mm', 'on_towel_n', 'on_bed_n', 'towel_n', 'tool_n', 'floor_n', 'person_n', 'good15', 'at_peak', 'touch', 'over_s', 'drag_n', 'tries', 'seen_up_mm', 'short_mm', 'shift_mm', 'lifted_mm', 'up_s', 'moved_mm', 'time', 'seconds', 'error')
DOT_FOOT = np.array([-0.2416, -0.8966])                                  # where the foot of Dot's person is
DOT_TOWEL = np.array([-0.242, -0.876])                                   # and where the towel goes for it


def take(s, watch):
    if not s.move('settle', 1.0, watch=watch):
        return False
    s.taking = True
    ok = s.move('take', 2.0, s.d.geom_xpos[s.pad] + [0, 0, 0.020], watch=watch)
    s.taking = False
    if ok and not s.d.eq_active[s.hold].all():
        s.why, ok = 'a corner was not taken', False
    return ok


def dots(s, at, still, watch):
    """The steps and times of Dot's script, with the towel's middle going to ``at``."""
    from scene import BED, THICK, TOWEL_AT
    here = lambda **k: s.d.mocap_pos.copy()                                                              # noqa: E731
    if not take(s, watch) or not s.move('lift', 1.3, here() + [0, 0, 0.08], watch=watch) or not s.move('leg up', 1.8, leg=None if still else s.raised, watch=watch):
        return False
    t = here()
    t[:, 2] = 0.766 + s.anchor[:, 2]
    if not s.move('down to the leg', 1.0, t, watch=watch) or not s.move('under the leg', 3.2, t + [*(at - TOWEL_AT), 0], watch=watch):
        return False
    t = here()
    t[:, 2] = BED + THICK + 0.004 + s.anchor[:, 2]
    if not s.move('put down', 1.1, t, watch=watch):
        return False
    s.d.eq_active[s.hold] = False
    t = here()
    t[:, 1] += np.sign(t[:, 1] - at[1]) * 0.13
    return s.move('hands away', 1.2, t, watch=watch)


def ours(s, off, more, still, watch):
    """The towel waits low beside the leg before the person has to lift it. The hands turn and hold the corners from the side, so that nothing is higher than the
    towel itself. Then: leg up, towel in, let go, hands out from under the leg, leg down. The towel's middle goes to where the heel lies (``Scene.aim``; ``aim=0``: to the middle of
    the foot, 2 cm towards the knee, as in Dot's script). ``off``: by how much the hands are wrong about the leg's place."""
    from scene import BED, LENGTH, OUT, PAD, THICK, TOOL, TOWEL_AT, WIDTH
    if not take(s, watch) or not s.move('lift', 1.0, s.d.mocap_pos + [0, 0, 0.08], watch=watch):
        return False
    low, grip = BED + THICK + 0.004, TOOL + PAD - 0.001
    corner = np.array([[-WIDTH / 2, -LENGTH / 2], [WIDTH / 2, -LENGTH / 2], [-WIDTH / 2, LENGTH / 2], [WIDTH / 2, LENGTH / 2]])
    at = s.aim(off, knee=more.get('knee', 0.0)) if more.get('aim', 1) else s.foot0[:2] + [0, 0.02] + off

    def hands(middle, z):
        return np.c_[middle + corner + np.c_[np.zeros(4), OUT * grip], np.full(4, z)]
    reach = LENGTH / 2 + grip + TOOL
    if more.get('aim', 1):                                               # beside the leg, that far from its side
        wait = np.array([s.side((at[1] - reach, at[1] + reach)) + off[0] - more.get('gap', 0.05) - TOOL - WIDTH / 2, at[1]])
    else:
        wait = np.array([at[0] - WIDTH / 2 - 0.03 - s.m.geom_size[s.foot_g][0] - 0.04, at[1]])
    if not s.move('turn the hands', 1.0, hands(TOWEL_AT, s.d.mocap_pos[:, 2].mean()), turn=(0, 1), watch=watch):
        return False
    if not s.move('over the bed', 2.0, hands(wait, BED + 0.09), watch=watch) or not s.move('low beside the leg', 1.0, hands(wait, low), watch=watch):
        return False
    if not s.move('leg up', 1.8, leg=None if still else s.raised, watch=watch) or not s.move('under the leg', max(1.8, (at[0] - wait[0]) / 0.105), hands(at, low), watch=watch):
        return False
    s.d.eq_active[s.hold] = False
    t = hands(at, low)
    t[:, 1] += OUT * 0.03
    if not s.move('let go', 0.4, t, watch=watch):
        return False
    t[:, 0] = at[0] - 0.22 + np.array([0, 0.03, 0, 0.03])
    return s.move('hands out', 1.0, t, watch=watch)


def leg_down(s, still, watch, down=False):
    """The leg comes down, then its muscles let go and it rests with its weight for four seconds."""
    s.resting = True                                                       # from here on the leg may press on the towel
    if not down and not s.move('leg down', 1.8, leg=None if still else s.down, watch=watch):
        return None
    if s.muscle == 1:
        s.steady()
    if not s.move('leg rests', 1.0, relax=(s.muscle, 0), watch=watch):
        return None
    s.move('leg rests', 1.0, watch=watch)
    V, seen = s.d.flexvert_xpos.copy(), []
    for _ in range(8):
        if not s.move('stays', 0.5, watch=watch):
            return None
        seen.append(s.rests())
    return dict(on_towel=min(x['on_towel'] for x in seen), on_bed=max(x['on_bed'] for x in seen), edge=min(x['edge'] for x in seen), moved=float(np.linalg.norm(s.d.flexvert_xpos - V, axis=1).max()))


def good(e):
    """Heel and ankle rest on the towel and not on the mattress, all four seconds, with the middle of the weight at least 3 cm from every edge."""
    return e is not None and e['on_towel'] > 1 and e['on_bed'] < 0.5 and e['edge'] >= 0.03


def episode(job, watch=None):
    from scene import Scene, draw
    person, way = job
    t0, (base, *more) = time.time(), way.split('|')
    more, row = {k: float(v) for k, v in (x.split('=') for x in more)}, dict(person=person, way=way, good=0, error='')
    try:
        from tray import StretchTray, Tray, place
        s = dict(tray=Tray, stretch=StretchTray).get(base, Scene)({**(draw(person) if person >= 0 else {}), **{k: more[k] for k in ('lift', 'aside', 'rules', 'skin', 'mattress') if k in more}})
        still, a = bool(more.get('still')), np.random.default_rng([92, person + 1]).uniform(0, 2 * np.pi)
        off = more.get('wrong', 0.0) * np.array([np.cos(a), np.sin(a)])
        if base in ('tray', 'stretch'):
            ok = place(s, off, more, still, watch)
        else:
            ok = ours(s, off, more, still, watch) if base == 'ours' else dots(s, DOT_TOWEL if base == 'fixed' else s.foot0[:2] + off + DOT_TOWEL - DOT_FOOT, still, watch)
        row['placed'] = int(ok)
        e = leg_down(s, still, watch, down=base in ('tray', 'stretch')) if ok else None
        w = s.who
        row.update({k: w[k] if isinstance(w[k], str) else round(w[k], 4) for k in ('group', 'gender', 'height', 'thickness', 'lift', 'shake', 'tired')}, good=int(good(e)))
        if e is None:
            row.update(stage=s.stage, why=s.why)
        else:
            row.update(edge_mm=round(1000 * e['edge']), on_towel_n=round(e['on_towel'], 1), on_bed_n=round(e['on_bed'], 1), moved_mm=round(1000 * e['moved'], 1))
            if not row['good']:
                row.update(stage='end', why='the ankle is not on the towel' if e['on_towel'] <= 1 else 'the heel lies on the mattress' if e['on_bed'] >= 0.5 else 'less than 3 cm from an edge')
        if w['rules']:                                                   # the counting rule of our cloth tasks: at the end all is as it should be, and the highest force of the whole run
            end = good(e)
            row.update(good=int(end and s.peak['person'] <= 10), good15=int(end and s.peak['person'] <= 15), at_peak=s.at_peak[0], touch=s.at_peak[1], over_s=round(s.over, 2), drag_n=round(s.drag, 2),
                       tries=getattr(s, 'tries', 1), short_mm=round(1000 * getattr(s, 'short', 0)), seen_up_mm=round(1000 * getattr(s, 'seen_up', 0)), shift_mm=round(1000 * s.shift))
            if end and not row['good']:
                row.update(stage=s.at_peak[0], why='over 10 N')
        row.update({k + '_n': round(v, 2) for k, v in s.peak.items()}, lifted_mm=round(1000 * s.lifted), up_s=round(s.up_time, 1), time=round(float(s.d.time), 1))
    except Exception as x:                                                                               # noqa: BLE001
        row['error'] = '%s: %s' % (type(x).__name__, str(x)[:150])
    row['seconds'] = round(time.time() - t0, 1)
    return row


def summarize(path):
    from collections import Counter
    with open(path) as f:
        R = list(csv.DictReader(f))
    first = R[0]['way'] if not any(r['way'] == 'fixed' for r in R) else 'fixed'
    D = {(r['way'], r['person']): int(r['good']) for r in R}
    for w in sorted({r['way'] for r in R}, key=lambda w: (w != first, w)):
        S = [r for r in R if r['way'] == w]
        n, P = sum(int(r['good']) for r in S), [r['person'] for r in S if (first, r['person']) in D]
        print('%s: good %.0f %% (%d of %d); better %d, worse %d than %s; errors %d' % (w, 100 * n / len(S), n, len(S), sum(D[w, p] > D[first, p] for p in P), sum(D[w, p] < D[first, p] for p in P), first, sum(bool(r['error']) for r in S)))
        for key, bins in (('group', None), ('gender', None), ('height', (0.967, 1.033)), ('thickness', (0.983, 1.117))):
            G = Counter(), Counter()
            for r in S:
                if not r[key]:
                    continue
                b = r[key] if bins is None else ['low', 'middle', 'high'][int(np.digitize(float(r[key]), bins))]
                G[0][b] += int(r['good'])
                G[1][b] += 1
            print('   %-9s' % key, ', '.join('%s %.0f %% (%d of %d)' % (b, 100 * G[0][b] / G[1][b], G[0][b], G[1][b]) for b in sorted(G[1])))
        u = [float(r['up_s']) for r in S if r['edge_mm'] != '']
        print('   leg held up: median %.1f s; not good: %s' % (np.median(u) if u else -1, ', '.join('%s, %s %d' % (*k, v) for k, v in Counter((r['stage'] or r['error'][:60], r['why']) for r in S if not int(r['good'])).most_common())))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--usual', action='store_true')
    a.add_argument('--people')
    a.add_argument('--ways', default='fixed;look;ours')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    if a.usual:
        for w in a.ways.split(';'):
            print({k: v for k, v in episode((-1, w)).items() if v != ''}, flush=True)
        return
    people = [int(x) for x in a.people.split(',')] if ',' in a.people else list(range(int(a.people.split('-')[0]), int(a.people.split('-')[-1]) + 1))
    done = set()
    if os.path.exists(a.out):                                              # go on where it stopped
        with open(a.out) as f:
            done = {(int(r['person']), r['way']) for r in csv.DictReader(f)}
    jobs = [j for j in ((p, w) for p in people for w in a.ways.split(';')) if j not in done]
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.DictWriter(f, FIELDS)
        if not done:
            w.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
