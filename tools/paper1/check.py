"""Reads the compiled scene back at the moment a method takes over, and compares it with ``table.py`` (hub card 531).

``Guard(part).install()`` puts itself between the start of a run and the method's first order, for all five tasks. There it reads the MuJoCo model and data themselves, not the settings that made them,
raises ``Mismatch`` when a value is not the plan's, and takes a checksum of the start. ``Mismatch`` is no Exception on purpose: the tasks turn every Exception into a missed run.
"""
import functools
import hashlib
import json
import math
import os
import subprocess

import mujoco
import numpy as np

from tools.paper1 import table

BIT = 4                                                                    # the cloth meets geoms with this contype bit


class Mismatch(BaseException):
    pass


class Enough(BaseException):
    """Only the start was asked for."""


class LeftOut(BaseException):
    """This person's start is not the plan's: no method runs, whichever it is."""


class Cut(BaseException):
    """A check ends the removal here on purpose (second.py, stops)."""


def sure(f):
    """For what only measures: if it breaks, the batch stops. The tasks would take its exception for a failed run of the method."""
    @functools.wraps(f)
    def g(*a, **k):
        try:
            return f(*a, **k)
        except Exception as x:                                             # noqa: BLE001  (Mismatch, Enough, LeftOut and Cut are no Exceptions and pass)
            raise Mismatch('the measuring itself broke, in %s: %s: %s' % (f.__name__, type(x).__name__, x)) from x
    return g


# ---------------------------------------------------------------- before any scene
def git(*x):
    return subprocess.run(('git', *x), capture_output=True, text=True, check=True).stdout.strip()


