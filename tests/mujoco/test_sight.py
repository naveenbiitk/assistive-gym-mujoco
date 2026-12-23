"""A drink by sight, card 364 (tools/sight). The parts that need a renderer are skipped where there is none."""
import os
import subprocess
import sys

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from tools.sight import faces
from tools.sight.find import HeadFinder, HeadModel

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def with_renderer(code):
    """Run ``code`` in a child process that renders without a display: mujoco fixes its backend on import, and without a
    display its default one aborts the whole test run. Skipped where there is no EGL either. Returns what it printed."""
    env = dict(os.environ, MUJOCO_GL='egl', PYOPENGL_PLATFORM='egl', PYTHONPATH=REPO)
    look = "import mujoco; mujoco.Renderer(mujoco.MjModel.from_xml_string('<mujoco/>'), 8, 8).close()"
    if subprocess.run([sys.executable, '-c', look], env=env, cwd=REPO, capture_output=True).returncode:
        pytest.skip('no headless OpenGL here')
    out = subprocess.run([sys.executable, '-c', code], env=env, cwd=REPO, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-3000:]
    return out.stdout.split()


def test_every_seed_has_a_face_of_its_own_and_always_the_same():
    a, b, again = faces.Face(1), faces.Face(2), faces.Face(1)
    assert np.array_equal(a.vertices, again.vertices)
    assert np.linalg.norm(a.vertices - b.vertices, axis=1).max() > 0.004
    assert np.linalg.norm(a.mouth - faces.GYM_MOUTH) < 0.03


def test_finder_lays_the_known_head_into_points():
    model = HeadModel()
    rng = np.random.default_rng(0)
    b = model.prior_mean.copy()
    b[:5], b[-1] = [1.0, -1.0, 0.5, 0.0, 1.0], -0.05                           # a small head with a shape of its own
    v, n = model.shape(b)
    R, t = Rotation.from_euler('ZXY', [15, 5, -5], degrees=True).as_matrix(), np.array([0.02, 0.1, 1.1])
    skin = model.skin[n[model.skin] @ np.array([0.5, -0.85, 0]) > 0.2]          # the side towards the camera
    points = v[skin] @ R.T + t + rng.normal(scale=0.001, size=(len(skin), 3))
    f = HeadFinder(model)
    f.R, f.t = np.eye(3), t + [0.01, -0.01, 0.01]
    f.fit(points, (0.02,) * 8 + (0.01,) * 10)
    assert np.linalg.norm(f.mouth() - (R @ v[model.lips].mean(0) + t)) < 0.004


def test_robot_finds_the_mouth_with_a_badly_mounted_camera():
    sure, mm = with_renderer("""
import numpy as np
from tools.sight.eyes import Eyes
from tools.sight.person import FacesGripEnv
env = FacesGripEnv()
env.reset(seed=800251)                       # a practice person
eyes = Eyes(env, 800251)
for k in range(12):
    env.iteration = k
    if eyes.find_head(3):
        break
print(eyes.finder.sure, 1000 * np.linalg.norm(eyes.finder.mouth() - env.target_pos))
""")
    assert sure == 'True' and float(mm) < 10


def test_jaco_gives_a_drink_by_sight_to_a_person_who_turns():
    good, mm = with_renderer("""
from tools.sight.compare import one
row = one(('sight', 'turning', 800242, ''))  # a practice person
print(row['good'], row['mouth_mm'])
""")
    assert int(good) == 1 and float(mm) < 10                                    # it still knows where the mouth is
