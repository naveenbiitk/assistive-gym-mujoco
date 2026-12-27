"""The set-up of the real dressing recordings (hub card #477): the force read at the plate is the force the arm gives the gown, and the four people kept back stay kept back."""

import numpy as np
import pytest

mujoco = pytest.importorskip('mujoco')
if tuple(int(x) for x in mujoco.__version__.split('.')[:2]) < (4, 2):
    pytest.skip('needs MuJoCo 4.2', allow_module_level=True)


def test_split():
    from tools.real_pull.split import FIT, KEPT
    assert KEPT == (0, 5, 8, 11) and not set(FIT) & set(KEPT) and len(FIT) == 8 and 4 in FIT


def test_plate_reads_what_the_arm_gives():
    from tools.real_pull.fixture import Pull
    p = Pull(settle=3.0, ahead=-0.12)
    tare = p.hang()
    assert abs(tare[2] + p.weight) < 0.05 * p.weight         # hanging still: the plate carries the gown
    m, d, plate, arm = p.m, p.d, [], []
    f, moved = np.zeros(6), 0.0
    for i in range(400):
        moved += p.v['speed'] * p.v['step']
        d.mocap_pos[0] = p.home - [moved, 0, 0]
        mujoco.mj_step(m, d)
        if i >= 200:                                         # over a second: what the cloth gains in speed cancels out
            push = np.zeros(3)
            for c in range(d.ncon):
                mujoco.mj_contactForce(m, d, c, f)
                s = -1.0 if d.contact[c].geom[0] < 0 else 1.0      # the force points from the first to the second of the pair
                push += s * d.contact[c].frame.reshape(3, 3).T @ f[:3]
            plate.append(p.grip() - tare)
            arm.append(push)
    plate, arm = np.mean(plate, axis=0), np.mean(arm, axis=0)
    assert np.linalg.norm(arm) > 0.2
    assert np.linalg.norm(plate - arm) < 0.15 * np.linalg.norm(arm) + 0.05, (plate, arm)


def test_finer_mesh_is_the_same_gown():
    from tools.cotton_gown import pattern
    from tools.real_pull.fixture import finer
    g = pattern.make()
    h = finer(g)
    assert len(h['elements']) == 4 * len(g['elements'])
    assert abs(pattern.areas(h).sum() - pattern.areas(g).sum()) < 1e-9
