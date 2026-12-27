"""The whole gown on many people with one limp arm (hub card #405).

    python -m tools.limp_gown.run --ways '' --people 1000000-1000029 --out rows.csv       # goes on where it stopped
    python -m tools.limp_gown.run --table rows.csv

A way is a list of numbers for ``dress.py`` with | between them ('' the script as it stands, three ideal hands); those of the gown's tools begin with 'g_'.
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.cotton_gown.run import people, settings                                                        # noqa: E402

LOCKED = range(500000, 500300)                                                                            # for the paper's final test
PULL, RAISED = 1.2, 90.0                                                                                  # the shoulder's pull (times the arm's weight), degrees
FIELDS = ('way', 'person', 'group', 'rest', 'gender', 'height', 'thickness', 'round_cm', 'wide', 'good', 'good15', 'strict', 'strict15', 'held_l', 'held_r', 'mid_l', 'mid_r', 'locked', 'tips_mm', 'magnet', 'low_l', 'low_r', 'hole_l', 'hole_r', 'after_l', 'after_r',
          'peak', 'when', 'what', 'cloth', 'robot', 'alone', 'over10', 'part', 'part_of', 'hold', 'edge', 'traction', 'raised', 'turns', 'freed', 'tries', 'takes', 'time', 'n_robot', 'n_push', 'n_both', 'n_part', 'n_part_of', 'n_part_when', 'n_spot', 'n_strap', 'rest_all', 'rest_part', 'rest_strap', 'snag', 'hauled', 'stages', 'why', 'wall')


def judge(r, most):
    """Locked behind the neck, both sleeves' middles above the elbow all the ten seconds after everybody has let go, never pressed harder than ``most`` (N) while a tool or a hand had the gown or the arm,
    the limp shoulder never pulled with more than 1.2 times the arm's weight, the arm never above 90 degrees."""
    f = lambda k: float(r.get(k) or 0)                                                                    # noqa: E731
    return int(not r.get('why') and f('locked') == 1 and min(f('low_l'), f('low_r')) > 0 and max(f('low_l'), f('low_r')) < 9 and f('peak') <= most and f('traction') <= PULL and f('raised') <= RAISED)


RULES = {'all presses added up (the present rule)': ('peak',), 'what the robot adds': ('n_push', 'n_robot'), 'hardest part of the body': ('n_part', 'n_robot'), 'both of the last two': ('n_push', 'n_part', 'n_robot')}      # card #442; n_robot: what a robot itself pressed with at any time, also before the gown and when it lets go


def by_rule(r, keys, most):
    """``judge``, with the force counted another way."""
    return judge(dict(r, peak=max(float(r.get(k) or 0) for k in keys)), most)


def episode(job, watch=None):
    from tools.limp_arm.scene import draw
    way, person = job
    assert person not in LOCKED, 'locked for the final test'
    t0, who = time.time(), draw(person)
    row = dict(way=way, person=person, group=who['group'], rest=who['rest'], gender=who['gender'], height=who['height'], thickness=who['thickness'], why='')
    try:
        given = settings(way)
        if given.pop('robot', 0):
            from tools.limp_gown.robots import Arms as Way
        else:
            from tools.limp_gown.dress import ThreeHands as Way
        h = Way(who, watch, **given).run()
        row.update(h.row())
        if os.environ.get('TRACES') and hasattr(h, 'counts'):                                             # the force over time, card #442
            h.counts.save(os.path.join(os.environ['TRACES'], '%s_%d.npz' % (''.join(c if c.isalnum() or c in '.=-_' else '_' for c in way) or 'usual', person)))
    except Exception as err:                                                                              # noqa: BLE001
        if os.environ.get('LOUD'):
            raise
        row['why'] = '%s: %s' % (type(err).__name__, str(err)[:120])
        if hasattr(err, 'pressed'):
            row.update(n_robot=round(float(err.pressed), 2), peak=round(float(err.pressed), 2))
    late = dict(row, peak=max(float(row.get('peak') or 0), float(row.get('alone') or 0)))                 # strict: also what presses once everybody has let go, the limp arm's own weight in the gown
    row.update(good=judge(row, 10), good15=judge(row, 15), strict=judge(late, 10), strict15=judge(late, 15), wall=time.time() - t0)
    return {k: (round(x, 3) if isinstance(x, float) else x) for k, x in ((k, row.get(k, '')) for k in FIELDS)}


