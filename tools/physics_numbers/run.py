"""Which physics numbers decide the cloth results (hub card #395): one number changed at a time, the five scripts unchanged, the same people.

    cd <checkout of the task's branch>; python <here>/run.py --task blanket --changes 'base;friction=0.5' --workers 4 --out folder
    python <here>/table.py folder

The five scripts are on branches that are not merged, so this file runs inside a checkout of the task's own branch (BRANCH) and changes the
numbers from outside. All runs: MuJoCo 4.2.0, elliptic cone and impratio 100 (what ASSISTIVE_FRICTION=true sets).
"""
import argparse
import csv
import json
import multiprocessing as mp
import os
import sys
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')
sys.path.insert(0, os.getcwd())
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]                                # its folder has a run.py too

BRANCH = {'sleeve on': 'card-382-true-friction', 'sleeve off': 'card-354-first-grip', 'bib': 'card-331-closure', 'blanket': 'card-378-blanket-real', 'towel': 'card-378-towel-real'}
PEOPLE = {'sleeve on': 448000, 'sleeve off': 421000, 'bib': 2000, 'blanket': 7000, 'towel': 8000}        # the first of 50, all used before
ON = 'hand|thread=0.08|by_length=1|look=12|fit=0.08|thick=1|climb=0.04|on=0.1|ring=1|shift=0.15|room=0.08|hold=8|longer=100|sway=0.03'
WAY = {'bib': 'shut|straps=0.2|wrong=0.02', 'blanket': 'wide|wrong=0.02|sees=0.01', 'towel': 'ours|wrong=0.02'}
USUAL = {'bib': dict(density=0.42, friction=0.45), 'blanket': dict(density=0.32, friction=0.45), 'towel': dict(density=0.45, friction=0.45)}
SLEEVES, BED = ('sleeve on', 'sleeve off'), ('blanket', 'towel')
# number=times the usual; mattress=its friction. 'nothing' multiplies the friction by 1.001: how many people come out differently by chance alone
CHANGES = ('base', 'nothing', 'friction=0.5', 'friction=1.5', 'weight=0.5', 'weight=2', 'stretch=0.5', 'stretch=2', 'bend=0.5', 'bend=2', 'mattress=0.6', 'mattress=1.5', 'step=0.5')
FIELDS = ('task', 'change', 'person', 'scene', 'counted', 'good', 'good_own_limit', 'force_n', 'reached', 'error', 'seconds', 'cloth_friction', 'cloth_kg', 'edge_d', 'bend_n_per_m', 'time_step')
SEEN = {}


def changes_of(task):
    return [c for c in CHANGES if not (c.startswith('bend') and task not in SLEEVES) and not (c.startswith('mattress') and task not in BED)]


def setup(task, change):
    """In every worker, before the task's modules build a scene."""
    import mujoco
    also = dict(c.split('=') for c in change.split('+')[1:])            # 'weight=2+stretch=0.5': two numbers, only for what was looked up after the table
    name, _, v = change.split('+')[0].partition('=')
    v = float(v or 1)
    if name == 'nothing':
        name, v = 'friction', 1.001
    stretch = float(also.get('stretch', v if name == 'stretch' else 0))
    step = float(also.get('step', v if name == 'step' else 0))
    build = mujoco.MjSpec.compile

    def compile(self, *a, **k):
        m = build(self, *a, **k)
        if m.nflex:
            m.opt.cone, m.opt.impratio = mujoco.mjtCone.mjCONE_ELLIPTIC, 100.0
            edge = [e for e in range(m.neq) if m.eq_type[e] == mujoco.mjtEq.mjEQ_FLEX]
            assert edge
            if stretch:                                                 # an edge gives (1-d)/d under a load, so this makes it v times as stiff at every time step
                for e in edge:
                    d = m.eq_solimp[e, :2]
                    m.eq_solimp[e, :2] = d / (d + (1 - d) / stretch)
            SEEN.update(cloth_friction=round(float(m.flex_friction[0, 0]), 5), cloth_kg=round(float(sum(m.body_mass[b] for b in set(m.flex_vertbodyid.tolist()))), 5),
                        edge_d=round(float(m.eq_solimp[edge[0], 1]), 5), bend_n_per_m=round(float(m.tendon_stiffness.max()), 4) if m.ntendon else 0)
        return m
    mujoco.MjSpec.compile = compile
    if task in SLEEVES:
        from assistive_mujoco.envs.agents.sleeve import Sleeve
        from assistive_mujoco.envs.dressing import DressingEnv
        attribute = dict(friction='FRICTION', weight='AREA_DENSITY', bend='BEND_STIFFNESS').get(name)
        if attribute:                                                   # times what this kind of sleeve has
            usual = Sleeve.__init__

            def init(self):
                setattr(self, attribute, getattr(type(self), attribute) * v)
                usual(self)
            Sleeve.__init__ = init
        if step:
            DressingEnv.N_SUBSTEPS, DressingEnv.TIME_STEP = round(DressingEnv.N_SUBSTEPS / step), DressingEnv.TIME_STEP * step
    elif step:
        import importlib
        scene = importlib.import_module('tools.bib_place.scene' if task == 'bib' else 'tools.blanket_cover.scene')
        scene.SUBSTEPS, scene.DT = round(scene.SUBSTEPS / step), scene.DT * step
    from assistive_mujoco.core.sim import Simulator
    init_sim = Simulator.__init__

    def noted(self, model, timestep, *a, **k):
        init_sim(self, model, timestep, *a, **k)
        if model.nflex:
            SEEN['time_step'] = timestep
    Simulator.__init__ = noted


