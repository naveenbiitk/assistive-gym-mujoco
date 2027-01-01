"""The fixed plan of the final test on made-up rows: nothing is simulated (cards 389, 414)."""
import csv
import json
import os
import signal
import sys

import pytest

from tools.compare import plan, run, sizes
from tools.compare.run import FIELDS, jobs_of, key_of

NET, SCENE = 'net.npz', ('Jaco', 'low')


@pytest.fixture
def there(tmp_path, monkeypatch):
    """A plan with one network, all its rows, and the note beside them."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / NET).write_bytes(b'weights')
    methods = ['script', 'rl=%s|slow=0.03' % NET]
    text = dict(frozen=True, people='100-104', files={NET: plan.sha(NET)}, parts={'on': dict(task='sleeve on', methods=methods)})
    (tmp_path / 'plan.json').write_text(json.dumps(text))
    p = plan.read('plan.json', 'on', final=True)
    made = dict({k: '' for k in plan.SAME}, commit='c', task='sleeve on', methods=';'.join(methods), people='100-104', plan=p['plan'], files=p['files'])
    expected = [key_of('sleeve on', j[2], '', j[3]) for some in jobs_of('sleeve on', methods, range(100, 105)) for j in some]
    expected = {k: SCENE for k in expected}
    write(expected)
    (tmp_path / 'rows.csv.txt').write_text(json.dumps([made]))
    return text, made, expected


def write(keys, robot='Jaco', **other):
    with open('rows.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, FIELDS, restval='')
        w.writeheader()
        w.writerows(dict(task='sleeve on', robot=robot, method=m, cond='low', person=p, **other) for m, _, p in keys)


def of_row(r):
    return key_of(r['task'], r['method'], r['cond'], r['person'])


def test_goes_on_with_its_own_rows(there):
    _, made, expected = there
    assert plan.may_go_on('rows.csv', made, expected, of_row) == set(expected) and len(expected) == 10
    some = list(expected)[:4]
    write(some)
    assert plan.may_go_on('rows.csv', made, expected, of_row) == set(some)
    plan.check(list(expected), expected)


@pytest.mark.parametrize('what', ['methods', 'people', 'plan', 'files', 'commit', 'machine', 'step', 'sizes'])
def test_other_settings_are_refused(there, what):
    _, made, expected = there
    with pytest.raises(plan.NotThePlan, match=what):
        plan.may_go_on('rows.csv', dict(made, **{what: 'other'}), expected, of_row)


def test_rows_without_a_note_are_refused_and_not_touched(there, tmp_path):
    _, made, expected = there
    with open('rows.csv', 'a') as f:
        f.write('sleeve on,cut of')
    before = (tmp_path / 'rows.csv').read_bytes()
    (tmp_path / 'rows.csv.txt').unlink()
    with pytest.raises(plan.NotThePlan, match='no note'):
        plan.may_go_on('rows.csv', made, expected, of_row)
    assert (tmp_path / 'rows.csv').read_bytes() == before


def test_twice_foreign_and_missing_runs(there):
    _, made, expected = there
    write([*expected, next(iter(expected))])
    with pytest.raises(plan.NotThePlan, match='1 runs twice'):
        plan.may_go_on('rows.csv', made, expected, of_row)
    write([*list(expected)[:3], ('script', '', '999')])
    with pytest.raises(plan.NotThePlan, match='not planned'):
        plan.may_go_on('rows.csv', made, expected, of_row)
    with pytest.raises(plan.NotThePlan, match='1 runs missing'):
        plan.check(list(expected)[1:], expected)


def test_another_network_or_a_draft_is_refused(there, tmp_path):
    text, _, _ = there
    (tmp_path / NET).write_bytes(b'other weights')
    with pytest.raises(plan.NotThePlan, match='not the file of the plan'):
        plan.read('plan.json', 'on')
    (tmp_path / NET).unlink()
    with pytest.raises(plan.NotThePlan, match='missing'):
        plan.read('plan.json', 'on')
    (tmp_path / NET).write_bytes(b'weights')
    (tmp_path / 'draft.json').write_text(json.dumps(dict(text, frozen=False)))
    plan.read('draft.json', 'on')
    with pytest.raises(plan.NotThePlan, match='draft'):
        plan.read('draft.json', 'on', final=True)


def test_rows_of_another_body_scene_or_half_a_row_are_refused(there):
    _, made, expected = there
    write(expected, sizes='real')
    with pytest.raises(plan.NotThePlan, match='sizes'):
        plan.may_go_on('rows.csv', made, expected, of_row)
    write(expected, robot='Panda')
    with pytest.raises(plan.NotThePlan, match='another scene'):
        plan.may_go_on('rows.csv', made, expected, of_row)
    write(expected)
    with open('rows.csv', 'a') as f:
        f.write('sleeve on,Jaco\n')
    with pytest.raises(plan.NotThePlan, match='not whole'):
        plan.may_go_on('rows.csv', made, expected, of_row)


def test_an_empty_note_is_refused_and_a_note_is_written_whole(there, tmp_path):
    _, made, expected = there
    (tmp_path / 'rows.csv.txt').write_text('[]')
    with pytest.raises(plan.NotThePlan, match='says nothing'):
        plan.may_go_on('rows.csv', made, expected, of_row)
    plan.write_note('rows.csv.txt', [made])
    assert json.loads((tmp_path / 'rows.csv.txt').read_text()) == [made] and not (tmp_path / 'rows.csv.txt.new').exists()


def test_only_one_program_writes_a_file(there):
    first = plan.alone('rows.csv')
    with pytest.raises(plan.NotThePlan, match='another program'):
        plan.alone('rows.csv')
    first.close()
    plan.alone('rows.csv').close()


def _job(x):
    if x == ['killed']:
        os.kill(os.getpid(), signal.SIGKILL)
    return x


@pytest.mark.skipif(not os.path.isdir('/proc/self/fd'), reason='counts the open files of Linux')
def test_workers_that_ended_keep_no_files_open(monkeypatch):
    monkeypatch.setattr(run, 'several', _job)
    files = [len(os.listdir('/proc/self/fd')) for _ in run.made([[k] for k in range(24)], 2, 1)]
    assert len(files) == 24 and files[-1] <= files[1] + 6, files


def test_a_killed_worker_stops_everything(monkeypatch):
    monkeypatch.setattr(run, 'several', _job)
    assert sorted(run.made([[1], [2], [3]], 2, 1)) == [[1], [2], [3]]
    with pytest.raises(RuntimeError, match='killed'):
        list(run.made([[1], ['killed'], [3]], 2, 5))


def test_the_usual_body_does_not_pass_as_real(monkeypatch):
    monkeypatch.setenv('ASSISTIVE_SIZES', 'real')
    assert sizes.fits(dict(arm_mm=50, arm_cm=31.4)) and not sizes.fits(dict(arm_mm=40, arm_cm=31.4))


def test_the_plan_in_the_repository():
    with open(os.path.join(os.path.dirname(__file__), '..', 'tools', 'compare', 'final_plan.json')) as f:
        parts = json.load(f)['parts']
    assert len(parts) == 10 and sum(len(p['questions']) for p in parts.values()) == 7       # Naveen, 24 December: judged on the usual body
    for name, p in parts.items():
        groups = p.get('together', {})
        assert all(m in p['methods'] or m in groups for q in p['questions'] for m in q) and all(len(set(g)) == 3 and set(g) <= set(p['methods']) for g in groups.values()), name
        alone = [m for m in p['methods'] if m.startswith(('rl=', 'copy=', 'diffusion=')) and not any(m in g for g in groups.values())]
        assert not alone, 'all three trainings run (Naveen, 26 December): %s' % alone
        assert not any(m.startswith('rl=') for q in p['questions'] for m in q), name                 # and PPO's questions are asked of the three together
        assert jobs_of(p['task'], p['methods'], range(100, 101)), name
        assert p['against'] in p['methods'] and (not p['questions'] or p.get('sizes', 'usual') == 'usual'), name
        assert (p.get('scene') == 'final') == (p['task'] in ('bib', 'blanket', 'towel')), name
        assert name != 'sleeve off, real' or p['start'] == 'way'                                    # card 446: the sleeve is on for 38 of 40 used people, with 'today' for 28
        assert all(m.split('|')[0].split('=')[1] == 'joints' or '.npz' in m for m in p['methods'] if m.startswith('foresee=')), name


@pytest.mark.parametrize('people', ['500299-500299', '619990-620000', '620299-620310', '876299-876310'])
def test_nobody_runs_the_locked_people(monkeypatch, people):
    monkeypatch.setattr(sys, 'argv', ['run', '--task', 'towel', '--methods', 'script', '--people', people, '--out', 'never.csv'])
    with pytest.raises(plan.NotThePlan, match='locked'):
        run.main()
