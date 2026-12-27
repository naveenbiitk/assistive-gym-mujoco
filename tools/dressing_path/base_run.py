"""Card 505: every sleeve-on method with the base where it is today and out of the way of the arm (base.py), on the same people.

    python -m tools.dressing_path.base_run run OUT.csv usual|real 4 JOBS.json      # each job: [method, person, skin, version]; goes on where it stopped
    python -m tools.dressing_path.base_run scan OUT.jsonl usual|real 4 740000-744999 Jaco,Panda      # only the start of everybody: whose base moves
    python -m tools.dressing_path.base_run jobs OUT.jsonl JOBS.json      # what the test runs of them (PLAN_BASE.md)

version: old (today's place), clear (the check), aside (its control: the base moved as far, for the same people, to where the least room is left), shake (today's place, every movement of the slow-down rule shaken by a
thousandth of the largest), or text for the start, e.g. down=0.1 (the base 10 cm lower for everybody). All with card 499's slow-down rule (ASSISTIVE_LIMITS=all).
"""
import csv
import json
import multiprocessing as mp
import os
import sys

FIELDS = ('task', 'sizes', 'body', 'skin', 'step', 'version', 'method', 'person', 'robot', 'cond', 'good', 'good15', 'up', 'peak_n', 'cloth_n', 'robot_n', 'at', 'arm_cm', 'error', 'seconds',
          'base_room', 'base_moved', 'base_way', 'base_after', 'base_at', 'foot_n', 'foot_cm', 'pair')
VERSIONS = {'old': '', 'clear': 'clear=1', 'aside': 'clear=2', 'shake': ''}
NOW = {}


def shaken():
    """The slow-down rule's answer shaken, where it is asked for and NOW says so."""
    from tools.dressing_path import damper
    if hasattr(damper, 'not_shaken'):
        return
    rule = damper.not_shaken = damper.damped

    def damped(u, act, *a, **k):
        x = rule(u, act, *a, **k)
        return x + NOW['rng'].normal(0, 1e-3, len(x)) if NOW.get('shake') and x is not act else x
    damper.damped = damped


class Look:
    """At every step: who presses hardest, what the foot and the first link press, and how near the arm came to them."""

    def __init__(self):
        self.u, self.most, self.pair, self.foot_n, self.near = None, 0.0, '', 0.0, 0.5

    def __call__(self, u):
        import mujoco
        import numpy as np

        from tools.dressing_path.base import foot
        from tools.sleeve_off.stand import ARM
        m, d = u.sim.model, u.sim.data
        if self.u is None:
            self.u, self.foot = u, foot(u)[0]
            self.arm = [g for g in u.human_geoms if m.body(m.geom_bodyid[g]).name.split('/')[-1] in ARM and (m.geom_contype[g] or m.geom_conaffinity[g])]
        if u.robot.placement == 'wheelchair':
            self.near = min([self.near, *(mujoco.mj_geomDistance(m, d, int(g), int(h), 0.5, np.zeros(6)) for g in self.foot for h in self.arm)])
        touch = list(u.sim.contacts(u.robot_geoms, u.human_geoms))
        if touch:
            g, h, _, n = max(touch, key=lambda c: c[3])[:4]
            if n > self.most:
                self.most, self.pair = n, '>'.join(m.body(m.geom_bodyid[int(i)]).name.split('/')[-1] for i in (g, h))
            self.foot_n = max(self.foot_n, sum(c[3] for c in touch if int(c[0]) in self.foot or int(c[1]) in self.foot))


