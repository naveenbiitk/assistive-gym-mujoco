"""Blanket, towel and bib with classic control (card 390).

The scenes, the robots, the cloth and the rule of each task are the tasks' own. The path is the task's own row of straight lines (carry, together or back, lower, let go)
without what our scripts added to it: nothing looks at the cloth (but for 'follows, looks', which is 'follows' with the scripts' look at the front edge) and nothing is changed for a kind of posture.
"""
import dataclasses

import numpy as np

from tools.bib_place import run as bib_run
from tools.bib_place import scene as bib
from tools.blanket_cover import run as blanket_run
from tools.blanket_cover import scene as blanket
from tools.classic.hands import Compliance, IdealBase, SoftBase
from tools.classic.numbers import MEAN, numbers
from tools.towel import run as towel_run
from tools.towel import scene as towel

WRONG = 0.02
SCRIPT = {'blanket': 'wide|wrong=0.02|sees=0.01', 'towel': 'ours|chin=0.06|wrong=0.02|sees=0.01', 'bib': 'shut|straps=0.2|wrong=0.02'}      # as in tools/compare/others.py (card 389)
IDEAL = {'blanket': 'wide', 'towel': 'ours|chin=0.06', 'bib': 'shut|straps=0.2'}
TARGETS = tuple(towel.TARGETS)
SIMPLE = ('fixed', 'follows', 'follows, looks', 'gives way')


