"""What the runner writes down beside a run of sleeve off: the state after 300 steps, and what a network read at the place of the force. Nothing long is simulated."""
import json
from types import SimpleNamespace

import numpy as np
import pytest

from tools.paper1 import beside, second, table


class Cloth:
    """A scene that counts who touches it: a note may only look."""

    def __init__(self):
        self.cloth_force_newtons = 0.0

    def __getattr__(self, name):
        raise AssertionError('the note asked for ' + name)


@pytest.fixture
def scene(monkeypatch):
    from tools.compare import rl_off
    from tools.firm_contacts import crossing
    from tools.sleeve_off import run as off
    now = dict(rings=9, grips=0, crossed=[])
    monkeypatch.setattr(off, 'rings', lambda u: now['rings'])
    monkeypatch.setattr(off, 'EACH', None)
    monkeypatch.setattr(rl_off, 'layers', lambda w, x: np.zeros(4))
    monkeypatch.setitem(crossing.NOW, 'watch', SimpleNamespace(events=now['crossed']))
    return now


def row(steps, rings, peak, crossed=0, error='', start=''):
    good = [beside.good(rings, peak, 1, crossed, most) for most in table.LIMITS]
    return dict(error=error, start=start, crossed=crossed, good=good[0], good15=good[1], raw=json.dumps(dict(off_steps=steps, rings_left=rings, off_n=peak)) if not error else '{}')


def walk(notes, now, steps, off_at=10 ** 9, press=lambda k: 4.0, grips=(5,)):
    """A run of so many steps. ``off_at``: the step at which the sleeve is off; ``grips``: the steps at which the hand takes it."""
    from tools.sleeve_off import run as off
    u, most = Cloth(), np.zeros(3)
    for k in range(1, steps + 1):
        most = np.maximum(most, press(k))
        now['rings'], now['grips'] = 0 if k >= off_at else 9, sum(k >= g for g in grips)
        u.cloth_force_newtons = press(k)
        off.EACH(u, k, most)
    return now['rings'], float(most[0])


@pytest.mark.parametrize('steps, off_at, press, good, at, state', [
    (200, 190, lambda k: 4.0, (1, 1), 200, (0, 4.0)),                     # it ended in time: the note is its end
    (300, 300, lambda k: 4.0, (1, 1), 300, (0, 4.0)),                     # the very last step still counts
    (301, 301, lambda k: 4.0, (0, 0), 300, (9, 4.0)),                     # one later does not
    (640, 500, lambda k: 4.0, (0, 0), 300, (9, 4.0)),                     # good at its end, not in time
    (640, 250, lambda k: 30.0 if k > 300 else 12.0, (0, 1), 300, (0, 12.0))])      # what it presses later does not count
def test_the_note_is_the_state_after_300_steps(scene, steps, off_at, press, good, at, state):
    notes = beside.Beside(lambda: scene['grips']).install(False)
    rings, peak = walk(notes, scene, steps, off_at, press)
    out, wrong = notes.row(row(steps, rings, peak))
    assert not wrong and (out['good_30'], out['good15_30']) == good and out['steps_30'] == at and (out['rings_30'], out['peak_30']) == state and set(out) <= set(beside.COLUMNS)


def test_a_grip_and_a_passage_after_the_note_do_not_count_in_it(scene):
    notes = beside.Beside(lambda: scene['grips']).install(False)
    walk(notes, scene, 300, grips=(5, 200))
    scene['crossed'] += [1, 2]
    scene['grips'] = 7
    out, wrong = notes.row(row(500, 0, 4.0, crossed=2))
    assert not wrong and (out['grips_30'], out['crossed_30']) == (2, 0)


def test_a_passage_through_the_arm_or_a_hand_that_never_held_is_no_success():
    assert [beside.good(*x, 10.0) for x in ((0, 4, 1, 0), (1, 4, 1, 0), (0, 4, 0, 0), (0, 4, 1, 1), (0, 10.0, 1, 0), (0, 10.01, 1, 0))] == [1, 0, 0, 0, 1, 0]


def test_a_note_that_does_not_fit_its_end_stops_the_batch(scene):
    def noted(steps):
        notes = beside.Beside(lambda: scene['grips']).install(False)
        walk(notes, scene, steps)
        return notes
    assert noted(300).row(row(500, 9, 3.0))[1]                                # the end says less force than the note
    assert noted(200).row(row(500, 9, 4.0))[1]                                # it went on, and there is no note
    notes = noted(500)
    assert not notes.row(row(500, 9, 4.0))[1] and notes.row(row(200, 9, 4.0))[1]      # it ended before, and there is a note
    assert notes.row(row(500, 9, 4.0, error='RuntimeError: x'))[0]['steps_30'] == 300      # a crash after the note: the note stands
    assert noted(200).row(row(0, 9, 0, error='RuntimeError: x'))[0]['good_30'] == 0      # a crash before it: no success
    assert noted(200).row(row(0, 9, 0, start='no room to the chair'))[0]['good_30'] == 0


