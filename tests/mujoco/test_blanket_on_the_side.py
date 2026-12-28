"""The larger blanket over people on their side (card 510): the bed goes further down for them alone, and the hands stop earlier the harder caught cloth pulls."""
import pytest

from tools.blanket_cover import scene
from tools.blanket_cover.run import way_of
from tools.blanket_cover.scene import Way
from tools.larger_blanket import run, side, side_test
from tools.thick_bodies.run import scene_of

LOWER, STAYS = '|dry|softer|bath70|stays|lower', '|dry|softer|bath70|stays'


@pytest.fixture(autouse=True)
def as_in_the_test(monkeypatch):
    for k, v in dict(ASSISTIVE_FRICTION='true', ASSISTIVE_BODY='real', ASSISTIVE_CHEST='measured', ASSISTIVE_CLOTH_SKIN='').items():
        monkeypatch.setenv(k, v)
    for k in ('DT', 'SUBSTEPS', 'CELL'):                                  # ``side.prepare`` sets them for its process
        monkeypatch.setattr(scene, k, getattr(scene, k))


def test_off_by_default():
    assert Way().bed_side is None and Way().tug is None and scene.CELL == 0.1
    assert run.full(LOWER) == '|dry|softer|%s|%s|%s' % (run.SIZES['bath70'], run.STAYS, run.LOWER)
    assert way_of('ours|' + run.LOWER)['tug'] == (2.5, 0.04, 0.1)


def test_the_bed_goes_further_down_on_the_side_only():
    """Used people: 731261 is curled up, 731003 lies on the back."""
    low = {(p, w): scene_of('blanket', '', 'usual', run.full(w), p)[1].low for p in (731261, 731003) for w in (STAYS, LOWER)}
    assert low[731261, STAYS] == pytest.approx(0.12) and low[731261, LOWER] == pytest.approx(0.20)
    assert low[731003, STAYS] == low[731003, LOWER]


def test_the_one_test_has_new_people_only():
    who = side_test.people()
    assert len(who) == len({p for _, p, _ in who}) == 400 and all(p in run.NEW_510 for _, p, _ in who)
    assert not set(run.NEW_510) & {*run.LOCKED, *run.NEW, *run.NEW_493}
    for b in side_test.GROUPS:
        for q in side_test.SIDE:
            n = [sum(1 for x, p, s in who if (x, s) == (b, skin) and side_test.pose(p) == q) for skin in ('dry', 'moist')]
            assert abs(n[0] - n[1]) <= 1


@pytest.mark.parametrize('person', ['750000', '500000'])
def test_new_and_locked_people_do_not_run_by_accident(monkeypatch, tmp_path, person):
    (tmp_path / 'jobs.txt').write_text('real %s %s\n' % (LOWER, person))
    monkeypatch.setattr('sys.argv', ['side', '--jobs', str(tmp_path / 'jobs.txt'), '--out', str(tmp_path / 'rows.csv')])
    with pytest.raises(AssertionError):
        side.main()


def test_a_curled_up_person_whose_arm_caught_the_edge():
    """Used person 731261: with the old path the edge hooked on the raised arm, pressed with 11 N and swung over 73 % of the head."""
    r = side.episode(('usual', LOWER, 731261, 'today:0.01'))
    assert r['good'] and r['face'] <= 0.02 and r['peak_n'] < 10 and set(r) <= set(side.fields())
