"""The bib's force on head and neck, and its magnet, on cases that can be worked out by hand (wiki page Paper-1-Next-Experiments, section 6, number 5)."""
from types import SimpleNamespace

import mujoco
import numpy as np
import pytest

from tools.bib_place.run import good
from tools.bib_place.scene import CATCH, HOLD, TAB, Bib, NoForce
from tools.blanket_cover.scene import Forces

G = 9.81
LYING = '''<mujoco><option timestep="0.0025" cone="elliptic" gravity="0 0 -9.81"/><worldbody>
  <geom name="head" type="box" size="0.2 0.2 0.05" pos="0 0 0"/><geom name="neck" type="box" size="0.2 0.2 0.05" pos="0 1 0"/><geom name="chest" type="box" size="0.2 0.2 0.05" pos="0 2 0"/><geom name="chair" type="box" size="0.2 0.2 0.05" pos="0 3 0"/>
  <flexcomp name="c0" type="grid" dim="2" count="5 5 1" spacing="0.05 0.05 0.05" pos="0 %g 0.06" radius="0.004" mass="%g"><edge equality="true"/><contact selfcollide="none"/></flexcomp>
  <body name="tab" pos="0 %g 0.06"><freejoint/><geom name="tab" type="capsule" fromto="-0.05 0 0 0.05 0 0" size="0.006" mass="%g"/></body>
  <body name="one" pos="0.16 %g 0.081"><freejoint/><geom name="one" type="box" size="0.03 0.03 0.03" mass="0.2"/></body>
  <body name="two" pos="0.16 %g 0.081"><freejoint/><geom name="two" type="box" size="0.03 0.03 0.03" mass="0.3"/></body>
  <body name="held" pos="0 5 1"><freejoint/><geom type="sphere" size="0.01" mass="0.05" contype="0" conaffinity="0"/></body>
</worldbody><equality><connect name="grip" body1="held" anchor="0 0 0"/></equality></mujoco>'''


def felt(cloth_at=0, cloth_kg=0.1, tab_at=0, tab_kg=0.05, one_at=3, two_at=3, tabs=True):
    """The bib's own count (``Bib._feel``, with its own groups) after cloth, tab and two robots have come to rest on head (0), neck (1), chest (2) or chair (3)."""
    m = mujoco.MjModel.from_xml_string(LYING % (cloth_at, cloth_kg, tab_at, tab_kg, one_at, two_at + (0.1 if one_at == two_at else 0)))
    d = mujoco.MjData(m)
    ids = lambda *names: [m.geom(k).id for k in names]                      # noqa: E731
    s = SimpleNamespace(sim=SimpleNamespace(model=m, data=d), forces=None, human=SimpleNamespace(geoms=ids('head', 'neck', 'chest')), neck_geoms=ids('head', 'neck'), chair_geoms=ids('chair'), tab_geoms=ids('tab') if tabs else [], robot_geoms=(ids('one'), ids('two')),
                        grips=[m.equality('grip').id], peak=dict.fromkeys(('cloth', 'neck', 'robot_person', 'robot_chair', 'robots', 'grip'), 0.0), _magnet=lambda: None)
    mujoco.mj_step(m, d, 1600)
    Bib._feel(s)
    return s


@pytest.mark.parametrize('cloth_at, tab_at, counts', [(0, 1, (1, 1)), (1, 0, (1, 1)), (0, 2, (1, 0)), (2, 1, (0, 1)), (2, 2, (0, 0)), (3, 3, (0, 0))])
def test_what_lies_on_head_and_neck_is_counted_together_and_nothing_else(cloth_at, tab_at, counts):
    """A cloth of 100 g (0.98 N) and a tab of 50 g (0.49 N), on the head (0), the neck (1), the chest (2) or the chair (3)."""
    p = felt(cloth_at, 0.1, tab_at, 0.05).peak
    assert p['neck'] == pytest.approx(G * (0.1 * counts[0] + 0.05 * counts[1]), abs=0.02)
    assert p['cloth'] == pytest.approx(G * (0.1 * (cloth_at < 3) + 0.05 * (tab_at < 3)), abs=0.02)
    assert p['robot_person'] == p['robots'] == 0 and p['robot_chair'] == pytest.approx(G * 0.5, abs=0.02) and p['grip'] == pytest.approx(G * 0.05, abs=0.001)


