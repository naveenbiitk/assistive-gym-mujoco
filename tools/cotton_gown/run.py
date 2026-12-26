"""The cotton gown on many people (hub card #425).

    python -m tools.cotton_gown.run --ways '' --kind usual --people 518000-518029 --out rows.csv       # goes on where it stopped
    python -m tools.cotton_gown.run --table rows.csv

A way is a list of numbers for ``dress.py`` with | between them ('' the script as it stands, ideal hands); 'robot=1': two Sawyer arms (``arms.py``), whose own numbers begin with 'arm_'.
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

FIELDS = ('way', 'kind', 'person', 'gender', 'impairment', 'round_cm', 'wide', 'tab', 'good', 'good15', 'held_l', 'held_r', 'mid_l', 'mid_r', 'locked', 'lock_l', 'lock_r', 'corners', 'tips_mm', 'magnet_n', 'pull_n', 'out_l', 'out_r', 'low_l', 'low_r', 'after_l', 'after_r', 'hem_l', 'hem_r',
          'peak', 'what', 'cloth_n', 'tool_n', 'arm_n', 'n_arms', 'n_lock', 'n_out', 'n_alone', 'dress_s', 'lock_s', 'seconds', 'miss_mm', 'near_mm', 'tries', 'error', 'wall',
          'fair', 'fair15', 'n_push', 'push_when', 'n_part', 'part_of', 'rest_part', 'snag_n', 'hauled', 'front', 'rear')
UP = 0.4                                                                 # share of the upper arm that the armhole's seam has to reach before the clamps go over the shoulders; the sleeve's middle ('mid') is 11 cm lower


def settings(way):
    out = {}
    for kv in filter(None, way.split('|')):
        k, x = kv.split('=')
        try:
            out[k] = float(x)
        except ValueError:
            out[k] = x
    return out


def good(r, most):
    """Locked behind the neck, both sleeves' middles above the elbow all the ten seconds after everybody has let go, never pressed harder than ``most``."""
    f = lambda k: float(r.get(k) or 0)                                                                   # noqa: E731
    return int(not r.get('error') and f('locked') == 1 and min(f('low_l'), f('low_r')) > 0 and f('peak') <= most)


def fair(r, most):
    """As ``good``, by the count that Naveen chose for the gown (card #442): what the robots add, and the hardest pressed part of the body, each within ``most``."""
    f = lambda k: float(r.get(k) or 0)                                                                   # noqa: E731
    return int(not r.get('error') and f('locked') == 1 and min(f('low_l'), f('low_r')) > 0 and max(f('n_push'), f('n_part')) <= most)


def episode(job, watch=None):
    way, kind, person = job
    from tools.cotton_gown.people import LOCKED
    assert person not in LOCKED, 'locked for the final test'
    t0, v, row = time.time(), settings(way), dict(way=way, kind=kind, person=person, error='')
    try:
        if v.pop('robot', 0):
            from tools.cotton_gown.arms import ArmDresser as Dresser
        else:
            from tools.cotton_gown.dress import Dresser
        d = Dresser(person, kind, watch, **v)
        row.update(d.run())
    except Exception as err:                                                                             # noqa: BLE001
        if os.environ.get('LOUD'):
            raise
        row['error'] = '%s: %s' % (type(err).__name__, str(err)[:90])
    if os.environ.get('TRACES') and 'd' in locals():                      # every tenth of a second: phase, the counts, the hardest part, how far both sleeves are up
        with open(os.path.join(os.environ['TRACES'], '%d_%s_%s.csv' % (person, kind, way.replace('|', '_').replace('=', ''))), 'w', newline='') as f:
            csv.writer(f).writerows([('t', 'phase', 'all', 'push', 'part', 'tool', 'part_of', 'seam_l', 'seam_r', 'mid_l', 'mid_r'), *[[round(x, 2) if isinstance(x, float) else x for x in r] for r in d.counts.trace]])
    row.update(good=good(row, 10), good15=good(row, 15), fair=fair(row, 10), fair15=fair(row, 15), wall=time.time() - t0)
    return {k: (round(x, 3) if isinstance(x, float) else x) for k, x in ((k, row.get(k, '')) for k in FIELDS)}


def people(text):
    return [k for part in text.split(',') for lo, _, hi in [part.partition('-')] for k in range(int(lo), int(hi or lo) + 1)]


def table(paths):
    import numpy as np
    R = []
    for p in paths:
        with open(p) as f:
            R += list(csv.DictReader(f))
    print('%-44s %-6s %4s | %5s %5s | %5s %6s %6s %6s | %s' % ('way', 'kind', 'n', '10 N', '15 N', 'up', 'locked', 'elbow', '0.2', 'peak median, 90 %, most; seam in hand, middle when locked, 10 s later; errors'))
    for w in dict.fromkeys((r['way'], r['kind']) for r in R):
        v = [r for r in R if (r['way'], r['kind']) == w]
        f = lambda r, k: float(r[k] or 0)                                                                # noqa: E731
        both = lambda r, k: min(f(r, k + '_l'), f(r, k + '_r'))                                          # noqa: E731
        ok = [r for r in v if not r['error']]
        P = [f(r, 'peak') for r in ok] or [0]
        done = [r for r in ok if r['locked'] == '1'] or [{k: 0 for k in FIELDS}]
        print('%-44s %-6s %4d | %5d %5d | %5d %6d %6d %6d | %.1f %.1f %.1f; %.2f %.2f %.2f; %d' % (w[0] or 'ideal hands', w[1], len(v), sum(int(r['good']) for r in v), sum(int(r['good15']) for r in v), sum(both(r, 'held') >= UP for r in v), sum(r['locked'] == '1' for r in v),
              sum(both(r, 'low') > 0 for r in v), sum(both(r, 'low') >= 0.2 for r in v), np.median(P), np.percentile(P, 90), max(P), *(np.median([both(r, k) for r in done]) for k in ('held', 'lock', 'after')), len(v) - len(ok)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--ways', default='')
    p.add_argument('--kind', default='usual')
    p.add_argument('--people')
    p.add_argument('--out')
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--table', nargs='+')
    a = p.parse_args()
    if a.table:
        return table(a.table)
    os.environ.update(ASSISTIVE_FRICTION='true', ASSISTIVE_BODY='real')
    seen = set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            seen = {(r['way'], r['kind'], int(r['person'])) for r in csv.DictReader(f)}
    jobs = [j for n in people(a.people) for k in a.kind.split(',') for w in a.ways.split(';') for j in [(w, k, n)] if j not in seen]
    from tools.cotton_gown.people import SIZES, SOLD
    from tools.cotton_gown.scene import CottonGown, opened
    asked = [settings(w) for w in a.ways.split(';')]
    for v in asked:                                                      # the stored hanging gowns, before the workers start
        for k in SOLD.values() if v.get('sold') and not v.get('wide') else [dict(v, wide=w) for w in ([v['wide']] if v.get('wide') else SIZES)]:
            opened(CottonGown('cotton', k['wide'], k.get('front') or None, k.get('rear') or None, cuff=k.get('cuff') or None))
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=6) as pool:
        out = csv.DictWriter(f, FIELDS)
        if not seen and f.tell() == 0:
            out.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            out.writerow(r)
            f.flush()
    table([a.out])


if __name__ == '__main__':
    main()
