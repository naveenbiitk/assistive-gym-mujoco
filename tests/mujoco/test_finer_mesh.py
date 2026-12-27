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
