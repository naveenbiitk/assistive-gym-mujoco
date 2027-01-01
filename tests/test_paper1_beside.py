"""What the runner writes down beside a run of sleeve off: the state after 300 steps, and what a network read at the place of the force. Nothing long is simulated."""
import json
import math
from types import SimpleNamespace

import numpy as np
import pytest

from tools.paper1 import beside, check, run, second, table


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


def goes_on(now, first, last, press=4.0, rings=0, **new):
    """The same run from one step to another, with another state."""
    from tools.sleeve_off import run as off
    u = Cloth()
    u.cloth_force_newtons = press
    now.update(rings=rings, **new)
    for k in range(first, last + 1):
        off.EACH(u, k, np.full(3, press))


def test_a_grip_and_a_passage_after_the_note_do_not_count_in_it(scene):
    """A new grip, two passages, 30 N and a sleeve that comes off, all at step 301: in time the run is judged as it was at 300."""
    notes = beside.Beside(lambda: scene['grips']).install(False)
    walk(notes, scene, 300, grips=(5, 200))
    scene['crossed'] += [1, 2]
    goes_on(scene, 301, 500, press=30.0, grips=7)
    out, wrong = notes.row(row(500, 0, 30.0, crossed=2))
    assert not wrong and [out[k] for k in beside.NOTE] == [300, 9, 4.0, 2, 0] and out['steps_done'] == 500


def test_a_passage_before_the_removal_counts_in_the_note_and_one_of_an_earlier_placing_stands_beside_it(scene, monkeypatch):
    """The sleeve went through the arm twice at the first placing and once at the second. The rule's count knows the second only, in the note as at the end; the first is written down by itself."""
    from tools.firm_contacts import crossing
    monkeypatch.setattr(crossing, 'place', lambda sleeve: crossing.NOW.update(watch=SimpleNamespace(events=[])))
    monkeypatch.delitem(crossing.NOW, 'watch')
    notes = beside.Beside(lambda: scene['grips']).install(False)
    for passages in (['a', 'b'], ['c']):
        crossing.place(None)
        crossing.NOW['watch'].events.extend(passages)
    walk(notes, scene, 200, off_at=150)
    out, wrong = notes.row(row(200, 0, 4.0, crossed=1))
    assert not wrong and (out['crossed_30'], out['crossed_before'], out['good_30'], out['good15_30']) == (1, 2, 0, 0)


def test_a_passage_of_the_first_placing_alone_is_written_down_and_changes_no_verdict(scene, monkeypatch):
    """The rule, as in the final test: the placing that is used counts, its preparation included; the sleeve of an earlier one is gone. That one's passages stand in ``crossed_before``."""
    from tools.firm_contacts import crossing
    monkeypatch.setattr(crossing, 'place', lambda sleeve: crossing.NOW.update(watch=SimpleNamespace(events=[])))
    monkeypatch.delitem(crossing.NOW, 'watch')
    notes = beside.Beside(lambda: scene['grips']).install(False)
    for passages in (['a', 'b', 'c'], []):
        crossing.place(None)
        crossing.NOW['watch'].events.extend(passages)
    walk(notes, scene, 200, off_at=150)
    out, wrong = notes.row(row(200, 0, 4.0, crossed=0))
    assert not wrong and (out['crossed_30'], out['crossed_before'], out['good_30'], out['good15_30']) == (0, 3, 1, 1)


def test_a_fault_of_the_measuring_stops_the_batch_and_is_no_miss(scene, monkeypatch):
    """Found by Codex: the tasks take every ordinary exception for a run that failed."""
    from tools.compare import rl_off
    from tools.firm_contacts import crossing
    from tools.sleeve_off import run as off
    notes = beside.Beside(lambda: 1 / 0).install(False)
    with pytest.raises(check.Mismatch, match='ZeroDivisionError'):
        walk(notes, scene, 300)
    for broken in (math.nan, math.inf):                                     # one reading that is no number would be lost in the largest so far
        notes = beside.Beside(lambda: 1).install(False)
        with pytest.raises(check.Mismatch):
            walk(notes, scene, 300, press=lambda k: broken if k == 7 else 4.0)
    for name, call in (('NOW', lambda: crossing.place(None)), ('EACH', lambda: off.EACH(None, 1, np.zeros(3))), ('look', lambda: rl_off.layers(None, None))):
        beside.Beside(lambda: 1).install(False)
        monkeypatch.setitem(crossing.NOW, 'watch', None)
        with pytest.raises(check.Mismatch, match='the measuring itself broke'):
            call()
    for passes in (check.Mismatch, check.LeftOut, check.Enough, check.Cut):
        with pytest.raises(passes):
            check.sure(lambda: (_ for _ in ()).throw(passes('x')))()