def sha(path):
    with open(os.path.expanduser(path), 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def network(method):
    return method.partition('=')[2].partition('|')[0] if '.npz' in method else ''


def networks(methods, files=None):
    """[(item, wanted, found)] for the networks of these methods that are missing or others."""
    files, out = table.FILES if files is None else files, []
    for path in filter(None, map(network, methods)):
        there = os.path.exists(os.path.expanduser(path))
        if not there or sha(path) != files.get(path):
            out.append(('network ' + path, files.get(path), sha(path) if there else 'missing'))
    return out


def environment(part, environ=None):
    """The switches of this process against the table's, and any other that begins with ASSISTIVE_."""
    environ, want = os.environ if environ is None else environ, table.switches(part)
    names = {*want, *(k for k in environ if k.startswith('ASSISTIVE_'))}
    return [('switch ' + k, want.get(k), environ.get(k)) for k in sorted(names) if environ.get(k) != want.get(k)]


def rules(task):
    """The limits and shares by which the code scores, read from the code."""
    import inspect

    from tools.bib_place import run as bib
    from tools.blanket_cover import run as blanket
    from tools.classic import beds, sleeves
    from tools.compare import sleeve
    from tools.sleeve_off import room
    from tools.sleeve_off import run as off
    from tools.towel import run as towel
    from tools.tuned_script import run as script
    share = lambda f: inspect.signature(f).parameters['share'].default                                   # noqa: E731
    got = {'sleeve on: share of the upper arm': (table.SCORE['sleeve on']['up'], script.UP)} if task == 'sleeve on' else {}
    if task == 'sleeve on':
        low = table.SCORE['sleeve on']['up']
        got['sleeve on: scored'] = [True, False, False], [script.good(low, 10.0, 10.0), script.good(low - 0.01, 1.0, 10.0), script.good(low, 10.01, 10.0)]
    if task == 'sleeve off':
        r = dict(error='', rings_left=0, off_n=10.0)
        got['sleeve off: scored'] = [True, False, False], [off.good(r), off.good(dict(r, rings_left=1)), off.good(dict(r, off_n=10.01))]
        k = table.SCORE['sleeve off']['on_at_start']
        from tools.classic import sleeves as simple
        from tools.compare import copying_off, others, rl_off
        got['sleeve off: how near an edge has to be, m (S, C, P, B and D, and how far those two put their fingers)'] = (0.05, 0.05, 0.085, 0.05, 0.1), (off.way_of(others.OFF)['grips'], simple.GRIPS, rl_off.REACH, copying_off.REACH, copying_off.FAR_AWAY)
        got['sleeve off: the ideal hand dresses, and which count of the rings the start is judged by'] = (table.IDEAL_HAND, 'rings_end' if table.RING_OVER_THE_SHOULDER else 'rings_on'), (room.paper(), room.ring_rule())
        from tools.classic.numbers import numbers
        simple_path, change, _ = others.split(task, table.YIELDS)
        have = numbers(task, simple_path, change)
        got['sleeve off: the controller that gives way, its numbers'] = ('gives way', table.YIELDING), (simple_path, {k: have.get(k) for k in table.YIELDING})
        got['sleeve off: steps of a policy, and the place of the force in what it reads'] = (table.DEADLINE, 71), (rl_off.STEPS, rl_off.SEES)
        got['sleeve off: on at the start'] = [True, False], [off.was_on(dict(up_moved=k)), off.was_on(dict(up_moved=k - 0.001))]
    if task in ('bib', 'blanket', 'towel'):
        got[task + ': share covered'] = table.SCORE[task]['covered'], share(dict(bib=bib, blanket=blanket, towel=towel)[task].good)
    if task.startswith('sleeve'):
        got['sleeve: widths, times the usual'] = table.WIDTHS, script.SIZES
        got['sleeve: room at the start, m'] = (table.ROOM['chair'], table.ROOM['trunk']), (room.CHAIR, room.TRUNK)
    got['error of the body\'s place, m'] = [table.WRONG] * 4, [sleeve.WRONG, script.WRONG, beds.WRONG, sleeves.WRONG]
    return [(k, want, found) for k, (want, found) in got.items() if want != found]


def program(commit=''):
    """MuJoCo and the code."""
    out = [] if mujoco.__version__ == table.MUJOCO and mujoco.mj_versionString() == table.MUJOCO else [('MuJoCo', table.MUJOCO, '%s, library %s' % (mujoco.__version__, mujoco.mj_versionString()))]
    changed = git('status', '--porcelain', '--untracked-files=no').splitlines()
    out += [('committed code', 'nothing changed', changed)] if changed else []
    now = git('rev-parse', 'HEAD')
    return out + ([('commit', commit, now)] if commit and now != commit else [])


# ---------------------------------------------------------------- the compiled model
def close(want, found, share):
    return found is not None and np.shape(want) == np.shape(found) and bool(np.all(np.abs(np.asarray(found, float) - np.asarray(want, float)) <= share * np.abs(np.asarray(want, float))))


def area_and_edge(X, T):
    """Every point's share of the cloth's area (m2) and of its edge (m)."""
    area, edge, sides = np.zeros(len(X)), np.zeros(len(X)), {}
    for t in T.tolist():
        A = np.linalg.norm(np.cross(X[t[1]] - X[t[0]], X[t[2]] - X[t[0]])) / 6
        for i in range(3):
            area[t[i]] += A
            k = tuple(sorted((t[i], t[(i + 1) % 3])))
            sides[k] = sides.get(k, 0) + 1
    for (a, b), n in sides.items():
        if n == 1:
            edge[[a, b]] += np.linalg.norm(X[a] - X[b]) / 2
    return area, edge


def pull_at_1mm(solref, solimp, inverse_mass):
    """The force (N) of an attachment that is 1 mm away from its place, by MuJoCo's rule for a constraint."""
    (T, damping), (d0, d1, width) = solref[:2], solimp[:3]
    d0, d1 = np.clip((d0, d1), 1e-4, 0.9999)
    x = min(0.001 / width, 1.0)
    d = d0 + (2 * x * x if x < 0.5 else 1 - 2 * (1 - x) ** 2) * (d1 - d0)
    k = (-T if T < 0 else 1 / (T * damping) ** 2) / d1 ** 2                # a negative number is the stiffness itself, not a time
    return d * 0.001 * k / ((1 - d) / d * inverse_mass)


def shared_out(m):
    """Every point's stiffness (N per m) as the runs use it: what tools/skin_contact/spots.py shares out between the contacts."""
    from tools.skin_contact import skin, spots
    kind = skin.BODIES.get(skin.chosen())
    return np.asarray(spots.points(m, *kind[:2])[3]) if kind else np.zeros(m.flex_vertnum[0])


def waist(m, side):
    """How thick (m round) the arm is where forearm and hand meet, the hand held straight: the circle in which the forearm's round end and the hand's ball cut each other; 0 if they don't."""
    f, h, body = m.geom('human/%s_forearm' % side).id, m.geom('human/%s_hand' % side).id, m.body('human/%s_hand' % side).id
    if m.geom_type[f] != mujoco.mjtGeom.mjGEOM_CAPSULE or m.geom_type[h] != mujoco.mjtGeom.mjGEOM_SPHERE:
        return None
    r, R = float(m.geom_size[f, 0]), float(m.geom_size[h, 0])
    far = float(np.linalg.norm(m.body_pos[body]) + np.linalg.norm(m.geom_pos[h]) - np.linalg.norm(m.geom_pos[f]) - m.geom_size[f, 1])      # from ball to round end; all of it lies on the forearm's line
    if far >= r + R:
        return 0.0
    a = (far ** 2 + r ** 2 - R ** 2) / (2 * far)
    return 2 * math.pi * math.sqrt(max(r ** 2 - a ** 2, 0.0)) if 0 <= a <= far else 2 * math.pi * min(r, R)


def ties(m, d, only=None):
    """[(name, its mass if it is a point of a sleeve, force at 1 mm, force at 1 mm as it was before any change of the contact)] of the attachments that hold now."""
    cloth, out = set(m.flex_vertbodyid[:m.flex_vertnum[0]].tolist()), []
    for e in range(m.neq):
        if m.eq_type[e] != mujoco.mjtEq.mjEQ_CONNECT or not d.eq_active[e]:
            continue
        a, b = int(m.eq_obj1id[e]), int(m.eq_obj2id[e])
        if only is not None and only not in (a, b):
            continue
        point = [x for x in (a, b) if x in cloth]
        now, plain = sum(m.body_invweight0[x, 0] for x in (a, b)), sum(1 / m.body_mass[x] if x in cloth else m.body_invweight0[x, 0] for x in (a, b))
        out.append((mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_EQUALITY, e) or str(e), float(m.body_mass[point[0]]) if point else 0.0, pull_at_1mm(m.eq_solref[e], m.eq_solimp[e], now), plain))
    return out