def one(job):
    import numpy as np

    from tools.compare import run, sizes, sleeve
    from tools.dressing_path.run import ROBOTS, SIX
    method, p, skin, version = job
    assert p not in run.LOCKED and not 500000 <= p < 500300 and not 620000 <= p < 620300
    os.environ['ASSISTIVE_MORE'] = '|friction=0.65' if skin == 'moist' else ''
    os.environ['ASSISTIVE_ARM'] = VERSIONS.get(version, version)
    shaken()
    NOW.update(shake=version == 'shake', rng=np.random.default_rng([505, p]))
    look = Look()
    if not hasattr(sleeve, 'as_written'):
        sleeve.as_written = sleeve.episode
    sleeve.episode = lambda j: sleeve.as_written(j, watch=look)
    r = run.one((ROBOTS[p % 5], SIX[p // 5 % 6], method, p))
    r.update(task='sleeve on', sizes=sizes.chosen(), body=sizes.body(), skin=skin, step=os.environ['ASSISTIVE_STEP'], version=version)
    if look.u is not None:
        u = look.u
        r.update(pair=look.pair, foot_n=round(look.foot_n, 1), foot_cm=round(100 * look.near, 1), **(u.__dict__.get('base_row') or {} if 'clear' in os.environ['ASSISTIVE_ARM'] else {}))
        if u.robot.placement == 'wheelchair':
            r['base_at'] = ' '.join('%.3f' % x for x in u.sim.model.body_pos[u.robot.base_id])
    return {k: ' '.join(v.split()) if isinstance(v, str) else v for k, v in r.items()}


def reach(u, p, way):
    from tools.dressing_path.starts import look_along
    return [round(100 * float(x), 1) for x in look_along(u, u.sim.data.qpos[u.robot_qadr].copy(), p, way)]


def begun(p):
    """Only the start, with the check: what it finds and does. For whom the base moves also, from today's place and from the new one, how far the hand falls behind the script's whole path and how near the links come
    to the person on it (cm), both with the joints alone (``starts.look_along``): can the robot reach everything from there?"""
    from tools.compare import run, sizes, sleeve
    from tools.dressing_path.run import ROBOTS, SIX
    from tools.tuned_script.run import arm_radius
    assert p not in run.LOCKED
    sizes.finer(os.environ['ASSISTIVE_STEP'])
    os.environ['ASSISTIVE_MORE'], os.environ['ASSISTIVE_ARM'] = '', 'clear=1'
    r = dict(person=p, robot=ROBOTS[p % 5], cond=SIX[p // 5 % 6], sizes=sizes.chosen(), error='')
    u = None
    try:
        from tools.tuned_script.run import env_of
        u = env_of(r['robot'], sizes.scene(r['robot'], r['cond'], p)).unwrapped
        u.base_row = {}
        _, way, _ = sleeve.start(r['robot'], r['cond'], p)
        r['arm_mm'] = round(1000 * arm_radius(u), 1)
        found = dict(u.base_row)
        if found.get('base_moved'):
            r.update(zip(('near_new', 'behind_new'), reach(u, p, way)))
            os.environ['ASSISTIVE_ARM'] = ''
            _, way, _ = sleeve.start(r['robot'], r['cond'], p)
            r.update(zip(('near_old', 'behind_old'), reach(u, p, way)))
            u.base_row = found
    except Exception as err:                                            # noqa: BLE001
        r['error'] = '%s: %s' % (type(err).__name__, str(err)[:90])
    return dict(r, **(u.__dict__.get('base_row') or {} if u is not None else {}))


def scan(out, size, workers, people, robots):
    settings(size)
    first, last = map(int, people.split('-'))
    from tools.dressing_path.run import ROBOTS
    have = set()
    if os.path.exists(out):
        with open(out) as f:
            have = {json.loads(x)['person'] for x in f}
    P = sorted((p for p in range(first, last + 1) if ROBOTS[p % 5] in robots.split(',') and p not in have), key=lambda p: (p % 30, p))
    with open(out, 'a') as f, mp.get_context('spawn').Pool(workers, maxtasksperchild=40) as pool:
        for r in pool.imap_unordered(begun, P, chunksize=4):
            f.write(json.dumps(r) + '\n')
            f.flush()


def jobs(seen, out, sample=10):
    """Everybody whose base moves, both ways. Of those with a Jaco whose base stays: all who have less than 5 cm of room and the first ``sample`` of each posture as today, and every sixth of these both ways, who must come
    out identical."""
    from tools.dressing_path.limits_run import METHODS
    with open(seen) as f:
        R = sorted(map(json.loads, f), key=lambda r: r['person'])
    J, n = [], {}
    for r in R:
        M = METHODS['sleeve on', r['sizes']]
        if r.get('base_moved') or r.get('base_way') == 'none found':
            J += [[m, r['person'], 'dry', v] for m in M for v in ('old', 'clear')]
        elif r['robot'] == 'Jaco':
            k = n[r['cond']] = n.get(r['cond'], 0) + 1
            if k <= sample or r.get('base_room', 9) < 5:
                J += [[m, r['person'], 'dry', v] for m in M for v in (('old', 'clear') if k <= sample and k % 6 == 1 else ('old',))]
    with open(out, 'w') as f:
        json.dump(J, f)
    print(len(J), 'runs')


def rows(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return list(csv.DictReader(f))


def settings(size):
    os.environ.update(ASSISTIVE_FRICTION='true', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', ASSISTIVE_STEP='0.005', ASSISTIVE_SIZES=size, ASSISTIVE_LIMITS='all',
                      **{k: '' for k in ('ASSISTIVE_ARM', 'ASSISTIVE_GIVES', 'ASSISTIVE_WRONG', 'ASSISTIVE_SCENE', 'ASSISTIVE_CHAIR', 'ASSISTIVE_FREE', 'ASSISTIVE_DONE')})
    os.environ.pop('ASSISTIVE_BODY', None)
    if size == 'real':
        os.environ.update(ASSISTIVE_BODY='real', ASSISTIVE_CHEST='measured')


def run(out, size, workers, jobs):
    settings(size)
    have = {(r['method'], int(r['person']), r['skin'], r['version']) for r in rows(out)}
    with open(jobs) as f:
        J = [j for j in json.load(f) if tuple(j) not in have]
    J.sort(key=lambda j: (j[1] if size == 'real' else j[1] % 30, j[1]))   # one scene after the other
    new = not os.path.exists(out)
    with open(out, 'a', newline='') as f, mp.get_context('spawn').Pool(workers, maxtasksperchild=12) as pool:
        w = csv.DictWriter(f, FIELDS, extrasaction='ignore', restval='')
        if new:
            w.writeheader()
        for r in pool.imap_unordered(one, J, chunksize=2):
            w.writerow(r)
            f.flush()


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5])
    elif sys.argv[1] == 'scan':
        scan(sys.argv[2], sys.argv[3], int(sys.argv[4]), *sys.argv[5:7])
    else:
        jobs(*sys.argv[2:4])