def way_of(task, change):
    name, _, v = change.split('+')[0].partition('=')
    if name == 'nothing':
        name, v = 'friction', 1.001
    key = dict(friction='friction', weight='density').get(name)
    return WAY[task] + ('|%s=%r' % (key, USUAL[task][key] * float(v)) if key else '|mattress=%s' % v if name == 'mattress' else '')


def one(job):
    task, change, person, scene = job
    t, row = time.time(), dict(task=task, change=change, person=person, scene=scene, counted=1)
    if task == 'sleeve on':
        from tools.tuned_script import run as r
        robot, kind = scene.split('/')
        o = dict(zip(r.FIELDS, r.episode((robot, kind, ON, person, tuple(r.HAND)))))
        ok = not o['error'] and r.good(o['up'], o['peak_n'])
        row.update(good=ok, good_own_limit=ok, force_n=o['peak_n'], reached=o['up'], error=o['error'])
    elif task == 'sleeve off':
        from tools.sleeve_off import run as r
        robot, arm = scene.split('/')
        o = r.episode((robot, 'nominal', arm, 'ours', person))
        ok = r.good(o)
        row.update(counted=r.was_on(dict(o, up_moved=o.get('up_moved', ''))), good=ok, good_own_limit=ok, force_n=o.get('off_n', ''), reached=o.get('rings_left', ''), error=o['error'])
    else:
        import importlib
        r = importlib.import_module(dict(bib='tools.bib_place.run', blanket='tools.blanket_cover.run', towel='tools.towel.run')[task])
        w = way_of(task, change)
        o = r.episode((person, scene, w) if task == 'towel' else (person, w))
        row.update(good=r.good(o, force=10.0), good_own_limit=r.good(o), force_n=o.get('cloth_n', ''), reached=o.get('target_min' if task == 'towel' else 'cover_min', ''), error=o['error'])
    row.update({k: int(row[k]) for k in ('counted', 'good', 'good_own_limit')}, seconds=round(time.time() - t, 1), **SEEN)
    return row


def scenes(task, n):
    first, out = PEOPLE[task], []
    for p in range(first, first + n):
        assert not 500000 <= p < 500300
        if task == 'sleeve on':                                         # as in the test of #382: Panda and Jaco in turn, eight kinds of sleeve in turn
            kinds = ('usual', 'narrow', 'wide', 'long', 'slippery', 'rough', 'stiff', 'heavy')
            out.append((p, '%s/%s sleeve' % (('Panda', 'Jaco')[p % 2], kinds[p // 2 % 8])))
        elif task == 'sleeve off':                                      # as in the test of #339 and in #381
            out.append((p, '%s/%s' % (ROBOTS5[p % 5], ('same', 'low', 'bent', 'bent and low')[p % 4])))
        elif task == 'towel':
            out += [(p, t) for t in ('chest', 'middle', 'lower legs')]
        else:
            out.append((p, ''))
    return sorted(out, key=lambda s: s[1]) if task in SLEEVES else out


ROBOTS5 = ('Baxter', 'Jaco', 'PR2', 'Panda', 'Sawyer')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--task', choices=BRANCH)
    a.add_argument('--changes', help='default: all of this task')
    a.add_argument('--n', type=int, default=50)
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a = a.parse_args()
    if a.task in BED:
        os.environ['ASSISTIVE_BODY'] = 'real'                           # what touches the legs or the seat
    os.makedirs(a.out, exist_ok=True)
    for change in a.changes.split(';') if a.changes else changes_of(a.task):
        path = os.path.join(a.out, '%s.%s.csv' % (a.task.replace(' ', '_'), change.replace('=', '_')))
        if os.path.exists(path):
            continue
        t, jobs = time.time(), [(a.task, change, p, s) for p, s in scenes(a.task, a.n)]
        with mp.get_context('spawn').Pool(a.workers, setup, (a.task, change)) as pool:
            rows = sorted(pool.imap_unordered(one, jobs, chunksize=2), key=lambda r: (r['person'], r['scene']))
        with open(path + '.new', 'w', newline='') as f:
            w = csv.DictWriter(f, FIELDS)
            w.writeheader()
            w.writerows(rows)
        os.replace(path + '.new', path)
        q = [r for r in rows if r['counted']]
        print(json.dumps(dict(task=a.task, change=change, good='%d of %d' % (sum(r['good'] for r in q), len(q)), errors=sum(bool(r['error']) for r in rows), seconds=round(time.time() - t))), flush=True)


if __name__ == '__main__':
    main()
