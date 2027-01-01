"""Other programs beside the runner, to check what it writes down (wiki page Paper-1-Next-Experiments, section 6). Only for people who were used before.

    python -m tools.paper1.second run --how stops --part "sleeve off, usual" --methods S,P --people 612002-612006 --workers 8 --out FOLDER
    python -m tools.paper1.second run --how plain --part "sleeve off, usual" --methods M,Y --people 612002-612006 --workers 8 --out FOLDER
    python -m tools.paper1.second run --how eyes  --part "sleeve off, usual" --methods P,M --people 612002-612006 --workers 8 --out FOLDER
    python -m tools.paper1.second run --how eyes  --part "bib, real" --people 446030-446035 --workers 5 --out FOLDER
    python -m tools.paper1.second same --commit THIS --old FROZEN1.csv ... --new NEW.csv ... --plain PLAIN.csv ... --stops STOPS.csv ... --eyes EYES.csv ... --resumed RESUMED.csv ...

stops   takes no note of the 300th step. The removal really ends there, and the task's ordinary end judges what it has. Its result must be what the runner noted of a run that went on.
plain   a whole run, as the runner makes it but without any note: for the two methods that the frozen version of the final test does not have.
eyes    a network: before every look it builds what the network would have read WITHOUT the masking, and measures the cloth's force on the person anew from MuJoCo's contacts, one by one, and the pull on the hand from the ties' own rows.
        After every physics step it measures the whole force on the person anew. Only place 62 may differ, there must be 0 (masked) or the force (not masked), and the hardest press must be the row's. How often the network has to be asked is
        counted from the orders: once for each, but for those while the arm is out and the hand stands still.
        The bib: after every physics step the forces on head and neck, on the whole person, of the robots on the person, on the chair and on each other, contact by contact and by the bodies' names; and whether the magnet holds.
orders, count   for checks.sh: which runs a comparison needs, and whether a folder has all of its runs and no other.
same    compares, for the people and methods of ``CHECK`` and ``WANT``, and refuses to say anything good if one of these runs is missing, twice, of another commit, or ended so that nothing could be compared.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import re
import subprocess
import sys

from tools.paper1 import beside, run, table
from tools.paper1.check import Cut, Mismatch, sure

SAID = ('looks', 'sees', 'orders', 'due', 'other_places', 'masked_wrong', 'force_wrong_n', 'pull_wrong_n', 'force_most', 'pull_most', 'peak_again', 'neck_again', 'cloth_again', 'robot_again', 'chair_again', 'apart_again', 'magnet_again')
ABOUT = ('commit', 'seconds', 'checked', 'room_mm', 'start', 'crossed_start', *beside.COLUMNS)      # what may differ between the frozen version's row and this one's; the room and the reasons are compared by themselves (``alike``)
TINY = 1e-6                                                                 # N; the network reads 32-bit numbers, where it is 1e-5
FROZEN = 'c6e5a36d'                                                         # the version of the final test
# Who is compared: (all methods, only our script), people who were used before. 40 of sleeve off, as the plan asks.
CHECK = {'sleeve off, usual': (range(612002, 612007), range(612007, 612022)), 'sleeve off, real': (range(612036, 612040), range(612040, 612056)), 'bib, usual': (range(446030, 446036), ()), 'bib, real': (range(446030, 446036), ())}
CUT = r'exit 124, ([1-9]\d*) here, ([1-9]\d*) missing, 0 too many, 0 of another commit'      # what checks.sh writes when the time was up in the middle
WANT = {'old': 'SPC', 'plain': 'MY', 'new': 'SPMYC', 'stops': 'SPMY', 'eyes': 'PMC'}      # which methods; the bib's script has a second reading too


def no_note(letter):
    """The runner takes no note and hangs nothing into the removal. It stops a batch whose network nobody saw look: here nobody is to look."""
    beside.Beside.install = lambda s, masked: s.__dict__.update(looks=int(letter in 'PM')) or s
    beside.Beside.row = lambda s, r: ({}, '')
    return lambda: {}


def stops(letter):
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
                    raise Cut                                              # the guard looks at what the controller that gives way has done up to here (check.py)
            try:
                return inner(u, t, until, **kw)
            except Cut:
                return 0.0
            finally:
                undress.busy = False
        undress.busy, off.undress = False, undress
        try:
            return episode(*a, **k)
        finally:
            off.undress = inner
    off.episode = short
    return no_note(letter)


def most(it, k, v):
    """The largest so far. max() would hide what is no number."""
    if not math.isfinite(v):
        raise Mismatch('the second reading: %s is %s' % (k, v))
    it[k] = max(it[k], float(v))


def eyes():
    """Reads everything a second time, by other ways than the runner and the senses."""
    import mujoco
    import numpy as np

    from assistive_mujoco.core.sim import Simulator
    from tools.compare import rl_off
    from tools.sleeve_off import run as off
    it = dict(looks=0, sees=0, orders=0, due=0, other_places=0, masked_wrong=0, force_wrong_n=0.0, pull_wrong_n=0.0, force_most=0.0, pull_most=0.0, peak_again=0.0)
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
        if type(s) is not Plain:
            compared(s, before, x)
        return x

    @sure
    def compared(s, before, x):
        u, plain = s.u, Plain.__new__(Plain)
        plain.__dict__.update({k: v for k, v in before.items() if k != 'force'})
        cloth = forces(u)[0] if s.k else 0.0                                # before its first order the network is told no force
        plain.force = cloth
        full, hand = see(plain), pull(u, {int(s.u.sleeve.grab_eq[k]) for k in s.f.held})
        want = 0.0 if now['masked'] else min(cloth, 30.0) / 10
        it['other_places'] += int((np.delete(x, table.FORCE_AT) != np.delete(full, table.FORCE_AT)).any())
        it['masked_wrong'] += int(x[table.FORCE_AT] != 0) if now['masked'] else 0
        for k, v in (('force_wrong_n', 10 * abs(float(x[table.FORCE_AT]) - want)), ('pull_wrong_n', float(np.abs(10 * x[55:58] - np.clip(hand, -30, 30)).max())), ('force_most', cloth), ('pull_most', float(np.linalg.norm(hand)))):
            most(it, k, v)
        it['sees'] += 1
        now['x'] = x.copy()

    @sure
    def the_same(x):
        if not np.array_equal(np.asarray(x), now['x']) or not np.isfinite(x).all():
            raise Mismatch('the network got something else than the senses gave')
        it['looks'] += 1

    def network(w, x):
        the_same(x)
        return layers(w, x)

    @sure
    def presses(u):
        most(it, 'peak_again', sum(forces(u)))

    @sure
    def asks(u):
        it['orders'], it['due'] = it['orders'] + 1, it['due'] + int(off.seems_on(u) != 0)      # while the arm is out the hand stands still and nobody asks the network

    def step(sim):
        physics(sim)
        if now['on'] and now['u'] is not None and now['u'].sim is sim:
            presses(now['u'])

    def whole(*a, **k):
        inner = off.undress

        def undress(u, t, go, **kw):
            if now['on']:
                return inner(u, t, go, **kw)
            now.update(u=u, on=True)

            def then(action):
                asks(u)
                go(action)
                presses(u)                                                 # the step ends with one more reading of the state it has reached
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


def eyes_of_the_bib():
    """The bib's forces a second time, contact by contact; what touches what goes by the names of the bodies, not by the scene's own groups."""
    import mujoco
    import numpy as np

    from tools.bib_place.scene import Bib
    it, feel, run_ = dict(neck_again=0.0, cloth_again=0.0, robot_again=0.0, chair_again=0.0, apart_again=0.0, magnet_again=-1), Bib._feel, Bib.run

    @sure
    def holds(s):
        """Do the tabs hang together now? By the ties of the simulation alone."""
        e = mujoco.mj_name2id(s.sim.model, mujoco.mjtObj.mjOBJ_EQUALITY, 'magnet')
        return None if e < 0 else bool(s.sim.data.eq_active[e])

    def felt(s):
        feel(s)
        again(s)
        if holds(s):
            it['magnet_again'] = 1                                        # it has caught; whether it still holds is asked at the end

    @sure
    def again(s):
        m, d, f, neck, cloth, robot, chair, apart = s.sim.model, s.sim.data, np.zeros(6), 0.0, 0.0, 0.0, 0.0, 0.0
        for i in range(d.ncon):
            c = d.contact[i]
            on = [m.body(int(m.geom_bodyid[g])).name for g in c.geom if g >= 0]
            person = [x for x in on if x.startswith('human/')]
            if c.efc_address < 0:
                continue
            mujoco.mj_contactForce(m, d, i, f)
            kinds = {x.split('/')[0] for x in on}
            chair += float(f[0]) if 'furniture/wheelchair' in on and kinds & {'robot', 'robot2'} else 0.0
            apart += float(f[0]) if kinds == {'robot', 'robot2'} else 0.0
            if len(person) != 1:
                continue
            other = [x for x in on if not x.startswith('human/')]
            if max(c.flex) >= 0:
                n = math.sqrt(f[0] ** 2 + f[1] ** 2 + f[2] ** 2)
            elif other[0] in ('tab0', 'tab1'):
                n = float(f[0])
            else:
                robot += 0.0 if other[0].startswith(('furniture', 'world')) else float(f[0])
                continue
            cloth, neck = cloth + n, neck + n * (person[0] in ('human/head', 'human/neck'))
        for k, v in (('neck_again', neck), ('cloth_again', cloth), ('robot_again', robot), ('chair_again', chair), ('apart_again', apart)):
            most(it, k, float(v))

    def whole(s, *a, **k):
        out, now = run_(s, *a, **k), holds(s)
        it['magnet_again'] = -1 if now is None else max(it['magnet_again'], 0) + now      # as the row has it: 0 never caught, 1 gave way, 2 holds
        return out
    Bib._feel, Bib.run = felt, whole
    return lambda: dict(it)


def one(pipe, job):
    how, work = job
    try:
        if how in ('stops', 'plain'):
            said = dict(stops=stops, plain=no_note)[how](work[1])
        elif work[0].startswith('bib'):
            said = eyes_of_the_bib()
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
    run.need(a.how == 'eyes' or a.part.startswith('sleeve off'), 'the bib has no 300th step')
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


def expected(kind, check=None):
    """The runs that this comparison needs."""
    out = set()
    for part in check or CHECK:
        everything, script = (check or CHECK)[part]
        for m, letter in run.methods_for(part).items():
            if letter in WANT[kind] or kind == 'eyes' and part.startswith('bib'):
                out |= {(part, m, p) for p in everything}
            if letter == 'S' and letter in WANT[kind] and kind != 'eyes':
                out |= {(part, m, p) for p in script}
    return {k for k in out if not k[0].startswith('bib')} if kind in ('plain', 'stops') else out


def orders(kind, part):
    """[(letters, people)] for the runs of ``expected``. The frozen version takes two people a command."""
    out, want = [], {k for k in expected(kind) if k[0] == part}
    for block in CHECK[part]:
        letters = ','.join(dict.fromkeys(run.methods_for(part)[m] for m in run.methods_for(part) if block and (part, m, block[0]) in want))
        size = 2 if kind == 'old' else len(block)
        out += [(letters, '%d-%d' % (block[k], min(block[k] + size, block[-1] + 1) - 1)) for k in range(0, len(block), size or 1)] if letters else []
    return out


def count(folder, part, letters, people, commit=None):
    """(runs that are here, missing, too many, of another commit) in this folder of rows."""
    lo, hi = map(int, people.split('-'))
    want = {(part, m, p) for m in run.methods_for(part, letters.split(',')) for p in range(lo, hi + 1)}
    have = rows_of(sorted(os.path.join(folder, x) for x in os.listdir(folder) if x.endswith('.csv')) if os.path.isdir(folder) else [])
    return len(want & set(have)), len(want - set(have)), len(set(have) - want), sum(r['commit'] != commit for r in have.values()) if commit else 0


def inner(r, *without):
    """All of a row but the computing time and what is named, ``raw`` opened."""
    raw = {'raw ' + k: v for k, v in json.loads(r['raw'] or '{}').items() if k != 'seconds'}
    return dict({k: v for k, v in r.items() if k not in (*ABOUT, *without, 'raw')}, **raw)


def alike(r, b):
    """What ``inner`` leaves out: the room, which was written with one decimal in the frozen version, and who was left out; the reasons can be more now, by where the arm is held too."""
    a, c = ([round(float(x), 1) for x in z['room_mm'].split()] for z in (r, b))
    return ([] if a == c else ['room %s, %s' % (r['room_mm'], b['room_mm'])]) + ([] if bool(r['start']) == bool(b['start']) and set(filter(None, r['start'].split(', '))) <= set(filter(None, b['start'].split(', '))) else ['start %r, %r' % (r['start'], b['start'])])


def differ(k, a, b, one, other):
    return ['%s: %s is %s %s, %s %s' % (k, x, a.get(x), one, b.get(x), other) for x in sorted(set(a) | set(b)) if a.get(x) != b.get(x)]


def whole(rows, commit, check=None):
    """What is missing, too much, of another commit or not one machine's. ``rows``: {kind: {key: row}}."""
    wrong = []
    for kind, R in rows.items():
        want = expected(kind, check)
        for said, some in (('are missing', want - set(R)), ('too many', set(R) - want)):
            wrong += ['%s: %d runs %s, first %s' % (kind, len(some), said, min(some))] if some else []
        made = {r['commit'] for r in R.values()}
        wrong += ['%s was made with %s' % (kind, sorted(made))] if R and not (len(made) == 1 and next(iter(made)).startswith(FROZEN if kind == 'old' else commit)) else []
    on = {}
    for R in rows.values():
        for (part, _, p), r in R.items():
            on.setdefault((part, p), set()).add(r['machine'])
    return wrong + ['%s: on %s' % (k, sorted(v)) for k, v in on.items() if len(v) > 1]