def grip_items(task, m, d, hand=None, took=None, wide=1.0):
    """The hold on the cloth: [(item, wanted, found, good)]. ``took``, sleeve off: (which end, how many points of mesh 1, the sleeve's width) of this grip; sleeve on: the shoulder end by three points, ``wide`` as the sleeve."""
    g = table.GRIP[task]
    held = ties(m, d, hand)
    if 'attachments' in g:
        T, imp = (g['hold']['solref'], 1.0), (*g['hold']['solimp'], g['hold']['width'])
        worst = max((abs(f / pull_at_1mm(T, imp, plain) - 1) for _, _, f, plain in held), default=9.0)
        return [('grip: attachments', g['attachments'], len(held), len(held) == g['attachments']), ('grip: force at 1 mm against the original, largest difference', '0 +- 0.1', round(worst, 3), worst <= 0.1)]
    end, n, wide = took or ('top', 3, wide)
    kg, f, reference = sum(x[1] for x in held), [x[2] for x in held] or [0.0], table.HOLD[end].get(wide)
    want_kg, want_f, points = n * g['mass'], n / 3 * reference if reference else None, table.POINTS.get(n)
    return [('grip: points', points, len(held), len(held) == points), ('grip: mass of the held points, kg', want_kg, round(kg, 6), abs(kg / want_kg - 1) <= 0.01),
            ('grip: force at 1 mm, N (%s, sleeve %s times the usual)' % (end, wide), want_f and round(want_f, 3), round(sum(f), 3), want_f is not None and bool(abs(sum(f) / want_f - 1) <= 0.1)),
            ('grip: weakest against strongest point', '>= 0.9', round(min(f) / max(max(f), 1e-9), 3), bool(min(f) >= 0.9 * max(f) > 0))]


def reach_most(letter, end, commit=None):
    """How far from the hand this method can take the sleeve at this end, m; for a run of the commit that the final runs began with what that one allowed: a right angle between the 7 and the 4 cm, for every grip of S and Y."""
    r = table.REACH[letter]
    return (0.07 ** 2 + 0.04 ** 2) ** 0.5 + 0.05 if commit == table.BEGUN[0] and letter in 'SY' else r.get('far_' + end, r['far'])


def reach_items(letter, end, n, far):
    """Is this a grip that the method (its letter) can take as it is frozen? ``far``: from the robot's hand to the middle one of the ``n`` points, m."""
    r, most = table.REACH[letter], reach_most(letter, end)
    return [('grip: points that %s takes at the %s' % (letter, end), ' or '.join(map(str, r[end])) or 'none', n, n in r[end]), ('grip: how far from the hand, m', '<= %.3f' % most, round(far, 4), far <= most + 1e-9)]


def reach_said(r, end):
    """The limit that the settings record of this run of "sleeve off" has to name: that of its own version, at the end where the hand took the sleeve."""
    return '<= %.3f' % reach_most(r['letter'], end, r['commit'])


def fits(m, body):
    """How many times as wide as the usual one this person's sleeve has to be."""
    if body != 'real':
        return 1.0
    arm = max(float(m.geom('human/left_' + x).size[0]) for x in ('upperarm', 'forearm', 'hand'))
    return next((k for k in table.WIDTHS if k * table.CLOTH['sleeve on']['size'][2] - arm >= 0.02), table.WIDTHS[-1])


def impairment(u):
    """(kind, how much) of the person who sits there, from the compiled scene and what drives the arm, not from the name it goes by: how wide the joints' ranges are against the full ones, the force that holds
    the arm against a healthy one's, the shaking (degrees)."""
    from assistive_mujoco.envs.agents.human import HUMAN_REACTIVE_FORCE
    h, m = u.human, u.sim.model
    full, now = np.ptp(h.poser.live_range, axis=1), np.ptp(m.jnt_range[h.joint_ids], axis=1)
    some = np.asarray(h.poser.live_scaled, bool) & (full > 0)
    limits, strength = float((now[some] / full[some]).min()), float(m.dof_frictionloss[h.dofadr].min()) / (HUMAN_REACTIVE_FORCE * u.BULLET_SUBSTEPS)
    shakes = float(np.degrees(np.abs(h.tremors).max())) if u.impairment == 'tremor' else 0.0
    found = [x for x in (('tremor', shakes, shakes > 0), ('limits', limits, limits < 1 - 1e-9), ('weakness', strength, strength < 1 - 1e-9)) if x[2]]
    return ('none', 1.0) if not found else found[0][:2] if len(found) == 1 else ('more than one', 0.0)


def drawn(person):
    """The impairment that this number is drawn with: the first three draws of ``env._sample_human``."""
    from gymnasium.utils import seeding
    r = seeding.np_random(person)[0]
    r.uniform(0.025, 0.5), r.choice(['male', 'female'])
    return str(r.choice(['none', 'limits', 'weakness', 'tremor']))


def person_items(part, person, u):
    kind = impairment(u)[0]
    want = 'none' if table.healthy(part) else drawn(person)
    return [('person: impairment', want, kind, kind == want), ('person: impairment, by its name', want, u.impairment, u.impairment == want)]


