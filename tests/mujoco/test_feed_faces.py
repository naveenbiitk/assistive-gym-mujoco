"""Feeding people whose mouth opens and closes, card 374 (tools/feed_faces). The part that needs a renderer is skipped where there is none."""
import os
import subprocess
import sys

import numpy as np
import pytest

from tools.feed_faces.mouth import Mouth, eater

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_every_seed_has_a_mouth_of_its_own_and_always_the_same():
    a, b, again = Mouth(1200000), Mouth(1200001), Mouth(1200000)
    assert np.array_equal(a.vertices, again.vertices) and np.abs(a.vertices - b.vertices).max() > 0.002
    assert eater(1200000) == eater(1200000)
    assert 0.35 < a.full < 0.55 and 0.03 < a.width < 0.08                       # rad that the jaw can open, m between the corners


def test_a_person_opens_and_closes_and_the_hand_leaves_the_food_inside():
    from tools.feed_faces.episode import one
    from tools.feed_faces.bite import Way
    row = one(('hand', 1200001, Way(), dict(spoon='flat')))                     # a practice person
    assert row['good'] == 1 and row['on_spoon'] == 0
    assert [w for w in ('sees it', 'open', 'closed') if w in row['log']] == ['sees it', 'open', 'closed']


def test_jaco_feeds_when_told_the_mouth_and_the_old_script_does_not():
    from tools.feed_faces.episode import one
    from tools.feed_faces.bite import Way
    from tools.feed_faces.run import WAYS
    new, old = (one((*WAYS[w][:1], 1200001, Way(), WAYS[w][1])) for w in ('told', 'script-pr31'))
    assert new['good'] == 1 and new['force'] <= 10
    assert old['eaten'] < 6


def test_jaco_feeds_by_sight():
    env = dict(os.environ, MUJOCO_GL='egl', PYOPENGL_PLATFORM='egl', PYTHONPATH=REPO)
    look = "import mujoco; mujoco.Renderer(mujoco.MjModel.from_xml_string('<mujoco/>'), 8, 8).close()"
    if subprocess.run([sys.executable, '-c', look], env=env, cwd=REPO, capture_output=True).returncode:
        pytest.skip('no headless OpenGL here')
    code = """
from tools.feed_faces.bite import Way
from tools.feed_faces.episode import one
from tools.feed_faces.run import WAYS
row = one(('Jaco', 1200001, Way(), WAYS['sight'][1]))
print(row['good'], row['sees_mm'], row['jaw_deg'])
"""
    out = subprocess.run([sys.executable, '-c', code], env=env, cwd=REPO, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-3000:]
    good, mm, degrees = out.stdout.split()
    assert good == '1' and float(mm) < 6 and float(degrees) < 5