def finite(r, names):
    return ['%s is %r' % (c, r.get(c)) for c in names if not (r.get(c) not in ('', None) and math.isfinite(float(r[c])))]


def noted(kind, rows):
    """The programs without a note must have written none: otherwise these are the runner's own rows and nothing was compared."""
    some = {c: k for k, r in sorted(rows.items(), reverse=True) for c in beside.COLUMNS if r.get(c)}
    return ['%s: %s has the column %s of a note, which this program does not take' % (kind, k, c) for c, k in some.items()]


def papers(files, commit):
    """What is wrong with the files of a comparison. ``files``: {kind: [path]}. One file may stand for one comparison only, a copy of it neither. What this version made lies in a folder of ``checks.sh``, called after its kind, with its record that
    every command and run was fine; a batch that was cut off has the record of that too, and the runner's own note says that it went on with as many rows as were there then."""
    wrong, seen = [], {}
    for kind, paths in files.items():
        for p in paths or ():
            with open(p, 'rb') as f:
                same_as = seen.setdefault(hashlib.sha256(f.read()).hexdigest(), (kind, p))
            wrong += ['%s: %s is %s once more' % (kind, p, ': '.join(same_as))] if same_as != (kind, p) or list(paths).count(p) > 1 else []
            if kind == 'old':                                              # the frozen version's rows say so themselves, by their commit
                continue
            folder, name = os.path.split(os.path.abspath(p))
            if not os.path.basename(folder).startswith(kind + '_') or not name.startswith((kind if kind in ('plain', 'stops', 'eyes') else 'check') + '_'):
                wrong.append('%s: %s is not of this kind' % (kind, p))
            wrong += ['%s: %s has no record that it was fine with this version' % (kind, folder)] if said_in(folder, 'fine') != commit else []
            if kind == 'resumed':
                wrong += ['%s: %s' % (folder, x) for x in cut_off(folder, p)]
    return wrong


