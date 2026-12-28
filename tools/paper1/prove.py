"""Does the check catch every value? Each one is changed on purpose, one at a time, and has to be reported under its own name (hub card 531).

    python -m tools.paper1.prove --part "sleeve on, usual" --person 604000 --out FOLDER           # in a scene that is ready to run
    python -m tools.paper1.prove --switches --part "sleeve on, usual" --person 604000 --out FOLDER    # a switch of the table changed before the scene is compiled, one process each

Exit code 1 if a change went unseen or if the unchanged scene is not the plan's (but for what waits for a repair: that is put right by hand first, then changed).
"""
import argparse
import csv
import os
import subprocess
import sys

import mujoco
import numpy as np

from tools.paper1 import check, run, table

FIELDS = ('part', 'person', 'changed', 'to', 'must_be_seen_in', 'seen', 'seen_as')


def put_right(g, sim):
    """The hold on the sleeve as the plan wants it, so that a change of it can be seen by itself."""
    m, d = sim.model, sim.data
    want = table.GRIP[g.task]
    if 'original' not in want or all(x[3] for x in check.grip_items(g.task, m, d, *([m.body('cloth/hand2').id] if g.task == 'sleeve off' else []))):
        return
    cloth, only = set(m.flex_vertbodyid[:m.flex_vertnum[0]].tolist()), m.body('cloth/hand2').id if g.task == 'sleeve off' else None
    each = want['original'] * check.pull_at_1mm((want['hold']['solref'], 1.0), (*want['hold']['solimp'], want['hold']['width']), 1 / want['mass']) / want['points']
    for e in held(m, d, only):
        p = [int(x) for x in (m.eq_obj1id[e], m.eq_obj2id[e]) if x in cloth][0]
        m.body_mass[p] = want['original'] * want['mass'] / want['points']
        m.eq_solimp[e, :3] = 0.98, 0.98, 0.001
        lo, hi = 1e-4, 1 - 1e-9
        for _ in range(80):                                                # the impedance that gives this force
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if check.pull_at_1mm(m.eq_solref[e], (mid, mid, 0.001), m.body_invweight0[p, 0]) < each else (lo, mid)
        if lo > 0.9999:                                                    # MuJoCo goes no higher: then a shorter time
            f = check.pull_at_1mm(m.eq_solref[e], (0.9999, 0.9999, 0.001), m.body_invweight0[p, 0])
            m.eq_solref[e, 0] *= (f / each) ** 0.5
        m.eq_solimp[e, :2] = min(lo, 0.9999)


def held(m, d, only):
    return [e for e in range(m.neq) if m.eq_type[e] == mujoco.mjtEq.mjEQ_CONNECT and d.eq_active[e] and (only is None or only in (m.eq_obj1id[e], m.eq_obj2id[e]))]


