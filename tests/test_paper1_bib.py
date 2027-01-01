"""The bib's force on head and neck, and its magnet, on cases that can be worked out by hand (wiki page Paper-1-Next-Experiments, section 6, number 5)."""
from types import SimpleNamespace

import mujoco
import numpy as np
import pytest

from tools.bib_place.run import good
from tools.bib_place.scene import CATCH, HOLD, TAB, Bib
from tools.blanket_cover.scene import Forces

G = 9.81
LYING = '''<mujoco><option timestep="0.0025" cone="elliptic" gravity="0 0 -9.81"/><worldbody>
  <geom name="head" type="box" size="0.2 0.2 0.05" pos="0 0 0"/><geom name="neck" type="box" size="0.2 0.2 0.05" pos="0 1 0"/><geom name="chest" type="box" size="0.2 0.2 0.05" pos="0 2 0"/>
  <flexcomp name="c0" type="grid" dim="2" count="5 5 1" spacing="0.05 0.05 0.05" pos="0 %g 0.06" radius="0.004" mass="%g"><edge equality="true"/><contact selfcollide="none"/></flexcomp>
  <body name="tab" pos="0 %g 0.06"><freejoint/><geom name="tab" type="capsule" fromto="-0.05 0 0 0.05 0 0" size="0.006" mass="%g"/></body>
</worldbody></mujoco>'''


def pressed(cloth_at, cloth_kg, tab_at, tab_kg):
    """(what is counted for head and neck, for the whole person), after the cloth and the tab have come to rest: the same sums as in ``Bib._feel``."""
    m = mujoco.MjModel.from_xml_string(LYING % (cloth_at, cloth_kg, tab_at, tab_kg))
    d = mujoco.MjData(m)
    ids = {k: m.geom(k).id for k in ('head', 'neck', 'chest', 'tab')}
    f = Forces(SimpleNamespace(model=m, data=d), person=[ids[k] for k in ('head', 'neck', 'chest')], neck=[ids['head'], ids['neck']], tabs=[ids['tab']])
    mujoco.mj_step(m, d, 1600)
    f.read()
    return f.cloth('neck') + f.between('tabs', 'neck'), f.cloth('person') + f.between('tabs', 'person')


@pytest.mark.parametrize('cloth_at, tab_at, counts', [(0, 1, (1, 1)), (1, 0, (1, 1)), (0, 2, (1, 0)), (2, 1, (0, 1)), (2, 2, (0, 0))])
def test_what_lies_on_head_and_neck_is_counted_together_and_nothing_else(cloth_at, tab_at, counts):
    """A cloth of 100 g (0.98 N) and a tab of 50 g (0.49 N), on the head (0), the neck (1) or the chest (2)."""
    neck, person = pressed(cloth_at, 0.1, tab_at, 0.05)
    assert neck == pytest.approx(G * (0.1 * counts[0] + 0.05 * counts[1]), abs=0.02)
    assert person == pytest.approx(G * 0.15, abs=0.02)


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
