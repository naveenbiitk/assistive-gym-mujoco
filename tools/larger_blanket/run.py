"""The blanket on bodies of real US sizes, with what stays bare and why (card 429). Goes on where it stopped.

    export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real
    python -m tools.larger_blanket.run --people 541100-541169 --bodies real --ways "|moist|softer;ideal|moist|softer" --out rows.csv
    python -m tools.larger_blanket.run --summarize rows.csv

Bodies and ways are those of tools/thick_bodies/run.py, and a way may name a blanket of ``SIZES`` ('|moist|softer|bath70') and card 450's path, 'stays' ('|moist|softer|bath70|stays'). New columns: what is bare at the end, as shares of the body: ``above`` lies on the head's side of the blanket's front edge,
``beside`` lies beside it; ``gap_go`` and ``gap_end``: from the front edge to the chin when the hands let go and at the end, m; ``off_middle``: the blanket's middle from the body's middle, m.
Card 450: ``gap_least``: the smallest gap in the whole run, without the camera's error; ``over_chin``: how far the hands were past the chin, m; ``chest``: ASSISTIVE_CHEST, 'measured' is the real-size body repaired in card 453.
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.blanket_cover.run import people_of                                                            # noqa: E402
from tools.thick_bodies import run as thick                                                              # noqa: E402

MORE = ('above', 'beside', 'gap_go', 'gap_end', 'off_middle', 'bare_chest', 'bare_arms', 'bare_middle', 'bare_shins', 'bare_feet',
        'gap_least', 'over_chin', 'chest', 'acted')                         # card 450; ``acted``: its path did something the old one would not (card 493)
FIELDS = tuple(f for f in thick.FIELDS if f not in ('task', 'target', 'neck_n', 'magnet')) + MORE
# Real hospital blankets, to the next 10 cm of the cloth's net; ``inset``: how far inside its corners the hands hold the front edge. Products and sources: RESULTS.md
SIZES = {'bath90': 'width=2.3|length=2.3|inset=0.6|density=0.195',       # cotton bath blanket 90 x 90 inches, 2.25 lb
         'bath70': 'width=1.8|length=2.3|inset=0.4|density=0.195',       # bath blanket 70 x 90 inches, 1.75 lb, held 1.0 m apart
         'bath3': 'width=1.8|length=2.3|inset=0.3|density=0.195',        # the same, held 1.2 m apart
         'thermal66': 'width=1.7|length=2.3|inset=0.3|density=0.296',    # cotton thermal blanket 66 x 90 inches, 2.5 lb
         'thermal74': 'width=1.9|length=2.5|inset=0.3|density=0.333',    # cotton thermal blanket 74 x 100 inches, 3.5 lb
         'old light': 'density=0.195'}                                   # today's 1.3 x 1.8 m, as light as the bath blankets
# Card 450, the edge stays off the face: over a person on the back the hands stop where cloth that comes free would not swing onto the face, and when they feel that it is caught; where the edge comes too near to the chin they go back until it does not
# (``springs`` and ``retreat`` in tools/blanket_cover/scene.py)
STAYS = 'springs=True|retreat=0.2'
# Card 510, people on the side: the bed goes down further, so that the cloth passes over arm, hip and foot in place of hooking on them, and the hands stop earlier the harder caught cloth pulls
LOWER = 'bed_side=0.2|tug=(2.5,0.04,0.1)'
NEW = (*range(610000, 610500),)                                         # card 450's, for its one test; 587000 to 587099 and 587200 to 587279 were card 429's and are used now
NEW_510 = range(750000, 760000)                                         # card 510's (tools/larger_blanket/side_test.py); 750000 to 751467 are used now
NEW_530 = range(780000, 790000)                                         # card 530's, for its one test (the same file)
NEW_493 = range(730000, 740000)                                         # card 493's, for its one test (tools/larger_blanket/face_test.py)
LOCKED = (*range(500000, 500300), *range(620000, 620300))


def full(way):
    """The way with the blankets' names spelled out."""
    return '|'.join({**SIZES, 'stays': STAYS, 'lower': LOWER}.get(w, w) for w in way.split('|'))


