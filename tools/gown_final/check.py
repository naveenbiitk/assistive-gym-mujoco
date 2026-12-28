"""Used people with the contact of card #513 (skin=arm) and with card #518's repair of it (skin=shared), and how hard the cloth is where it presses (hub card #527).

    python -m tools.gown_final.check --ways 'robot=1|rule=1|mesh=2|skin=shared|tol=1e-6|fine=4' --people 566013,566025 --out rows.csv --hard FOLDER       # goes on where it stopped

HARD's columns, ten times a second: second, phase, hardest pressed part, its press (N); then the force on that part over what its depth should give, all of it, on the cloth's edge, inside the cloth; the
share of the press on the edge; the share of the largest single contact; how many contacts.
"""
import argparse
import csv
import multiprocessing as mp
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.cotton_gown.run import people                                                                  # noqa: E402
from tools.finer_mesh.run import FIELDS, episode                                                          # noqa: E402

HEAD = ('t', 'phase', 'part', 'press_n', 'over', 'rim_share', 'over_rim', 'over_inside', 'single_share', 'contacts')


def one(job):
    way, kind, person, folder = job
    from tools.gown_final.shared import Hard
    h = Hard()
    r = episode((way, kind, person), h)
    with open(os.path.join(folder, '%d_%s.csv' % (person, way.replace('|', '_').replace('=', ''))), 'w', newline='') as f:
        csv.writer(f).writerows([HEAD, *[[round(x, 3) if isinstance(x, float) else x for x in q] for q in h.rows]])
    return r


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--ways')
    p.add_argument('--kind', default='real')
    p.add_argument('--people')
    p.add_argument('--out')
    p.add_argument('--hard')
    p.add_argument('--workers', type=int, default=4)
    a = p.parse_args()
    os.environ.update(ASSISTIVE_FRICTION='true', ASSISTIVE_BODY='real')
    os.makedirs(a.hard, exist_ok=True)
    seen = set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            seen = {(r['way'], int(r['person'])) for r in csv.DictReader(f)}
    jobs = [(w, a.kind, n, a.hard) for w in a.ways.split(';') for n in people(a.people) if (w, n) not in seen]
    with open(a.out, 'a', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=1) as pool:
        out = csv.DictWriter(f, FIELDS)
        if f.tell() == 0:
            out.writeheader()
        for r in pool.imap_unordered(one, jobs):
            out.writerow(r)
            f.flush()


if __name__ == '__main__':
    main()