def table(paths):
    import numpy as np
    R = []
    for p in paths:
        with open(p) as f:
            R += list(csv.DictReader(f))
    f = lambda r, k: float(r[k] or 0)                                                                     # noqa: E731
    for w in dict.fromkeys(r['way'] for r in R):
        v = [r for r in R if r['way'] == w]
        done = [r for r in v if r['locked'] == '1']
        P = [f(r, 'peak') for r in v if r['peak']] or [0]
        print('%s: %d people; good %d at 10 N, %d at 15 N; (strict %d, %d); locked %d; still on after 10 s %d; peak median %.1f, 90 %% %.1f, most %.1f; pull over 1.2: %d; hold median %.0f, most %.0f' % (
            w or 'ideal hands', len(v), sum(int(r['good']) for r in v), sum(int(r['good15']) for r in v), sum(int(r['strict']) for r in v), sum(int(r['strict15']) for r in v), len(done), sum(0 < min(f(r, 'low_l'), f(r, 'low_r')) < 9 for r in v), np.median(P), np.percentile(P, 90), max(P),
            sum(f(r, 'traction') > PULL for r in v), np.median([f(r, 'hold') for r in v]), max(f(r, 'hold') for r in v)))
        if any(r.get('n_push') for r in v):
            for rule, keys in RULES.items():
                most = [max(f(r, k) for k in keys) for r in v]
                print('   %-42s good %2d at 10 N, %2d at 15 N; median %.1f N, most %.1f N' % (rule + ':', sum(by_rule(r, keys, 10) for r in v), sum(by_rule(r, keys, 15) for r in v), np.median(most), max(most)))
            rest = [(f(r, 'rest_all'), f(r, 'rest_part')) for r in done if r.get('rest_all')]
            if rest:
                print('   the gown alone, on and closed, both hoops away (%d people): all presses added up median %.1f N, %.1f to %.1f; hardest part median %.1f N, most %.1f N' % (len(rest), np.median([a for a, _ in rest]), min(rest)[0], max(rest)[0], np.median([b for _, b in rest]), max(b for _, b in rest)))
        if done:
            print('   locked: armhole in the hand %.2f / %.2f, middle in the hand %.2f / %.2f, middle 10 s later %.2f / %.2f (limp / good arm, medians)' % tuple(np.median([f(r, k) for r in done]) for k in ('held_l', 'held_r', 'mid_l', 'mid_r', 'after_l', 'after_r')))
        for g in ('group', 'rest', 'gender'):
            print('   ' + ', '.join('%s %d and %d of %d' % (x, sum(int(r['good']) for r in v if r[g] == x), sum(int(r['good15']) for r in v if r[g] == x), sum(r[g] == x for r in v)) for x in sorted({r[g] for r in v})))
        for r in v:
            if not int(r['good']):
                print('   %s %s, %s: %s; %.1f N %s, %s; pull %s; %s' % (r['person'], r['group'], r['rest'], 'good at 15 N' if int(r['good15']) else 'not good', f(r, 'peak'), r['when'], r['what'], r['traction'], r['why'] or ('locked' if r['locked'] == '1' else 'tips %s mm apart' % r['tips_mm'])))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--ways', default='')
    p.add_argument('--people')
    p.add_argument('--out')
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--table', nargs='+')
    a = p.parse_args()
    if a.table:
        return table(a.table)
    seen = set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            seen = {(r['way'], int(r['person'])) for r in csv.DictReader(f)}
    jobs = [j for n in people(a.people) for w in a.ways.split(';') for j in [(w, n)] if j not in seen]
    from tools.limp_gown.scene import SIZES, threaded
    for w in map(settings, a.ways.split(';')):                                                            # the stored hanging gowns, before the workers start
        for size in SIZES if not w.get('g_wide') else [(w['g_wide'], w.get('g_front') or w['g_wide'])]:
            threaded(size[0], w.get('g_front') or size[1], w.get('g_cuff', 0.0), w.get('g_slit', 0.0), w.get('g_hook_low', 0.02 if w.get('card405') else 0.08), w.get('g_scoop', 0), w.get('g_hook_y', -0.02 if w.get('card405') else 0.04))
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=1) as pool:
        out = csv.DictWriter(f, FIELDS)
        if f.tell() == 0:
            out.writeheader()
        for r in pool.imap_unordered(episode, jobs):
            out.writerow(r)
            f.flush()
    table([a.out])


if __name__ == '__main__':
    main()