def test_the_second_reading_hides_nothing_that_is_no_number():
    it = dict(a=1.0)
    second.most(it, 'a', 0.5)
    second.most(it, 'a', 3)
    assert it == dict(a=3.0)
    for v in (math.nan, math.inf):
        with pytest.raises(check.Mismatch):
            second.most(it, 'a', v)


@pytest.mark.parametrize('steps, note', [(299, False), (300, True), (301, True)])
def test_a_crash_just_before_and_just_after_the_300th_step(scene, steps, note):
    """With an error there is no end. What was noted at step 300 stands, and before it there is no success and no note, also if the sleeve was off already. How far it came is written down."""
    notes = beside.Beside(lambda: scene['grips']).install(False)
    walk(notes, scene, steps, off_at=100)
    out, wrong = notes.row(row(0, 9, 0, error='SimulationUnstable: x'))
    assert not wrong and out['steps_done'] == steps and (out['good_30'], out['good15_30']) == (note, note) and [k in out for k in beside.NOTE] == [note] * 5


def test_a_note_that_cannot_be_stops_the_batch(scene):
    fine = dict(steps_30=300, rings_30=9, peak_30=4.0, grips_30=1, crossed_30=0)
    assert not beside.impossible(fine) and not beside.impossible({k: str(v) for k, v in fine.items()})
    for k, values in dict(steps_30=(0, 301, 12.5, math.nan), rings_30=(-1, 10, 2.5, math.nan), peak_30=(-0.1, math.inf, math.nan), grips_30=(-1, 0.5, math.inf), crossed_30=(-1, 0.5, math.nan)).items():
        for v in values:
            assert beside.impossible(dict(fine, **{k: v})) == [k], (k, v)
    notes = beside.Beside(lambda: scene['grips']).install(False)
    walk(notes, scene, 200)
    scene['grips'] = 0.5
    assert notes.row(row(200, 9, 4.0))[1]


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
    for broken in (np.ones(70, np.float32), np.full(71, np.nan, np.float32)):
        with pytest.raises(check.Mismatch):
            rl_off.layers(None, broken)                                    # no failed run, a batch that stops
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


NEW, ONE = 'e' * 40, {'sleeve off, usual': (range(612002, 612003), range(612007, 612008)), 'bib, usual': (range(446030, 446031), ())}


