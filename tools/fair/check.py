"""Before the final test: does every method get the same start and only what it may know? (card 414)

    ASSISTIVE_FRICTION=true python -m tools.fair.check --task "sleeve on" --methods "nothing;follows;gives way;script;foresee=joints|least=0.02;posture=plan" --people 446000-446009
    ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real python -m tools.fair.check --task towel --methods "nothing;follows;script" --people 446000-446006

Three questions, on used people, about a minute each:
1. SETTINGS  the physics that the rules ask for: MuJoCo 4.2.0, elliptic cones with impratio 100, the task's step and body, 1.0 between cloth and mattress.
2. START     the moment at which a method takes over: joints, speeds, cloth, masses, friction, grips. One number for all of it (a hash); it must be the same for all methods of a person.
3. PLACE     sleeve on: does a method read the person's exact place, which only the simulator knows? The method runs twice side by side in the same scene and gets the same told place both times,
             once as in the comparison (the person is told 2 cm wrong), once with the person really moved to the told place while it thinks. The same orders: it knows only what it is told.
Ends with 1 if something is not equal.
"""
import argparse
import contextlib
import hashlib
import importlib
import multiprocessing as mp
import os
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')

import mujoco                                                                                            # noqa: E402
import numpy as np                                                                                       # noqa: E402

from tools.compare.run import LOCKED, jobs_of                                                            # noqa: E402
from tools.fair.changes import put                                                                       # noqa: E402

STEP = {'sleeve on': 0.01, 'sleeve off': 0.01, 'bib': 0.005, 'blanket': 0.01, 'towel': 0.01}
SAME = 1e-6                                                              # orders closer than this are the same


class Enough(Exception):
    pass


def state(sim):
    """(hash of everything a run starts from, what the physics is set to)."""
    m, d, h = sim.model, sim.data, hashlib.sha256()
    for x in (d.qpos, d.qvel, d.mocap_pos, d.mocap_quat, d.eq_active, m.body_mass, m.body_pos, m.geom_size, m.geom_friction, m.geom_contype, m.geom_conaffinity, m.eq_data, m.eq_solref):
        h.update(np.round(np.asarray(x, float), 9).tobytes())
    beds = {float(m.geom_friction[g, 0]) for g in range(m.ngeom) if m.geom(g).name.startswith('furniture/cloth_bed')}
    return h.hexdigest()[:10], dict(version=mujoco.__version__, step=float(m.opt.timestep), cone=int(m.opt.cone), impratio=float(m.opt.impratio), mattress=sorted(beds))


@contextlib.contextmanager
def moved(u, wrong):
    """The person at another place for as long as this lasts, for everything that asks the simulator, copies of the scene included."""
    m, d, top = u.sim.model, u.sim.data, [b for b in range(1, u.sim.model.nbody) if m_name(u, b).startswith('human/') and not m_name(u, u.sim.model.body_parentid[b]).startswith('human/')]
    state = u.sleeve_state
    m.body_pos[top] += wrong
    mujoco.mj_kinematics(m, d)
    try:
        u.sleeve_state = arm_state(u)
        yield
    finally:
        m.body_pos[top] -= wrong
        mujoco.mj_kinematics(m, d)
        u.sleeve_state = state


def m_name(u, b):
    return u.sim.model.body(int(b)).name


def arm_state(u):
    from assistive_mujoco.envs.human_params import human_params
    from assistive_mujoco.envs.util import sleeve_on_arm
    r = human_params(u.gender).hand_radius
    return sleeve_on_arm(*u.sleeve.triangle_points(), *(u.sim.data.xpos[i] for i in (u.shoulder_id, u.elbow_id, u.wrist_id)), r, r, r)


def place(job, drive=''):
    """Sleeve on, a whole run: the first step at which the two copies order something else, and the largest difference. ``drive``: this method moves the robot, the two copies only think along
    (for a policy that is not trained, which would never get the sleeve onto the arm)."""
    from tools.classic import sleeves
    from tools.compare import sleeve
    from tools.tuned_script import run as script
    make, out = sleeve.method, dict(first=None, most=0.0, steps=0)

    def twice(name, u, *a):
        told = np.array(u.told_wrong)

        @contextlib.contextmanager
        def exact():                                                    # told nothing wrong, but the person stands where the other copy is told
            with put(script, 'WRONG', 0.0), put(sleeves, 'WRONG', 0.0), put(sleeve, 'WRONG', 0.0), moved(u, told):
                judged, u.told_wrong, u.judged_wrong = u.__dict__.get('judged_wrong', 0.0), np.zeros(3), 0.0
                try:
                    yield
                finally:
                    u.told_wrong, u.judged_wrong = told, judged
        one = make(name, u, *a)
        with exact():
            two = make(name, u, *a)
        act, leads = one.action, make(drive, u, *a) if drive else None

        def action():
            with exact():
                y = np.array(two.action(), float)
            x = act()
            off = float(np.abs(np.clip(x, -1, 1) - np.clip(y, -1, 1)).max())
            out['steps'] += 1
            out['most'] = max(out['most'], off)
            if off > SAME and out['first'] is None:
                out['first'] = out['steps']
            return leads.action() if drive else x
        one.action = action
        if hasattr(one, 'felt'):
            felt = one.felt

            def feels(info):
                with exact():
                    two.felt(info)
                felt(info)
            one.felt = feels
        return one
    with put(sleeve, 'method', twice):
        r = sleeve.episode(job)
    return dict(out, error=r['error'])


