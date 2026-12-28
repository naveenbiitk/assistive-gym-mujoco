"""One corner of cloth with two contacts at one place presses with its point's stiffness once, in the gown's integrator too (hub cards #518, #527)."""
import numpy as np
import pytest

mujoco = pytest.importorskip('mujoco')
if tuple(int(x) for x in mujoco.__version__.split('.')[:2]) < (4, 2):
    pytest.skip('needs MuJoCo 4.2', allow_module_level=True)


def pressed(way):
    """A sheet's corner 4 mm in a fixed ball: the forces of its contacts, what each should be, for one step of the discrete integrator."""
    from types import SimpleNamespace

    from tools.gown_final import shared
    from tools.skin_contact import spots
    from tools.skin_contact.skin import BODIES, like_skin
    s = mujoco.MjSpec()
    s.option.integrator, s.option.timestep, s.option.gravity = mujoco.mjtIntegrator.mjINT_DISCRETE, 0.0025, [0, 0, 0]
    s.option.cone, s.option.tolerance = mujoco.mjtCone.mjCONE_ELLIPTIC, 1e-12
    s.worldbody.add_geom(name='human/arm', type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[0.05, 0, 0], contype=1, conaffinity=1)
    n, names = 5, []                                         # 5 x 5 points 1.5 cm apart; the middle of one side is pressed in, the others rise from there
    for i in range(n * n):
        x, y = 0.015 * (i // n), 0.015 * (i % n - 2)
        b = s.worldbody.add_body(name='v%d' % i, pos=[x, y, 0.05 + 0.005 - 0.004 + 0.05 * x + 0.05 * abs(y)])
        b.explicitinertial, b.mass, b.inertia = True, 0.0002, [1e-8] * 3
        for axis, c in zip(np.eye(3), 'xyz'):
            b.add_joint(name='v%d%s' % (i, c), type=mujoco.mjtJoint.mjJNT_SLIDE, axis=list(axis))
        names.append(b.name)
    f = s.add_flex(name='gown/cloth', dim=2, radius=0.005, vertbody=names, elem=np.array([t for i in range(n - 1) for j in range(n - 1) for k in [n * i + j] for t in ((k, k + n, k + n + 1), (k, k + n + 1, k + 1))]).ravel().tolist())
    f.vert, f.selfcollide = np.zeros(3 * n * n).tolist(), int(mujoco.mjtFlexSelf.mjFLEXSELF_NONE)
    f.contype, f.conaffinity, f.priority, f.condim = 0, 1, 1, 3
    m = s.compile()
    like_skin(m, *BODIES['arm, shared'])
    m.dof_armature[:] = 1e6                                  # nothing moves
    d = mujoco.MjData(m)
    sim = SimpleNamespace(model=m, data=d)
    sim.physics_step, sim.forward = lambda: mujoco.mj_step(m, d), lambda: None
    if way == 'shared':
        shared.start(sim)
    sim.physics_step()
    k, want = shared.ought(m, d, spots.points(m, *BODIES['arm'][:2]))
    return d.efc_force[d.contact.efc_address[k]].sum(), (want * -d.contact.dist[k]).sum(), len(k)


def test_corner_counts_once():
    force, right, n = pressed('shared')
    assert n > 1
    assert force == pytest.approx(right, rel=1e-3)
    assert pressed('arm')[0] > 1.1 * right