@pytest.mark.parametrize('one_at, two_at, person', [(0, 3, 0.2), (1, 2, 0.5), (3, 2, 0.3)])
def test_a_robot_on_head_or_neck_is_the_robots_force_and_not_the_cloths(one_at, two_at, person):
    """The rule has a limit for each: 2 N of cloth and tabs on head and neck, 1 N of a robot on the person. One does not hide in the other."""
    p = felt(2, 0.1, 2, 0.05, one_at, two_at).peak
    assert p['robot_person'] == pytest.approx(G * person, abs=0.02) and p['neck'] == 0 and p['cloth'] == pytest.approx(G * 0.15, abs=0.02) and p['robot_chair'] == pytest.approx(G * (0.5 - person), abs=0.02)


def test_the_most_of_a_whole_run_counts():
    s = felt()
    first = dict(s.peak)
    s.sim.model.opt.gravity[2] = 9.81                                       # everything flies off: nothing presses any more, and the peaks stay
    mujoco.mj_step(s.sim.model, s.sim.data, 200)
    Bib._feel(s)
    assert s.now == 0 and s.peak == pytest.approx(first, abs=0.01) and first['neck'] > 1


@pytest.mark.parametrize('broken', [np.nan, np.inf, -0.1])
@pytest.mark.parametrize('what, a, b', [('robots', 'one', 'two'), ('robot_chair', 'both', 'chair'), ('robot_person', 'both', 'person'), ('cloth', 'tabs', 'person'), ('neck', 'tabs', 'neck')])
def test_a_reading_that_is_no_force_ends_the_run(monkeypatch, what, a, b, broken):
    """Found by Codex: max() kept the 0.3 N from before when the next reading was no number."""
    s = felt()
    before, between = dict(s.peak), Forces.between
    monkeypatch.setattr(Forces, 'between', lambda f, x, y: broken * 100 if (x, y) == (a, b) else between(f, x, y))
    with pytest.raises(NoForce, match=what):
        Bib._feel(s)
    monkeypatch.setattr(Forces, 'between', between)
    Bib._feel(s)
    assert s.peak == pytest.approx(before, abs=1e-6)


def test_a_grip_or_a_magnet_that_is_no_number_ends_the_run(monkeypatch):
    s, t = felt(), tabs(0.002)
    Bib._magnet(t)
    monkeypatch.setattr(Forces, 'grip', lambda *a: np.nan)
    with pytest.raises(NoForce, match='grip'):
        Bib._feel(s)
    with pytest.raises(NoForce, match='magnet'):                            # it would have held, whatever pulled at it
        Bib._magnet(t)


def test_a_bib_without_tabs_counts_its_cloth_only():
    assert felt(0, 0.1, 1, 0.05, tabs=False).peak['neck'] == pytest.approx(G * 0.1, abs=0.02)


TABS = '''<mujoco><option timestep="0.0025" gravity="0 0 0"/><worldbody>
  <body name="tab0" pos="-0.1 %g 0"><freejoint/><geom type="capsule" fromto="0 0 0 0.09 0 0" size="0.006" mass="0.012" contype="0" conaffinity="0"/></body>
  <body name="tab1" pos="%g %g 0"><freejoint/><geom type="capsule" fromto="0 0 0 -0.09 0 0" size="0.006" mass="0.012" contype="0" conaffinity="0"/></body>
</worldbody><equality><connect name="magnet" body1="tab0" body2="tab1" anchor="0 0 0" active="false"/></equality></mujoco>'''


def tabs(gap, behind=0.05):
    """Two tabs whose tips are ``gap`` m from touching, ``behind`` m behind the neck's middle."""
    m = mujoco.MjModel.from_xml_string(TABS % (behind, 0.08 + 2 * TAB + gap, behind))
    sim = SimpleNamespace(model=m, data=mujoco.MjData(m))
    mujoco.mj_forward(m, sim.data)
    s = SimpleNamespace(sim=sim, way=SimpleNamespace(tabs=0.09, hold=HOLD), view=SimpleNamespace(neck=np.zeros(3)), caught=False, magnet=m.equality('magnet').id, magnet_n=0.0, forces=Forces(sim))
    s.tab_tips, s.fasten = lambda: Bib.tab_tips(s), lambda *a: Bib.fasten(s, *a)
    return s


def state(s):
    return s.caught + bool(s.caught and s.sim.data.eq_active[s.magnet])      # as the row has it: 0 never caught, 1 gave way, 2 holds


def pull(s, newtons, steps=400):
    for k, sign in ((1, -1), (2, 1)):
        s.sim.data.xfrc_applied[k, 0] = sign * newtons
    for _ in range(steps):
        mujoco.mj_step(s.sim.model, s.sim.data)
        Bib._magnet(s)


@pytest.mark.parametrize('gap, behind, caught', [(CATCH - 0.001, 0.05, 2), (CATCH + 0.001, 0.05, 0), (CATCH - 0.001, -0.05, 0)])
def test_the_magnet_catches_only_near_and_only_behind_the_neck(gap, behind, caught):
    s = tabs(gap, behind)
    Bib._magnet(s)
    assert state(s) == caught


