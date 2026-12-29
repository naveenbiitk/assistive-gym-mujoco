"""What changes in a person's scene when only healthy people are asked for (``table.HEALTHY``)? Nothing else than the impairment may. (hub card 531)

    python -m tools.paper1.healthy --part "sleeve on, usual" --people 611000,611001 --workers 2 --out rows.csv

Every person's start is made twice, as drawn and with the switch, up to where the methods begin. Every number of the two compiled models is compared, and how the person sits there. No method runs.
``model``: the arrays that differ (jnt_range: how far the joints go; dof_frictionloss, actuator_forcerange: how strongly the arm is held; jnt_margin: only a trembling arm's joints are stopped hard at their ends).
``body_deg``: the largest difference of a joint of the person at the start, degrees, and which. ``same_draws``: gender, floor, skin, robot, robot's goal and the 2 cm error are the same.
"""
import argparse
import csv
import json
import os
import subprocess
import sys

import numpy as np

from tools.paper1 import check, run, table

FIELDS = ('part', 'person', 'drawn', 'read_drawn', 'read_healthy', 'model', 'same_draws', 'body_deg', 'arm_mm', 'left_out_drawn', 'left_out_healthy', 'same_start')


def start(part, person, out):
    """In a process of its own: the start of our script's run, written to ``out``."""
    m = table.METHODS[table.split(part)]['S'][0]
    found = {}

    def then(g, sim, again, wrong, eye):
        u = g.u
        found.update({'m.' + k: v.copy() for k, v in check.arrays(sim.model).items()})
        x = sim.data.xpos
        found.update(ill=g.ill, why=g.why, sum=g.start, said=np.array([u.gender, u.robot.__class__.__name__]), draws=np.array([u.human_draws['floor_friction'], u.human_draws['skin_value'], *u.target_ee_pos, *wrong]),
                     joints=np.array(u.human.live_joints), angles=np.degrees(sim.data.qpos[u.human.qadr]), points=np.array([x[u.shoulder_id], x[u.elbow_id], x[u.wrist_id]]))
        raise check.Enough
    g = run.guard(part, False, False, then)
    job = run.planned(part, [m], [person])[m, '', str(person)]
    g.begin(job, '', 'S')
    from tools.compare import run as command
    try:
        found['error'] = command.one(job)['error']
    except check.Enough:
        pass
    np.savez(out, **found)


def both(part, person, folder):
    got = []
    for healthy in (False, True):
        out, was = os.path.join(folder, '%s_%d_%s.npz' % (part.replace(', ', '_').replace(' ', '_'), person, 'healthy' if healthy else 'drawn')), table.HEALTHY
        table.HEALTHY = healthy
        env = dict(run.clean(part), PAPER1_HEALTHY=str(int(healthy)))
        table.HEALTHY = was
        subprocess.run([sys.executable, '-W', 'ignore', '-m', 'tools.paper1.healthy', '--one', '--part', part, '--people', str(person), '--out', out], env=env, cwd=run.ROOT, check=True)
        got.append({k: v if v.shape or k.startswith('m.') else v.item() for k, v in np.load(out).items()})
    a, b = got
    if 'ill' not in a or 'ill' not in b:
        return dict(part=part, person=person, drawn=check.drawn(person), model='no start: %s | %s' % (a.get('error'), b.get('error')))
    differ = [k[2:] for k in a if k.startswith('m.') and not (a[k].shape == b[k].shape and np.array_equal(a[k], b[k], equal_nan=a[k].dtype.kind == 'f'))]
    turn = np.abs(a['angles'] - b['angles'])
    return dict(part=part, person=person, drawn=check.drawn(person), read_drawn=a['ill'], read_healthy=b['ill'], model=' '.join(differ) or 'nothing', same_draws=int(np.array_equal(a['said'], b['said']) and np.array_equal(a['draws'], b['draws'])),
                body_deg='%.2f %s' % (turn.max(), a['joints'][turn.argmax()]), arm_mm=round(1000 * float(np.linalg.norm(a['points'] - b['points'], axis=1).max()), 1), left_out_drawn=a['why'], left_out_healthy=b['why'], same_start=int(a['sum'] == b['sum']))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--part', required=True)
    a.add_argument('--people', required=True)
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out', required=True)
    a.add_argument('--one', action='store_true', help=argparse.SUPPRESS)
    a = a.parse_args()
    people = [int(p) for p in a.people.split(',')]
    for p in people:
        run.people_for('check', str(p))
    if a.one:
        table.HEALTHY = os.environ['PAPER1_HEALTHY'] == '1'
        return start(a.part, people[0], a.out)
    from concurrent.futures import ThreadPoolExecutor
    folder = a.out + '.starts'
    os.makedirs(folder, exist_ok=True)
    new = not os.path.exists(a.out)
    with open(a.out, 'a', newline='') as f, ThreadPoolExecutor(a.workers) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        if new:
            w.writeheader()
        for r in pool.map(lambda p: both(a.part, p, folder), people):
            w.writerow(r)
            f.flush()
            print(json.dumps(r), flush=True)


if __name__ == '__main__':
    from tools.paper1 import healthy
    healthy.main()