def compared():
    """All the runs that a comparison of these three people needs, made up so that they agree: our script and the controller go on after step 300, the networks end at 200."""
    rows = {}
    for kind in second.WANT:
        rows[kind] = {}
        for part, m, p in second.expected(kind, ONE):
            letter, bib = run.methods_for(part)[m], part.startswith('bib')
            steps = (300 if kind == 'stops' else 420) if letter in 'SY' else 200
            end, full = (2, 7.5) if kind == 'stops' and letter in 'SY' else (0, 12.5 if letter in 'SY' else 7.5), steps != 200
            r = dict.fromkeys(('part', 'method', 'person', 'start', 'error', *beside.COLUMNS, 'crossed_start'), '')
            r.update(part=part, method=m, person=str(p), machine='one', commit=second.FROZEN + 'd' * 32 if kind == 'old' else NEW, seconds=str(len(kind)), checked='41', room_mm='100.0 40.0' if kind == 'old' else '100.04 39.96', good='0', good15=str(int(end[0] == 0)), grips='1', crossed='0', start_sum='s%d' % p, model_sum='m%d' % p)
            raw = dict(neck_n=1.5, cloth_n=4.0, robot_person_n=0.5, robot_chair_n=0.25, robots_n=0.125, magnet=2, seconds=3) if bib else dict(off_steps=steps, rings_left=end[0], off_n=end[1], off_cloth_n=end[1], off_robot_n=0.0, miss=0.01, seconds=len(kind))
            if not bib:
                r['good'] = str(int(end == (0, 7.5)))
                r.update(steps_done=steps, steps_30=min(steps, 300), rings_30=2 if full else 0, peak_30=7.5, grips_30=1, crossed_30=0, good_30=int(not full), good15_30=int(not full), crossed_before=0) if kind in ('new', 'eyes') else None
                r.update(force_looks=190, force_read=0.0 if letter == 'M' else 0.7, force_there=7.1, force_other=0) if letter in 'PM' and kind in ('new', 'eyes') else None
            if kind == 'eyes':
                r.update(dict(neck_again=1.5, cloth_again=4.0, robot_again=0.5, chair_again=0.25, apart_again=0.125, magnet_again=2) if bib else dict(looks=190, sees=201, orders=200, due=190, other_places=0, masked_wrong=0, force_wrong_n=1e-6, pull_wrong_n=0.0, force_most=7.1, pull_most=3.0, peak_again=7.5))
            rows[kind][part, m, p] = dict({k: str(v) for k, v in r.items()}, raw=json.dumps(raw))
    return rows


def spoilt(kind, which=lambda k: True, raw=None, **new):
    """The comparison after one row of this kind was changed."""
    rows = compared()
    k = min(k for k in rows[kind] if which(k))
    r = rows[kind][k]
    r.update({x: str(v) for x, v in new.items()}, raw=json.dumps(dict(json.loads(r['raw']), **(raw or {}))))
    return second.same(rows, NEW, ONE)[1]


def test_the_comparison_takes_what_agrees_and_says_how_much_it_was():
    said, wrong = second.same(compared(), NEW, ONE)
    assert wrong == [] and len(said) == 4
    assert 'compared 7, went on after step 300 2,' in said[0] and 'compared 4, went on after step 300 1,' in said[1] and 'went on 3, had ended 6' in said[2] and 'not masked 3, masked 3, bib 2' in said[3] and '1140 looks' in said[3]


def test_the_comparison_sees_every_difference():
    net, mask, bib, script = lambda k: k[1].startswith('rl=') and not k[1].endswith(table.MASK), lambda k: k[1].endswith(table.MASK), lambda k: k[0].startswith('bib'), lambda k: k[1].startswith('script') and k[0].startswith('sleeve')
    for kind in ('old', 'plain'):
        sleeve = lambda k: k[0].startswith('sleeve')                         # noqa: E731
        assert spoilt(kind, sleeve, grips=2) and spoilt(kind, sleeve, raw=dict(off_n=12.500001)) and spoilt(kind, sleeve, room_mm='100.2 40.0') and spoilt(kind, sleeve, start='no room to the chair') and spoilt(kind, sleeve, error='RuntimeError: x')
    for new in (dict(good=1), dict(grips=2), dict(crossed=1), dict(raw=dict(rings_left=3)), dict(raw=dict(off_n=7.4)), dict(raw=dict(off_steps=299)), dict(error='SimulationUnstable: x'), dict(start_sum='other'), dict(model_sum='other'), dict(start_sum='')):
        assert spoilt('stops', script, **new), new
    for new in (dict(steps_30=''), dict(peak_30='nan'), dict(rings_30=3)):
        assert spoilt('new', script, **new), new
    for new in (dict(other_places=1), dict(masked_wrong=1), dict(force_wrong_n=0.1), dict(pull_wrong_n=0.1), dict(force_wrong_n='nan'), dict(peak_again=7.4), dict(looks=189), dict(looks=0, due=0, force_looks=0), dict(due=191), dict(orders=199), dict(sees=203), dict(force_most=0.0), dict(pull_most=''), dict(good_30=1, good15_30=0), dict(peak_30=7.4)):
        assert spoilt('eyes', net, **new), new
    assert spoilt('eyes', mask, force_read=0.1)
    for new in (dict(neck_again=1.4), dict(cloth_again=4.1), dict(robot_again=0.0), dict(chair_again=0.0), dict(apart_again=0.0), dict(chair_again='nan'), dict(apart_again=''), dict(raw=dict(robots_n=math.nan)), dict(magnet_again=0), dict(magnet_again=1), dict(magnet_again=3), dict(magnet_again=''), dict(magnet_again=-1), dict(neck_again=''), dict(neck_again='nan'), dict(raw=dict(neck_n=1.4)), dict(raw=dict(neck_n=math.nan)), dict(raw=dict(magnet=3), magnet_again=3)):
        assert spoilt('eyes', bib, **new), new


