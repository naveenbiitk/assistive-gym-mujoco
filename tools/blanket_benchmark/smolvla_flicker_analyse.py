"""Time each grasp toggle of SmolVLA against the cloth's state. Usage: python smolvla_flicker_analyse.py DIR

The grasp is an equality constraint, so the cloth never slips on its own: every toggle is the policy's. For each release it
asks whether the tool was lifted (cloth carried) and what the target exposure did afterwards; for each regrasp, how far the tool
was from the cloth (a far regrasp yanks a vertex to the tool)."""
import json
import sys
from pathlib import Path

import numpy as np

TEACHER_MIN_HOLD = 19     # steps; the shortest hold in the 40 demonstrations is 1.9 s, the median 7.6 s
TEACHER_GAP = 13          # steps; median time between the teacher's two holds


def main(d):
    files = sorted(Path(d).glob('flicker_[0-9]*.json'))
    out, raw = [], []
    for f in files:
        e = json.load(open(f))
        s, res = e['steps'], e['result']
        raw += [x['raw_grasp'] for x in s]
        rel, reg = [], []
        for i in range(1, len(s)):
            a, b = s[i - 1], s[i]
            if a['held_after'] is not None and b['held_after'] is None:            # release
                after = s[min(i + 10, len(s) - 1)]
                rel.append(dict(i=i, tip_z=round(b['tip_z'], 2), chunk=b['chunk_start'], target_drop=round(a['target'] - after['target'], 2),
                                hold_len=i - max((j for j in range(i) if s[j]['held_after'] is None), default=-1) - 1))
            if a['held_after'] is None and b['held_after'] is not None:            # regrasp
                peak = max(x['force'] for x in s[i:i + 10])
                reg.append(dict(i=i, dist=b['cloth_dist'], chunk=b['chunk_start'], force_10=round(peak, 1),
                                gap=i - max((j for j in range(i) if s[j]['held_after'] is not None), default=-1) - 1))
        out.append(dict(seed=res['seed'], target=res['t'], force=res['peak_force_n'], grasps=res['grasps'], releases=rel, regrasps=reg))
    raw = np.array(raw)
    print('%d scenes; raw grasp output: %.1f %% within 0.2 of 0 or 1, %.1f %% within 0.4-0.6' % (
        len(out), 100 * np.mean((np.abs(raw) < 0.2) | (np.abs(raw - 1) < 0.2)), 100 * np.mean(np.abs(raw - 0.5) < 0.1)))
    R = [r for o in out for r in o['releases']]
    G = [g for o in out for g in o['regrasps']]
    print('releases %d: at a chunk boundary %d; hold shorter than the teacher ever holds (< 1.9 s) %d, <= 1 s %d; exposure fell within 1 s after %d; tool z median %.2f'
          % (len(R), sum(r['chunk'] for r in R), sum(r['hold_len'] < TEACHER_MIN_HOLD for r in R), sum(r['hold_len'] <= 10 for r in R),
             sum(r['target_drop'] > 0 for r in R), np.median([r['tip_z'] for r in R]) if R else 0))
    if G:
        dist = np.array([g['dist'] for g in G])
        print('regrasps %d: at a chunk boundary %d; gap shorter than the teacher\'s (< 1.3 s) %d, <= 0.3 s %d; tool-to-cloth distance median %.3f m, > 0.05 m in %d, > 0.10 m in %d; '
              'force > 1 N within 1 s after %d (after far regrasps %d)' % (len(G), sum(g['chunk'] for g in G), sum(g['gap'] < TEACHER_GAP for g in G), sum(g['gap'] <= 3 for g in G),
              np.median(dist), (dist > 0.05).sum(), (dist > 0.10).sum(), sum(g['force_10'] > 1 for g in G),
              sum(g['force_10'] > 1 for g in G if g['dist'] > 0.05)))
    print('per scene: seed target force switches  short-holds far-regrasps')
    for o in sorted(out, key=lambda o: o['grasps']):
        print(' %d %.2f %5.1f %3d  %d %d' % (o['seed'], o['target'], o['force'], o['grasps'], sum(r['hold_len'] < TEACHER_MIN_HOLD for r in o['releases']),
                                            sum(g['dist'] > 0.05 for g in o['regrasps'])))
    (Path(d) / 'flicker_timing.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
