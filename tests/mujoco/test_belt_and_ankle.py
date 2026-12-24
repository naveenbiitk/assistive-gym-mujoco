"""The belt and the ankle towel under the rules of the cloth tasks (tools/belt_and_ankle, hub card 372)."""
import importlib
import sys
from pathlib import Path

import mujoco
import numpy as np
import pytest

HERE = Path(__file__).parents[2] / 'tools' / 'belt_and_ankle'
NAMES = ('scene', 'run', 'tray', 'plan', 'gripper', 'robot', 'steps', 'film')                             # both folders use the same names


@pytest.fixture
def load(monkeypatch):
    """Modules of one of the two folders; afterwards everything as before."""
    monkeypatch.setenv('ASSISTIVE_BODY', 'real')
    before = {n: sys.modules.pop(n) for n in NAMES if n in sys.modules}

    def get(folder, *names):
        monkeypatch.syspath_prepend(str(HERE / folder))
        return [importlib.import_module(n) for n in names]
    yield get
    for n in NAMES:
        sys.modules.pop(n, None)
    sys.modules.update(before)


def test_ankle_towel_friction_is_what_the_rules_say(load):
    scene, tray = load('ankle', 'scene', 'tray')
    s = tray.StretchTray(dict(scene.draw(6000), rules=1))
    m = s.m
    assert m.opt.impratio == 100 and m.opt.cone == mujoco.mjtCone.mjCONE_ELLIPTIC
    # MuJoCo takes the larger number of the two that touch
    assert max(m.flex_friction[0, 0], m.geom_friction[s.foot_g, 0]) == 0.45
    assert max(m.flex_friction[0, 0], m.geom_friction[s.bed, 0]) == 1.0
    assert tray.StretchTray(scene.draw(6000)).m.opt.impratio == 1                                        # without the word, as it was


def test_belt_robot_is_told_a_wrong_place_and_girth(load):
    scene, run = load('belt', 'scene', 'run')
    s = scene.Scene(dict(scene.draw(4000), rules=1))
    assert run.told(4000, s, 0, 0) is None
    for fat in (0.0, 0.05):
        seen = scene.Scene(run.told(4000, s, 0.02, 0.05, fat))
        assert abs(abs(seen.waist / (1 + fat) / s.waist - 1) - 0.05) < 0.002
        off = np.array([seen.d.geom_xpos[seen.trunk[1]][0] - s.d.geom_xpos[s.trunk[1]][0], seen.mid[1] - s.mid[1], seen.waist_z - s.waist_z])
        assert np.linalg.norm(off) == pytest.approx(0.02, abs=0.003)
    assert s.m.flex_friction[0, 0] == 0.45 and s.m.geom_friction[s.trunk, 0].max() == 0.45


@pytest.mark.slow
def test_robot_leaves_a_shaking_leg_that_is_too_low_alone(load):
    run, = load('ankle', 'run')
    r = run.episode((6002, 'stretch|aside=0.12|rules=1|wrong=0.02|touchy=1|lift=0.03'))
    assert not r['error'] and r['person_n'] <= 1 and 'too low' in r['why']


def test_table_numbers():
    spec = importlib.util.spec_from_file_location('belt_and_ankle_table', HERE / 'table.py')
    t = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t)
    assert t.sign(6, 0) == pytest.approx(0.03125) and t.sign(0, 0) == 1 and t.sign(3, 3) == 1
    lo, hi = t.likely(118, 120)
    assert 94 < lo < 94.5 and 99.5 < hi < 99.6
