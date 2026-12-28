"""Runs whose rows we have, once more with the detector of card 531, and the sleeve and the arm at their end kept.

    python -m tools.firm_contacts.again --rows tools/new_scene/results/usual_on_stop_shared_mesh2_bar.csv ... --which suspicious --workers 6 --out rows.csv

The rows' own setup has to be set outside (ASSISTIVE_...), as for tools/fair/through_arm.py. ``--which``: suspicious (``through`` over 0), or a file with lines ``person<tab>method``.
Beside every row stand the row's old values (was_...). OUT.npz.d/PERSON_i.npz: the cloth's points and the middle line at the end.
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                         # noqa: E402

from tools.fair import through_arm                                         # noqa: E402

WAS = ('good', 'good15', 'up', 'peak_n', 'through', 'left_at_cm')


def one(a):
    from tools.firm_contacts import crossing
    i, r, out = a
    new = through_arm.one((r['robot'], r['cond'], r['method'], int(r['person'])))
    w = crossing.NOW.get('watch')
    if w is not None and w.x is not None:
        np.savez_compressed('%s.d/%s_%d.npz' % (out, r['person'], i), x=w.x.astype(np.float32), line=w.line, method=r['method'])
    return dict(new, i=i, **{'was_' + k: r[k] for k in WAS})


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--rows', nargs='+', required=True)
    a.add_argument('--which', required=True)
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--step', default='0.00125')
    a.add_argument('--out', required=True)
    a = a.parse_args()
    os.environ['ASSISTIVE_STEP'], os.environ['TASK'] = a.step, 'sleeve on'
    R = [r for f in a.rows for r in csv.DictReader(open(f))]
    assert {r['step'] for r in R} == {a.step}
    asked = None if a.which == 'suspicious' else {tuple(x.rstrip('\n').split('\t')) for x in open(a.which)}
    J = [(i, r, a.out) for i, r in enumerate(R) if (int(r['through'] or 0) if asked is None else (r['person'], r['method']) in asked)]
    J.sort(key=lambda j: int(j[1]['person']))                              # the runs of one person after each other
    os.makedirs(a.out + '.d', exist_ok=True)
    from tools.firm_contacts import again
    with open(a.out, 'w', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=12) as pool:
        w = csv.DictWriter(f, (*through_arm.count.FIELDS, 'i', *('was_' + k for k in WAS)))
        w.writeheader()
        for r in pool.imap_unordered(again.one, J):
            if r['contact'] != R[r['i']]['contact']:
                raise SystemExit('another setup: %s, the row: %s' % (r['contact'], R[r['i']]['contact']))
            w.writerow(r)
            f.flush()


if __name__ == '__main__':
    main()
