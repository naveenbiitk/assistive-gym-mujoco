"""What the look ahead sees from every starting posture of a list of scenes: the smallest room up to steps 140, 150, 160 and 175 and how far the hand
falls behind its path, with the person at the believed place, 2 cm to each of six sides of it, and at the true place (card 363).

    python -m tools.dressing_path.look_features results/worst_scenes_long.csv out.csv
"""
import csv, os, sys
os.environ['OMP_NUM_THREADS'] = '1'
import numpy as np                                                                                       # noqa: E402
from tools.tuned_script import run as S
from tools.dressing_path import starts as T
N = 'hand|thread=0.08|look=12|by_length=2|whole=1|go_on=0.01|share=0.3'; CUT = (140, 150, 160, 175)
PLACES = np.concatenate([np.eye(3), -np.eye(3)])
def line(u, q, p, wrong):
    a = T.Ahead(u, q); t = S.teacher_with(a, S.HAND, N, p); a.share = .3; t.whole = t.go_on = 0; a.wrong = wrong(np.broadcast_to(t.wrong, (3, 3))[0]); a.now(); c, h, mv = [], [], t._move
    t._move = lambda err, d: (h.append(float(np.linalg.norm(err))), mv(err, d))[1]
    for k in range(175):
        a.go(t.action())
        if k % 3 == 0: c.append(a.clear())
    c, h = np.array(c), np.array(h + [0.0] * (175 - len(h)))
    return [c[:n // 3].min() for n in CUT] + [h[60:n].max() for n in CUT]
W = csv.writer(open(sys.argv[2], 'w', newline=''))
W.writerow(['robot', 'cond', 'person', 'start', 'place'] + ['room%d' % n for n in CUT] + ['behind%d' % n for n in CUT])
for r in csv.DictReader(open(sys.argv[1])):
    p = int(r['person']); u = S.env_of(r['robot'], r['cond']).unwrapped; T.other_start(u, p, 0, range(1, 13))
    try: u.reset(seed=p)
    except Exception as e: print(p, e); continue
    for k, q in sorted(u.starts.items()):
        for n, f in [('guess', lambda w: w), *(('six%d' % i, lambda w, o=o: w + o * S.WRONG) for i, o in enumerate(PLACES)), ('true', lambda w: 0 * w)]:
            W.writerow([r['robot'], r['cond'], p, k, n] + ['%.4f' % x for x in line(u, q, p, f)])
    print(p, flush=True)
