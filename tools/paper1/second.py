"""Two other programs beside the runner, to check what it writes down in sleeve off (wiki page Paper-1-Next-Experiments, section 6, numbers 1 and 2). Only for people who were used before.

    python -m tools.paper1.second run --how stops --part "sleeve off, usual" --methods S,P --people 612000-612009 --workers 8 --out FOLDER
    python -m tools.paper1.second run --how eyes  --part "sleeve off, usual" --methods P,M --people 612000-612009 --workers 8 --out FOLDER
    python -m tools.paper1.second same --old FROZEN1.csv FROZEN2.csv ... --new NEW.csv ... --stops STOPS.csv ... --eyes EYES.csv ...

stops   takes no note of the 300th step. The removal really ends there, and the task's ordinary end judges what it has. Its result must be what the runner noted of a run that went on.
eyes    before every look of the network it builds what the network would have read WITHOUT the masking, and measures the cloth's force on the person anew from MuJoCo's contacts, one by one, and the pull on the hand from the
        ties' own rows. After every physics step it measures the whole force on the person anew. Only place 62 may differ, there must be 0 (masked) or the force (not masked), and the hardest press must be the row's.
same    compares: the frozen version's rows (commit c6e5a36d, no note) with the runner's, every field but the computing time, the commit and the new columns; then both programs above with the runner's rows.
"""
import argparse
import csv
import json
import os
import subprocess
import sys

from tools.paper1 import beside, run, table

SAID = ('looks', 'other_places', 'masked_wrong', 'force_wrong_n', 'pull_wrong_n', 'force_most', 'pull_most', 'peak_again')
ABOUT = ('commit', 'seconds', *beside.COLUMNS)                              # what may differ between the frozen version's row and the runner's
TINY = 1e-6                                                                 # N; the network reads 32-bit numbers, where it is 1e-5


class Stop(BaseException):
    """The 300 steps are over. Not an Exception: the task must not take it for a crash."""


def stops():
    """The removal ends after ``table.DEADLINE`` steps, and the runner takes no note."""
    from tools.sleeve_off import run as off
    episode = off.episode

    def short(*a, **k):
        inner = off.undress

        def undress(u, t, go, **kw):
            if undress.busy:                                               # the script calls itself again: still the same removal
                return inner(u, t, go, **kw)
            undress.busy, steps = True, 0

            def until(action):
                nonlocal steps
                go(action)
                steps += 1
                if steps >= table.DEADLINE:
                    raise Stop
            try:
                return inner(u, t, until, **kw)
            except Stop:
                return 0.0
            finally:
                undress.busy = False
        undress.busy, off.undress = False, undress
        try:
            return episode(*a, **k)
        finally:
            off.undress = inner
    off.episode = short
    beside.Beside.install = lambda s, masked: s.__dict__.update(looks=1) or s      # the runner stops a batch whose network nobody saw look; here nobody is to look
    beside.Beside.row = lambda s, r: ({}, '')
    return lambda: {}


