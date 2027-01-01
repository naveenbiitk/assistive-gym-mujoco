"""Card 414: one change at a time leaves nothing behind, every method starts from the same scene, and the final test does not start with wrong settings."""
import sys

import pytest

from tools.compare import run as command
from tools.compare.plan import NotThePlan
from tools.fair import changes, check, measure


@pytest.mark.parametrize('task,names', [('sleeve on', ['links free', 'real up', 'stop', 'own start']), ('sleeve off', ['any', 'far', 'exact', 'grip 5']), ('sleeve on', ['a hair']), ('towel', ['a hair']), ('blanket', ['half step'])])
def test_a_change_is_taken_away_again(task, names):
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.blanket_cover import scene as bed
    from tools.classic import sleeves
    from tools.compare import rl_off, sleeve
    from tools.dressing_path import aside, ring, starts
    from tools.sleeve_off import grip
    places = [(rl_off, 'REACH'), (DressingEnv, 'TIME_STEP'), (DressingEnv, 'step'), (bed, 'DT'), (bed.Base, 'command'), (sleeves, 'ROOM'), (sleeves, 'GRIPS'), (sleeve, 'method'), (aside, 'push'),
              (ring, 'as_told'), (starts, 'best_start'), (starts, 'look_along'), (grip.TwoGripSleeve, 'within')]
    before = [getattr(*p) for p in places]
    with changes.changed(task, names):
        assert [getattr(*p) for p in places] != before
    assert [getattr(*p) for p in places] == before


@pytest.mark.parametrize('task', ['sleeve on', 'sleeve off'])
def test_without_the_force_a_network_reads_zero(task):
    from tools.compare import rl, rl_off
    kind = rl.Senses if task == 'sleeve on' else rl_off.Senses
    s = kind.__new__(kind)
    with changes.changed(task, ['no force']):
        s.force = 12.5
        assert s.force == 0.0
    s.force = 12.5
    assert s.force == 12.5 and 'force' not in vars(kind)
    with pytest.raises(AssertionError):
        with changes.changed('towel', ['no force']):
            pass


def test_an_unknown_change_stops():
    with pytest.raises(KeyError):
        with changes.changed('towel', ['no such thing']):
            pass


def test_the_locked_people_stay_locked(monkeypatch):
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    monkeypatch.setenv('ASSISTIVE_BODY', 'real')
    from tools.compare.plan import NotThePlan
    from tools.fair import search_on
    assert not set(range(446000, 446300)) & set(command.LOCKED)
    assert set(command.LOCKED) == {*range(500000, 500300), *range(620000, 620300), *range(876000, 876300)}      # numbers, not ranges: many tools ask 'set(people) & set(LOCKED)'
    for people in ('499990-500000', '620299-620310', '875999-876000'):
        for module, more in ((command, ['--out', 'no.csv']), (measure, ['--out', 'no.csv']), (check, [])):
            with pytest.MonkeyPatch.context() as p, pytest.raises((AssertionError, NotThePlan), match='locked'):
                p.setattr(sys, 'argv', ['x', '--task', 'towel', '--methods', 'script', '--people', people, *more])
                module.main()
    for task, (search, look) in search_on.PEOPLE.items():
        assert not set(search) & set(look) and not {*search, *look} & set(search_on.COMPARE[task]) and not {*search, *look, *search_on.COMPARE[task]} & set(command.LOCKED)


def test_the_final_test_asks_for_its_settings(monkeypatch):
    monkeypatch.delenv('ASSISTIVE_FRICTION', raising=False)
    monkeypatch.delenv('FRICTION', raising=False)
    monkeypatch.setenv('ASSISTIVE_BODY', '')
    with pytest.raises(RuntimeError, match='friction is not true.*body is tubes, not real'):
        command.made_by('towel', 'usual', final=True)
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    monkeypatch.setenv('ASSISTIVE_BODY', 'real')
    wrong = command.made_by('towel', 'usual', final=False)['not_as_the_comparison']
    assert not [x for x in wrong if 'committed' not in x]


def test_the_simple_controller_starts_from_the_scripts_scene(monkeypatch):
    monkeypatch.setenv('ASSISTIVE_BODY', 'real')
    for task, cond in (('bib', ''), ('towel', 'middle')):
        a, b = (check.start((task, '', cond, m, 446001)) for m in ('script', 'follows'))
        assert a == b and a[1]['version'] == '4.2.0'


def test_every_method_gets_the_same_bed(monkeypatch):
    """How far the bed goes down does not hang on how high a method carries the cloth (card 433)."""
    from tools.classic import beds
    from tools.classic.numbers import numbers
    from tools.compare.others import FINAL
    monkeypatch.setenv('ASSISTIVE_BODY', 'real')
    low = [beds.make_blanket('follows, looks', 446002, numbers('blanket', 'follows, looks', 'above=%s' % x), more=FINAL['blanket']).low for x in (0.05, 0.3)]
    assert low[0] == low[1] > 0


def test_the_searched_numbers_are_used():
    """A place of the towel can have its own numbers, and the simple controller that looks has some for real sizes (card 433)."""
    from tools.classic.numbers import BEST, numbers
    from tools.compare.others import split
    from tools.real_sizes.numbers import LOOKS
    here = numbers('towel', 'follows, looks', None, 'chest')
    assert set(here) == set(numbers('towel', 'follows, looks')) and all(here[k] == v for k, v in BEST.get(('towel', 'follows, looks', 'chest'), {}).items())
    assert split('blanket', 'follows, looks, tuned for real sizes|speed=0.1') == ('follows, looks', LOOKS['blanket'] + '|speed=0.1', '')
    with pytest.raises(AssertionError):
        numbers('blanket', 'follows, looks', 'wind=1')


def test_the_hand_holds_only_what_is_within_reach():
    import numpy as np

    from tools.sleeve_off.grip import TwoGripSleeve
    s = TwoGripSleeve.__new__(TwoGripSleeve)
    s.N_AROUND, s.vertices = 4, range(8)
    s.positions = lambda: np.array([[k % 4, 0, k // 4] for k in range(8)], float)
    assert s.within([0, 1, 2], np.array([2.1, 0, 0]), 0.2) == [1, 2, 3]  # the nearest of the same edge and its neighbours, not the piece it went for
    assert s.within([6], np.array([3.0, 0, 1.0]), 0.2) == [7] and s.within([6], np.array([2.5, 0, 1.0]), 0.2) == []


def test_the_difference_of_pairs():
    from tools.fair.table import difference
    points, low, high, better, worse = difference([1, 1, 1, 0, 0] * 20, [1, 1, 0, 0, 1] * 20)
    assert (points, better, worse) == (0, 20, 20) and low < 0 < high and abs(low + high) < 1e-9
    points, low, high, *_ = difference([1] * 100, [1] * 100)
    assert points == 0 and -4 < low < 0 < high < 4                       # nobody changed: still not proven to be nothing