def test_readings_that_are_no_numbers_are_no_agreement():
    """Found by Codex: a difference with NaN in it is never larger than the tolerance. Here both readings say the same."""
    bib, sleeve = lambda k: k[0].startswith('bib'), lambda k: k[0].startswith('sleeve')      # noqa: E731
    rows = compared()
    for kind in ('new', 'old', 'eyes'):
        for k in filter(bib, rows[kind]):
            rows[kind][k]['raw'] = json.dumps(dict(json.loads(rows[kind][k]['raw']), neck_n=math.nan))
            rows[kind][k].update(neck_again='nan') if kind == 'eyes' else None
    assert second.same(rows, NEW, ONE)[1]
    assert spoilt('old', sleeve, raw=dict(off_n=math.nan))


def test_an_agreed_failure_is_no_comparison():
    """Found by Codex: a run that failed in both versions was passed over, and the rest was called the same. Of every part and method at least one run has to be compared to its end."""
    for kind in ('old', 'plain', 'stops', 'eyes'):
        for group in sorted({k[:2] for k in compared()[kind]}):
            rows = compared()
            for k in rows[kind]:
                if k[:2] == group:
                    for other in (kind, 'new'):
                        rows[other][k].update(error='SimulationUnstable: x', good='0', good15='0')
            assert any('could be compared' in w and group[1] in w for w in second.same(rows, NEW, ONE)[1]), (kind, group)


def test_a_batch_that_was_cut_off_must_have_the_same_rows():
    def rows():
        r = compared()
        r['resumed'] = {k: dict(x, seconds='77') for k, x in r['new'].items() if k[0].startswith('bib')}
        return r
    r = rows()
    said, wrong = second.same(r, NEW, ONE)
    assert not wrong and said[-1].endswith('2 runs')
    k = min(r['resumed'])
    for new in (dict(good='1'), dict(checked='40'), dict(raw=json.dumps(dict(json.loads(r['resumed'][k]['raw']), neck_n=1.4)))):
        r = rows()
        r['resumed'][k].update(new)
        assert second.same(r, NEW, ONE)[1]
    r = rows()
    r['resumed'].pop(k)
    assert second.same(r, NEW, ONE)[1] and second.same(dict(compared(), resumed={}), NEW, ONE)[1]


def left_out(**stops):
    """The comparison when one person was left out for every method; ``stops``: what the program that stops says otherwise."""
    rows = compared()
    for kind in second.WANT:
        for k, r in rows[kind].items():
            if k[2] == 612007:                                              # has only our script
                notes = dict(good_30='0', good15_30='0', crossed_before='0') if kind in ('new', 'eyes') else {}
                r.update(dict.fromkeys(beside.COLUMNS, ''), start='pressed over 10 N', good='0', good15='0', grips='0', crossed='', raw=json.dumps(dict(prep_n=12)), **notes)
                r.update(stops if kind == 'stops' else {})
    return second.same(rows, NEW, ONE)


def test_somebody_who_was_left_out_is_compared_too():
    """Found by Codex: the checksums of the model and of the start were not looked at, because no method had run."""
    said, wrong = left_out()
    assert wrong == [] and 'left out 1' in said[2], wrong
    for new in (dict(model_sum='other'), dict(start_sum='other'), dict(model_sum=''), dict(start_sum=''), dict(room_mm='90.0 40.0'), dict(start='no room to the chair'), dict(good='1'), dict(good15='1'), dict(raw='{}'), dict(start='')):
        assert left_out(**new)[1], new
    for verdict in ('good_30', 'good15_30'):
        rows = compared()
        for kind in second.WANT:
            for k, r in rows[kind].items():
                if k[2] == 612007:
                    r.update(dict.fromkeys(beside.COLUMNS, ''), start='pressed over 10 N', good='0', good15='0', **(dict(dict(good_30='0', good15_30='0'), **{verdict: '1'}) if kind in ('new', 'eyes') else {}))
        assert any(verdict in w for w in second.same(rows, NEW, ONE)[1]), verdict


