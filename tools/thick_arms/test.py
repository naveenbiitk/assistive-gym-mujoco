"""The one test of card 411 (PLAN.md). Goes on where it stopped; never run people again who have a row.

    python -m tools.thick_arms.test sleeve 541000-541099 rows.csv [minutes]       # ASSISTIVE_BODY=tubes
    python -m tools.thick_arms.test blanket 541100-541169 rows.csv [minutes]      # ASSISTIVE_BODY=real
"""
import csv
import multiprocessing as mp
import os
import sys
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

THICK = ('1.3 times thicker', '1.6 times thicker')
ARMS = {'sleeve': [(g, w) for g in THICK for w in ('before', 'after', 'ideal')] + [('usual', 'after')],
        'blanket': [(g, w) for g in ('usual', *THICK) for w in ('0.32', '0.20')] + [(THICK[1], w) for w in ('ideal 0.32', 'ideal 0.20')]}
FIELDS = ('task', 'group', 'way', 'person', 'good', 'good20', 'share', 'peak_n', 'cloth_n', 'robot_n', 'rest_n', 'robot', 'pose', 'gender', 'size_mm', 'why', 'steps', 'at', 'seconds', 'error')


def sleeve(group, way, person):
    if way == 'ideal':
        from tools.thick_arms import ideal, why
        why.with_rule('repaired')
        r = ideal.episode((group, 'script|longer=100|wrong=0.02', person))
        return dict(r, cloth_n=r.get('peak_n', ''), robot=person % 5)
    from tools.other_people import run as R
    from tools.thick_arms import why
    why.with_rule('as it is' if way == 'before' else 'repaired')
    return R.episode(('sleeve on', group, person, ''))


def blanket(group, way, person):
    from tools.thick_arms import blanket as B
    who = 'ideal' if way.startswith('ideal') else ''
    r = B.episode((group, '%s|density=%s' % (who, way.split()[-1]), person))
    return dict(r, share=r.get('cover_min', ''), peak_n=r.get('cloth_n', ''), robot_n=r.get('robot_person_n', ''), rest_n=r.get('cloth_rest_n', ''), size_mm=round(1000 * float(r['radius'])) if r.get('radius') else '')


def several(jobs):
    out = []
    for task, g, w, p in jobs:
        t = time.time()
        r = dict(sleeve=sleeve, blanket=blanket)[task](g, w, p)
        out.append(dict({k: v for k, v in r.items() if k in FIELDS}, task=task, group=g, way=w, person=p, seconds=round(time.time() - t)))
    return out


def main():
    task, people, path = sys.argv[1:4]
    end = time.time() + 60 * float(sys.argv[4] if len(sys.argv) > 4 else 1e6)
    lo, hi = map(int, people.split('-'))
    from tools.compare.run import LOCKED
    assert not {*range(lo, hi + 1)} & LOCKED, 'these people are locked for the final test'
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true' and os.environ.get('ASSISTIVE_BODY') == dict(sleeve='tubes', blanket='real')[task]
    new, done = not os.path.exists(path), set()
    if not new:
        with open(path) as f:
            done = {(r['group'], r['way'], int(r['person'])) for r in csv.DictReader(f)}
    jobs = []
    for first in range(lo, hi + 1, 20):                                 # twenty people at a time, everybody in every arm
        for g, w in ARMS[task]:
            for k in range(5):
                v = [(task, g, w, p) for p in range(first, min(first + 20, hi + 1)) if p % 5 == k and (g, w, p) not in done]
                if v:
                    jobs.append(v)
    print('%d runs to do, %d done' % (sum(map(len, jobs)), len(done)), flush=True)

    def given():
        for j in jobs:
            if time.time() < end:
                yield j
    with open(path, 'a', newline='') as f, mp.get_context('spawn').Pool(4, maxtasksperchild=4) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        if new:
            w.writeheader()
        for rows in pool.imap_unordered(several, given()):
            w.writerows(rows)
            f.flush()


if __name__ == '__main__':
    main()
