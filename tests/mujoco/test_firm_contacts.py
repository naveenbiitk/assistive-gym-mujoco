"""Firm contacts and a finer mesh for the cloth (hub card #512): only what is asked for changes."""
import numpy as np
import pytest

mujoco = pytest.importorskip('mujoco')

from tools.firm_contacts import cloth, finer                               # noqa: E402
from tools.firm_contacts.contact import firm                               # noqa: E402


@pytest.mark.parametrize('name', list(cloth.CLOTHS))
def test_only_the_cloths_contacts_get_firm_and_it_sinks_by_the_hand_formula(name, monkeypatch):
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')                        # as in the paper's runs: an elliptic cone, whose first row is the whole normal force. ``depth`` reads that row; of a pyramidal cone it is a quarter
    a, b = cloth.flat(name, 1, None), cloth.flat(name, 1, 0.999)
    assert abs(a['value'] - a['by_hand']) < 1e-3 * a['by_hand'] and abs(b['value'] - b['by_hand']) < 1e-3 * b['by_hand']      # it carries the cloth's weight
    assert abs(b['sinks_mean_mm'] / b['sinks_by_hand_mm'] - 1) < 0.02 and a['sinks_mean_mm'] > 40 * b['sinks_mean_mm']


def test_firm_changes_nothing_else():
    p = cloth.Piece('bib', 4, 4, 1, None, lambda x, y: (x, y, 0.0), body=(mujoco.mjtGeom.mjGEOM_BOX, [1, 1, 0.5], [0, 0, -0.5], [1, 0, 0, 0]), tie=False)
    m = p.m
    before = {k: np.array(getattr(m, k)) for k in ('geom_solimp', 'geom_solref', 'geom_friction', 'geom_priority', 'eq_solimp', 'eq_solref', 'flex_friction', 'body_mass')}
    firm(m, 0.999)
    assert all((getattr(m, k) == v).all() for k, v in before.items())
    assert (m.flex_solimp[:, :2] == 0.999).all()


def test_the_finer_mesh_keeps_the_old_points_and_the_weight():
    T, of = finer.halves([[0, 1, 2], [1, 3, 2]])
    assert len(T) == 8 and len(of) == 5 and {tuple(sorted(x)) for x in of.tolist()} == {(0, 1), (1, 2), (0, 2), (1, 3), (2, 3)}
    s = mujoco.MjSpec.from_string('<mujoco><worldbody><flexcomp name="cloth/x" type="grid" count="4 4 1" spacing=".1 .1 .1" dim="2" mass=".3" radius=".005"><edge equality="true"/></flexcomp></worldbody></mujoco>')
    old = s.copy().compile()
    finer.cut(s)
    new = s.compile()
    assert new.flex_vertnum[0] == 16 + 33 and new.flex_elemnum[0] == 4 * old.flex_elemnum[0]
    assert abs(new.body_mass.sum() - old.body_mass.sum()) < 1e-9
    d = mujoco.MjData(new)
    mujoco.mj_forward(new, d)
    e = mujoco.MjData(old)
    mujoco.mj_forward(old, e)
    assert np.allclose(d.flexvert_xpos[:16], e.flexvert_xpos)
    d.qpos[:] += np.random.default_rng(0).normal(size=new.nq) * 0.01
    finer.settle(new, d)
    mujoco.mj_forward(new, d)
    x = d.flexvert_xpos
    at = {tuple(sorted(p)): q for p, q in zip(finer.halves(old.flex_elem.reshape(-1, 3))[1].tolist(), range(16, 49))}
    assert all(np.allclose(x[q], (x[a] + x[b]) / 2) for (a, b), q in at.items())