def start(job):
    """The scene when the method takes over."""
    from tools.classic import beds
    from tools.compare import others, sleeve
    from tools.sleeve_off import run as off
    seen = []

    def stop(sim):
        seen.append(state(sim))
        raise Enough
    with contextlib.ExitStack() as s:
        if job[0] not in others.TASKS:
            s.enter_context(put(sleeve, 'method', lambda name, u, *a: stop(u.sim)))
            sleeve.episode(job)
        elif job[0] == 'sleeve off':
            s.enter_context(put(off, 'way_of', lambda way: stop(sys._getframe(1).f_locals['u'].sim)))      # asked right before the sleeve comes off
            others.episode(job)
        else:
            scene = importlib.import_module(others.TASKS[job[0]]['module'].replace('.run', '.scene'))
            s.enter_context(put(getattr(scene, 'Bib' if job[0] == 'bib' else 'Cover'), 'run', lambda self, *a: stop(self.sim)))
            s.enter_context(put(beds, 'hold_and_let_go', lambda self: stop(self.sim)))
            others.episode(job)
    return seen[0] if seen else ('no start', None)


def one(job):
    what, job, drive = job
    return what, job, start(job) if what == 'start' else place(job, drive)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--task', default='sleeve on')
    a.add_argument('--methods', default='nothing;follows;script')
    a.add_argument('--people', default='446000-446009')
    a.add_argument('--drive', default='', help='PLACE: this method moves the robot, the others only think along; for untrained policies')
    a.add_argument('--workers', type=int, default=4)
    a = a.parse_args()
    lo, hi = map(int, a.people.split('-'))
    assert not any(lo <= x[-1] and hi >= x[0] for x in LOCKED), 'these people are locked for the final test'
    names, bad, n = a.methods.split(';'), 0, 2 if a.task == 'sleeve on' else 3
    jobs = [j for some in jobs_of(a.task, names, range(lo, hi + 1)) for j in some]
    asked = [('start', j, '') for j in jobs] + [('place', j, a.drive) for j in jobs if a.task == 'sleeve on' and j[n] != 'nothing']
    asked.sort(key=lambda x: (x[0], str(x[1][:2])))
    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=10) as pool:
        got = pool.map(one, asked, chunksize=2)
    ways = [str(x[2][1]) for x in got if x[0] == 'start' and x[2][1]]
    want = dict(version='4.2.0', step=STEP[a.task], cone=1, impratio=100.0, mattress=[1.0] if a.task in ('blanket', 'towel') else [])
    ok = set(ways) == {str(want)} and (os.environ.get('ASSISTIVE_BODY') or 'tubes') == ('tubes' if a.task.startswith('sleeve') else 'real')
    bad += not ok
    print('SETTINGS %s: %s, body %s' % ('as the rules ask' if ok else 'NOT as the rules ask, %s' % want, ' and '.join(sorted(set(ways))), os.environ.get('ASSISTIVE_BODY') or 'tubes'))
    S = {}
    for what, j, r in got:
        if what == 'start':
            S.setdefault(tuple(x for i, x in enumerate(j) if i != n), {})[j[n]] = r[0]
    other = {k: v for k, v in S.items() if len(set(v.values())) > 1}
    bad += bool(other)
    print('START the same for all %d methods: %d of %d scenes%s' % (len(names), len(S) - len(other), len(S), ''.join('\n   %s: %s' % x for x in other.items())))
    for m in names:
        R = [(j, r) for what, j, r in got if what == 'place' and j[n] == m]
        if R:
            reads = [(j[-1], r['first'], '%.2g' % r['most']) for j, r in R if r['first']]
            bad += bool(reads)
            print('PLACE %-34s %s' % (m, 'reads the exact place in %d of %d runs (person, first step, largest difference in an order): %s' % (len(reads), len(R), reads[:6]) if reads else 'knows only the told place (%d runs, largest difference %.1g)' % (len(R), max(r['most'] for _, r in R)))
                  + ''.join(' | stopped: %s %s' % (j[-1], r['error']) for j, r in R if r['error']))
    print('ALL EQUAL' if not bad else 'NOT EQUAL')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
