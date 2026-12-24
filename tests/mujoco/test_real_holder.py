"""The holder that a robot can have (hub card #420): it is a body with weight and contacts, and the cloth's edge is tied to it."""
import os
import subprocess
import sys

import pytest

CODE = '''
import os, sys
os.environ.update(ASSISTIVE_SLEEVE="cotton,hoop=90,side,front=75,holder=%s", ASSISTIVE_FRICTION="true")
import numpy as np
from tools.real_holder.start import begin
from tools.real_holder.drive import frame, rotvec
env, t = begin("Panda", "nominal", 446003)
u = env.unwrapped
m, h = u.sim.model, u.sleeve.holder
kg = sum(m.body_mass[b] for b in range(m.nbody) if m.body(b).name in ("cloth/holder", "cloth/holder_base"))
assert 0.12 < kg < 0.23, kg
assert len(u.sleeve.held) == 12
for _ in range(15):
    env.step(np.clip(t.action(), -1, 1))
p, R = h.pose()
edge = u.sleeve.positions()[list(u.sleeve.held)]
assert np.abs(edge - (p + h.points @ R.T)).max() < 0.006          # the edge stays on the hoop
assert h.geoms and all(m.geom_contype[g] or m.geom_conaffinity[g] for g in h.geoms)
assert set(h.geoms) <= set(u.robot_geoms)                          # so its press on the person counts as the robot's
assert t.at > 0.05 and t.worst[0] < 0.05, (t.at, t.worst)
W = t.way()
for a in np.linspace(0, W.far[-1], 7):                             # the whole turn is about the stem
    r = rotvec(W.axes(a) @ W.axes(0).T)
    assert np.linalg.norm(r - (r @ W.axes(0)[:, 0]) * W.axes(0)[:, 0]) < 0.05
print("ok")
'''


@pytest.mark.parametrize('kind', ['wrist', 'motor', 'swivel'])
def test_holder_is_a_body_and_holds_the_edge(kind):
    r = subprocess.run([sys.executable, '-c', CODE % kind], capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    assert r.stdout.strip().endswith('ok'), r.stdout + r.stderr[-1500:]