def test_the_runners_own_rows_are_no_program_without_a_note():
    """Found by Codex: the ordinary new rows in the place of those without a note were called the same."""
    for kind in ('plain', 'stops'):
        rows = compared()
        rows[kind] = {k: dict(r) for k, r in rows['new'].items() if k in rows[kind]}
        wrong = second.same(rows, NEW, ONE)[1]
        assert any(kind in w and 'of a note' in w for w in wrong), wrong
        for c in beside.COLUMNS:
            assert any('of a note' in w for w in spoilt(kind, **{c: 0})), c


def folders(tmp_path):
    """The folders as ``checks.sh`` leaves them, one for each kind. Returns {kind: [the file with the rows]}."""
    files = {}
    for kind in (*second.WANT, 'resumed'):
        d = tmp_path / (kind + '_446030-446035')
        d.mkdir()
        p = d / (('%s_bib_real_446030-446035.csv' % kind) if kind in ('plain', 'stops', 'eyes') else 'check_bib_real.csv')
        p.write_text('part,method,person,seconds\n' + ''.join('"bib, real",follows,%d,%s\n' % (x, kind) for x in range(446030, 446036)))
        files[kind] = [str(p)]
        if kind != 'old':
            (d / 'fine').write_text(NEW + '\n')
    (d / 'cut').write_text('exit 124, 4 here, 2 missing, 0 too many, 0 of another commit\n')
    (d / 'check_bib_real.csv.txt').write_text(json.dumps([dict(rows_before=0), dict(rows_before=4)]))
    return files


def test_every_file_stands_for_its_own_comparison_only(tmp_path):
    """Found by Codex: nothing said whether the rows of the interrupted batch came from one. The files come together from three machines."""
    import os
    import shutil
    files = folders(tmp_path)
    assert second.papers(files, NEW) == [] and second.papers({'old': files['old'], 'plain': None}, NEW) == []
    assert second.papers(files, 'f' * 40)
    for kind in ('old', 'plain', 'stops', 'eyes', 'resumed'):
        assert any('once more' in w for w in second.papers(dict(files, **{kind: files['new']}), NEW)), kind
        os.makedirs(tmp_path / 'copies' / (kind + '_446030-446035'))        # a copy in a folder that is called right is the same file too
        copy = tmp_path / 'copies' / (kind + '_446030-446035') / os.path.basename(files[kind][0])
        shutil.copy(files['new'][0], copy)
        assert any('once more' in w for w in second.papers(dict(files, **{kind: [str(copy)]}), NEW)), kind
    assert any('once more' in w for w in second.papers(dict(files, new=2 * files['new']), NEW))
    assert any('not of this kind' in w for w in second.papers({'plain': files['new']}, NEW)) and any('not of this kind' in w for w in second.papers({'resumed': files['new']}, NEW))


@pytest.mark.parametrize('spoil', [
    lambda d: (d / 'fine').unlink(), lambda d: (d / 'fine').write_text('f' * 40), lambda d: (d / 'cut').unlink(), lambda d: (d / 'check_bib_real.csv.txt').unlink(),
    *(lambda d, x=x: (d / 'cut').write_text('exit %s too many, 0 of another commit\n' % x) for x in ('0, 6 here, 0 missing, 0', '124, 6 here, 0 missing, 0', '124, 0 here, 6 missing, 0', '1, 4 here, 2 missing, 0', '124, 4 here, 2 missing, 1', '124, 3 here, 2 missing, 0', '124, 3 here, 3 missing, 0')),
    *(lambda d, x=x: (d / 'check_bib_real.csv.txt').write_text(json.dumps([dict(rows_before=n) for n in x])) for x in ((), (0,), (0, 0), (0, 6), (4, 4), (0, 3, 4)))])