@pytest.mark.parametrize('newtons, after', [(HOLD - 1, 2), (HOLD + 1, 1)])
def test_the_magnet_gives_way_above_its_holding_force(newtons, after):
    s = tabs(0.002)
    Bib._magnet(s)
    pull(s, newtons)
    assert state(s) == after and (after == 1 or s.magnet_n == pytest.approx(newtons, abs=0.1))


def test_the_limits_of_a_good_bib():
    """2 N on head and neck together still counts, a little more does not; the magnet is reported and does not count, as in the final test."""
    fine = dict(error='', cover_min=0.9, face_max=0.02, neck_n=2.0, cloth_n=10.0, robot_person_n=1, robots_n=1, robot_chair_n=5, magnet=2)
    assert good(fine, force=10.0) and good(dict(fine, magnet=0), force=10.0) and not good(dict(fine, neck_n=2.01), force=10.0) and not good(dict(fine, cloth_n=10.01), force=10.0)


@pytest.fixture
def real_scene(monkeypatch):
    """The paper's own bib scene of a used person, for both bodies, whose run is only its end: nothing moves, and the numbers until then are given. ``Bib._let_go`` and everything behind it are the real ones."""
    from tools.compare import others
    from tools.paper1 import analysis

    def made(part, method, peak, caught, holds):
        seen = {}

        def end(s, watch=None, pilot=None):
            seen['bib'] = s
            s._feel()
            s.peak.update(peak)
            s.caught = caught
            s.sim.data.eq_active[s.magnet] = holds
            looks = []
            return s._let_go(lambda phase, *a, **k: looks.append((phase, 0.95, 0.0)), s.clips(), looks, 2.0)
        monkeypatch.setattr(Bib, 'run', end)
        with analysis.switched(part):
            return others.episode(('bib', '', '', method, 446030)), seen['bib']
    return made


@pytest.mark.parametrize('part', ['bib, usual', 'bib, real'])
def test_the_real_scene_counts_head_and_neck_and_both_tabs(real_scene, part):
    """Which shapes the scene itself calls head and neck: all of the head's and the neck's, no other, and they can touch the cloth and the tabs."""
    _, s = real_scene(part, 'script, repaired', {}, False, False)
    m = s.sim.model
    of = lambda g: m.body(int(m.geom_bodyid[g])).name                        # noqa: E731
    wanted = [g for g in range(m.ngeom) if of(g) in ('human/head', 'human/neck') and (m.geom_contype[g] or m.geom_conaffinity[g])]
    assert sorted(s.neck_geoms) == wanted and {of(g) for g in wanted} == {'human/head', 'human/neck'} and set(wanted) < set(s.human.geoms)
    assert len(s.tab_geoms) == 2 and all(m.geom_contype[g] & m.geom_conaffinity[t] or m.geom_contype[t] & m.geom_conaffinity[g] for g in wanted for t in s.tab_geoms)
    assert s.sim.on_substep == s._feel


@pytest.mark.parametrize('method', ['script, repaired', 'follows'])
@pytest.mark.parametrize('neck, cloth, good10, good15', [(2.0, 10.0, 1, 1), (2.01, 9.0, 0, 0), (1.9, 12.0, 0, 1), (1.9, 15.1, 0, 0)])
def test_the_largest_force_on_head_and_neck_is_what_stands_in_the_row_and_decides(real_scene, method, neck, cloth, good10, good15):
    import json
    r, _ = real_scene('bib, usual', method, dict(neck=neck, cloth=cloth), True, True)
    x = json.loads(r['raw'])
    assert not r['error'] and (x['neck_n'], x['cloth_n'], r['peak_n']) == (neck, cloth, cloth) and (r['good'], r['good15']) == (good10, good15)


@pytest.mark.parametrize('caught, holds, number', [(False, False, 0), (True, False, 1), (True, True, 2)])
def test_the_row_says_what_the_magnet_did_and_it_changes_no_verdict(real_scene, caught, holds, number):
    import json
    r, _ = real_scene('bib, usual', 'script, repaired', dict(neck=1.0, cloth=5.0), caught, holds)
    assert json.loads(r['raw'])['magnet'] == number and (r['good'], r['good15']) == (1, 1)


