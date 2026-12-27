"""The larger blanket (card 429): a choice by name beside today's, and the locked people stay locked."""
import numpy as np
import pytest

from tools.blanket_cover import scene
from tools.blanket_cover.scene import Way
from tools.larger_blanket import run
from tools.larger_blanket.size import along, hull


def test_todays_blanket_is_unchanged():
    assert (Way().width, Way().length, Way().inset) == (0.9, 1.3, 0.0)
    assert not set(run.NEW) & set(run.LOCKED)
    assert {500000, 500299, 620000, 620299} <= set(run.LOCKED)


@pytest.mark.parametrize('people', ['610000', '500000', '620299'])
def test_new_and_locked_people_do_not_run_by_accident(monkeypatch, tmp_path, people):
    monkeypatch.setattr('sys.argv', ['run', '--people', people, '--out', str(tmp_path / 'rows.csv')])
    with pytest.raises(AssertionError):
        run.main()


def test_the_shortest_line_over_a_box():
    x = np.linspace(0, 4, 5)
    z = np.array([0.0, 0.0, 1.0, 0.0, 0.0])
    assert np.allclose(hull(x, z), [0, 0.5, 1, 0.5, 0])
    assert np.isclose(along(x, hull(x, z))[-1], 2 * np.hypot(2, 1))


def test_the_larger_blanket_covers_thick_arms_apart(monkeypatch):
    """Used person 541129, waist 114 cm, arms apart: 85 % under today's blanket, 93 % under the one of 1.8 x 2.3 m."""
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    monkeypatch.setenv('ASSISTIVE_BODY', 'real')
    r = run.episode(('real', '|moist|softer|bath70', 541129))
    assert r['good'] and r['share'] > 0.9 and r['way'] == '|moist|softer|bath70'
    assert set(r) <= set(run.FIELDS)


def test_the_hands_stop_earlier_over_a_flat_body():
    """Card 450: the higher the hands are above the chest, the further cloth that comes free swings, so the sooner they stop. Off by default."""
    assert not Way().springs and Way().retreat == 0.0
    assert run.full('|dry|softer|bath70|stays') == '|dry|softer|%s|%s' % (run.SIZES['bath70'], run.STAYS)
    assert list(scene.ABOVE) == sorted(scene.ABOVE)
    for v in (scene.PAST, scene.TIGHT, scene.SAFE):
        assert len(v) == len(scene.ABOVE) and list(v) == sorted(v, reverse=True)
    assert all(a >= b for a, b in zip(scene.PAST, scene.SAFE))


def test_the_edge_stays_off_the_face(monkeypatch):
    """Used person 587071, knees bent: before, the edge swung over 27 % of the head and 21 % stayed covered."""
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    monkeypatch.setenv('ASSISTIVE_BODY', 'real')
    monkeypatch.setenv('ASSISTIVE_CHEST', 'measured')
    r = run.episode(('real', '|dry|softer|bath70|stays', 587071))
    assert r['good'] and r['face'] <= 0.02 and r['chest'] == 'measured'


def test_the_larger_test_counts_people(monkeypatch):
    """Card 493: everybody on the back, half of those on the side, only new people; and the exact paired test and interval."""
    from tools.larger_blanket import face_test
    who = face_test.people()
    assert len(who) == len(set(who)) == 1100 and sum(face_test.pose(p) not in face_test.SIDE for _, p in who) == 800
    assert all(p in run.NEW_493 for _, p in who) and not set(run.NEW_493) & {*run.LOCKED, *run.NEW}
    assert face_test.chance(5, 1) == pytest.approx(0.21875) and face_test.chance(0, 0) == 1.0
    assert face_test.most(0, 100) == (0.0, pytest.approx(0.0362, abs=1e-4)) and face_test.most(2, 560) == pytest.approx((0.00043, 0.01284), abs=1e-4)


def test_a_path_that_did_nothing_is_not_run_twice(monkeypatch):
    from tools.larger_blanket import face_test
    ran = []
    monkeypatch.setattr(face_test, 'episode', lambda job: ran.append(job) or dict(way=job[1], acted=int(job[2] == 730001), error=''))
    a, b = face_test.pair(('real', 730000, 'dry'))
    assert len(ran) == 1 and (a['copied'], b['copied']) == (0, 1) and b['way'] == '|dry|softer|bath70'
    face_test.pair(('real', 730001, 'dry')), face_test.pair(('real', 730003, 'dry'))
    assert len(ran) == 5


def test_new_people_of_card_493_run_only_in_its_test(monkeypatch, tmp_path):
    monkeypatch.setattr('sys.argv', ['run', '--test', '--people', '730000', '--out', str(tmp_path / 'rows.csv')])
    with pytest.raises(AssertionError):
        run.main()
