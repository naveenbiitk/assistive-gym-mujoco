"""The turning in bed of card #379 (``tools/turn_in_bed``). Everything that builds a scene runs in a child process: the folder's modules have plain names (``person``, ``scene``), and drawing
there cannot disturb the other tests' pictures."""
import csv
import importlib.util
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, 'tools', 'turn_in_bed')

pytest.importorskip('scipy')


def child(code, **env):
    path = os.pathsep.join([ROOT, HERE] + os.environ.get('PYTHONPATH', '').split(os.pathsep))
    r = subprocess.run([sys.executable, '-c', code], cwd=HERE, env={**os.environ, 'PYTHONPATH': path, **env}, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-4000:]
    return r.stdout


def marks():
    spec = importlib.util.spec_from_file_location('turn_in_bed_marks', os.path.join(HERE, 'marks.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


GOOD = dict(done='1', chest='34', hips='32', sacrum='9', sacrum_before='28', arm='0', arm_worst='0', twist='9', neck='12', links='0', aside='35', bump='0', pull='120', edge='0.18')


def test_marks():
    m = marks()
    assert m.why(GOOD) == []
    for k, v in dict(chest='19', hips='51', sacrum='20', arm='25', arm_worst='60', twist='26', links='61', aside='81', bump='2', pull='300', edge='0.02').items():
        assert len(m.why({**GOOD, k: v})) == 1, k
    assert m.why({**GOOD, 'done': '0', 'why': 'x'}) == ['did not finish: x']


def test_the_written_numbers_are_in_the_file():
    m = marks()
    with open(os.path.join(HERE, 'results', 'test.csv')) as f:
        rows = [x for x in csv.DictReader(f) if x['who'] == 'robots' and x['errors'] == '1.0' and x['settings'] == '{}' and x['group'] != m.MOVES]
    good = {way: sum(not m.why(x) for x in rows if x['way'] == way) for way in ('feel', 'set')}
    assert [sum(x['way'] == way for x in rows) for way in ('feel', 'set')] == [160, 160]
    assert good == {'feel': 152, 'set': 137}
    assert min(int(x['person']) for x in rows) == 1410000


def test_person_lies_and_robots_reach():
    """The people are the same every time; the mattress pushes up; both arms find their first joints; the pull of the sheet is a real force."""
    child('''
import numpy as np
import person as P
from robot import RobotTurn
from run import told
from scene import PREFIX
a, b = P.draw(1410001), P.draw(1410001)
assert a == b and a['group'] == 'heavy' and P.LIGHTEST <= a['weight'] <= P.HEAVIEST
t = RobotTurn(P.draw(1410000), told=told(1410000))
z = t.d.xpos[t.root][2]
for _ in range(25):
    assert t.step(), t.why
assert np.isfinite(t.d.qpos).all() and t.mattress.total[2] > 0 and abs(t.d.xpos[t.root][2] - z) < 0.05
assert t.rod.load < 0.6 and t.fork.load < 0.6 and len(t.sacrum) > 5
''')


def test_friction_holds():
    """Pushed with nine tenths of what friction can hold, the wedge does not creep."""
    out = child('from check import creep; print(creep(0.9, 6.0))')
    assert abs(float(out.split()[-1])) < 5e-4


def test_it_can_be_filmed(tmp_path):
    out = str(tmp_path / 'a.gif')
    child('''
import person as P
from film import Film
from robot import RobotTurn
b = RobotTurn(P.draw(1410000))
f = Film(b)
f.shot()
for _ in range(3):
    b.step()
f.frames = [f.shot(), f.shot()]
f.save(%r)
''' % out, MUJOCO_GL=os.environ.get('MUJOCO_GL') or 'egl')
    assert os.path.getsize(out) > 10000
