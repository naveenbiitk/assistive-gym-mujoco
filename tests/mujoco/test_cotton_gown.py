"""The cotton gown that a hoop puts on and a lock behind the neck keeps up (hub card #425). A whole run takes minutes, so these look at its parts."""
import os
import subprocess
import sys

import numpy as np
import pytest


def test_the_gown_is_sewn_together_and_weighs_what_cotton_weighs():
    from tools.cotton_gown.pattern import areas, make
    for wide in (1.0, 1.2):
        g = make(wide)
        a, edges = areas(g), {}
        assert a.min() > 1e-4 and 0.15 < 0.175 * a.sum() < 0.32          # kg of cotton at 175 g/m2
        for t in g['elements']:
            for k in range(3):
                e = frozenset((t[k], t[(k + 1) % 3]))
                edges[e] = edges.get(e, 0) + 1
        assert max(edges.values()) == 2                                  # no edge belongs to three triangles
        for s in ('left', 'right'):                                      # the armhole is a seam all round: sleeve on one side, front or back on the other
            ring = g['armhole_' + s][:, 0].astype(int)
            assert all(edges[frozenset((ring[j], ring[(j + 1) % len(ring)]))] == 2 for j in range(len(ring)))


def test_a_larger_body_keeps_the_armholes():
    from tools.cotton_gown.pattern import make
    a, b = make(1.4), make(1.4, 1.6, back=1.6)
    wide = lambda g: float(np.ptp(g['vertices'][g['armhole_left'][:, 0].astype(int)][:, 2]))              # noqa: E731
    assert abs(wide(a) - wide(b)) < 1e-9 and len(a['vertices']) == len(b['vertices'])
    sweep = lambda g: 2 * float(np.ptp(g['vertices'][[k for k, w in enumerate(g['what']) if ' seam 20' in w], 0]))              # noqa: E731
    assert sweep(b) > 1.1 * sweep(a)


def test_nobody_of_the_final_test_is_met():
    from tools.cotton_gown.people import LOCKED, scene_of
    assert {500000, 500299, 620000, 620299} <= LOCKED and not {499999, 500300, 557000, 620300} & LOCKED
    with pytest.raises(AssertionError):
        scene_of(620010)


def test_what_counts_as_good():
    from tools.cotton_gown.run import fair, good
    r = dict(error='', locked=1, low_l=0.1, low_r=0.2, peak=9.9)
    assert good(r, 10) and not good(dict(r, peak=12), 10) and good(dict(r, peak=12), 15)
    r.update(n_push=6.0, n_part=9.0)                                     # card #457: what the robots add and the hardest pressed part of the body, each by itself
    assert fair(dict(r, peak=14), 10) and not fair(dict(r, n_push=11), 10) and not fair(dict(r, n_part=11), 10) and fair(dict(r, n_part=11), 15) and not fair(dict(r, low_l=0), 15)
    assert not good(dict(r, locked=0), 15) and not good(dict(r, low_l=0.0), 15) and not good(dict(r, error='x'), 15)


ROBOT = '''
import os
os.environ.update(ASSISTIVE_FRICTION="true", ASSISTIVE_BODY="real")
import numpy as np
from tools.cotton_gown.arms import ArmDresser
t = ArmDresser(518016, "usual")
t.phase = "to the hands"
t.atnow = dict(left=0.0, right=0.0)
for k in range(35):
    for s in ("left", "right"):
        t.goal[s] = t.goal_on_arm(s, 0.0)[:3]
    t.step()
r = t.robot
print("ROW", dict(behind=max(t.behind(s) for s in r), stop=min(float(min((r[s]["now"] - t.model.lo).min(), (t.model.hi - r[s]["now"]).min())) for s in r), tilt=t.tilt, near=t.near))
'''


def test_two_arms_bring_the_tools_to_the_hands_and_no_joint_ends_at_its_stop():
    out = subprocess.run([sys.executable, '-c', ROBOT], capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS='1'))
    assert out.returncode == 0, out.stderr[-2000:]
    r = eval(out.stdout.split('ROW')[1])                                # our own print
    assert r['behind'] < 0.04 and r['stop'] > 0.05 and r['tilt'] == 0 and r['near'] > 0.02


MOVES = '''
import os
os.environ.update(ASSISTIVE_FRICTION="true", ASSISTIVE_BODY="real", ASSISTIVE_CHEST="measured")
import mujoco
import numpy as np
import tools.cotton_gown.moves as M
x = M.Mover("tools/cotton_gown/an_end.npz")
x.back()
row = dict(start=x.ups())
for part, at in (("lap", M.HELD), ("reach", M.HELD), ("lean", M.HELD)):      # the paths: they end where they begin, and nobody's limbs get longer
    P, R = x.path(part, 0.0)
    Q, S = x.path(part, at)
    row[part] = max(np.abs(P - x.pos).max(), np.abs(x.path(part, 10.0)[0] - x.pos).max()), float(np.abs(Q - P).max())
    for s in M.SIDES:
        for a, b in (("_upperarm", "_forearm"), ("_forearm", "_hand")):
            i, j = x.i(s + a), x.i(s + b)
            assert abs(np.linalg.norm(Q[i] - Q[j]) - np.linalg.norm(P[i] - P[j])) < 1e-9
row["thigh"] = x.info["hand_thigh_mm"]
M.SECONDS = 1.0
row["still"] = {k: v for k, v in x.run("still").items() if k in ("end_l", "end_r", "locked", "part_n")}
print("ROW", row)
'''


def test_the_person_moves_and_a_still_one_keeps_the_gown():
    out = subprocess.run([sys.executable, '-c', MOVES], capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS='1'))
    assert out.returncode == 0, out.stderr[-2000:]
    r = eval(out.stdout.split('ROW')[1], dict(np=np))                   # our own print
    assert all(r[k][0] < 1e-9 and r[k][1] > 0.1 for k in ('lap', 'reach', 'lean')) and 10 < r['thigh'] < 40
    assert max(abs(r['still']['end_' + s[0]] - a) for s, a in zip(('left', 'right'), r['start'])) < 0.01 and r['still']['locked'] == 1 and r['still']['part_n'] < 4