def body_items(task, body, m, person, gender, times=1.0):
    from assistive_mujoco.envs import human_shape
    from assistive_mujoco.envs.human_params import _dims
    from tools.thick_bodies import sizes
    names = {m.geom(g).name for g in range(m.ngeom)}
    real = body == 'real' or not task.startswith('sleeve')
    found = m.geom('human/left_upperarm').size[0]
    out = [('body: legs of real people', real, 'human/left_buttock' in names, real == ('human/left_buttock' in names))]
    if body == 'real':
        arms, trunk = sizes.body(person, gender)[:2]
        r, wide = _dims(gender, trunk, 1.0)['waist']
        chest = human_shape.chest(gender, 100 * (2 * np.pi * r + 2 * wide))[0]
        want = _dims(gender, arms, 1.0)['upperarm'][0]
        out += [('body: arm as thick as the table says, m', round(want, 4), round(float(found), 4), close(want, found, 0.01)), ('body: chest as measured, m', round(chest, 4), round(float(m.geom('human/chest').size[0]), 4), close(chest, m.geom('human/chest').size[0], 0.01))]
    else:
        usual = _dims(gender, 1.0, 1.0)['upperarm'][0]
        low, high = (times, times) if task.startswith('sleeve') else (0.92, 1.12)
        out.append(('body: usual arm, times the original', '%g to %g' % (low, high), round(float(found / usual), 4), low - 1e-3 <= found / usual <= high + 1e-3))
    return out


def read(part, place, sim, person, gender, wrong, eye, every_step, times=1.0):
    """[(item, wanted, found, good)] of a scene as it stands. ``times``: the thickness of this kind of person in sleeve on (dressing_path/run.py: CONDS). ``wrong``, ``eye``: what the robot is told, minus what is, for the body and for the cloth's edge (None: this task has none)."""
    task, body = table.split(part)
    m, d, c = sim.model, sim.data, {k: table.of_place(v, place) for k, v in table.CLOTH[task].items()}
    out = []
    add = lambda item, want, found, ok=None: out.append((item, want, found, bool(want == found if ok is None else ok)))                                          # noqa: E731
    add('step, s', c['step'], float(m.opt.timestep))
    add('time between two orders, s', table.CONTROL, round(float(m.opt.timestep) * sim.n_substeps, 9))
    for k, v in table.SOLVER.items():
        add('solver: ' + k, v, type(v)(getattr(m.opt, k)))
    add('cloths', 1, m.nflex)
    add('cloth', c['name'], mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_FLEX, 0))
    a, n, e0 = m.flex_vertadr[0], m.flex_vertnum[0], m.flex_elemdataadr[0]
    add('cloth: points', c['points'], int(n))
    add('cloth: triangles', c['triangles'], int(m.flex_elemnum[0]))
    T, points = m.flex_elem[e0:e0 + 3 * m.flex_elemnum[0]].reshape(-1, 3), m.flex_vertbodyid[a:a + n]
    flat = mujoco.MjData(m)                                                # as it was cut
    mujoco.mj_kinematics(m, flat)
    mujoco.mj_flex(m, flat)
    X = flat.flexvert_xpos[a:a + n].copy()
    area, edge = area_and_edge(X, T)
    mass, sleeve = m.body_mass[points], task.startswith('sleeve')
    old = 108
    density = float(np.median(mass)) * (n - 3) * old / (old - 3) / area.sum() if sleeve else float(mass.sum() / area.sum())      # three of the sleeve's 108 points weigh 5 g for the hand instead
    add('cloth: kg per m2', round(c['density'], 5), round(density, 5), close(c['density'], density, 0.01))
    if sleeve:
        R = [np.linalg.norm((X[k:k + 12] - X[k:k + 12].mean(axis=0)), axis=1).mean() for k in (0, 96)]
        wide = fits(m, body)
        want = (c['size'][0], wide * c['size'][1], wide * c['size'][2])
        size = (float(np.ptp(X[:old, 1])), float(R[0]), float(R[1]))
    else:
        want, size = c['size'], (float(np.ptp(X[:, 0])), float(np.ptp(X[:, 1:], axis=0).max()))         # the bib is cut standing
    add('cloth: size, m', tuple(round(x, 4) for x in want), tuple(round(x, 4) for x in size), close(want, size, 0.005))
    add('cloth: half its thickness, m', c['thick'], round(float(m.flex_radius[0]), 9))
    threads = [e for e in range(m.neq) if m.eq_type[e] == mujoco.mjtEq.mjEQ_FLEX and d.eq_active[e]]
    add('cloth: how its threads give', (c['damping'], *c['stretch']), tuple(round(float(x), 9) for e in threads for x in (m.flex_edgedamping[0], *m.eq_solref[e], *m.eq_solimp[e, :2])))
    bend = m.tendon_stiffness, m.tendon_damping
    add('cloth: bending', c['bending'], (int(m.ntendon), *(round(float(x.max(initial=0.0)), 9) if np.ptp(x) == 0 else None for x in bend)) if m.ntendon else (0, 0.0, 0.0))
    skins = np.array([g for g in range(m.ngeom) if m.geom(g).name.startswith('human/') and (m.geom_contype[g] or m.geom_conaffinity[g])])
    add('cloth: friction on the person', c['friction'], round(float(m.flex_friction[0, 0]), 9))
    add('contact: the cloth\'s own numbers count', True, bool(m.flex_priority[0] > m.geom_priority[skins].max()))
    add('contact: every part of the person meets the cloth', len(skins), int(((m.geom_contype[skins] & m.flex_conaffinity[0]) > 0).sum()))
    add('contact: response time, s', (c['response'], 1.0), tuple(round(float(x), 9) for x in m.flex_solref[0]))
    add('contact: constant impedance', True, bool(m.flex_solimp[0, 0] == m.flex_solimp[0, 1]))
    stiff = 1 / (m.body_invweight0[points, 0] * (1 - m.flex_solimp[0, 0]) * m.flex_solref[0, 0] ** 2)
    for name, at, per in (('inside', edge == 0, table.CONTACT['inside'] * area), ('edge', edge > 0, table.CONTACT['edge'] * edge)):
        k = stiff[at] / per[at]
        if name == 'inside':                                               # MuJoCo has one softness for all inner points; the sharing out gives each its own (below)
            add('contact: stiffness inside, times the plan\'s, middle', '1 +- 0.01', round(float(np.median(k)), 4), abs(np.median(k) - 1) <= 0.01)
        else:
            add('contact: stiffness at the edge, times the plan\'s, least and most', '1 +- 0.01', (round(float(k.min()), 4), round(float(k.max()), 4)), abs(k.min() - 1) <= 0.01 and abs(k.max() - 1) <= 0.01)
    k = shared_out(m) / np.where(edge > 0, table.CONTACT['edge'] * edge, table.CONTACT['inside'] * area)
    add('contact: stiffness of every point as it is shared out, times the plan\'s, least and most', '1 +- 0.01', (round(float(k.min()), 4), round(float(k.max()), 4)), abs(k.min() - 1) <= 0.01 and abs(k.max() - 1) <= 0.01)
    from tools.skin_contact import skin
    add('contact: a point presses once', True, bool(getattr(type(sim), 'cloth_spots', None)) and 'shared' in skin.chosen())
    if task in ('blanket', 'towel'):
        beds = [g for g in range(m.ngeom) if m.geom(g).name.startswith('furniture/') and m.geom_contype[g] & m.flex_conaffinity[0]]
        add('mattress: friction', table.MATTRESS, sorted({round(float(x), 9) for x in m.geom_friction[beds, 0]}), bool(beds) and all(m.geom_friction[g, 0] == table.MATTRESS for g in beds))
        add('mattress: its own number counts', True, bool(beds) and bool(m.geom_priority[beds].min() > m.flex_priority[0]))
    from assistive_mujoco.envs.human_params import _dims
    for side in ('left', 'right'):
        want = table.WRIST[gender] * float(m.geom('human/%s_hand' % side).size[0]) / _dims(gender, 1.0, 1.0)['hand']
        found = waist(m, side)
        add('wrist: %s, m round' % side, round(want, 4), None if found is None else round(found, 4), close(want, found, 0.01))
    out += body_items(task, body, m, person, gender, times)
    out += grip_items(task, m, d, wide=wide if sleeve else 1.0) if task != 'sleeve off' else []           # sleeve off: when the hand takes the cloth
    add('error of the body\'s place, m', table.WRONG, None if wrong is None else round(float(np.linalg.norm(wrong)), 9))
    if task in ('blanket', 'towel'):
        add('error of the edge, m', table.SEES, None if eye is None else round(float(np.linalg.norm(eye)), 9))
    add('force read at every physics step', True, every_step)
    return out