def test_a_batch_that_was_cut_off_needs_its_records(tmp_path, spoil):
    files = folders(tmp_path)
    spoil(tmp_path / 'resumed_446030-446035')
    assert second.papers(files, NEW)


def test_a_batch_may_be_gone_on_with_more_than_once(tmp_path):
    files = folders(tmp_path)
    (tmp_path / 'resumed_446030-446035' / 'check_bib_real.csv.txt').write_text(json.dumps([dict(rows_before=n) for n in (0, 4, 5)]))
    assert second.papers(files, NEW) == []


def test_the_command_looks_at_the_files_too(tmp_path, capsys, monkeypatch):
    files = folders(tmp_path)
    monkeypatch.setattr(second, 'same', lambda rows, commit: (['compared'], []))

    def says(files):
        monkeypatch.setattr(run.sys, 'argv', ['second', 'same', '--commit', NEW, *(x for k, v in files.items() for x in ('--' + k, *v))])
        return second.main(), capsys.readouterr().out
    assert says(files) == (0, 'compared\nALL THE SAME\n')
    code, text = says(dict(files, resumed=files['new']))
    assert code == 1 and 'WRONG' in text and 'ALL THE SAME' not in text


def test_the_comparison_needs_every_run_of_this_version_from_one_machine():
    for kind in second.WANT:
        rows = compared()
        k = min(rows[kind])
        gone = rows[kind].pop(k)
        assert second.same(rows, NEW, ONE)[1], kind
        rows[kind][k] = gone
        assert not second.same(rows, NEW, ONE)[1]
        rows[kind][k[0], 'another', k[2]] = gone
        assert second.same(rows, NEW, ONE)[1]
        assert spoilt(kind, commit='f' * 40) and spoilt(kind, machine='two') and second.same(dict(compared(), **{kind: {}}), NEW, ONE)[1]
    assert second.same(compared(), 'f' * 40, ONE)[1] and len(second.same({k: {} for k in second.WANT}, NEW)[1]) >= 5


def test_the_people_that_are_compared_are_the_forty_of_the_plan_and_free():
    n = [len(x) + len(y) for part, (x, y) in second.CHECK.items() if part.startswith('sleeve')]
    assert n == [20, 20] and [len(second.expected(k)) for k in ('old', 'plain', 'new', 'stops', 'eyes')] == [91, 36, 127, 103, 78]
    for part, some in second.CHECK.items():
        for block in some:
            for p in block:
                assert list(run.people_for('check', str(p))) == [p]


def test_a_run_that_ends_at_the_300th_step_may_differ_in_the_miss_only():
    """There the program that stops cuts the script off before it can say how far its hand was from the goal."""
    def at_300(**raw):
        rows = compared()
        k = min(k for k in rows['stops'] if k[1].startswith('script'))
        state = dict(rings_left=2, off_n=7.5, off_cloth_n=7.5, off_robot_n=0.0, off_steps=300)
        for kind in ('new', 'stops', 'old'):
            rows[kind][k].update(good='0', good15='0', raw=json.dumps(dict(state, **dict(raw, miss=0.02) if kind == 'stops' else dict(miss=0.01))))
        rows['new'][k].update(steps_done='300')
        return second.same(rows, NEW, ONE)[1]
    assert at_300() == [] and at_300(rest_s=3)


def test_the_commands_of_the_checks_make_exactly_the_runs_that_the_comparison_needs():
    for kind in second.WANT:
        made = [(part, m, p) for part in second.CHECK for letters, people in second.orders(kind, part) for m in run.methods_for(part, letters.split(',')) for p in range(int(people.split('-')[0]), int(people.split('-')[1]) + 1)]
        assert len(made) == len(set(made)) and set(made) == second.expected(kind), kind