@pytest.mark.parametrize('masked', [False, True])
def test_what_a_network_reads_at_the_place_of_the_force(scene, masked):
    from tools.compare import rl_off
    notes, x = beside.Beside(lambda: 1).install(masked), np.ones(71, np.float32)
    for force, read, wrong in ((0.0, 0.0, 0), (12.5, 0.0 if masked else 1.25, 0), (80.0, 0.0 if masked else 3.0, 0), (12.5, 0.7, 1)):
        notes.cloth = force
        x[table.FORCE_AT] = read
        rl_off.layers(None, x)
        assert notes.other == wrong
    assert notes.looks == 4


@pytest.mark.parametrize('masked', [False, True])
def test_only_the_place_of_the_force_is_masked(monkeypatch, masked):
    """The real senses on a made-up scene: with the masking, 70 of 71 numbers stay and number 62 is 0; the hand's pull stays."""
    from assistive_mujoco.envs import human_params
    from tools.classic import hands
    from tools.compare import rl_off
    from tools.fair.changes import changed
    from tools.sleeve_off import run as off
    from tools.tuned_script import run as script
    for place, name, new in ((hands, 'pull_on_hand', lambda *a: np.array([3.0, -4.0, 50.0])), (off, 'told_line', lambda u: np.array([[0.1, 0, 0], [0.2, 0.1, 0], [0.4, 0, 0.3]])), (off, 'seems_on', lambda u: 6), (script, 'arm_radius', lambda u: 0.04),
                             (human_params, 'human_params', lambda g: SimpleNamespace(hand_radius=0.043))):
        monkeypatch.setattr(place, name, new)
    points = np.random.default_rng(0).normal(size=(24, 3))
    sleeve = SimpleNamespace(positions=lambda: points, N_AROUND=8, N_ALONG=3, RING=1, grab_eq=[0], top_eq=[0], sim=SimpleNamespace(data=SimpleNamespace(eq_active=np.array([1]))))
    u = SimpleNamespace(sleeve=sleeve, ee_site=0, gender='male', sim=SimpleNamespace(site_pose=lambda s: (np.array([0.5, 0.2, 0.9]), np.array([1.0, 0, 0, 0]))))

    def looks():
        s = rl_off.Senses(u, 'Jaco', SimpleNamespace(held=[0], nearest=lambda: (0, 0.01, np.zeros(3))))
        s.force = 17.0
        return s.see()
    plain = looks()
    with changed('sleeve off', ['no force'] * masked):
        x = looks()
    differ = np.flatnonzero(x != plain)
    assert len(x) == rl_off.SEES == 71 and plain[table.FORCE_AT] == np.float32(1.7) and differ.tolist() == ([table.FORCE_AT] if masked else []) and x[table.FORCE_AT] == np.float32(0.0 if masked else 1.7)
    assert x[55:58].tolist() == pytest.approx([0.3, -0.4, 3.0])
    assert looks()[table.FORCE_AT] == np.float32(1.7)                         # it is over after the run


def test_the_masking_leaves_what_is_scored_alone():
    import inspect

    from assistive_mujoco.envs import dressing
    from tools.fair import changes
    assert 'Senses' in inspect.getsource(changes.no_force) and 'cloth_force' not in inspect.getsource(changes.no_force) and 'Senses' not in inspect.getsource(dressing)


def test_the_comparison_sees_a_difference():
    r = {k: '' for k in ('part', 'method', 'person', *beside.COLUMNS)}
    r.update(part='sleeve off, usual', method='m', person='612000', start='', error='', good='0', good15='0', grips='1', crossed='0', commit='new', seconds='5', raw=json.dumps(dict(off_steps=420, rings_left=0, off_n=12.5, seconds=5)))
    r.update(steps_30='300', rings_30='2', peak_30='7.5', grips_30='1', crossed_30='0', good_30='0', good15_30='0')
    key = ('sleeve off, usual', 'm', 612000)
    old = {k: v for k, v in dict(r, commit='old', seconds='9', raw=json.dumps(dict(off_steps=420, rings_left=0, off_n=12.5, seconds=9))).items() if k not in beside.COLUMNS}
    stop = dict(old, raw=json.dumps(dict(off_steps=300, rings_left=2, off_n=7.5)))
    assert second.same({key: old}, {key: r}, {key: stop}, {})[1] == []
    for spoilt in (dict(old, grips='2'), dict(old, raw=json.dumps(dict(off_steps=420, rings_left=0, off_n=12.500001)))):
        assert second.same({key: spoilt}, {key: r}, {}, {})[1]
    for spoilt in (dict(stop, good='1'), dict(stop, grips='2'), dict(stop, raw=json.dumps(dict(off_steps=300, rings_left=3, off_n=7.5)))):
        assert second.same({}, {key: r}, {key: spoilt}, {})[1]