ITEMS = ('step, s', 'time between two orders, s', *('solver: ' + k for k in table.SOLVER), 'cloths', 'cloth', 'cloth: points', 'cloth: triangles', 'cloth: kg per m2', 'cloth: size, m', 'cloth: half its thickness, m', 'cloth: how its threads give', 'cloth: bending',
         'cloth: friction on the person', 'contact: the cloth\'s own numbers count', 'contact: every part of the person meets the cloth', 'contact: response time, s', 'contact: constant impedance', 'contact: stiffness inside, times the plan\'s, middle',
         'contact: stiffness at the edge, times the plan\'s, least and most', 'contact: stiffness of every point as it is shared out, times the plan\'s, least and most', 'contact: a point presses once', 'wrist: left, m round', 'wrist: right, m round', 'body: legs of real people')
ITEMS_OF_BODY = {'usual': ('body: usual arm, times the original',), 'real': ('body: arm as thick as the table says, m', 'body: chest as measured, m')}
ITEMS_OF_TASK = {'bib': ('grip: attachments', 'grip: force at 1 mm against the original, largest difference', 'error of the body\'s place, m', 'force read at every physics step'),
                 'sleeve off': ('error of the body\'s place, m', 'force read at every physics step', 'person: impairment', 'person: impairment, by its name', 'sleeve off: the ideal hand has put the sleeve on')}
OF_A_GRIP = ('grip: points', 'grip: mass of the held points, kg', 'grip: force at 1 mm, N (', 'grip: weakest against strongest point', 'grip: points that %s takes at the ', 'grip: how far from the hand, m')
OF_ITS_FINGERS = ('gives way: takes the nearest point of the cuff and its two neighbours', 'gives way: from between its fingers to the cuff, m')
OF_ITS_WAYS = ('gives way: speed of the %s, m/s', 'gives way: how soft the hand is in the %s', 'gives way: slow-down rule in the %s, m', 'gives way: steps of the %s, at most, and fewer only at the end of the way', 'gives way: orders of the %s that went through the slow-down rule')
GAVE = ('gives way: the numbers it was called with', 'gives way: closes its fingers only on what is within 5 cm', 'gives way: ways it went', *(k % w for w in ('reach', 'pull') for k in OF_ITS_WAYS))