@pytest.mark.parametrize('method', ['script, repaired', 'follows'])
def test_a_force_that_is_no_number_stops_the_batch_and_is_no_miss(monkeypatch, method):
    """In the paper's own scene, through the runner's task: the error says what it was, and the runner stops at it."""
    from tools.compare import others
    from tools.paper1 import analysis, check, run
    from tools.skin_contact import run as skins

    def breaks(s, watch=None, pilot=None):
        s._feel()
        monkeypatch.setattr(Forces, 'between', lambda *a: np.nan)
        s._feel()
    monkeypatch.setattr(Bib, 'run', breaks)
    with analysis.switched('bib, usual'):
        r = others.episode(('bib', '', '', method, 446030))
    assert r['error'].startswith('NoForce') and not r['good'] and not r['good15']
    g = check.Guard('bib, usual')
    g.begin = lambda *a: None
    for place, name, new in ((check, 'program', lambda c: []), (run, 'opened', lambda *a: None), (run, 'guard', lambda *a: g), (skins, 'one', lambda job: r)):
        monkeypatch.setattr(place, name, new)
    assert 'NoForce' in run.one(('bib, usual', 'S', method, '', ('bib', '', '', method, 446030), dict(commit='', machine='', body=''), True, False))['stop']


@pytest.mark.parametrize('one_at, two_at, chair, person', [(3, 3, 0.5, 0), (3, 2, 0.2, 0.3), (1, 3, 0.3, 0.2)])
def test_the_second_reading_finds_the_robots_on_the_chair(one_at, two_at, chair, person):
    """second.py goes by the bodies' names, contact by contact."""
    it = read_again(one_at, two_at)
    assert it['chair_again'] == pytest.approx(G * chair, abs=0.02) and it['robot_again'] == pytest.approx(G * person, abs=0.02) and it['apart_again'] == 0


def test_the_second_reading_finds_one_robot_on_the_other():
    it = read_again(3, 3, stacked=True)
    assert it['apart_again'] == pytest.approx(G * 0.3, abs=0.02) and it['chair_again'] == pytest.approx(G * 0.5, abs=0.02) and it['robot_again'] == 0


def read_again(one_at, two_at, stacked=False):
    """What ``second.eyes_of_the_bib`` sees of a small scene whose bodies are called as in the real one: two robots come to rest on a person's head (0), neck (1), chest (2) or the chair (3), or the second on the first. Both readings must agree."""
    from tools.paper1 import second
    box = '<body name="%s" pos="0 %d 0"><geom name="%s" type="box" size="0.3 0.3 0.05"/></body>'
    bodies = ''.join(box % x for x in (('human/head', 0, 'head'), ('human/neck', 1, 'neck'), ('human/chest', 2, 'chest'), ('furniture/wheelchair', 3, 'chair')))
    at = (0.0, 0.0) if stacked else (-0.15, 0.15)
    bodies += ''.join('<body name="%s/hand" pos="%g %d %g"><freejoint/><geom name="%s" type="box" size="0.05 0.05 0.03" mass="%g"/></body>' % (n, at[i], y, 0.082 + 0.061 * (stacked and i), n, kg) for i, (n, y, kg) in enumerate((('robot', one_at, 0.2), ('robot2', two_at, 0.3))))
    m = mujoco.MjModel.from_xml_string('<mujoco><option timestep="0.0025" cone="elliptic" gravity="0 0 -9.81"/><worldbody>%s<body name="held" pos="0 5 1"><freejoint/><geom type="sphere" size="0.01" mass="0.05" contype="0" conaffinity="0"/></body></worldbody><equality><connect name="grip" body1="held" anchor="0 0 0"/></equality></mujoco>' % bodies)
    d = mujoco.MjData(m)
    ids = lambda *names: [m.geom(k).id for k in names]                      # noqa: E731
    s = SimpleNamespace(sim=SimpleNamespace(model=m, data=d), forces=None, human=SimpleNamespace(geoms=ids('head', 'neck', 'chest')), neck_geoms=ids('head', 'neck'), chair_geoms=ids('chair'), tab_geoms=[], robot_geoms=(ids('robot'), ids('robot2')),
                        grips=[m.equality('grip').id], peak=dict.fromkeys(('cloth', 'neck', 'robot_person', 'robot_chair', 'robots', 'grip'), 0.0), _magnet=lambda: None)
    mujoco.mj_step(m, d, 1600)
    feel, whole = Bib._feel, Bib.run
    try:
        said = second.eyes_of_the_bib()
        Bib._feel(s)
    finally:
        Bib._feel, Bib.run = feel, whole
    it = said()
    assert [it[k] for k in ('neck_again', 'cloth_again', 'robot_again', 'chair_again', 'apart_again')] == pytest.approx([s.peak[k] for k in ('neck', 'cloth', 'robot_person', 'robot_chair', 'robots')], abs=second.TINY)
    return it
