"""The first paper's runner: what it refuses, what it counts, and that no switch escapes the table (card 531). Nothing long is simulated."""
import os
import re
import subprocess

import pytest

from tools.paper1 import check, run, table

ROOT = run.ROOT


@pytest.mark.parametrize('people', ['500000', '500299-500300', '620000-620001', '619999-620000', '446000-446001', '446029-446030', '700000', '604059-604060', '604000-604002', 'abc', None, '5-3'])
def test_people_that_a_check_refuses(people):
    with pytest.raises(run.Refused):
        run.people_for('check', people)


def test_people_that_it_takes():
    assert list(run.people_for('check', '604000-604001')) == [604000, 604001]
    assert (run.people_for('rehearsal', None)[0], len(run.people_for('rehearsal', None)), run.people_for('final', None)[0], len(run.people_for('final', None))) == (446000, 30, 620000, 300)
    for stage in table.BLOCKS:
        with pytest.raises(run.Refused):
            run.people_for(stage, '604000')


def test_the_go_ahead_needs_both_names_this_commit_and_this_table():
    made_up = {'codex': table.SENTENCE + '\nSigned: Codex (OpenAI), a made-up text for this test', 'naveen': 'made up for this test', 'commit': 'c', 'table': 't'}
    run.allowed({'final': made_up}, 'final', 'c', 't')
    for go in (None, {}, {'rehearsal': made_up}, *({'final': {**made_up, k: v}} for k, v in (('codex', table.SENTENCE), ('codex', 'Signed: Codex (OpenAI)'), ('naveen', ' '), ('commit', 'd'), ('table', 'u')))):
        with pytest.raises(run.Refused):
            run.allowed(go, 'final', 'c', 't')


@pytest.mark.parametrize('stage', ['rehearsal', 'final'])
def test_nothing_long_starts_today(stage, tmp_path):
    r = subprocess.run([run.sys.executable, '-m', 'tools.paper1.run', '--stage', stage, '--part', 'bib, usual', '--out', str(tmp_path)], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True, text=True)
    assert r.returncode == 2 and 'REFUSED' in r.stdout and not list(tmp_path.iterdir())


def test_the_runs_of_the_plan():
    n = {}
    for part in table.PARTS:
        task = table.split(part)[0]
        n[task] = n.get(task, 0) + len(run.planned(part, run.methods_for(part), range(300)))
    assert n == {'sleeve on': 6600, 'sleeve off': 6600, 'bib': 1200, 'blanket': 1200, 'towel': 3600}


def test_every_switch_that_the_code_reads_is_in_the_table():
    """A new switch that nobody wrote down could change the paper's scene from the shell."""
    seen = set()
    for top in ('assistive_mujoco', 'tools'):
        for folder, _, names in os.walk(os.path.join(ROOT, top)):
            for name in names:
                if name.endswith('.py') and 'paper1' not in folder:
                    with open(os.path.join(folder, name), encoding='utf-8') as f:
                        seen.update(re.findall(r"['\"](ASSISTIVE_[A-Z_]+)['\"]", f.read()))
    seen -= {k for k in seen if k.startswith('ASSISTIVE_UPSTREAM')}         # where the old program lies, for comparisons with it
    assert seen
    for part in table.PARTS:
        assert not seen - set(table.switches(part)), part


def test_the_shell_does_not_count():
    env = run.clean('sleeve on, usual', {'ASSISTIVE_FRICTION': 'old', 'ASSISTIVE_NEW': '1', 'FRICTION': 'cone=0', 'HOME': '/h'})
    assert env['ASSISTIVE_FRICTION'] == 'true' and env['HOME'] == '/h' and not {'ASSISTIVE_NEW', 'FRICTION'} & set(env)
    assert not check.environment('sleeve on, usual', env)
    assert [x[0] for x in check.environment('sleeve on, usual', dict(env, ASSISTIVE_NEW='1'))] == ['switch ASSISTIVE_NEW']


def test_every_network_of_the_plan_has_a_checksum_and_a_changed_file_is_seen(tmp_path):
    names = {check.network(m) for part in table.PARTS for m in run.methods_for(part)} - {''}
    assert names == set(table.FILES) and len(names) == 36
    f = tmp_path / 'net.npz'
    f.write_bytes(b'one')
    known = {str(f): check.sha(str(f))}
    assert not check.networks(['rl=%s|slow=0.03' % f], known)
    f.write_bytes(b'two')
    assert check.networks(['rl=%s|slow=0.03' % f], known)
    f.unlink()
    assert check.networks(['rl=%s|slow=0.03' % f], known)[0][2] == 'missing'