def listed(r, items):
    """Is this the whole list of what has to be read for this run, name by name? '' or what is not. ``r``: its row; ``items``: its settings record. The lists are written out above, so that a check that is left out everywhere is missed too."""
    task, body = table.split(r['part'])
    names, n = [str(i[0]) for i in items], int(r['checked'] or 0)
    if len(names) != n:
        return '%d settings, the row says %d' % (len(names), n)
    if not r['start_sum']:
        return '' if not names and r['error'] else 'the start was never summed up, %d settings read' % len(names)
    want = [*ITEMS, *ITEMS_OF_BODY[body], *ITEMS_OF_TASK[task]]
    if names[:len(want)] != want:
        return 'not read: %s; not known: %s' % ([x for x in want if x not in names][:3], [x for x in names[:len(want)] if x not in want][:3])
    rest, grips, gives = names[len(want):], int(r['grips'] or 0), r['letter'] == 'Y'
    if task == 'sleeve off' and grips:
        hold = [x % r['letter'] if '%s' in x else x for x in OF_A_GRIP]
        if len(rest) < 6 or not all(a == b or b.endswith(('(', ' ')) and a.startswith(b) for a, b in zip(rest, hold)) or gives and tuple(rest[6:8]) != OF_ITS_FINGERS:
            return 'the hand took the sleeve, and not all of its hold was read: %s' % rest[:8]
        rest = rest[8 if gives else 6:]
    if gives and tuple(rest) == GAVE or not rest and not (gives and r.get('steps_done') and not r['error']):
        return ''
    return 'what the controller that gives way did was not all read' if gives else 'read and not known: %s' % rest[:3]


def waits(item):
    return next((w for w in table.WAITS if item.startswith(w)), None)


def judge(items, allow_waiting):
    """The items that are wrong and stop a batch, and those that are wrong and wait for a repair."""
    bad = [x for x in items if not x[3]]
    later = [x for x in bad if allow_waiting and waits(x[0])]
    return [x for x in bad if x not in later], later


def said(items):
    return '; '.join('%s is %s, the plan says %s' % (i, found, want) for i, want, found, *_ in items)


def arrays(m):
    """Every number of a compiled model, by name."""
    out = {k: v for k in dir(m) if not k.startswith('_') and isinstance(v := getattr(m, k), np.ndarray)}
    out.update({'opt.' + k: np.asarray(getattr(m.opt, k)) for k in dir(m.opt) if not k.startswith('_') and isinstance(getattr(m.opt, k), (int, float, np.ndarray))})
    return out


def checksums(m, d, *told):
    """(of the start's state and what the robot is told, of the compiled model), exact to the last bit."""
    spec = mujoco.mjtState.mjSTATE_INTEGRATION
    s = np.zeros(mujoco.mj_stateSize(m, spec))
    mujoco.mj_getState(m, d, s, spec)
    state = hashlib.sha256(s.tobytes())
    for x in told:
        state.update(b'none' if x is None else np.asarray(x, float).tobytes())
    model = hashlib.sha256()
    for k, v in sorted(arrays(m).items()):
        model.update(k.encode() + np.ascontiguousarray(v).tobytes())
    return state.hexdigest()[:16], model.hexdigest()[:16]