@pytest.mark.parametrize('does, fine', [('nothing', False), ('fails', False), ('all', True), ('one short', False), ('another commit', False)])
def test_the_check_script_passes_only_if_every_run_is_there(tmp_path, does, fine):
    """A stand-in for the simulation that says it is fine: the script counts for itself."""
    import os
    import subprocess
    stub = tmp_path / 'python'
    stub.write_text("""#!%s
import csv, os, subprocess, sys
a = sys.argv[1:]
if 'orders' in a or 'count' in a:
    sys.exit(subprocess.run([sys.executable, *a]).returncode)
get = lambda k: a[a.index('--' + k) + 1]
from tools.paper1 import run
lo, hi = map(int, get('people').split('-'))
rows = [(m, p) for m in run.methods_for(get('part'), get('methods').split(',')) for p in range(lo, hi + 1)]
os.makedirs(get('out'))
does = %r
with open(get('out') + '/x.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(('part', 'method', 'person', 'commit'))
    w.writerows((get('part'), m, p, %r if does != 'another commit' else 'c') for m, p in {'nothing': [], 'one short': rows[1:]}.get(does, rows))
sys.exit(does == 'fails')
""" % (run.sys.executable, does, check.git('rev-parse', 'HEAD')))
    stub.chmod(0o755)
    order = ['bash', os.path.join(run.ROOT, 'tools/paper1/checks.sh'), str(stub), '2', str(tmp_path / 'out'), 'sleeve off, real', 'plain', 'eyes']
    env = dict(os.environ, PYTHONPATH=run.ROOT, FROZEN=run.ROOT)            # a path of the same length
    r = subprocess.run(order, env=env, capture_output=True, text=True)
    assert (r.returncode == 0) == fine and ('CHECKS FINE' in r.stdout) == fine and ('FAILED' in r.stdout) != fine, (r.stdout, r.stderr)
    if fine:                                                                # complete: nothing is run a second time
        assert subprocess.run(order, env=env, capture_output=True, text=True).stdout.count('there already') == 2
        for only, n, ok in (('612036-612039', 2, True), ('612040-612055', 0, False), ('612037-612039', 0, False)):      # two machines share a part; a block is never cut
            r = subprocess.run(order, env=dict(env, ONLY=only), capture_output=True, text=True)
            assert r.stdout.count('there already') == n and (r.returncode == 0) == ok, (only, r.stdout)
    else:                                                                   # also when the folder looks complete by now: the command that made it had failed, so it begins anew, and what was there is kept aside
        again = subprocess.run(order, env=env, capture_output=True, text=True)
        assert not list((tmp_path / 'out').glob('*/fine')) and 'there already' not in again.stdout and again.stdout.count('an unfinished try is now in') == len(list((tmp_path / 'out' / 'aside').glob('*/*/x.csv'))) > 0
        stub.write_text(stub.read_text().replace('does = %r' % does, "does = ''"))
        last = subprocess.run(order, env=env, capture_output=True, text=True)
        assert last.returncode == 0 and 'CHECKS FINE' in last.stdout and len(list((tmp_path / 'out').glob('*/fine'))) == 2, last.stdout      # one interrupted batch does not stand in the way for ever
    r = subprocess.run(order, env=dict(env, FROZEN=run.ROOT + '-longer'), capture_output=True, text=True)
    assert r.returncode == 1 and 'not equally long' in r.stdout