def row(method, start='a', error='', person='1'):
    return dict(method=method, cond='', person=person, part='bib, usual', start_sum=start, model_sum='m' if start else '', error=error)


def test_counting_and_starts():
    jobs = {(m, '', p): None for m in 'xyz' for p in '12'}
    rows = [row('x'), row('y', error='RuntimeError: stuck'), row('x', person='2')]
    numbers, missing = run.count(rows, jobs)
    assert numbers == (6, 2, 1, 3) and missing == [('y', '', '2'), ('z', '', '1'), ('z', '', '2')]
    assert not run.other_starts(rows)
    assert run.other_starts([*rows, row('z', start='b')])
    assert run.other_starts([row('x'), row('y', start='', error='InitialPoseError: none')])
    assert not run.other_starts([row('x', start='', error='InitialPoseError: none'), row('y', start='', error='InitialPoseError: none')])


def answer(pipe, w):
    if w == 'killed':
        os._exit(9)
    pipe.send(dict(row=w))
    pipe.close()


def test_every_run_has_its_own_process_and_a_killed_one_is_seen():
    assert sorted(r['row'] for r in run.fresh(list(range(5)), 2, answer)) == [0, 1, 2, 3, 4]
    assert 'killed' in list(run.fresh(['killed'], 1, answer))[0]['stop']


def test_what_waits_for_a_repair_goes_through_a_check_only():
    items = [('grip: force at 1 mm, N', 3.75, 2.76, False), ('grip: points', 5, 3, False), ('step, s', 1, 1, True)]
    assert check.judge(items, False) == ([items[0], items[1]], [])
    if table.WAITS:
        assert check.judge(items, True) == ([items[1]], [items[0]])
    mass = ('grip: mass of the held points, kg', 0.015, 0.025, False)                       # repaired: a wrong mass stops a check too
    assert check.judge([mass], True) == ([mass], [])


def test_the_force_of_the_original_hold():
    """5 g, 0.98 to 0.99, 0.02 s: 1.25 N at 1 mm, three of them 3.75 N."""
    assert check.pull_at_1mm((0.02, 1.0), (0.98, 0.99, 0.001), 1 / 0.005) == pytest.approx(1.25, rel=0.01)
    assert check.pull_at_1mm((-1 / 0.02 ** 2, -100.0), (0.98, 0.99, 0.001), 1 / 0.005) == pytest.approx(1.25, rel=0.01)      # the same hold in MuJoCo's direct form


def test_the_early_check_of_a_job(tmp_path):
    """No rows, a run that stands still, and a row with an error are seen; a run that moves counts."""
    import csv
    import json

    from tools.paper1 import pace
    part, log, p = 'sleeve off, real', tmp_path / 'log', pace.Pace()
    need = lambda n=1, commit=None: pace.early(str(tmp_path), str(log), [(part, n)], commit)               # noqa: E731
    assert need()
    p.of, p.steps = 0.00125, 100
    log.write_text(p.line(part, 612001, '', 0.0, 0, 0.0, 60.0) + '\n')
    assert not need() and need(2)
    log.write_text(log.read_text() + p.line(part, 612001, '', 0.0, 100, 60.0, 120.0) + '\n')
    assert need()
    row = dict(part=part, person=612001, error='', checked=43, start_sum='a')
    for more, fine in (({}, True), (dict(error='SimulationUnstable'), False), (dict(checked=0), False)):
        with open(tmp_path / 'check_sleeve_off_real.csv', 'w', newline='') as f:
            w = csv.DictWriter(f, row)
            w.writeheader()
            w.writerow({**row, **more})
        (tmp_path / 'check_sleeve_off_real.csv.txt').write_text(json.dumps([dict(commit='abc', mujoco='4.2.0')]))
        assert bool(need(commit='abc')) != fine
    assert need(commit='abd')


def test_the_controllers_own_error_must_be_the_same_2_cm():
    from tools.classic.sleeves import error_of
    from tools.other_people.run import error_of as scripts
    e = error_of(612000)
    assert (e == scripts(612000)).all()
    check.Guard.same_error(e, e.copy())
    for found in (None, 0 * e, 1.1 * e, -e, error_of(612001)):
        with pytest.raises(check.Mismatch):
            check.Guard.same_error(e, found)