class Guard:
    """Stands at the start of every run of one part."""

    def __init__(self, part, allow_waiting=False, only_start=False, then=None):
        self.part, (self.task, self.body) = part, table.split(part)
        self.allow_waiting, self.only_start, self.then = allow_waiting, only_start, then
        self.clear()

    def clear(self):
        self.own_seen = False
        self.start, self.model, self.place, self.room, self.times, self.letter, self.why, self.lacks, self.ill, self.how, self.dressed = '', '', '', '', 1.0, '', '', '', '', [], False
        self.items, self.later, self.shared, self.person, self.u, self.grips = [], [], 0, None, None, 0
        self.body_of, self.prep, self.gives = {}, {}, None

    def begin(self, job, place, letter):
        """The next run, of the method with this letter."""
        self.clear()
        self.letter = letter
        self.person, self.place, self.own = job[-1], place, None
        self.simple = job[-2].startswith(('follows', 'gives way'))
        if self.task == 'sleeve on':
            from tools.dressing_path.run import CONDS
            self.times = CONDS[job[1]][2] if CONDS[job[1]] else 1.0

    @sure
    def measure(self, u):
        """How much room the arm has at the start (mm): to the wheelchair, and from the sleeve's part of the upper arm to the trunk, where it is held, a trembling arm at the worst end of its swing, and where it really is; and whether
        that is enough by the plan. In sleeve on also at the end of the person's own movement."""
        from tools.sleeve_off.room import Gaps
        gaps = Gaps(u)
        held, now = gaps.at({}), gaps.now()
        self.room = ' '.join('%r' % (1000 * float(x)) for x in held)           # where the arm is held; where it is stands in the raw measurements (start_mm). Nothing that a rule asks is rounded
        chair, trunk = min(held[0], now[0]), min(held[1], *now[1:])
        moves = (getattr(u, 'moves_to', None) or getattr(u, 'asked_move', None)) if self.task == 'sleeve on' else None
        if moves:
            end = gaps.at(moves)
            chair, trunk = min(chair, end[0]), min(trunk, end[1])
        self.why = ', '.join(w for w, bad in (('no room to the chair', not chair >= table.ROOM['chair']), ('no room to the trunk', not trunk >= table.ROOM['trunk'])) if bad)
        from tools.tuned_script.run import arm_radius
        self.body_of = dict(gender=u.gender, arm_mm=round(1000 * arm_radius(u), 1))
        kind, much = impairment(u)
        self.ill = 'none' if kind == 'none' else '%s %.4g' % (kind, much)

    def prepared(self):
        """What the preparation of sleeve off pressed, for the row, whether or not the person is left out."""
        return {k: self.prep.get(k, '') for k in ('prep_n', 'prep_parts', 'prep_last_n', 'placed')}

    def about(self):
        """For the row of a person who is left out: the body, and all that was measured of the preparation, as the other rows have it."""
        from tools.compare.sizes import about
        return dict(self.body_of, **about(self.person, self.body_of.get('gender')), **(dict(raw=json.dumps({k: v for k, v in self.prep.items() if v not in ('', None)}, default=float)) if self.prep else {}))

    def dresser_items(self):
        return [('sleeve off: the ideal hand has put the sleeve on', table.IDEAL_HAND, self.dressed, self.dressed == table.IDEAL_HAND)] if self.task == 'sleeve off' else []

    def enough(self):
        """After the start has been read and summed up."""
        if self.only_start:
            raise Enough()
        if self.why:
            raise LeftOut(self.why)

    @sure
    def look(self, sim, gender, wrong, eye, every_step, u=None):
        self.start, self.model = checksums(sim.model, sim.data, wrong, eye)
        again = lambda every=every_step: read(self.part, self.place, sim, self.person, gender, wrong, eye, every, self.times) + (person_items(self.part, self.person, u) if u is not None else []) + self.dresser_items()      # noqa: E731
        self.items = again()
        bad, later = judge(self.items, self.allow_waiting)
        self.later += later
        if bad:
            raise Mismatch(said(bad))
        if self.then:
            self.then(self, sim, again, wrong, eye)
        self.enough()

    @sure
    def hold(self, sleeve, points, gripper):
        """Sleeve off: the hand has just taken the cloth. ``points``: those of mesh 1, side by side; ``gripper``: where the robot's hand is."""
        if not points:
            return
        self.grips += 1
        m, d = sleeve.sim.model, sleeve.sim.data
        ends, middle = {'top' if k < sleeve.N_AROUND else 'cuff' for k in points}, points[len(points) // 2]
        end = ends.pop() if len(ends) == 1 else 'top'
        took, far = (end, len(points), fits(m, self.body)), float(np.linalg.norm(sleeve.positions()[middle] - gripper))
        fingers = self.fingers(sleeve, points, gripper) if self.gives is not None else []
        again = lambda every=None: grip_items(self.task, m, d, m.body(sleeve.n('hand2')).id, took) + reach_items(self.letter, end, len(points), far) + fingers      # noqa: E731
        items = again()
        self.how.append('%s, %d of %d points, %s N, %.0f mm' % (end, len(points), items[0][2], items[2][2], 1000 * far))
        if self.then:
            self.then(self, sleeve.sim, again, None, None)
        self.items = [x for x in self.items if not x[0].startswith('grip')] + items
        bad, later = judge(items, self.allow_waiting)
        self.later += later
        if bad:
            raise Mismatch(said(bad))

    def forearm(self):
        """The direction from elbow to wrist as the controllers are told it, now."""
        from tools.classic.sleeves import error_of
        elbow, wrist = (self.u.sim.data.xpos[i] + error_of(self.person) for i in (self.u.elbow_id, self.u.wrist_id))
        return (wrist - elbow) / np.linalg.norm(wrist - elbow)

    def to_the_cuff(self, sleeve, gripper):
        """The controller that gives way: its fingers are 7 cm below and 4 cm beside the hand, along the forearm as it was told at the beginning (it looks once). (Nearest point of the cuff, how far it is from there, m), worked out here once more."""
        ring = np.linalg.norm(sleeve.positions()[-sleeve.N_AROUND:] - (gripper - [0, 0, 0.07] - 0.04 * self.gives['along']), axis=1)
        return int(ring.argmin()), float(ring.min())

    def fingers(self, sleeve, points, gripper):
        """Does it take the nearest point of the cuff with its two neighbours, and is that within 5 cm?"""
        (j, near), n = self.to_the_cuff(sleeve, gripper), sleeve.N_AROUND
        first = len(sleeve.positions()) - n
        want, found = [first + (j + i) % n for i in (-1, 0, 1)], [int(k) for k in points]
        return [(OF_ITS_FINGERS[0], want, found, want == found), (OF_ITS_FINGERS[1], '<= 0.05', round(near, 4), near <= 0.05)]

    def gave_way(self, cut=False):
        """After a run of the controller that gives way: what it really did, against the plan's numbers. ``self.gives``: seen in its own calls (install). ``cut``: a check has ended the removal at ``table.DEADLINE``; then the pull has gone on up to there."""
        s, want = self.gives, table.YIELDING
        add, out = lambda item, w, f, ok=None: out.append((item, w, f, bool(w == f if ok is None else ok))), []                                      # noqa: E731
        add(GAVE[0], ('gives way', want), (s['method'], {k: s['numbers'].get(k) for k in want}))
        near, took = s.get('near', (None, None))
        add(GAVE[1], None if near is None else bool(near <= 0.05), took, near is not None and took == (near <= 0.05))
        add(GAVE[2], 2, len(s['ways']))
        for (name, speed, soft, most), w in zip((('reach', 0.12, None, 150), ('pull', want['speed'], tuple(want[k] for k in ('stiff', 'slow', 'dead')), int(want['steps']))), s['ways']):
            if cut and name == 'pull':                                     # it was not over: it has to have gone on to the very step of the cut
                most, full = table.DEADLINE - s['ways'][0]['steps'], False
            else:
                full = w['steps'] < most and w['done']
            for k, a, b, *ok in zip(OF_ITS_WAYS, (speed, soft, want['damper'], most, w['steps']), (w['speed'], w['soft'], w['damper'], w['steps'], w['slowed'])):
                add(k % name, a, b, *([a == b or full] if k == OF_ITS_WAYS[3] else []))
        return out

    @sure
    def gave(self, cut=False):
        """Adds that to the settings record."""
        more = self.gave_way(cut)
        self.items = self.items + more
        bad, later = judge(more, self.allow_waiting)
        self.later += later
        if bad:
            raise Mismatch(said(bad))

    def watch_the_one_that_gives_way(self):
        from tools.classic import hands, sleeves
        pull, damped, order = sleeves.pull_off, hands.damped, sleeves.Lines.action

        def pulls(u, t, go, person, v, method):
            if self.letter != 'Y':
                return pull(u, t, go, person, v, method)
            self.gives = dict(numbers=dict(v), method=method, ways=[], at={}, along=sure(self.forearm)())

            def steps(action):
                self.gives['ways'][-1]['steps'] += 1
                go(action)
            try:
                out = pull(u, t, steps, person, v, method)
            except Cut:
                self.gave(cut=True)
                raise
            self.gave()
            return out

        @sure
        def begins(s):
            """A new way: its speed and softness. At the beginning of the second, before anything has moved, whether there was anything to take, and whether it took it."""
            g = self.gives
            if id(s) not in g['at']:
                g['at'][id(s)] = s
                soft = None if isinstance(s.soft, hands.Stiff) else tuple(float(getattr(s.soft, k)) for k in ('stiff', 'slow', 'dead'))
                g['ways'].append(dict(speed=round(s.step / table.CONTROL, 9), soft=soft, damper=s.hand.slow, steps=0, slowed=0, done=False))
                if len(g['ways']) == 2:
                    g['near'] = self.to_the_cuff(self.u.sleeve, s.hand.at())[1], self.grips > 0

        def action(s, points, force):
            g = self.gives
            if g is not None:
                begins(s)
            out = order(s, points, force)
            if g is not None:
                g['ways'][-1]['done'] = s.done
            return out

        def slowed(u, act, J, slow):
            if self.gives is not None and self.gives['ways'] and slow == table.YIELDING['damper']:
                self.gives['ways'][-1]['slowed'] += 1
            return damped(u, act, J, slow)
        sleeves.pull_off, hands.damped, sleeves.Lines.action = pulls, slowed, action

    @staticmethod
    def same_error(want, found):
        if want is None or found is None or not np.array_equal(want, found) or abs(float(np.linalg.norm(found)) - table.WRONG) > 1e-9:
            raise Mismatch('error of the body\'s place that the controller has by itself is %s, the plan says %s m, the same as every method\'s: %s' % (found, table.WRONG, want))

    def install(self):
        """Once in a process, after the task's own changes of the simulation."""
        from tools.skin_contact import spots
        share = spots.share

        def counted(*a, **k):
            r = share(*a, **k)
            self.shared += len(r[0]) > 0
            return r
        spots.share = counted
        if self.task == 'sleeve on':
            from tools.compare import sleeve
            method = sleeve.method

            def begin(name, u, way, person, *a):
                self.u = u
                self.measure(u)
                self.look(u.sim, u.gender, u.told_wrong, None, u.EVERY_PHYSICS_STEP, u)
                return method(name, u, way, person, *a)
            sleeve.method = begin
        elif self.task == 'sleeve off':
            from tools.sleeve_off import room
            from tools.sleeve_off import run as off
            from tools.sleeve_off.grip import TwoGripSleeve
            from tools.classic import sleeves
            dress = room.Dresser.dress

            def dressed(s, *a, **k):
                out = dress(s, *a, **k)
                self.dressed = True
                return out
            room.Dresser.dress = dressed
            arm = sleeves.Arm.__init__

            def carries(s, u, person, *a, **k):
                arm(s, u, person, *a, **k)
                want = u.__dict__.get('told_wrong') if self.own is None else self.own
                self.same_error(want, s.wrong)
                self.own_seen = True
            sleeves.Arm.__init__ = carries
            self.watch_the_one_that_gives_way()
            ready, begins, hold = off.ready, TwoGripSleeve.begins, TwoGripSleeve.hold

            def then(u, arm, person, row, *a, **k):
                self.u = u
                out = ready(u, arm, person, row, *a, **k)
                self.lacks, self.prep = row['start_why'], dict(row)        # what the whole preparation lacks (tools/sleeve_off/room.py), and all that was measured
                return out

            def look(s):
                begins(s)
                u = self.u
                self.measure(u)
                wrong = u.told_wrong
                if wrong is None and self.simple:                          # real sizes: the scene tells nothing, the simple controller has the 2 cm by itself; ``carries`` holds it to this
                    wrong = self.own = sleeves.error_of(self.person)
                self.why = ', '.join(dict.fromkeys(x for w in (self.lacks, self.why) for x in w.split(', ') if x))      # by where the arm is and by where it is held, every reason once
                self.look(s.sim, u.gender, wrong, None, u.EVERY_PHYSICS_STEP, u)

            def held(s, points, gripper):
                hold(s, points, gripper)
                self.hold(s, points, gripper)
            off.ready, TwoGripSleeve.begins, TwoGripSleeve.hold = then, look, held
        else:
            from tools.bib_place.scene import Bib as Scene
            if self.task != 'bib':
                from tools.blanket_cover.scene import Cover as Scene
            run = Scene.run

            def from_here(s, *a, **k):
                self.look(s.sim, s.person.gender, s.off, getattr(s, 'eye', None), s.sim.on_substep == s._feel)
                return run(s, *a, **k)
            Scene.run = from_here
        return self