@pytest.mark.parametrize('first, fine', [('some, then time is up', True), ('all, and it ends', False), ('none, then time is up', False), ('some, and it fails', False), ('all, then time is up', False)])
def test_a_batch_counts_as_cut_off_only_if_the_time_was_up_in_the_middle(tmp_path, first, fine):
    """Found by Codex: a first try that had ended by itself, or had failed before a row, passed as an interruption."""
    import os
    import subprocess
    stub = tmp_path / 'python'
    stub.write_text("""#!%s
import csv, os, subprocess, sys, time
a = sys.argv[1:]
if 'orders' in a or 'count' in a:
    sys.exit(subprocess.run([sys.executable, *a]).returncode)
get, first = lambda k: a[a.index('--' + k) + 1], %r
path, rows = get('out') + '/x.csv', [(m, p) for m in ('script, repaired', 'follows') for p in range(446030, 446036)]
begun = os.path.exists(path)
with open(path, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(('part', 'method', 'person', 'commit'))
    w.writerows((get('part'), m, p, %r) for m, p in (rows if begun or first.startswith('all') else rows[:5] if first.startswith('some') else []))
if not begun:
    time.sleep(60 * first.endswith('time is up'))
    sys.exit(first.endswith('fails'))
""" % (run.sys.executable, first, check.git('rev-parse', 'HEAD')))
    stub.chmod(0o755)
    order = ['bash', os.path.join(run.ROOT, 'tools/paper1/checks.sh'), str(stub), '2', str(tmp_path / 'out'), 'bib, usual', 'resumed']
    r = subprocess.run(order, env=dict(os.environ, PYTHONPATH=run.ROOT, FROZEN=run.ROOT, CUT='2'), capture_output=True, text=True)
    assert (r.returncode == 0) == fine and ('CHECKS FINE' in r.stdout) == fine and ('not up in the middle' in r.stdout) != fine, (r.stdout, r.stderr)
    if fine:
        assert (tmp_path / 'out' / 'resumed_446030-446035' / 'cut').read_text() == 'exit 124, 5 here, 7 missing, 0 too many, 0 of another commit\n'
    else:                                                                   # the next try begins anew and can be right
        stub.write_text(stub.read_text().replace('first = lambda k: a[a.index(\'--\' + k) + 1], %r' % first, "first = lambda k: a[a.index('--' + k) + 1], 'some, then time is up'"))
        again = subprocess.run(order, env=dict(os.environ, PYTHONPATH=run.ROOT, FROZEN=run.ROOT, CUT='2'), capture_output=True, text=True)
        assert again.returncode == 0 and 'an unfinished try is now in' in again.stdout and len(list((tmp_path / 'out' / 'aside').glob('*/resumed_*/cut'))) == 1, again.stdout


def without_a_grip(rows, k, pull='0.0'):
    """This run as one whose hand never took the sleeve, in every kind."""
    for kind in second.WANT:
        r = rows[kind].get(k)
        if r:
            r.update(grips='0', good='0', good15='0', **(dict(grips_30='0', good_30='0', good15_30='0') if kind in ('new', 'eyes') else {}), **(dict(pull_most=pull) if kind == 'eyes' else {}))


def test_a_network_that_never_takes_the_sleeve_feels_no_pull_and_that_is_right():
    """Found by a second reader: person 612005 has such a run in the frozen version, and the comparison called it wrong."""
    networks = [k for k in compared()['eyes'] if k[0].startswith('sleeve')]
    rows = compared()
    without_a_grip(rows, networks[0])
    said, wrong = second.same(rows, NEW, ONE)
    assert wrong == [] and 'never took the sleeve 1' in said[3]
    rows = compared()
    without_a_grip(rows, networks[0], pull='3.0')
    assert any('0 grips and a pull of 3.0 N' in w for w in second.same(rows, NEW, ONE)[1])
    assert any('1 grips and a pull of 0.0 N' in w for w in spoilt('eyes', lambda k: k[0].startswith('sleeve'), pull_most='0.0'))
    assert any('never pressed' in w for w in spoilt('eyes', lambda k: k[0].startswith('sleeve'), force_most='0.0'))
    rows = compared()                                                       # a check that never saw a pull has not checked the pull
    for k in networks:
        without_a_grip(rows, k)
    assert [w for w in second.same(rows, NEW, ONE)[1]] == ['%s: no network ever pulled, so the pull was not read a second time' % part for part in sorted({k[0] for k in networks})]


def test_a_robot_without_a_first_posture_is_the_same_in_the_program_that_stops():
    def rows_with(**stops):
        rows = compared()
        empty = dict(dict.fromkeys(('start_sum', 'model_sum', 'grips', 'crossed', 'good', 'good15', 'room_mm', *beside.COLUMNS), ''), error='InitialPoseError: no posture', raw='{}')
        for kind in second.WANT:
            for k in rows[kind]:
                if k[2] == 612007:                                          # has only our script
                    rows[kind][k].update(dict(empty, **(stops if kind == 'stops' else dict(good_30='0', good15_30='0', crossed_before='0') if kind in ('new', 'eyes') else {})))
        return second.same(rows, NEW, ONE)
    said, wrong = rows_with()
    assert wrong == [] and 'without a first posture 1' in said[2], wrong
    assert any('error' in w for w in rows_with(error='')[1]) and rows_with(error='SimulationError: fell apart', start_sum='s')[1]