def said_in(folder, name):
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        return ''
    with open(path) as f:
        return f.read().strip()


def cut_off(folder, path):
    """Why this batch was not cut off in the middle and gone on with; empty if it was."""
    said, notes = re.fullmatch(CUT, said_in(folder, 'cut')), json.loads(said_in(folder, os.path.basename(path) + '.txt') or '[]')
    if not said:
        return ['no record that the time was up in the middle: %r' % said_in(folder, 'cut')]
    here, missing = map(int, said.groups())
    n, before = len(rows_of([path])), [x.get('rows_before') for x in notes]
    return [] if here + missing == n and len(before) > 1 and before[:2] == [0, here] else ['cut off with %d rows here and %d missing, but there are %d, and the runner began with %s' % (here, missing, n, before)]


def usable(kind, n, check=None):
    """Of every part and method at least one run must have been compared that reached its end. ``n``: {(part, method): how many}."""
    return ['%s: no run of %s could be compared' % (kind, ', '.join(k)) for k in sorted({(part, m) for part, m, _ in expected(kind, check)}) if not n.get(k)]


def gone_on(rows, new, check=None):
    """(what was compared, what is wrong): the bib's batches that were cut off in the middle and gone on with, against those that never were. All of a row but the computing time."""
    want = {k for k in expected('new', check) if k[0].startswith('bib')}
    wrong = ['cut off and gone on with: %d runs are missing or too many' % len(want ^ set(rows))] if want != set(rows) else []
    for k in sorted(want & set(rows) & set(new)):
        a, b = ({x: v for x, v in dict(inner(r), **{c: r[c] for c in ABOUT if c != 'seconds'}).items()} for r in (rows[k], new[k]))
        wrong += differ(k, a, b, 'after a stop', 'without')
    return ['cut off in the middle and gone on with, against a batch that never was: %d runs' % len(want & set(rows) & set(new))], wrong