def episode(job):
    body, way, seed = job
    text, seen = full(way), {}

    def watch(c, phase):
        seen['cover'] = c
        seen['least'] = min(seen.get('least', 9.0), c.gap() - float(c.eye[1]))
        seen['over'] = max(seen.get('over', -9.0), max(b.tip()[1] for b in c.bases) - float(c.area.chin.min()))
        if phase != 'let go':
            seen['gap'] = c.gap()

    r = thick.episode(('blanket', '', body, text, seed), watch)
    r.update(way=way, chest=os.environ.get('ASSISTIVE_CHEST', 'trunk'), gap_least=seen.get('least', ''), over_chin=seen.get('over', ''))
    c = seen.get('cover')
    r['acted'] = int(c.acted) if c is not None else 1
    if c is not None and not r['error']:
        a, V = c.area, c.sim.data.flexvert_xpos[c.ny - 1::c.ny]
        k = np.argsort(V[:, 0])
        bare = a.body & ~a.last
        above = a.y[None, :] > np.interp(a.x, V[k, 0], V[k, 1])[:, None]
        n = a.body.sum()
        r.update(above=(bare & above).sum() / n, beside=(bare & ~above).sum() / n, gap_go=seen['gap'], gap_end=c.gap(), off_middle=float(c.sim.data.flexvert_xpos[:, 0].mean()) - a.middle, **a.bare())
    return {k: round(float(v), 4) if isinstance(v, (float, np.floating)) else v for k, v in r.items() if k in FIELDS}


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for body in dict.fromkeys(r['body'] for r in rows):
        for way in dict.fromkeys(r['way'] for r in rows if r['body'] == body):
            v = [r for r in rows if (r['body'], r['way']) == (body, way)]
            z = [r for r in v if not r['error']]
            f = lambda k, q=z: np.array([float(r[k] or 0) for r in q] or [0.0])                          # noqa: E731
            waist = [[int(r['good']) for r in v if lo <= float(r['waist_cm'] or 0) < hi] for lo, hi in ((0, 95), (95, 110), (110, 999))]
            why = {}
            for r in v:
                for w in r['why'].split(', '):
                    why[w] = why.get(w, 0) + 1
            why.pop('', 0)
            print('%-6s %-70s 10 N %3.0f %% (%d of %d), 15 N %d | waist under 95, to 110, over: %s | cloth middle %.1f, most %.1f, at rest %.1f N, robot most %.0f | bare: above %.1f, beside %.1f %% | gap %.0f -> %.0f mm | %s' % (
                body, way, 100 * np.mean([int(r['good']) for r in v]), sum(int(r['good']) for r in v), len(v), sum(int(r['good15']) for r in v), ', '.join('%d/%d' % (sum(w), len(w)) for w in waist), np.median(f('peak_n')), f('peak_n', v).max(), np.median(f('rest_n')),
                f('robot_person_n', v).max(), 100 * f('above').mean(), 100 * f('beside').mean(), 1000 * f('gap_go').mean(), 1000 * f('gap_end').mean(), ', '.join('%s %d' % x for x in why.items())))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--people')
    a.add_argument('--bodies', default='real')
    a.add_argument('--ways', default='|moist|softer')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--test', action='store_true', help='the one test: only this may run people 610000 to 610499')
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    people = people_of(a.people)
    assert not set(people) & set(LOCKED), 'locked for the final test'
    assert a.test or not set(people) & set(NEW), 'new people are for the one test'
    assert not set(people) & {*NEW_493, *NEW_530}, 'only tools/larger_blanket/face_test.py and side_test.py run these'
    assert os.environ.get('ASSISTIVE_BODY') == 'real' and os.environ.get('ASSISTIVE_FRICTION') == 'true'
    done, new = set(), not os.path.exists(a.out)
    if not new:
        with open(a.out) as f:
            done = {(r['body'], r['way'], int(r['person'])) for r in csv.DictReader(f)}
    jobs = [j for p in people for b in a.bodies.split(';') for w in a.ways.split(';') for j in [(b, w, p)] if j not in done]
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        if new:
            w.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            w.writerow(r)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
