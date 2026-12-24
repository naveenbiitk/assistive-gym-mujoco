"""The hoop that lets go of the sleeve, and the robot that notices an empty one (hub card #421)."""
import os
import subprocess
import sys

import numpy as np

RUN = '''
import os
os.environ.update(ASSISTIVE_FRICTION="true", ASSISTIVE_BODY="tubes", LOUD="1")
from tools.hoop_off import run
sleeve = {}
def watch(u, t):
    m = u.sim.model
    sleeve.setdefault("rods", sum(m.body(m.geom_bodyid[g]).name in ("cloth/holder_front", "cloth/holder_rear") for g in t.holder.geoms))
    sleeve["tied"] = sum(int(u.sim.data.eq_active[m.equality(u.sleeve.n("hold%%d" %% k)).id]) for k in u.sleeve.held)
r = run.episode(("%s", "usual", %d), watch)
print("ROW", dict({k: r[k] for k in ("good", "let_go", "up", "up_10s", "out_n", "out_miss_mm", "tries", "said_empty", "was_empty") if k in r}, **sleeve))
'''


def row(way, person):
    out = subprocess.run([sys.executable, '-c', RUN % (way, person)], capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS='1'))
    assert out.returncode == 0, out.stderr[-2000:]
    return eval(out.stdout.split('ROW')[1])                             # our own print


def test_the_hoop_lets_go_and_comes_away():
    r = row('hand,front=75,clip', 446001)
    assert r['rods'] == 16 and r['tied'] == 0
    assert r['good'] and r['let_go'] and r['out_n'] < 3 and r['out_miss_mm'] < 20
    assert r['up_10s'] < r['up']                                        # it slides down once nobody holds it


def test_the_robot_notices_an_empty_sleeve():
    r = row('wrist,front=75,clip|keep=1', 446043)                       # the one practice person of card 420 whose hand was beside the sleeve
    assert r['said_empty'] == r['was_empty'] == r['tries'] - 1 >= 1 and r['good']


def test_the_turn_begins_earlier_for_a_thick_arm():
    from tools.real_holder.drive import Drive, Way
    s, e, w = np.array([0.18, 0.0, 1.05]), np.array([0.18, 0.05, 0.8]), np.array([0.18, -0.2, 0.8])
    before = [Way(s, e, w, 0.043, dict(Drive.V, arm=a, high=0.14)).before for a in (0.0, 0.043, 0.065)]
    assert before[0] == Drive.V['before'] < before[1] < before[2]


def test_bodies_come_from_the_tables():
    from tools.hoop_off.sizes import ARM, body
    around = np.array([body(p, 'female')[0] * ARM['female'] for p in range(446000, 446200)])
    assert 24.4 < around.min() and around.max() < 42.8 and abs(np.median(around) - 31.6) < 1.5