def same(rows, commit, check=None):
    """(what was compared, what is wrong). ``rows``: {'old', 'plain', 'new', 'stops', 'eyes', and maybe 'resumed': {key: row}}."""
    resumed, rows = rows.get('resumed'), {k: v for k, v in rows.items() if k != 'resumed'}
    said, wrong, new = [], whole(rows, commit, check), rows['new']
    steps = lambda r: json.loads(r['raw'])['off_steps']                     # noqa: E731
    wrong += noted('plain', rows['plain']) + noted('stops', rows['stops'])
    for kind, one in (('old', 'in the frozen version'), ('plain', 'without a note')):
        n, full = dict.fromkeys(('compared', 'went on after step %d' % table.DEADLINE, 'left out', 'ended with an error'), 0), {}
        for k, r in sorted(rows[kind].items()):
            b = new.get(k)
            if b is None:
                continue                                                    # ``whole`` has said so
            wrong += differ(k, inner(r), inner(b), one, 'in this one') + ['%s: %s' % (k, x) for x in alike(r, b)]
            if not r['start'] and not r['error']:
                n['compared'], full[k[:2]] = n['compared'] + 1, full.get(k[:2], 0) + 1
                wrong += ['%s: %s' % (k, w) for w in finite(json.loads(r['raw']), ('neck_n', 'cloth_n', 'robot_person_n', 'robot_chair_n', 'robots_n') if k[0].startswith('bib') else ('off_n', 'off_cloth_n', 'off_robot_n'))]
            n['left out'] += bool(r['start'])
            n['ended with an error'] += bool(r['error'])
            n['went on after step %d' % table.DEADLINE] += k[0].startswith('sleeve') and not r['start'] and not r['error'] and steps(r) > table.DEADLINE
        said.append('%s against this one, every field: %s' % (one, ', '.join('%s %d' % x for x in n.items())))
        wrong += usable(kind, full, check)
    full = {}
    n = {'went on': 0, 'had ended': 0, 'ended at that very step': 0, 'left out': 0, 'without a first posture': 0, 'another verdict than at the end': 0}
    for k, r in sorted(rows['stops'].items()):
        b = new.get(k)
        if b is None:
            continue
        if r['start'] or b['start']:                                       # no method ran, so all of it must be the same, both checksums included; and it is no success at either limit
            n['left out'] += 1
            wrong += differ(k, *(dict(inner(z), start=z['start'], room_mm=z['room_mm']) for z in (r, b)), 'in the one that stops', 'in this one') + ['%s: left out, but %s is %r' % (k, c, r[c]) for c in ('start_sum', 'model_sum') if not r[c]]
            wrong += ['%s: left out, but %s is %r' % (k, c, z[c]) for z, some in ((r, ('good', 'good15')), (b, ('good', 'good15', 'good_30', 'good15_30'))) for c in some if z[c] != '0']
            continue
        if 'InitialPose' in r['error'] and not r['start_sum']:             # the robot found no posture to begin with: nothing ran in either program
            n['without a first posture'] += 1
            wrong += differ(k, inner(r), inner(b), 'in the one that stops', 'in this one') + ['%s: no posture, but %s is %r' % (k, c, b[c]) for c in ('good_30', 'good15_30') if b[c] != '0']
            continue
        if r['error'] or b['error']:
            wrong.append('%s: an error, look at it: %s | %s' % (k, r['error'], b['error']))
            continue
        x, y = json.loads(r['raw']), json.loads(b['raw'])
        full[k[:2]] = full.get(k[:2], 0) + 1
        wrong += ['%s: %s is %s, the run that stops there has %s' % (k, c, b[c], r[c]) for c in ('start_sum', 'model_sum') if r[c] != b[c] or not r[c]]
        got = dict(steps_30=float(x['off_steps']), rings_30=float(x['rings_left']), peak_30=float(x['off_n']), grips_30=float(r['grips']), crossed_30=float(r['crossed']), good_30=float(r['good']), good15_30=float(r['good15']))
        wrong += ['%s: %s' % (k, w) for w in finite(b, got)] or ['%s: %s noted %s, the run that stops there has %s' % (k, c, b[c], v) for c, v in got.items() if float(b[c]) != v]
        if y['off_steps'] > table.DEADLINE:
            n['went on'] += 1
            n['another verdict than at the end'] += (b['good_30'], b['good15_30']) != (b['good'], b['good15'])
        else:
            n['had ended'] += 1
            at = y['off_steps'] == table.DEADLINE
            n['ended at that very step'] += at
            p, q = inner(r), inner(b)
            if at:                                                          # there the program that stops cuts the script off before it can say how far its hand was from the goal
                p.pop('raw miss', None), q.pop('raw miss', None)
            wrong += differ(k, p, q, 'in the one that stops', 'although it ended in time')
    said.append('against a program that stops at step %d: %s' % (table.DEADLINE, ', '.join('%s %d' % x for x in n.items())))
    wrong += usable('stops', full, check) + (['the program that stops: no run that went on, or none that had ended'] if not n['went on'] or not n['had ended'] else [])
    full, looks, pulled, n = {}, 0, set(), dict.fromkeys(('not masked', 'masked', 'bib', 'left out', 'ended with an error', 'never took the sleeve'), 0)
    for k, r in sorted(rows['eyes'].items()):
        b, mask, bib = new.get(k), k[1].endswith(table.MASK), k[0].startswith('bib')
        if b is not None:
            wrong += differ(k, inner(r, *SAID), inner(b), 'with the second reading', 'without') + ['%s: %s is %s with the second reading, %s without' % (k, c, r[c], b[c]) for c in (*beside.COLUMNS, 'checked', 'room_mm', 'start', 'crossed_start') if r[c] != b[c]]
        if r['start'] or r['error']:
            n['left out' if r['start'] else 'ended with an error'] += 1
            continue
        x = json.loads(r['raw'])
        full[k[:2]] = full.get(k[:2], 0) + 1
        if bib:
            n['bib'] += 1
            pairs = [('neck_again', 'neck_n'), ('cloth_again', 'cloth_n'), ('robot_again', 'robot_person_n'), ('chair_again', 'robot_chair_n'), ('apart_again', 'robots_n')]
            bad = finite(r, [c for c, _ in pairs]) + finite(x, [raw for _, raw in pairs]) or ['%s is %s, the row has %s' % (c, r[c], x[raw]) for c, raw in pairs if abs(float(r[c]) - float(x[raw])) > TINY]
            bad += ['the magnet is %s (0 never caught, 1 gave way, 2 holds), the row has %s' % (r['magnet_again'], x['magnet'])] if x['magnet'] not in (0, 1, 2) or float(r['magnet_again'] or -1) != x['magnet'] else []
            wrong += ['%s: %s' % (k, w) for w in bad] + ['%s: the cloth never pressed' % (k,)] * (not float(r['cloth_again']))
            continue
        n['masked' if mask else 'not masked'] += 1
        bad = finite(r, ('looks', 'sees', 'orders', 'due', 'other_places', 'masked_wrong', 'force_wrong_n', 'pull_wrong_n', 'force_most', 'pull_most', 'peak_again')) + finite(x, ('off_n',))
        wrong += ['%s: %s' % (k, w) for w in bad]
        if bad:
            continue
        looks += int(r['looks'])
        bad = [c for c in ('other_places', 'masked_wrong') if int(r[c])] + [c for c in ('force_wrong_n', 'pull_wrong_n') if float(r[c]) > 2e-5]
        bad += ['peak_again'] if abs(float(r['peak_again']) - float(x['off_n'])) > TINY else []
        bad += ['looks'] if not int(r['looks']) == int(r['due']) == int(r['force_looks']) or not int(r['looks']) else []
        bad += ['orders'] if int(r['orders']) != x['off_steps'] or int(r['sees']) - int(r['orders']) not in (0, 1) else []      # one more look of the senses when it ends because the arm is out
        bad += ['force_read'] if mask and float(r['force_read']) else []
        bad += ['nothing to see: the cloth never pressed'] if not float(r['force_most']) else []
        took, felt = int(r['grips']) > 0, float(r['pull_most']) > 0
        bad += ['%s grips and a pull of %s N in the hand' % (r['grips'], r['pull_most'])] if took != felt else []      # a hand that never took the sleeve feels nothing
        n['never took the sleeve'] += not took
        pulled |= {k[0]} if felt else set()
        wrong += ['%s: %s %s' % (k, c, r.get(c)) for c in bad]
    said.append('read a second time: %s; %d looks of a network' % (', '.join('%s %d' % x for x in n.items()), looks))
    wrong += usable('eyes', full, check) + ['%s: no network ever pulled, so the pull was not read a second time' % part for part in sorted({part for part, _, _ in expected('eyes', check)}) if part.startswith('sleeve') and part not in pulled]
    if resumed is not None:
        more, bad = gone_on(resumed, new, check)
        said, wrong = said + more, wrong + bad
    return said, wrong


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('do', choices=('run', 'same', 'orders', 'count'))
    a.add_argument('--kind', choices=tuple(WANT))
    a.add_argument('--how', choices=('stops', 'plain', 'eyes'))
    a.add_argument('--part', choices=table.PARTS)
    a.add_argument('--methods')
    a.add_argument('--people')
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out')
    a.add_argument('--commit', help='same: that of the version that is checked, 40 letters; count: that of the rows')
    for k in (*WANT, 'resumed'):
        a.add_argument('--' + k, nargs='*')
    a = a.parse_args()
    try:
        if a.do == 'same':
            run.need(a.commit and len(a.commit) == 40, '--commit, 40 letters')
            files = {k: getattr(a, k) for k in (*WANT, 'resumed')}
            said, wrong = same({k: rows_of(v) for k, v in files.items()}, a.commit)
            wrong = papers(files, a.commit) + wrong
            print('\n'.join([*said, *wrong[:60], 'WRONG: %d' % len(wrong) if wrong else 'ALL THE SAME']))
            return int(bool(wrong))
        if a.do == 'orders':
            run.need(a.kind and a.part, '--kind and --part')
            print('\n'.join('%s %s' % x for x in orders(a.kind, a.part)))
            return 0
        if a.do == 'count':
            here, *bad = count(a.out, a.part, a.methods, a.people, a.commit)
            print('%d here, %d missing, %d too many, %d of another commit' % (here, *bad))
            return int(any(bad))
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
