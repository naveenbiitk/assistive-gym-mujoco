"""Card 528: on a finer mesh the hand holds every point of its stretch of the edge alike. In a process of its own, because the mesh, the contact and the hold are chosen once for a process."""
import os
import subprocess
import sys

import pytest

HOLDS = """
import os
import mujoco
from tools.sleeve_off_mesh import many                                     # noqa: F401  (mesh, hold, contact)
from tools.compare import sizes
from tools.sleeve_off import run as off
sizes.choose('sleeve off', 'usual')
sizes.finer(os.environ['ASSISTIVE_STEP'])
u = off.scene('Baxter', 'nominal')
u.reset(seed=650000)
m, d, s = u.sim.model, u.sim.data, u.sleeve
s.release()
first = len(s.vertices) - s.N_AROUND
s.hold([first, first + 1, first + 2], u.sim.data.site_xpos[u.ee_site].copy())
mujoco.mj_forward(m, d)
hard = {}
for i in range(d.nefc):
    name = m.equality(int(d.efc_id[i])).name if d.efc_type[i] == mujoco.mjtConstraint.mjCNSTR_EQUALITY else ''
    if '/grab' in name:
        law = d.efc_KBIP.reshape(-1, 4)[i]
        hard[name] = law[0] * law[2] / d.efc_R[i]                          # N per m
print(len(hard), min(hard.values()), max(hard.values()))
"""


@pytest.mark.parametrize('n, step', [(2, '0.00125'), (3, '0.000833333')])
def test_the_hand_holds_every_point_alike(n, step):
    env = dict(os.environ, ASSISTIVE_FRICTION='true', ASSISTIVE_CLOTH_SKIN='arm, shared', ASSISTIVE_WRIST='measured', ASSISTIVE_CLOTH_MESH=str(n), ASSISTIVE_GRAB='bar', ASSISTIVE_STEP=step, OMP_NUM_THREADS='1')
    for k in ('ASSISTIVE_GRIP', 'ASSISTIVE_BODY', 'ASSISTIVE_SIZES'):
        env.pop(k, None)
    out = subprocess.run([sys.executable, '-W', 'ignore', '-c', HOLDS], env=env, capture_output=True, text=True, cwd=os.path.join(os.path.dirname(__file__), '..', '..'))
    assert out.returncode == 0, out.stderr[-2000:]
    points, least, most = map(float, out.stdout.split()[-3:])
    assert points == 1 + 2 * n and most < 1.05 * least and least > 100