def eyes():
    """Reads everything a second time, by other ways than the runner and the senses."""
    import mujoco
    import numpy as np

    from assistive_mujoco.core.sim import Simulator
    from tools.compare import rl_off
    from tools.sleeve_off import run as off
    it = dict(looks=0, other_places=0, masked_wrong=0, force_wrong_n=0.0, pull_wrong_n=0.0, force_most=0.0, pull_most=0.0, peak_again=0.0)
    now, see, layers, physics, episode = dict(u=None, on=False, masked=False), rl_off.Senses.see, rl_off.layers, Simulator.physics_step, off.episode

    class Plain(rl_off.Senses):
        force = 0.0                                                       # its own, so that the masking of the parent class does not reach it

    def forces(u):
        """(cloth, robot) on the person, N, contact by contact."""
        m, d, f, cloth, robot = u.sim.model, u.sim.data, np.zeros(6), 0.0, 0.0
        for i in range(d.ncon):
            c = d.contact[i]
            on = [g for g in c.geom if g >= 0 and m.body(int(m.geom_bodyid[g])).name.startswith('human/')]
            if not on or c.efc_address < 0:
                continue
            mujoco.mj_contactForce(m, d, i, f)
            if max(c.flex) >= 0:
                cloth += float(np.sqrt(f[0] ** 2 + f[1] ** 2 + f[2] ** 2))
            elif len(on) == 1 and not m.body(int(m.geom_bodyid[c.geom[0] + c.geom[1] - on[0]])).name.startswith(('furniture', 'world')):
                robot += float(f[0])
        return cloth, robot

    def pull(u, held):
        d, out = u.sim.data, np.zeros(3)
        for r in range(d.nefc):
            if d.efc_type[r] == mujoco.mjtConstraint.mjCNSTR_EQUALITY and int(d.efc_id[r]) in held:
                n = sum(1 for q in range(r) if d.efc_type[q] == mujoco.mjtConstraint.mjCNSTR_EQUALITY and d.efc_id[q] == d.efc_id[r])
                out[n] -= d.efc_force[r]
        return out

    def seen(s):
        before = {k: v for k, v in s.__dict__.items()}
        x = see(s)
        if type(s) is Plain:
            return x
        u, plain = s.u, Plain.__new__(Plain)
        plain.__dict__.update({k: v for k, v in before.items() if k != 'force'})
        cloth = forces(u)[0] if s.k else 0.0                                # before its first order the network is told no force
        plain.force = cloth
        full, hand = see(plain), pull(u, {int(s.u.sleeve.grab_eq[k]) for k in s.f.held})
        want = 0.0 if now['masked'] else min(cloth, 30.0) / 10
        it['other_places'] += int((np.delete(x, table.FORCE_AT) != np.delete(full, table.FORCE_AT)).any())
        it['masked_wrong'] += int(x[table.FORCE_AT] != 0) if now['masked'] else 0
        it['force_wrong_n'] = max(it['force_wrong_n'], 10 * abs(float(x[table.FORCE_AT]) - want))
        it['pull_wrong_n'] = max(it['pull_wrong_n'], float(np.abs(10 * x[55:58] - np.clip(hand, -30, 30)).max()))
        it['force_most'], it['pull_most'] = max(it['force_most'], cloth), max(it['pull_most'], float(np.linalg.norm(hand)))
        now['x'] = x.copy()
        return x

    def network(w, x):
        assert (np.asarray(x) == now['x']).all(), 'the network got something else than the senses gave'
        it['looks'] += 1
        return layers(w, x)

    def step(sim):
        physics(sim)
        if now['on'] and now['u'] is not None and now['u'].sim is sim:
            it['peak_again'] = max(it['peak_again'], sum(forces(now['u'])))

    def whole(*a, **k):
        inner = off.undress

        def undress(u, t, go, **kw):
            if now['on']:
                return inner(u, t, go, **kw)
            now.update(u=u, on=True)

            def then(action):
                go(action)
                it['peak_again'] = max(it['peak_again'], sum(forces(u)))      # the step ends with one more reading of the state it has reached
            try:
                return inner(u, t, then, **kw)
            finally:
                now['on'] = False
        off.undress = undress
        try:
            return episode(*a, **k)
        finally:
            off.undress = inner
    rl_off.Senses.see, rl_off.layers, Simulator.physics_step, off.episode = seen, network, step, whole
    return lambda: dict(it), now


def one(pipe, job):
    how, work = job
    try:
        if how == 'stops':
            said = stops()
        else:
            said, now = eyes()
            now['masked'] = work[2].endswith(table.MASK)
        r = run.one(work)
        pipe.send(dict(r, said=said()) if 'row' in r else r)
    except BaseException as x:                                             # noqa: BLE001
        pipe.send(dict(stop='%s: %s' % (type(x).__name__, x)))
    pipe.close()