def target_of(person):
    """The part of the body the towel is for: all 21 pairs of a posture and a part come up."""
    return TARGETS[person // 7 % 3]


def change_hands(s, method, v):
    """Ideal or yielding hands in place of the two robots' own."""
    ties = [[s.grips[i], *([s.grips[i + 2]] if len(s.grips) > 2 else [])] for i in range(2)]
    if method == 'ideal':
        s.bases = [IdealBase(b) for b in s.bases]
        for b, t in zip(s.bases, ties):
            b.take(t)

        def after():
            for b in s.bases:
                b.move()
            s._feel()
        s.sim.on_substep = after
    elif method == 'gives way':
        s.bases = [SoftBase(b, t, Compliance(v['stiff'], v['slow'], v['dead'])) for b, t in zip(s.bases, ties)]


def bed_numbers(method, v):
    """The path's numbers as the task's ``Way``: straight lines, no look at the cloth's edge (but for 'follows, looks'), one height for every posture."""
    way = dict(speed=v['speed'], taut=v['taut'], lay=v['lay'], spread=v['spread'], above_body=v['above'], below_head=v['before'], edge=None, back=False, ridge=None, lay_ridge=None, centre=True, wrong=0.0 if method == 'fixed' else WRONG)
    if method == 'follows, looks':                                      # it sees the cloth's front edge as the script does, 1 cm wrong, and stops by it (card 414)
        way.update(edge=0.05, sees=0.01, **(dict(chin=0.06) if 'chin' in v else {}))
    return way


def same_for_all(area, mean):
    """The fixed path: the robots take everybody for the mean person. What is covered is still measured on this one."""
    area.head_y, area.middle, area.highest = mean['head_y'], mean['middle'], lambda before: mean['highest']


def make_blanket(method, person, v, target=None, more=''):
    way = blanket_run.way_of({'script': SCRIPT, 'ideal': IDEAL}.get(method, SCRIPT)['blanket'] + more)
    if method in SIMPLE:
        way.update(bed_numbers(method, v))
    s = blanket.Cover(person, blanket.Way(**way))
    if method == 'fixed':
        same_for_all(s.area, MEAN['blanket'])
    return s


def make_towel(method, person, v, target=None, more=''):
    target, way = target or target_of(person), towel_run.way_of({'script': SCRIPT, 'ideal': IDEAL}.get(method, SCRIPT)['towel'] + more)
    way['length'] = way.pop('lengths', {}).get(target, towel.Way.length)
    if method in SIMPLE:
        way.update(bed_numbers(method, v), evenly=method == 'follows, looks')
    s = towel.Lay(person, target, towel.Way(**way))
    if method in SIMPLE:                     # the hands stop where the towel's middle would be over the part's middle; before the chin if that is nearer
        a = s.area
        low, high, chin = (a.low, a.top_end, float(a.face[1].min())) if method != 'fixed' else (MEAN['towel'][target][k] for k in ('low', 'high', 'chin'))
        if method == 'fixed':
            same_for_all(a, dict(MEAN['towel'][target], head_y=0.0))
        a.head_y = min((low + high + way['length']) / 2, chin - v['chin'])      # ``before`` counts from here
    return s


class SeenNeck:
    """The person as the simple path takes them: the place of the neck's joint, and for all else the same distances from it for everybody."""

    def __init__(self, neck, look):
        self.neck, self.look = neck, look
        self.shoulders, self.head_x = np.full(2, neck[2]), (neck[0], neck[0])
        self.top = lambda x: -9.0


def make_bib(method, person, v, target=None, more=''):
    way = bib_run.way_of({'script': SCRIPT, 'ideal': IDEAL}.get(method, SCRIPT)['bib'] + more)
    if method in SIMPLE:
        way.update(speed=v['speed'], high=v['high'], pass_by=v['beside'], down=v['down'], corridor=0.0, wrong=0.0 if method == 'fixed' else WRONG)
    s = bib.Bib(person, bib.Way(**way))
    if method in SIMPLE:
        s.simple = np.array(MEAN['bib']['neck']) if method == 'fixed' else s.view.neck + s.off
        s.behind = v['behind']
    return s


class _Room:
    """Where the tabs meet: the same distance behind the neck for everybody."""

    def __init__(self, y):
        self.y = y

    def room(self, z):
        return self.y, self.y + 1.0


def run_bib(s):
    if not hasattr(s, 'simple'):
        return s.run()
    real, neck, at = s.view, s.simple, bib.Seen
    bib.Seen = lambda view, off: SeenNeck(neck, real.look)
    close = s._close

    def _close(step, goal, v, reach):
        s.view, off, s.off = _Room(neck[1] + s.behind - bib.TAB), s.off, np.zeros(3)
        magnet, s._magnet = s._magnet, lambda: _with(s, real, magnet)
        try:
            return close(step, goal, v, reach)
        finally:
            s.view, s.off = real, off
    s._close, collar = _close, s.collar
    s.collar = lambda: _with(s, real, collar)
    try:
        return s.run()
    finally:
        bib.Seen = at


def _with(s, view, f):
    """``f`` with the real view: the magnets and the count do not go by what the robots take for true."""
    now, s.view = s.view, view
    try:
        return f()
    finally:
        s.view = now


def hold_and_let_go(s, seconds=20):
    """The floor: the robots stand still, then let go."""
    seen, start = [], [b.tip() for b in s.bases]
    look = s.view.look if hasattr(s, 'view') else s.area.look
    for k in range(int(10 * seconds) + 40):
        if k == 10 * seconds:
            s.sim.data.eq_active[s.grips] = False
        for b, g in zip(s.bases, start):
            b.command(g, 0.0, False)
        s.sim.step()
        if k >= 10 * seconds:
            seen.append(look())
    r = {k + '_n': v for k, v in s.peak.items()}
    if hasattr(s, 'view'):
        return dict(r, cover_min=min(x[0] for x in seen), face_max=max(x[1] for x in seen))
    return dict(r, cover_min=min(x[0] for x in seen), head_max=max(x[1] for x in seen), head_after=max(x[1] for x in seen))


def episode(task, method, person, change=None, target=None, more='', raw=False):
    """``target``: the part of the body for the towel; ``more``: what the way's text gets behind it for every method, e.g. another body; ``raw``: the task's own numbers (card 423)."""
    v = numbers(task, method, change, target or target_of(person) if task == 'towel' else None)
    s = dict(blanket=make_blanket, towel=make_towel, bib=make_bib)[task](method, person, v, target, more)
    p = s.person
    row = dict(scene='%s, %s' % (p.posture if task == 'bib' else p.pose, target or target_of(person)) if task == 'towel' else p.posture if task == 'bib' else p.pose, gender=p.gender)
    change_hands(s, method, v)
    try:
        r = hold_and_let_go(s) if method == 'nothing' else run_bib(s) if task == 'bib' else s.run()
    except RuntimeError as x:                                           # the task stops a run in which a robot is stuck
        r = dict({k + '_n': n for k, n in s.peak.items()}, error=str(x)[:120])
    r = dict(dict(error='', target_min=r.get('cover_min', 0.0)), **r)
    if raw:
        return dict(r, gender=p.gender, posture=row['scene'].split(',')[0])
    row.update(error=r['error'], peak_n=round(float(r['cloth_n']) + float(r['robot_person_n']), 2), cloth_n=round(float(r['cloth_n']), 2), robot_n=round(float(r['robot_person_n']), 2), place=round(float(r.get('cover_min', 0.0)), 4))
    if task == 'bib':
        row.update(good=int(bib_run.good(r, force=10.0)), neck_n=round(float(r['neck_n']), 2), face=round(float(r.get('face_max', 0.0)), 4))
        row['done'] = int(not r['error'] and r['cover_min'] >= 0.9 and r['face_max'] <= 0.02)
    else:
        rule = blanket_run.good if task == 'blanket' else towel_run.good
        row.update(good=int(rule(r, force=10.0)), good20=int(rule(r, force=20.0)), face=round(float(r.get('head_max', 0.0)), 4))
        row['done'] = int(rule(dict(r, cloth_n=0.0), force=20.0))
    row['steps'] = round(float(r.get('seconds_task', 0)) * 10)
    return row


__all__ = ['episode', 'dataclasses']
