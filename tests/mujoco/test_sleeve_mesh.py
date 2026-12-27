"""The sleeve on a finer mesh and in air (hub card #518): only what is asked for changes."""
import numpy as np
import pytest

mujoco = pytest.importorskip('mujoco')

from assistive_mujoco.core import contact, scene                           # noqa: E402
from assistive_mujoco.envs.agents.sleeve import Sleeve                     # noqa: E402
from tools.firm_contacts import finer                                      # noqa: E402
from tools.sleeve_mesh import air, mesh                                    # noqa: E402
from tools.sleeve_mesh.alone import sleeve_alone                           # noqa: E402


def hung(n=1, step=0.0025, change=None):
    s, sleeve = scene.new_world(step, (0, 0, -9.81), name='cloth'), Sleeve()
    sleeve.add_to_scene(s, [])
    W = (change or (lambda x: mesh.cut(x, n)))(s) if n > 1 or change else None
    m = s.compile()
    contact.apply(m)
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    return sleeve, m, d, W


def test_cut_in_two_is_card_512s_finer_mesh():
    a, b = hung(change=finer.cut)[1], hung(2)[1]
    assert a.nv == b.nv and np.allclose(a.body_mass, b.body_mass) and np.allclose(a.eq_solimp, b.eq_solimp)
    assert np.allclose(sorted(a.flexedge_length0), sorted(b.flexedge_length0))


@pytest.mark.parametrize('n', (2, 3))
def test_the_old_points_stay_and_the_weight_too(n):
    old, new = hung()[1:3], hung(n)
    x, y = old[1].flexvert_xpos, new[2].flexvert_xpos
    assert len(y) == len(x) + len(new[3]) and new[1].flex_elemnum[0] == n * n * old[0].flex_elemnum[0]
    assert np.allclose(x, y[:len(x)]) and np.allclose(new[3] @ x, y[len(x):]) and np.allclose(new[3].sum(axis=1), 1)
    assert abs(new[1].body_mass.sum() - old[0].body_mass.sum()) < 1e-9
    new[2].qpos[:] += np.random.default_rng(0).normal(size=new[1].nq) * 0.01
    mesh.settle(new[1], new[2], new[3])
    mujoco.mj_forward(new[1], new[2])
    y = new[2].flexvert_xpos
    assert np.allclose(new[3] @ y[:len(x)], y[len(x):])


def test_a_finer_sleeve_stretches_alike_only_with_a_smaller_step():
    usual, fine, wrong = (sleeve_alone(n, step, 'drawn', 15.0)['value'] for n, step in ((1, 0.0025), (2, 0.00125), (2, 0.0025)))
    assert abs(fine / usual - 1) < 0.02 < 0.08 < wrong / usual - 1


def test_air_holds_back_what_moves_and_nothing_else():
    sleeve, m, d, _ = hung()
    dof, F = air.push(m, d)
    assert not F.any()
    d.qvel[dof[:, 2]] = -2.0                                                # everything falls at 2 m/s
    mujoco.mj_forward(m, d)
    dof, F = air.push(m, d)
    x, T = d.flexvert_xpos, sleeve.elements
    N = np.cross(x[T[:, 1]] - x[T[:, 0]], x[T[:, 2]] - x[T[:, 0]]) / 2
    by_hand = 0.5 * 1.2 * 1.2 * 4.0 * (np.abs(N[:, 2]) ** 3 / np.linalg.norm(N, axis=1) ** 2).sum()
    assert abs(F[:, 2].sum() / by_hand - 1) < 1e-6 and abs(F[:, 0].sum()) < 1e-3 * by_hand


def test_a_bar_holds_every_new_point_between_the_held_ones(monkeypatch):
    monkeypatch.setenv('ASSISTIVE_GRIP', 'bar')
    a, b = hung(2)[1], hung(3)[1]
    monkeypatch.delenv('ASSISTIVE_GRIP')
    c = hung(3)[1]
    assert (a.neq, b.neq, c.neq) == (6, 8, 4)