def inside(a):
    from tools.compare.sizes import body as body_name
    from tools.paper1 import check
    people, methods = run.people_for('check', a.people), run.methods_for(a.part, a.methods.split(',') if a.methods else None)
    wrong = check.environment(a.part) + check.program() + check.rules(table.split(a.part)[0]) + check.networks(methods)
    run.need(not wrong, 'nothing was run: ' + check.said(wrong))
    made = dict(commit=check.git('rev-parse', 'HEAD'), machine='%s, %s, %s' % (run.platform.node(), run.platform.machine(), run.processor()), body=body_name())
    jobs = run.planned(a.part, methods, people)
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, '%s_%s_%s.csv' % (a.how, a.part.replace(', ', '_').replace(' ', '_'), a.people))
    run.need(not os.path.exists(path), path + ' is there already')
    with open(path, 'w', newline='') as f:
        w, n = csv.DictWriter(f, (*run.fields(), *(SAID if a.how == 'eyes' else ()))), 0
        w.writeheader()
        for r in run.fresh([(a.how, (a.part, methods[k[0]], k[0], k[1], j, made, True, False)) for k, j in jobs.items()], a.workers, one):
            run.need('stop' not in r, 'STOPPED: ' + r.get('stop', ''))
            w.writerow(dict(r['row'], **r['said']))
            f.flush()
            n += 1
            print('%d of %d  %s %s' % (n, len(jobs), r['row']['person'], r['row']['method']), flush=True)
    return 0


# ---------------------------------------------------------------- comparing
def rows_of(paths):
    out = {}
    for p in paths or ():
        with open(p, newline='') as f:
            for r in csv.DictReader(f):
                k = r['part'], r['method'], int(r['person'])
                run.need(k not in out, '%s: %s twice' % (p, k))
                out[k] = r
    return out


def inner(r, *without):
    """All of a row but the computing time and what is named, ``raw`` opened."""
    raw = {'raw ' + k: v for k, v in json.loads(r['raw'] or '{}').items() if k != 'seconds'}
    return dict({k: v for k, v in r.items() if k not in (*ABOUT, *without, 'raw')}, **raw)


