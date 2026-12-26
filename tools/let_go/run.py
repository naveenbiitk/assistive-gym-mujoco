"""After letting go: does the cloth stay when the person moves? (card 397)

    ASSISTIVE_FRICTION=true ASSISTIVE_BODY=tubes python -m tools.let_go.run --tasks 'sleeve;bib' --people 516000-516029 --workers 4 --out rows.csv
    ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real  python -m tools.let_go.run --tasks 'blanket;towel' --people 516000-516029 --workers 4 --out rows.csv
    python -m tools.let_go.run --summarize rows.csv [more.csv]

The scripts put the cloth on as they always do. Then the robots are away, and after 10 s the person makes one small movement (moves.py), each from the same moment.
One row for each person and movement ('still': no movement). The columns that end in _held, _10s, _there and _back say how much is still in place (sleeve: how far up the upper
arm; bib: share of the chest; blanket: of the body; towel: of the part it was laid on) at the last moment in the robots' hands, 10 s after, in the new posture, and back in the old one.
"""
import argparse
import csv
import itertools
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

LOCKED = range(500000, 500300)                                          # for the one final test of all methods
SLEEVE = 'script'                                                       # tools/compare/sleeve.py: the script of cards 382 and 385
BIB = 'shut|straps=0.2|wrong=0.02'
BLANKET = 'wide|wrong=0.02|sees=0.01'
TOWEL = 'ours|chin=0.06|wrong=0.02'
TARGETS = ('chest', 'middle', 'lower legs')
BODY = dict(sleeve='tubes', bib='tubes', blanket='real', towel='real')
WAIT = 10.0                                                             # s from letting go to the first look
FIELDS = ('task', 'person', 'kind', 'robot', 'gender', 'body', 'move', 'side', 'ran_n', 'run_ok', 'run_ok_20n', 'usual_rule', 'place_held', 'bad_held', 'place_10s', 'bad_10s', 'place_there', 'bad_there', 'place_back', 'bad_back',
          'move_n', 'rest_n', 'retreat_n', 'slope', 'closed', 'seconds', 'error')
FORCE = 10.0
ALL = dict(sleeve=0.75, bib=0.85, towel=0.75, blanket=0.70)               # mark 3 of PLAN.md
EYE = None                                                              # film_runs.py: called with the sleeve's scene, the time from letting go and how far up the sleeve is


class Shim:
    """What the tasks' own ways of measuring ask of a scene."""

    def __init__(self, **k):
        self.__dict__.update(k)


def in_place(task, place, bad):
    """The task's own rule for where the cloth is. ``bad``: the share of the face or head that is covered."""
    return float(place) >= (0.6 if task == 'sleeve' else 0.9) and float(bad) <= 0.02


