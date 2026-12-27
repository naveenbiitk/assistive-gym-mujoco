"""The gown on a finer mesh is the same gown (hub card #508)."""
import numpy as np
import pytest

mujoco = pytest.importorskip('mujoco')
if tuple(int(x) for x in mujoco.__version__.split('.')[:2]) < (4, 2):
    pytest.skip('needs MuJoCo 4.2', allow_module_level=True)


@pytest.mark.parametrize('n', [2, 3])
def test_same_cloth(n):
    from tools.cotton_gown import pattern
    from tools.cotton_gown.scene import SIDES, CottonGown
    from tools.finer_mesh.mesh import gown_of
    a, b = CottonGown('cotton', 1.2), gown_of(n)('cotton', 1.2)
    k = len(a.vertices)
    assert len(b.elements) == n * n * len(a.elements)
    assert np.array_equal(b.vertices[:k], a.vertices)        # the old points keep their numbers and places
    assert abs(pattern.areas(b.data).sum() - pattern.areas(a.data).sum()) < 1e-9
    assert abs(b.mass.sum() - a.mass.sum()) < 1e-9
    t = lambda g: np.sign(np.linalg.det(g.data['uv'][:, 1:] - g.data['uv'][:, :1]))                      # noqa: E731
    assert np.array_equal(t(b), np.repeat(t(a), n * n))      # no triangle is turned over
    e = np.sort(np.concatenate([b.elements[:, [0, 1]], b.elements[:, [1, 2]], b.elements[:, [2, 0]]]), axis=1)
    assert np.unique(e, axis=0, return_counts=True)[1].max() == 2
    for s in SIDES:                                          # held all along the hoop and the clamp, nowhere else
        assert len(b.on_hoop[s]) == n * (len(a.on_hoop[s]) - 1) + 1
        assert len(b.on_clamp[s]) == n * len(a.on_clamp[s])
        r = [np.linalg.norm(p) for p in b.on_hoop[s].values()]
        assert max(r) - min(r) < 1e-9


def test_let_go_together():
    from types import SimpleNamespace

    from tools.cotton_gown.scene import SIDES
    from tools.finer_mesh.mesh import gown_of
    spec = mujoco.MjSpec()
    g = gown_of(2, 0.999)('cotton', 1.0)
    g.add_hands(spec)
    g.add_cloth(spec)
    m = spec.compile()
    g.bind(SimpleNamespace(model=m, data=mujoco.MjData(m)))
    assert np.allclose(m.flex_solimp[:, :2], 0.999)
    kept = sum(m.body_mass[g.vbody[k]] for s in SIDES for k in (*g.on_hoop[s], *g.on_clamp[s]))
    assert abs(kept - 0.6 * 0.005 * 2 * (17 + 6)) < 1e-9     # as much as on the coarse mesh: 17 points on each hoop, 6 on each clamp
    for s in SIDES:
        while g.free_hoop(s):
            for k, (p, q) in g.with_.items():
                if k in g.on_hoop[s]:                        # never held alone between two free ones
                    assert not g.still(s, k) or g.still(s, p) and g.still(s, q)
        assert sum(g.still(s, k) for k in g.on_hoop[s]) == 1      # the armhole's top stays with the clamp
        assert all(g.still(s, k) for k in g.on_clamp[s])


def test_gives_way_like_an_arm():
    """The skin's contact stays when points are let go, and is as stiff for each area on both meshes."""
    from types import SimpleNamespace

    from tools.cotton_gown.scene import SIDES
    from tools.finer_mesh.mesh import gown_of
    per_area = []
    for n in (1, 2):
        spec = mujoco.MjSpec()
        g = gown_of(n, skin='arm')('cotton', 1.0)
        g.add_hands(spec)
        g.add_cloth(spec)
        m = spec.compile()
        g.bind(SimpleNamespace(model=m, data=mujoco.MjData(m)))
        before = m.body_invweight0[g.vbody, 0].copy()
        for s in SIDES:
            g.let_go(s)
        assert np.allclose(m.body_invweight0[g.vbody, 0], before)
        stiff = 1 / (before * (1 - m.flex_solimp[0, 0]) * m.flex_solref[0, 0] ** 2)
        k = g.data['sleeve_left'][4]                         # the sleeve's middle ring
        per_area.append(np.median(stiff[k] / (g.mass[k] / 0.175)))
    assert abs(per_area[1] / per_area[0] - 1) < 0.1
    assert abs(per_area[0] / (1000 / 0.3e-3) - 1) < 0.3      # 0.3 mm for each kPa


def test_arm_through_the_cloth_is_seen():
    from tools.cotton_gown import pattern
    from tools.finer_mesh.mesh import cut
    from tools.finer_mesh.through_cloth import crossings
    g = pattern.make()
    V, T, *_ = cut(g['vertices'], g['elements'], g['uv'], 2)
    a = np.array([0.013, -0.2, -0.6])
    assert crossings(a, a + [0, 0.1, 0], V, T) == 0          # ends before the cloth
    assert crossings(a, a + [0, 0.4, 0], V, T) == 2          # through the front and the back, which lie on each other
