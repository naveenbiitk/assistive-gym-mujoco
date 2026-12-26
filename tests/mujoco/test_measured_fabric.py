"""A sleeve of measured fabric and the motors it needs (hub card #408)."""
import os

import mujoco
import numpy as np
import pytest

from assistive_mujoco.core.sim import Simulator
from assistive_mujoco.envs.agents.sleeve import Sleeve
from tools.measured_fabric.strip import table


def test_flat_piece_has_the_measured_numbers():
    got = table('cotton', 0.025)
    for name in ('stretch at 50 N/m, %', 'askew, gf/(cm deg)', 'stretch at 45 degrees and 4.9 N/m, %'):
        is_, should = got[name]
        assert is_ == pytest.approx(should, rel=0.12), name


ARM = '''<mujoco><option integrator="%s" gravity="0 0 0"/><worldbody><body><joint name="a" type="hinge" axis="0 1 0" actuatorfrcrange="-9 9"/><geom type="capsule" fromto="0 0 0 0.3 0 0" size="0.03"/>
<body pos="0.3 0 0"><joint name="b" type="hinge" axis="0 1 0"/><geom type="capsule" fromto="0 0 0 0.3 0 0" size="0.02"/></body></body></worldbody>
<actuator><position joint="a"/><position joint="b"/></actuator></mujoco>'''


@pytest.mark.parametrize('limit', (0.6, 100.0))
def test_motors_do_the_same_with_the_discrete_integrator(limit):
    """At rest, driving, and at their limit (0.6 Nm is too little for the first steps)."""
    ways = []
    for integrator in ('implicitfast', 'discrete'):
        sim = Simulator(mujoco.MjModel.from_xml_string(ARM % integrator), 0.01, (0, 0, 0), 10)
        sim.set_servos([0, 1], 4.0, limit)
        way = []
        for k in range(20):
            sim.step(np.array([0.3, -0.2]) * (k > 1))
            way.append(sim.data.qpos.copy())
        ways.append(np.array(way))
    assert np.abs(ways[0][-1]).max() > 0.1
    assert np.abs(ways[0] - ways[1]).max() < 2e-3


def test_the_usual_sleeve_stays_as_it_was(monkeypatch):
    monkeypatch.delenv('ASSISTIVE_SLEEVE', raising=False)
    s = Sleeve()
    assert (s.N_AROUND, s.N_ALONG, s.held, s.fabric) == (12, 9, (11, 0, 1), '') and len(s.vertices) == 108


def test_the_measured_sleeve_with_a_bow(monkeypatch):
    monkeypatch.setenv('ASSISTIVE_SLEEVE', 'cotton,hoop=90,side')
    s = Sleeve()
    assert len(s.vertices) == 24 * 9 and len(s.held) == 13 and s.held[6] == 6
    assert np.allclose(s.top, [s.BASE_RADIUS, 0, 0])
    assert s.mass == pytest.approx(0.175 * s.area())
    edges = s.vertices[s.elements]                                      # one thread runs around: every triangle has an edge within a ring and one along the sleeve
    y = edges[:, :, 1]
    assert all(len(set(np.round(row, 9))) == 2 for row in y)