def same(old, new, stop, eye):
    """(what was compared, what is wrong)."""
    said, wrong = [], []
    both = sorted(set(old) & set(new))
    for k in both:
        a, b = inner(old[k]), inner(new[k])
        wrong += ['%s: %s was %s, is %s' % (k, x, a.get(x), b.get(x)) for x in sorted(set(a) | set(b)) if a.get(x) != b.get(x)]
    late = [k for k in both if not new[k]['start'] and not new[k]['error'] and json.loads(new[k]['raw']).get('off_steps', 0) > table.DEADLINE]
    said.append('without and with the note: %d runs of %d people, %d fields each; %d of them went on after step %d, %d were left out' % (len(both), len({(k[0], k[2]) for k in both}), len(inner(new[both[0]])) if both else 0, len(late), table.DEADLINE, sum(bool(new[k]['start']) for k in both)))
    wrong += ['%s: only the frozen version has it' % (k,) for k in set(old) - set(new)]
    n = {'went on': 0, 'had ended': 0, 'left out': 0, 'another verdict than at the end': 0}
    for k, r in sorted(stop.items()):
        b = new.get(k)
        if b is None:
            wrong.append('%s: only the program that stops has it' % (k,))
            continue
        if r['start'] or b['start']:
            n['left out'] += 1
            wrong += ['%s: %s against %s' % (k, r['start'], b['start'])] if r['start'] != b['start'] or b['good_30'] != '0' else []
            continue
        if r['error'] or b['error']:
            wrong.append('%s: an error, look at it: %s | %s' % (k, r['error'], b['error']))
            continue
        x, y = json.loads(r['raw']), json.loads(b['raw'])
        got = dict(steps_30=float(x['off_steps']), rings_30=float(x['rings_left']), peak_30=float(x['off_n']), grips_30=float(r['grips']), crossed_30=float(r['crossed']), good_30=float(r['good']), good15_30=float(r['good15']))
        wrong += ['%s: %s noted %s, the run that stops there has %s' % (k, c, b[c], v) for c, v in got.items() if float(b[c]) != v]
        if y['off_steps'] > table.DEADLINE:
            n['went on'] += 1
            n['another verdict than at the end'] += (b['good_30'], b['good15_30']) != (b['good'], b['good15'])
        else:
            n['had ended'] += 1
            p, q = inner(r), inner(b)
            wrong += ['%s: %s is %s, not %s, although it ended in time' % (k, c, p.get(c), q.get(c)) for c in sorted(set(p) | set(q)) if p.get(c) != q.get(c)]
    said.append('against a program that stops at step %d: %d runs: %s' % (table.DEADLINE, len(stop), ', '.join('%s %d' % x for x in n.items())))
    looks = 0
    for k, r in sorted(eye.items()):
        b, mask = new.get(k), k[1].endswith(table.MASK)
        if b is not None:
            p, q = inner(r, *SAID), inner(b)
            wrong += ['%s: %s is %s with the second reading, %s without' % (k, c, p.get(c), q.get(c)) for c in sorted(set(p) | set(q)) if p.get(c) != q.get(c)]
        if r['start'] or r['error']:
            continue
        looks += int(r['looks'])
        bad = [c for c in ('other_places', 'masked_wrong') if int(r[c])] + [c for c, most in (('force_wrong_n', 2e-5), ('pull_wrong_n', 2e-5)) if float(r[c]) > most]
        bad += ['peak_again'] if abs(float(r['peak_again']) - float(json.loads(r['raw'])['off_n'])) > TINY else []
        bad += ['looks'] if r['looks'] != r['force_looks'] or not int(r['looks']) else []
        bad += ['force_read'] if mask and float(r['force_read']) else []
        bad += ['nothing to see: the cloth never pressed or the hand never pulled'] if not float(r['force_most']) or not float(r['pull_most']) else []
        wrong += ['%s: %s %s' % (k, c, r.get(c)) for c in bad]
    said.append('read a second time: %d runs (%d masked), %d looks of a network' % (len(eye), sum(k[1].endswith(table.MASK) for k in eye), looks))
    return said, wrong


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('do', choices=('run', 'same'))
    a.add_argument('--how', choices=('stops', 'eyes'))
    a.add_argument('--part', choices=[p for p in table.PARTS if p.startswith('sleeve off')])
    a.add_argument('--methods')
    a.add_argument('--people')
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out')
    for k in ('old', 'new', 'stops', 'eyes'):
        a.add_argument('--' + k, nargs='*')
    a = a.parse_args()
    try:
        if a.do == 'same':
            said, wrong = same(*(rows_of(x) for x in (a.old, a.new, a.stops, a.eyes)))
            print('\n'.join([*said, *wrong[:60], 'WRONG: %d' % len(wrong) if wrong else 'ALL THE SAME']))
            return int(bool(wrong))
        run.need(a.how and a.part and a.out, '--how, --part and --out')
        run.people_for('check', a.people)
        if os.environ.get('PAPER1_INSIDE'):
            return inside(a)
        args = [x for k in ('how', 'part', 'methods', 'people', 'workers') if getattr(a, k) for x in ('--' + k, str(getattr(a, k)))]
        return subprocess.run([sys.executable, '-W', 'ignore', '-m', 'tools.paper1.second', 'run', *args, '--out', os.path.abspath(a.out)], env=run.clean(a.part), cwd=run.ROOT).returncode
    except run.Refused as x:
        print('REFUSED: %s' % x)
        return 2


if __name__ == '__main__':
    from tools.paper1 import second                                          # the workers find ``one`` by this module's name
    sys.exit(second.main())
