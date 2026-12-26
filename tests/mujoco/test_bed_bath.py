"""The bed bath of card 362 (tools/bed_bath)."""
import os
import re
import sys

import mujoco
import numpy as np
import pytest

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'tools', 'bed_bath')
new = pytest.mark.skipif(mujoco.__version__ != '4.2.0', reason='the bed bath is for MuJoCo 4.2.0 only')


@pytest.fixture
def path(monkeypatch):
    monkeypatch.syspath_prepend(HERE)
    yield
    for k in ('scene', 'hands', 'hug', 'pad', 'hook', 'arm', 'robots', 'summary'):
        sys.modules.pop(k, None)


def test_table_says_what_the_data_say(path):
    """Every row of the main table in RESULTS.md is counted again from the committed lines."""
    import summary
    rows = re.findall(r'^\|.*?`([\w:.=]+)`.*?\| *(\d+) of (\d+) \(([\d.]+) %\) *\| *([\d.]+) % *\| *([\d.]+) N *\|', open(os.path.join(HERE, 'RESULTS.md')).read(), re.M)
    assert len(rows) >= 5
    for way, good, people, share, washed, most in rows:
        c = summary.count(list(summary.load(way).values()))
        assert (c['good'], c['people']) == (int(good), int(people)), way
        assert abs(100 * c['good'] / c['people'] - float(share)) < 0.051
        assert abs(c['washed'] - float(washed)) < 0.051 and abs(c['most'] - float(most)) < 0.051, way


@new
def test_skin_and_wipes(path):
    """Patches lie on the skin; a wipe needs way and pressure, and only the third one washes."""
    import scene
    b = scene.Bath()
    assert 300 < len(b.skin) < 900 and set(b.part) == {0, 1}
    b.slid[:], b.pushed[:] = scene.SLIDE, 0.9 * scene.PRESS * scene.SLIDE
    b.close_pass(np.ones(len(b.skin), bool))
    assert b.wipes.sum() == 0
    for n in range(scene.WIPES):
        assert not b.washed().any()
        b.slid[:], b.pushed[:] = scene.SLIDE, scene.PRESS * scene.SLIDE
        b.close_pass(np.ones(len(b.skin), bool))
    assert b.washed().all()


@new
def test_hook_washes_a_practice_person(path):
    import hook
    r = hook.Hook().go()
    assert r['ok'] and r['washed'] >= 95 and r['peak'] <= 6 and r['hold'] <= 60


@new
def test_robot_refuses_when_there_is_no_room(path, monkeypatch):
    """With a bar that no plan can pass, the robots wash nothing, touch nobody and lay the arm down again."""
    import robots
    monkeypatch.setattr(robots, 'UNSURE', -1.0)
    monkeypatch.setattr(robots, 'OPTIONS', robots.OPTIONS[:1])
    monkeypatch.setattr(robots, 'FIRST', 1)
    monkeypatch.setattr(robots, 'TRIES', 1)
    b = robots.RobotHook()
    r = b.go()
    assert not r['ok'] and 'no way' in r['why'] and r['washed'] == 0 and r['peak'] == 0 and r['clash'] == 0
    assert np.linalg.norm(b.d.geom_xpos[b.gh] - b.laid) < 0.10
