"""tools/let_go: the cloth goes over into a scene where the person can move, and only what should change does (hub card #397)."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
CHECK = """
import numpy as np
from tools.let_go import run, second
from tools.let_go.moves import LYING, Person
got, s = run.STAGES['towel, chest'](4000)
scene = second.Second(s.model, s.data)
who = Person(scene, 4000, True)
P, Q = who.path('knee')(np.array([0.0, 3.0, 10.0]))
leg = who.names.index(who.leg + '_shin')
assert np.linalg.norm(P[1, leg] - P[0, leg]) > 0.15 and np.allclose(P[0], P[2]) and np.allclose(np.linalg.norm(Q, axis=-1), 1)
before = scene.data.flexvert_xpos.copy()
scene.lead(who.path('still'), 1.0)
assert np.linalg.norm(scene.data.flexvert_xpos - before, axis=1).mean() < 0.002        # nobody moves: the cloth lies still
scene.back()
assert np.allclose(scene.data.flexvert_xpos, before)
up = lambda t: (who.path('still')(t)[0] + np.minimum(t, 1)[:, None, None] * [0, 0.03, 0], who.path('still')(t)[1])
scene.lead(up, 1.0)
over = before[:, 2] > 0.88
assert np.median((scene.data.flexvert_xpos - before)[over, 1]) > 0.02                # the moving body takes the cloth along
"""


def test_second_scene():
    env = dict(os.environ, ASSISTIVE_FRICTION='true', ASSISTIVE_BODY='real')
    r = subprocess.run([sys.executable, '-c', CHECK], cwd=ROOT, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-1500:]