def changes(g, sim, wrong, eye, at_hold):
    """[(what, to what, the item that must report it, a function that does it)]."""
    m, d = sim.model, sim.data
    cloth = m.flex_vertbodyid[:m.flex_vertnum[0]]
    out = []

    def number(what, to, item, x, k, v):
        out.append((what, to, item, lambda: x.__setitem__(k, v)))
    only = m.body('cloth/hand2').id if g.task == 'sleeve off' else None
    if at_hold or g.task != 'sleeve off':
        e = held(m, d, only)
        number('one attachment let go', '', 'grip: ', d.eq_active, e[-1], False)
        number('one attachment ten times softer', '', 'grip: ', m.eq_solimp, (e[0], slice(0, 2)), 1 - 10 * (1 - m.eq_solimp[e[0], :2]))
        if 'original' in table.GRIP[g.task]:
            p = [int(m.eq_obj1id[k]) for k in e]
            number('held points 2 % heavier', '', 'grip: mass', m.body_mass, p, m.body_mass[p] * 1.02)
            number('every attachment 12 % weaker', '', 'grip: force', m.eq_solref, (e, 0), m.eq_solref[e, 0] * np.where(m.eq_solref[e, 0] < 0, 0.88, 1.07))
        else:
            number('every attachment 14 % weaker', '', 'grip: force', m.eq_solref, (e, 0), m.eq_solref[e, 0] * 1.08)
    if at_hold:
        return out
    for k, v in dict(timestep=m.opt.timestep * 2).items():
        out.append(('time step', v, 'step', lambda: setattr(m.opt, 'timestep', v)))
    out.append(('steps between two orders', sim.n_substeps // 2, 'time between', lambda: setattr(sim, 'n_substeps', sim.n_substeps // 2)))
    for k, v in table.SOLVER.items():
        to = {'cone': 0, 'solver': 1, 'integrator': 0, 'jacobian': 0}.get(k, v + 1 if isinstance(v, int) else v * 10)
        out.append(('opt.' + k, to, 'solver: ' + k, lambda k=k, to=to: setattr(m.opt, k, to)))
    f = m.flex_friction[0, 0]
    number('friction of the cloth', f + 0.01, 'cloth: friction', m.flex_friction, (0, 0), f + 0.01)
    number('priority of the cloth', 0, 'contact: the cloth', m.flex_priority, 0, 0)
    number('response time', 0.02, 'contact: response', m.flex_solref, (0, 0), 0.02)
    number('softness of all points', '10 %', 'contact: stiffness inside', m.flex_solimp, (0, slice(0, 2)), 1 - 1.1 * (1 - m.flex_solimp[0, :2]))
    _, edge = check.area_and_edge(d.flexvert_xpos[:len(cloth)], m.flex_elem[:3 * m.flex_elemnum[0]].reshape(-1, 3))
    one = cloth[np.flatnonzero(edge)[0]]
    number('softness of one point of the edge', '5 %', 'contact: stiffness at the edge', m.body_invweight0, (one, 0), m.body_invweight0[one, 0] * 1.05)
    from tools.skin_contact import skin, spots
    kind = skin.BODIES[skin.chosen()]
    out.append(('stiffness that is shared out', '5 % more', 'contact: stiffness of every point', lambda: skin.BODIES.__setitem__(skin.chosen(), (kind[0] * 1.05, *kind[1:]))))
    out.append(('sharing out switched off', '', 'contact: a point presses once', lambda: setattr(type(sim), 'cloth_spots', None)))
    number('weight of the cloth', '3 % more', 'cloth: kg', m.body_mass, cloth, m.body_mass[cloth] * 1.03)
    number('thickness of the cloth', '1 mm', 'cloth: half its thickness', m.flex_radius, 0, m.flex_radius[0] + 0.001)
    t = [e for e in range(m.neq) if m.eq_type[e] == mujoco.mjtEq.mjEQ_FLEX][0]
    number('threads give more', '', 'cloth: how its threads give', m.eq_solimp, (t, 0), m.eq_solimp[t, 0] - 0.01)
    number('size of the cloth', '1 % larger', 'cloth: size', m.body_pos, cloth, m.body_pos[cloth] * 1.01)
    if m.ntendon:
        number('bending springs', '10 % stiffer', 'cloth: bending', m.tendon_stiffness, slice(None), m.tendon_stiffness * 1.1)
    arm = m.geom('human/left_upperarm').id
    number('the upper arm lets cloth through', '', 'contact: every part', m.geom_contype, arm, m.geom_contype[arm] & ~check.BIT)
    low = m.geom_size[arm, 0]
    number('thickness of the arm', '30 % more', 'body: ', m.geom_size, (arm, 0), low * 1.3)
    if g.body == 'real':
        c = m.geom('human/chest').id
        number('depth of the chest', '3 % more', 'body: chest', m.geom_size, (c, 0), m.geom_size[c, 0] * 1.03)
    for side in ('left', 'right'):
        w = m.geom('human/%s_forearm' % side).id
        number('%s wrist' % side, 'forearm 2 mm shorter', 'wrist: ' + side, m.geom_size, (w, 1), m.geom_size[w, 1] - 0.001)
    if g.task in ('blanket', 'towel'):
        b = [i for i in range(m.ngeom) if m.geom(i).name.startswith('furniture/cloth_bed')]
        number('friction of one piece of the mattress', 2.5, 'mattress: friction', m.geom_friction, (b[0], 0), 2.5)
        number('priority of the mattress', 0, 'mattress: its own', m.geom_priority, b, 0)
        out.append(('error of the edge', '10 % more', 'error of the edge', lambda: eye.__imul__(1.1)))
    out.append(('error of the place', '10 % more', 'error of the body', lambda: wrong.__imul__(1.1)))
    return out


def keep(sim, wrong, eye):
    """Everything that a change can touch; returns the function that puts it back."""
    from tools.skin_contact import skin
    m, d = sim.model, sim.data
    was = {k: v.copy() for k, v in check.arrays(m).items() if not k.startswith('opt.')}
    opt = {k: getattr(m.opt, k) for k in (*table.SOLVER, 'timestep')}
    more = sim.n_substeps, d.eq_active.copy(), type(sim).cloth_spots, dict(skin.BODIES), None if wrong is None else wrong.copy(), None if eye is None else eye.copy()

    def back():
        now = check.arrays(m)
        for k, v in was.items():
            if v.size and not np.array_equal(now[k], v):
                now[k][...] = v
        for k, v in opt.items():
            setattr(m.opt, k, v)
        sim.n_substeps, d.eq_active[:], type(sim).cloth_spots = more[:3]
        skin.BODIES.clear(), skin.BODIES.update(more[3])
        for x, v in ((wrong, more[4]), (eye, more[5])):
            if x is not None:
                x[...] = v
    return back


def in_scene(part, person, place, rows):
    task, _ = table.split(part)

    def then(g, sim, again, wrong, eye):
        at_hold = bool(g.grips)
        first = keep(sim, wrong, eye)
        if at_hold or task != 'sleeve off':
            put_right(g, sim)
        base = [x for x in again() if not x[3]]
        rows.append(dict(part=part, person=person, changed='nothing' + (', the hand has the cloth' if at_hold else ''), to='', must_be_seen_in='nothing', seen=int(not base), seen_as=check.said(base)))
        back = keep(sim, wrong, eye)
        L = [(*c, again) for c in changes(g, sim, wrong, eye, at_hold)]
        if not at_hold:
            L.append(('force read only every 0.1 s', '', 'force read', lambda: None, lambda: again(False)))
        for what, to, item, do, look in L:
            do()
            try:
                bad = [x for x in look() if not x[3]]
            finally:
                back()
            hit = [x for x in bad if x[0].startswith(item)]
            rows.append(dict(part=part, person=person, changed=what, to=to, must_be_seen_in=item, seen=int(bool(hit)), seen_as=check.said(hit)))
        first()
        if at_hold or task != 'sleeve off':
            raise check.Enough()
    g = run.guard(part, True, False, then)
    m = table.METHODS[table.split(part)]['S'][0]
    job = run.planned(part, [m], [person])[m, place, str(person)]
    g.begin(job, place)
    from tools.compare import run as command
    if task.startswith('sleeve'):
        os.environ['TASK'] = task
    try:
        r = command.one(job)
        raise SystemExit('the run went on to its end: %s' % r.get('error'))
    except check.Enough:
        pass


def outside(part, rows, person):
    """What is looked at before any scene: the switches, the program, the networks, the rules."""
    import tempfile
    for k, v in table.switches(part).items():
        env = dict(os.environ, **{k: 'something else'})
        rows.append(dict(part=part, person=person, changed='switch ' + k, to='something else', must_be_seen_in='switch', seen=int([x[0] for x in check.environment(part, env)] == ['switch ' + k]), seen_as=check.said(check.environment(part, env))))
    env = dict(os.environ, ASSISTIVE_NEW='1')
    rows.append(dict(part=part, person=person, changed='a switch that the table does not know', to='1', must_be_seen_in='switch', seen=int(len(check.environment(part, env)) == 1), seen_as=check.said(check.environment(part, env))))
    was, mujoco.__version__ = mujoco.__version__, '4.1.0'
    bad = check.program()
    mujoco.__version__ = was
    rows.append(dict(part=part, person=person, changed='MuJoCo', to='4.1.0', must_be_seen_in='MuJoCo', seen=int('MuJoCo' in [x[0] for x in bad]), seen_as=check.said(bad)))
    bad = check.program('0' * 40)
    rows.append(dict(part=part, person=person, changed='commit', to='0000', must_be_seen_in='commit', seen=int('commit' in [x[0] for x in bad]), seen_as=check.said(bad)))
    for m in filter(check.network, run.methods_for(part)):
        path = check.network(m)
        with open(os.path.expanduser(path), 'rb') as f:
            data = bytearray(f.read())
        data[len(data) // 2] ^= 1
        with tempfile.NamedTemporaryFile(suffix='.npz') as f:
            f.write(data)
            f.flush()
            bad = check.networks([m.replace(path, f.name)], {f.name: table.FILES[path]})
        ok = not check.networks([m])
        rows.append(dict(part=part, person=person, changed=path, to='one bit', must_be_seen_in='network', seen=int(ok and len(bad) == 1), seen_as=check.said(bad)))


def compiled(part, person, rows):
    """A switch with another value before the scene is compiled. The look at the environment is left out, so only the model can give it away."""
    task, body = table.split(part)
    other = [('ASSISTIVE_FRICTION', 'old'), ('ASSISTIVE_CLOTH_SKIN', ''), ('ASSISTIVE_CLOTH_SKIN', 'arm'), ('ASSISTIVE_CLOTH_SKIN', 'soft end'), ('ASSISTIVE_WRIST', ''), ('ASSISTIVE_STEP', '0.01' if task == 'bib' else '0.0025')]
    if task.startswith('sleeve'):
        other += [('ASSISTIVE_CLOTH_MESH', '1'), ('ASSISTIVE_CLOTH_MESH', '3'), ('ASSISTIVE_GRIP', '')]
    if body == 'real':
        other += [('ASSISTIVE_CHEST', 'trunk')]
        other += [('ASSISTIVE_ROOM', 'arm')] if task.startswith('sleeve') else []
    if task != 'sleeve on':
        other += [('ASSISTIVE_MORE', '|wrong=0.03'), ('ASSISTIVE_MORE', '|friction=0.65'), ('ASSISTIVE_MORE', '|density=0.2')]
    else:
        other += [('ASSISTIVE_MORE', '|friction=0.65'), ('ASSISTIVE_WRONG', '0.04')]
    for k, v in other:
        env = dict(os.environ, **{k: v})
        r = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'tools.paper1.prove', '--one', '--part', part, '--person', str(person)], env=env, cwd=run.ROOT, capture_output=True, text=True)
        said = [x[6:] for x in r.stdout.splitlines() if x.startswith('SEEN: ')]
        rows.append(dict(part=part, person=person, changed='compiled with ' + k, to=v, must_be_seen_in='the model', seen=int(bool(said)), seen_as=said[0] if said else (r.stdout + r.stderr)[-300:]))


def one(part, person):
    check.environment = lambda *_: []
    place = table.PLACES.get(table.split(part)[0], ('',))[0]
    m = table.METHODS[table.split(part)]['S'][0]
    made = dict(commit='', machine='', body='')
    r = run.one((part, 'S', m, place, run.planned(part, [m], [person])[m, place, str(person)], made, True, True))
    print('SEEN: ' + r['stop'] if 'stop' in r else 'not seen')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--part', required=True)
    a.add_argument('--person', type=int, required=True)
    a.add_argument('--switches', action='store_true')
    a.add_argument('--one', action='store_true', help=argparse.SUPPRESS)
    a.add_argument('--out')
    a = a.parse_args()
    run.people_for('check', str(a.person))
    if not os.environ.get('PAPER1_INSIDE'):
        return subprocess.run([sys.executable, '-W', 'ignore', '-m', 'tools.paper1.prove', *sys.argv[1:]], env=run.clean(a.part), cwd=run.ROOT).returncode
    if a.one:
        return one(a.part, a.person)
    rows = []
    if a.switches:
        compiled(a.part, a.person, rows)
    else:
        outside(a.part, rows, a.person)
        in_scene(a.part, a.person, table.PLACES.get(table.split(a.part)[0], ('',))[0], rows)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, '%s_%s.csv' % ('compiled' if a.switches else 'changed', a.part.replace(', ', '_').replace(' ', '_'))), 'w', newline='') as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    missed = [r for r in rows if not r['seen']]
    print('%s: %d of %d as it must be' % (a.part, len(rows) - len(missed), len(rows)))
    for r in missed:
        print('   NOT SEEN: %s %s | %s' % (r['changed'], r['to'], r['seen_as']))
    return int(bool(missed))


if __name__ == '__main__':
    from tools.paper1 import prove
    sys.exit(prove.main())