# ------------------------------------------------------------------ the three stagings: each gives the scene 10 s after letting go
def sleeve(person):
    from tools.compare import sleeve as task
    from tools.compare.run import ROBOTS, SIX
    from tools.dressing_path.ring import ring_up
    from tools.let_go import second                                     # noqa: F401  before anything is compiled
    robot, cond = ROBOTS[person % 5], SIX[person // 5 % 6]
    env, way, _ = task.start(robot, cond, person)
    u = env.unwrapped
    m, d = u.sim.model, u.sim.data
    script, peak, track = task.method('script', u, way, person), 0.0, []
    driven = m.jnt_qposadr[m.actuator_trnid[u.robot_actuators, 0]]
    while True:
        track.append(d.qpos[driven].copy())
        _, _, term, trunc, info = env.step(np.clip(script.action(), -1, 1))
        peak = max(peak, info['total_force_on_human_newtons'])
        if EYE and u.iteration > u.EPISODE_STEPS - 10:
            EYE(u, (u.iteration - u.EPISODE_STEPS - 1) / 10, ring_up(u)[0])
        if term or trunc:
            break
    held = ring_up(u)[0]
    d.eq_active[[m.equality('cloth/hold%d' % k).id for k in u.sleeve.HELD]] = False
    far = np.concatenate([[0], np.cumsum(np.abs(np.diff(track, axis=0)).max(axis=1))])                 # the arm goes back the way it came, evenly, in 8 s
    back = [np.array([np.interp(s, far, q) for q in np.array(track).T]) for s in np.linspace(far[-1], 0, 80)]
    lie = d.xpos[u.shoulder_id] - d.xpos[u.elbow_id]                        # how steep the upper arm is, degrees
    slope, after = float(np.degrees(np.arcsin(lie[2] / np.linalg.norm(lie)))), 0.0
    for k in range(round(WAIT / u.control_dt)):
        u.iteration += 1
        d.ctrl[u.robot_actuators] = back[min(k, 79)]
        u.update_human_targets()
        u.sim.step()
        u._sense()
        after = max(after, u.robot_force_newtons)
        if EYE and (k < 20 or k % 5 == 0):
            EYE(u, (k + 1) / 10, ring_up(u)[0])

    def look(scene, moved):
        from assistive_mujoco.envs.agents.sleeve import Sleeve
        from assistive_mujoco.envs.human_params import human_params
        from assistive_mujoco.envs.util import sleeve_on_arm
        s, x = type(u.sleeve)(), scene.data.xpos
        assert isinstance(s, Sleeve)
        s.bind(Shim(model=scene.model, data=scene.data))
        ids = [scene.model.body('human/left_' + k).id for k in ('upperarm', 'forearm', 'hand')]
        r = human_params(u.gender).hand_radius
        return ring_up(Shim(sim=scene, sleeve=s, shoulder_id=ids[0], elbow_id=ids[1], wrist_id=ids[2], gender=u.gender, sleeve_state=sleeve_on_arm(*s.triangle_points(), *x[ids], r, r, r)))[0], 0.0
    ok = peak <= FORCE

    def longer(more):                                                   # for check.py: the same scene, so many seconds more
        for _ in range(round(more / u.control_dt)):
            u.iteration += 1
            u.update_human_targets()
            u.sim.step()
        u._sense()
        return d.flexvert_xpos.copy(), ring_up(u)[0]
    return dict(kind=cond, robot=robot, gender=u.gender, ran_n=peak, run_ok=ok, usual_rule=ok and held >= 0.6, place_held=held, bad_held=0.0, place_10s=ring_up(u)[0], bad_10s=0.0, retreat_n=after, slope=slope), \
        Shim(model=m, data=d, compiled=u.compiled_model(u.gender, u.model_variant(u.human_draws)), look=look, longer=longer, lying=False, dressed='left')


def wait_on(scene, more):
    """The robots stay where they went, for so many seconds more."""
    goals = [b.tip() for b in scene.bases]
    for _ in range(round(more / scene.sim.control_dt)):
        for b, g in zip(scene.bases, goals):
            b.command(g, 0.0, False)
        scene.sim.step()


def longer_of(scene, view):
    def longer(more):
        wait_on(scene, more)
        return scene.sim.data.flexvert_xpos.copy(), view.look()[0]
    return longer


def bib(person):
    from tools.bib_place.run import good, way_of
    from tools.bib_place.scene import Bib, View, Way
    held = []

    def watch(b, phase):
        if phase in ('close', 'lower'):
            held[:] = [b.view.look()]
    b = Bib(person, Way(**way_of(BIB)))
    r = dict(b.run(watch), error='')
    wait_on(b, WAIT - 4.0)

    def look(scene, moved):
        name = lambda g: scene.model.body(int(scene.model.geom_bodyid[g])).name                         # noqa: E731
        fake = Shim(sim=scene, human=Shim(geoms=scene.person), triangles=b.triangles, neck_geoms=[g for g in scene.person if name(g) in ('human/head', 'human/neck')], chair_geoms=[])
        if moved:
            return View(fake).look()
        b.view.bib = fake                                               # the first view of the body, with the cloth of now
        out = b.view.look()
        b.view.bib = b
        return out
    now = b.view.look()
    ok = r['cloth_n'] <= FORCE and r['neck_n'] <= 2 and max(r['robot_person_n'], r['robots_n']) <= 1 and r['robot_chair_n'] <= 5
    p = b.person
    return dict(kind=p.posture, robot='two Stretch', gender=p.gender, ran_n=r['cloth_n'], run_ok=ok, usual_rule=good(r, force=FORCE), place_held=held[0][0], bad_held=held[0][1], place_10s=now[0], bad_10s=now[1], closed=r['magnet']), \
        Shim(model=b.sim.model, data=b.sim.data, look=look, longer=longer_of(b, b.view), lying=False, dressed=None)


def on_bed(person, target=None):
    from tools.blanket_cover import run as blanket_run
    from tools.blanket_cover.scene import Area, Cover, Way
    held = []

    def watch(c, phase):
        if phase == 'lay down':
            held[:] = [c.area.look()]
    if target is None:
        c = Cover(person, Way(**blanket_run.way_of(BLANKET)))
    else:
        from tools.towel import run as towel_run
        from tools.towel.scene import Lay, Target
        from tools.towel.scene import Way as TowelWay
        w = towel_run.way_of(TOWEL)
        w['length'] = w.pop('lengths', {}).get(target, TowelWay.length)
        c = Lay(person, target, TowelWay(**w))
    r = dict(c.run(watch), error='')
    wait_on(c, WAIT - 4.0)

    def look(scene, moved):
        fake = Shim(sim=scene, human=Shim(geoms=scene.person), triangles=c.triangles)
        if moved:
            a = Area(fake)
            if target is not None:
                a.__class__ = Target
                a.aim(target, c.way)
            return a.look()
        c.area.cover = fake
        out = c.area.look()
        c.area.cover = c
        return out
    now = c.area.look()
    limit = lambda f: r['cloth_n'] <= f and max(r['robot_person_n'], r['robots_n']) <= 1 and r['robot_bed_n'] <= 5 and r['head_max'] <= 0.10       # noqa: E731
    rule = blanket_run.good(r, force=FORCE) if target is None else towel_run.good(dict(r, target_min=r['cover_min']), force=FORCE)
    p = c.person
    return dict(kind=p.pose, robot='two Stretch', gender=p.gender, ran_n=r['cloth_n'], run_ok=limit(FORCE), run_ok_20n=limit(20.0) if target is None else '', usual_rule=rule, place_held=held[0][0], bad_held=held[0][1],
                place_10s=now[0], bad_10s=now[1]), Shim(model=c.sim.model, data=c.sim.data, look=look, longer=longer_of(c, c.area), lying=True, dressed=None)


def blanket(person):
    return on_bed(person)


STAGES = dict(sleeve=sleeve, bib=bib, blanket=blanket, **{'towel, ' + t: (lambda p, t=t: on_bed(p, t)) for t in TARGETS})


def cloth_on_person(scene):
    """The sum of the cloth's forces on the person now, N."""
    import mujoco
    m, d, f, total = scene.model, scene.data, np.zeros(6), 0.0
    on = set(scene.person)
    for i in range(d.ncon):
        c = d.contact[i]
        if c.efc_address >= 0 and (c.geom[0] in on or c.geom[1] in on):
            mujoco.mj_contactForce(m, d, i, f)
            total += float(np.linalg.norm(f[:3]))
    return total


def person_rows(job, moves=None, watch=None):
    """All movements of one person after one task. ``watch(scene, move)`` is called ten times a second."""
    from tools.let_go import second as two
    from tools.let_go.moves import HELD, LYING, SECONDS, SITTING, Person
    task, person = job
    assert person not in LOCKED, 'these people are locked for the final test'
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true' and os.environ.get('ASSISTIVE_BODY', 'tubes') == BODY[task.split(',')[0]], 'friction or body not set as this task needs'
    t = time.time()
    moves = moves or (SITTING if task in ('sleeve', 'bib') else LYING)
    head = dict(task=task, person=person, body=BODY[task.split(',')[0]], error='')
    try:
        got, s = STAGES[task](person)
        head.update(got)
        scene = two.Second(s.model, s.data, getattr(s, 'compiled', None))
        who = Person(scene, person, s.lying, s.dressed)
    except Exception as x:                                                                               # noqa: BLE001
        from tools.tuned_script import run as script
        script._ENVS.clear()
        return [dict(head, move=v, run_ok=0, usual_rule=0, error='%s: %s' % (type(x).__name__, str(x)[:100]), seconds=round(time.time() - t)) for v in moves]
    out = []
    for v in moves:
        row = dict(head, move=v, side=dict(arm=who.arm, knee=who.leg, trunk=who.side).get(v, ''))
        try:
            scene.back()
            row['rest_n'], most, path = cloth_on_person(scene), 0.0, who.path(v)
            for k in range(round(SECONDS / 0.1)):
                scene.lead(path, 0.1)
                most = max(most, cloth_on_person(scene))
                if watch:
                    watch(scene, v)
                if k + 1 == round(HELD / 0.1):
                    row['place_there'], row['bad_there'] = s.look(scene, v in ('trunk', 'arm', 'knee'))
            row['place_back'], row['bad_back'] = s.look(scene, False)
            row['move_n'] = most
        except Exception as x:                                                                           # noqa: BLE001
            row['error'] = '%s: %s' % (type(x).__name__, str(x)[:100])
        out.append(row)
    for row in out:
        row['seconds'] = round(time.time() - t)
    return [{k: round(float(v), 4) if isinstance(v, (float, np.floating)) else int(v) if isinstance(v, (bool, np.bool_)) else v for k, v in row.items()} for row in out]


# ------------------------------------------------------------------ counting
def read(paths):
    R = [r for p in paths for r in csv.DictReader(open(p))]
    for r in R:                                                         # the test's rows of a run that stopped say False
        r.update({k: int(r[k] in ('1', 'True')) for k in ('run_ok', 'run_ok_20n', 'usual_rule')})
    return R


def stages(r, ok='run_ok'):
    """(held, after 10 s, after the movement): the force rule of the run, and the cloth in place then; after the movement: in the new posture and back again."""
    if r['error']:
        return False, False, False
    ok = [bool(int(r[ok])) and in_place(r['task'], r['place_' + k], r['bad_' + k]) for k in ('held', '10s', 'there', 'back')]
    return ok[0], ok[1], ok[1] and ok[2] and ok[3]


def summarize(paths):
    R = read(paths)
    pct = lambda k, n: '%3.0f %% (%d of %d)' % (100 * k / n, k, n) if n else '-'                          # noqa: E731
    names = list(dict.fromkeys(r['task'] for r in R))
    for task in names + (['towel, all'] if sum(t.startswith('towel') for t in names) > 1 else []):
        v = [r for r in R if r['task'] == task or task == 'towel, all' and r['task'].startswith('towel')]
        one = [r for r in v if r['move'] == 'still']
        s = [stages(r) for r in one]
        print('%s, body %s: errors %d | usual rule %s | force rule kept %s | held %s | 10 s after %s' % (
            task, v[0]['body'], sum(bool(r['error']) for r in one), pct(sum(int(r['usual_rule']) for r in one), len(one)), pct(sum(int(r['run_ok']) for r in one), len(one)), pct(sum(a for a, _, _ in s), len(s)), pct(sum(b for _, b, _ in s), len(s))))
        if task == 'blanket':
            print('    with up to 20 N on the person: ' + ', '.join('%s %s' % (m, pct(sum(stages(r, 'run_ok_20n')[2] for r in v if r['move'] == m), len(one))) for m in dict.fromkeys(r['move'] for r in v)))
        for m in dict.fromkeys(r['move'] for r in v):
            q = [(r, stages(r)) for r in v if r['move'] == m]
            was = [(r, z) for r, z in q if z[1]]
            f = lambda k: np.median([float(r['place_' + k]) for r, _ in was] or [np.nan])                 # noqa: E731
            print('    %-8s after it %s | stays, of those in place before %s | middle: %.2f before, %.2f in the new posture, %.2f back | cloth on the person at most, middle %.1f N' % (
                m, pct(sum(z[2] for _, z in q), len(q)), pct(sum(z[2] for _, z in was), len(was)), f('10s'), f('there'), f('back'), np.median([float(r['move_n']) for r, _ in was] or [np.nan])))


def marks(paths):
    """The marks of PLAN.md, for each cloth."""
    R = read(paths)
    say = lambda k, n, least: '%3.0f %% (%d of %d) %s' % (100 * k / max(n, 1), k, n, 'met' if n and k >= least * n else 'MISSED')      # noqa: E731
    for cloth in dict.fromkeys(r['task'].split(',')[0] for r in R):
        by = {}
        for r in R:
            if r['task'].split(',')[0] == cloth:
                by.setdefault(r['move'], []).append(stages(r))
        held, after = sum(a for a, _, _ in by['still']), sum(b for _, b, _ in by['still'])
        both, n = sum(a and b for a, b, _ in by['still']), len(by['still'])
        worst = min((m for m in by if m != 'still'), key=lambda m: sum(c for _, _, c in by[m]))
        k = sum(c for _, _, c in by[worst])
        print('%-8s 1. letting go %s | 2. moving, worst: %s %s | 3. all together %s      (held %d, after 10 s %d, of %d)' % (cloth, say(both, held, 0.9), worst, say(k, after, 0.9), say(k, n, ALL[cloth]), held, after, n))


def people_of(text):
    return [p for part in text.split(',') for lo, hi in [(part.split('-') * 2)[:2]] for p in range(int(lo), int(hi) + 1)]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--tasks', default='sleeve;bib')
    a.add_argument('--people')
    a.add_argument('--workers', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--summarize', nargs='+')
    a = a.parse_args()
    if a.summarize:
        summarize(a.summarize)
        return marks(a.summarize)
    tasks = list(itertools.chain(*[['towel, ' + t for t in TARGETS] if t == 'towel' else [t] for t in a.tasks.split(';')]))
    jobs = [(t, p) for t in tasks for p in people_of(a.people)]
    if 'sleeve' in tasks:                                               # the same robot and kind of arm together: a worker keeps one scene
        jobs.sort(key=lambda j: (j[0] != 'sleeve', j[1] % 5, j[1] // 5 % 6) if j[0] == 'sleeve' else (True, 0, 0))
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=8) as pool:
        w = csv.DictWriter(f, FIELDS, restval='')
        w.writeheader()
        for rows in pool.imap_unordered(person_rows, jobs):
            w.writerows(rows)
            f.flush()
    summarize([a.out])
    marks([a.out])


if __name__ == '__main__':
    main()
