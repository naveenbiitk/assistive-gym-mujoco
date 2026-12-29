"""Cloth contacts that give way like a person (hub card #513): the depth is the wanted one, also for the points in the hand and on a finer mesh."""
import numpy as np
import pytest

from tools.skin_contact.plain import one
from tools.skin_contact.skin import BODIES


@pytest.mark.parametrize('kind', ['arm', 'bone'])
@pytest.mark.parametrize('mesh', [1, 2])
@pytest.mark.parametrize('test, load', [('flat', 0.5), ('held', 100.0)])
def test_depth(monkeypatch, kind, mesh, test, load):
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    bed, line = BODIES[kind]
    r = one(('sleeve', test, mesh, kind, 1.0, load))
    assert r['depth_mm'] == pytest.approx(1e6 / bed if test == 'flat' else 1000 * load / line, rel=0.1)
    assert r['trembles'] < 0.01


def test_a_pressed_corner_has_its_stiffness_once():
    """Card #518: three contacts of a corner's triangles press like one point, and an evenly pressed side keeps its stiffness."""
    from tools.skin_contact.spots import weights
    X = np.array([[0.0, 0, 0], [0.06, 0, 0], [0, 0.06, 0], [-0.06, 0, 0]])
    T = np.array([[0, 1, 2], [0, 2, 3], [0, 1, 2]])
    W = weights(X, T, np.array([[0.0, 0, 0.003], [0, 0.0, 0.003], [0.03, 0.0, 0.003]]))
    np.testing.assert_allclose(W, [[1, 0, 0], [1, 0, 0], [0.5, 0.5, 0]], atol=1e-9)

    def stiffness(W, V, k):                                                # the sum in spots.share
        n = np.zeros(len(k))
        np.add.at(n, V, W / (W ** 2).sum(axis=1, keepdims=True))
        return 1 / (W ** 2 * n[V] / k[V]).sum(axis=1)
    k = np.array([1000.0, 1000, 1000, 1000])
    one = np.array([[1.0, 0, 0]] * 3)
    assert abs(stiffness(one, np.array([[0, 1, 2], [0, 2, 3], [0, 1, 2]]), k).sum() - 1000) < 1e-6          # a corner in three contacts
    line = np.array([[0.5, 0.5, 0.0]] * 3)
    np.testing.assert_allclose(stiffness(line, np.array([[0, 1, 9 % 4], [1, 2, 3], [2, 3, 0]]), k)[1], 1000)      # a side between two others: one contact for each point


def test_a_straight_edge_across_an_arm_presses_as_by_hand_on_the_finer_mesh():
    from tools.skin_contact import edge, spacing
    by_hand = spacing.exact(10, 1000 * edge.ARM)
    fine = [edge.edge('arm, shared', 2, 0.010, off) / by_hand for off in (-0.02, 0.0, 0.01)]
    assert max(abs(x - 1) for x in fine) < 0.15, fine
    assert edge.edge('arm', 1, 0.010, 0.0) / by_hand > 1.5                 # why card 518 changed both


@pytest.mark.parametrize('body', ['level', 'round'])
@pytest.mark.parametrize('inside', [0.0, 0.001])
def test_a_shape_that_is_there_twice_presses_once(monkeypatch, body, inside):
    """Card #531: two shapes in each other pressed the same cloth twice (2.00 times the force, and 1.7 with the second 1 mm deeper inside)."""
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    from tools.skin_contact import pressure
    for cloth in pressure.SETUP:
        r = pressure.double(cloth, body, 0.003, inside)
        assert r['over'] == pytest.approx(1, abs=0.1), (cloth, r)


@pytest.mark.parametrize('inside', [0.0005, 0.001, 0.002])
def test_a_smaller_shape_inside_adds_nothing_where_only_wide_triangles_reach_it(monkeypatch, inside):
    """Card #531, round 2: the cloth's corners are 0.3 mm in the outer shape and do not touch the inner one, its triangles dip into both. 1.38, 1.35 and 1.29 times the force with the blanket, 1.22 with the bib."""
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    from tools.skin_contact import pressure
    for cloth in pressure.SETUP:
        r = pressure.double(cloth, 'round', 0.0003, inside)
        assert r['over'] == pytest.approx(1, abs=0.1), (cloth, r)
        assert r['second_alone_n'] <= 1.01 * r['one_n'], (cloth, r)        # further from the cloth, so never harder


@pytest.mark.parametrize('angle', [30, 55, 90])
def test_two_slopes_press_a_fold_as_by_hand(monkeypatch, angle):
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    from tools.skin_contact import pressure
    assert pressure.two_sides(np.array([2.0, 1.0]), np.eye(3)[:2]) == pytest.approx(3) and pressure.two_sides(np.array([2.0, 1.0]), np.eye(3)[[0, 0]]) == pytest.approx(2)
    for cloth in pressure.SETUP:
        assert pressure.groove(cloth, 0.003, angle)['over'] == pytest.approx(1, abs=0.01), cloth


@pytest.mark.parametrize('cloth', ['sleeve', 'bib', 'blanket', 'towel'])
def test_a_heavy_load_that_slides_stays_on_the_body(monkeypatch, cloth):
    """5 kPa at 0.2 m/s, the load lying on the cloth as mass. The same as a bare force moves a blanket's point 390 mm in one step, and that test falls through (card #531)."""
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    from tools.skin_contact import pressure
    r = pressure.slide(cloth, 5.0, 0.2, 'weight')
    assert r['ok'] and r['deepest_mm'] < 30, r


def test_shapes_that_press_from_different_sides_keep_their_own():
    from tools.skin_contact.spots import across
    up, side, down = np.eye(3)[2], np.eye(3)[0], -np.eye(3)[2]
    keys, one = np.array([1, 5]), np.ones(2)                               # point 1 of four, pressed by shapes 0 and 1
    for other, n in ((up, 2), (side, 1), (down, 1)):
        np.testing.assert_allclose(across(keys, one, 4, np.array([0.002, 0.002]), np.array([up, other])), n)
    n = across(keys, one, 4, np.array([0.002, 0.001]), np.array([up, up]))  # one half as deep: together still the point's stiffness once
    assert (1 / n).sum() == pytest.approx(1) and 1 / n[0] == pytest.approx(16 / 17)


@pytest.mark.parametrize('cloth', ['sleeve', 'bib', 'blanket', 'towel'])
def test_depth_and_friction_as_the_paper_runs_them(monkeypatch, cloth):
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    from tools.skin_contact import pressure
    assert pressure.flat(cloth)['ok']
    assert all(pressure.slide(cloth, load, speed)['ok'] for load in (0.2, 1.0) for speed in (0.05, 0.2))
