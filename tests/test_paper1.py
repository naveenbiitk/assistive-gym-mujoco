"""The runner of the first paper's next experiments: what it refuses, what it counts, and that no switch escapes the table (card 531). Nothing long is simulated."""
import json
import os
import re
import subprocess

import pytest
from test_paper1_analysis import CRASH, NO_POSTURE, left_out, recorded
from test_paper1_analysis import row as made_up_row

from assistive_mujoco import closed
from tools.paper1 import beside, check, run, table

ROOT = run.ROOT


@pytest.mark.parametrize('people', ['500000', '500299-500300', '620000-620001', '619999-620000', '446000-446001', '446029-446030', '700000', '604059-604060', '604000-604040', '876000', '875999-876000', '876299-876300', '876100-876101', 'abc', None, '5-3'])
def test_people_that_a_check_refuses(people):
    with pytest.raises(run.Refused):
        run.people_for('check', people)


def test_people_that_it_takes():
    assert list(run.people_for('check', '604000-604001')) == [604000, 604001]
    assert (run.people_for('rehearsal', None)[0], len(run.people_for('rehearsal', None)), run.people_for('final', None)[0], len(run.people_for('final', None))) == (446000, 30, 876000, 300)
    for stage in table.BLOCKS:
        with pytest.raises(run.Refused):
            run.people_for(stage, '604000')


COMMIT = '0123456789abcdef0123456789abcdef01234567'
SAYS = {'rehearsal': 'Start the rehearsal', 'final': 'Start the final runs'}
READ = {'rehearsal': {'Clearance': '1' * 64}, 'final': {'Clearance': '1' * 64, 'Rehearsal': '2' * 64, 'Checks': '4' * 64, 'Frozen': '5' * 64}}      # what Codex has read, by its checksum


FROZEN = ''.join('%s  %s\n' % ('6' * 64, x) for x in ('allocation.json', 'plan_final.json', 'plan_repeats.json', 'repeats.txt', '/made/up/share_20of150.csv.refused'))


def approval(stage, commit=COMMIT):
    return run.approval(stage, commit, READ[stage])


def opens(stage, codex=None, naveen=None, **more):
    go = dict(dict(codex='\n'.join(approval(stage)) + '\n' if codex is None else codex, naveen=naveen or SAYS[stage], commit=COMMIT, table='t', evidence=READ[stage]), **more)
    try:
        run.allowed({stage: go}, stage, COMMIT, 't')
    except run.Refused:
        return False
    return True


@pytest.mark.parametrize('stage, other', [('rehearsal', 'final'), ('final', 'rehearsal')])
def test_only_codexs_exact_approval_of_this_commit_is_a_go_ahead(stage, other):
    lines = approval(stage)
    fine = '\n'.join(lines)
    assert opens(stage) and opens(stage, fine)
    assert lines == ['VERDICT: APPROVED', table.SENTENCES[stage], 'Commit ' + COMMIT, 'Clearance ' + '1' * 64, *['Rehearsal ' + '2' * 64, 'Checks ' + '4' * 64, 'Frozen ' + '5' * 64] * (stage == 'final'), "Signed: Codex (OpenAI), on Naveen's laptop"]
    for k in range(len(lines)):                                                     # a line less, a line twice, another line, a word more
        for wrong in (lines[:k] + lines[k + 1:], lines[:k + 1] + lines[k:], lines[:k] + ['Not this.'] + lines[k + 1:], lines[:k] + [lines[k] + ' Or not.'] + lines[k + 1:], lines[:k] + ['> ' + lines[k]] + lines[k + 1:], lines[:k] + ['The lock failed. Do not proceed.'] + lines[k:]):
            assert not opens(stage, '\n'.join(wrong)), wrong
    for wrong in ('', ' ', 5, lines, 'Not approved. The block would have been:\n' + fine, fine + '\nBut wait with it.', fine + '\n' + fine, '\n'.join(lines[::-1]), fine.upper(), '\n'.join(approval(other)), '\n'.join(approval(stage, 'f' * 40)), fine.replace('1' * 64, '3' * 64),
                  fine.replace(COMMIT, COMMIT[:8]), fine.replace('APPROVED', 'NOT APPROVED', 1), fine.replace('Codex (OpenAI)', 'Claude (Anthropic)')):
        assert not opens(stage, wrong), wrong
    for evidence in (None, {}, 'x', {'Clearance': '1' * 64, 'Rehearsal': '2' * 64} if stage == 'rehearsal' else {'Clearance': '1' * 64, 'Rehearsal': '2' * 64}, {k: x for k, x in READ['final'].items() if k != 'Frozen'}, dict(READ[stage], Clearance='3' * 64), dict(READ[stage], Clearance=None), dict(READ[stage], Clearance='1' * 63)):
        assert not opens(stage, evidence=evidence), evidence
    assert not opens(stage, commit='f' * 40) and not opens(stage, commit=None) and not opens(stage, table='u') and not opens(stage, table=None)
    for go in (None, {}, [], {stage: fine}, {stage: None}, {other: dict(codex=fine, naveen=SAYS[stage], commit=COMMIT, table='t', evidence=READ[stage])}):
        with pytest.raises(run.Refused):
            run.allowed(go, stage, COMMIT, 't')
    for commit, table_sum in ((None, 't'), ('', 't'), ('c', 't'), (COMMIT, None), (COMMIT, '')):       # a machine that cannot say what it runs
        with pytest.raises(run.Refused):
            run.allowed({stage: dict(codex='\n'.join(approval(stage, commit or '')), naveen=SAYS[stage], commit=commit, table=table_sum, evidence=READ[stage])}, stage, commit, table_sum)


@pytest.mark.parametrize('stage, other', [('rehearsal', 'final'), ('final', 'rehearsal')])
def test_only_naveens_exact_words_for_this_stage_are_a_go_ahead(stage, other):
    said = SAYS[stage]
    for words in (said, said.lower(), said + '.', 'Yes, ' + said.lower(), 'Yes. %s!' % said, '  %s \n' % said):
        assert opens(stage, naveen=words), words
    for words in (' ', 5, True, [said], {'answer': 'yes', 'words': said}, 'Yes', 'Go', 'Start', SAYS[other], 'Yes, ' + SAYS[other], said + '?', 'Not yet: ' + said, "Don't " + said.lower(), 'Do not ' + said.lower(), said + ' tomorrow', said + ', but only the bib', 'Yes, provided I approve the machines first. ' + said,
                  'Go back and fix the lock.', 'Yes, provided I approve the machines first.', 'Yes to the repair. Ask me again about starting.', 'No, do not start.', 'Repair the lock', said + ' ' + said, said.replace('Start', 'Restart'), said + '\nNo.'):
        assert not opens(stage, naveen=words), words


def test_the_go_ahead_is_written_from_codexs_own_file_and_only_if_it_opens(tmp_path):
    from tools.paper1 import go_ahead
    path, answer, clear, result, checks, frozen = str(tmp_path / 'paper1' / 'go-ahead.json'), *(tmp_path / (x + '.md') for x in ('answer', 'clearance', 'result', 'checks', 'frozen'))
    clear.write_text('Nobody has used the people 876000-876299.')
    result.write_text('# The first paper: the rehearsal. 600 runs of commit `%s`' % table.BEGUN[0])
    checks.write_text('. '.join(go_ahead.checked(COMMIT)))
    frozen.write_text(FROZEN)
    files = dict(Clearance=str(clear), Rehearsal=str(result), Checks=str(checks), Frozen=str(frozen))
    read = {k: check.sha(x) for k, x in files.items()}
    lines = lambda stage, **other: '\n'.join(run.approval(stage, COMMIT, dict(read, **other)))      # noqa: E731
    for text, words in (('Not approved.\n' + lines('rehearsal'), SAYS['rehearsal']), (lines('final'), SAYS['rehearsal']), (lines('rehearsal'), 'Repair the lock'), (lines('rehearsal', Clearance='3' * 64), SAYS['rehearsal'])):
        answer.write_text(text)
        with pytest.raises(run.Refused):
            go_ahead.write('rehearsal', str(answer), words, COMMIT, 't', path, files)
        assert not os.path.exists(path)
    for stage in ('rehearsal', 'final'):
        answer.write_text(lines(stage) + '\n')
        for some in ({}, dict(files, Clearance=str(result)), dict(files, Clearance=None)) + ((dict(files, Rehearsal=str(clear)), dict(files, Rehearsal=None), dict(files, Checks=str(result)), dict(files, Checks=None), dict(files, Frozen=str(checks)), dict(files, Frozen=None)) if stage == 'final' else ()):
            with pytest.raises(run.Refused):
                go_ahead.write(stage, str(answer), SAYS[stage], COMMIT, 't', path, some)
        go_ahead.write(stage, str(answer), SAYS[stage], COMMIT, 't', path, files)
        go = json.load(open(path))
        run.allowed(go, stage, COMMIT, 't')
        assert ('final' in go) == (stage == 'final') and 'rehearsal' in go
    with pytest.raises(run.Refused):
        run.allowed(json.load(open(path)), 'final', 'f' * 40, 't')
    clear.write_text('Nobody has used the people 876000-876299, or so I think.')      # another document than the one that Codex has read
    with pytest.raises(run.Refused):
        go_ahead.write('final', str(answer), SAYS['final'], COMMIT, 't', str(tmp_path / 'other.json'), files)


@pytest.mark.parametrize('wrong', [lambda text: text.replace(COMMIT, 'f' * 40), lambda text: text.replace(table.BEGUN[0], 'f' * 40), lambda text: text.replace('80 runs', '79 runs', 1), lambda text: text.replace('the same in every field', 'the same but for one field'), lambda text: ''])
def test_checks_of_another_commit_or_with_a_difference_are_no_evidence(tmp_path, wrong):
    from tools.paper1 import go_ahead
    texts = dict(Clearance='876000-876299', Rehearsal='the rehearsal: 600 runs, commit `%s`' % table.BEGUN[0], Checks='. '.join(go_ahead.checked(COMMIT)), Frozen=FROZEN)
    files = {k: str(tmp_path / k) for k in texts}
    for k, x in texts.items():
        (tmp_path / k).write_text(x)
    assert go_ahead.evidence('final', files, COMMIT) == {k: check.sha(x) for k, x in files.items()}
    (tmp_path / 'Checks').write_text(wrong(texts['Checks']))
    with pytest.raises(run.Refused, match='is not the Checks'):
        go_ahead.evidence('final', files, COMMIT)


@pytest.mark.parametrize('line', ['allocation.json', 'repeats.txt', '.csv.refused'])
def test_a_list_of_what_was_frozen_that_lacks_something_is_no_evidence(tmp_path, line):
    from tools.paper1 import go_ahead
    texts = dict(Clearance='876000-876299', Rehearsal='the rehearsal: 600 runs, commit `%s`' % table.BEGUN[0], Checks='. '.join(go_ahead.checked(COMMIT)), Frozen=''.join(x for x in FROZEN.splitlines(True) if line not in x))
    for k, x in texts.items():
        (tmp_path / k).write_text(x)
    with pytest.raises(run.Refused, match='is not the Frozen'):
        go_ahead.evidence('final', {k: str(tmp_path / k) for k in texts}, COMMIT)


def test_checks_that_changed_after_codex_has_read_them_open_nothing(tmp_path):
    from tools.paper1 import go_ahead
    texts = dict(Clearance='876000-876299', Rehearsal='the rehearsal: 600 runs, commit `%s`' % table.BEGUN[0], Checks='. '.join(go_ahead.checked(COMMIT)), Frozen=FROZEN)
    files, answer, path = {k: str(tmp_path / k) for k in texts}, tmp_path / 'answer', str(tmp_path / 'go.json')
    for k, x in texts.items():
        (tmp_path / k).write_text(x)
    answer.write_text('\n'.join(run.approval('final', COMMIT, {k: check.sha(x) for k, x in files.items()})))
    (tmp_path / 'Checks').write_text(texts['Checks'] + ' Made once more.')
    with pytest.raises(run.Refused, match='not exactly the approval'):
        go_ahead.write('final', str(answer), SAYS['final'], COMMIT, 't', path, files)
    assert not os.path.exists(path)
    (tmp_path / 'Checks').write_text(texts['Checks'])
    go_ahead.write('final', str(answer), SAYS['final'], COMMIT, 't', path, files)


@pytest.fixture
def nobody_simulates(monkeypatch):
    """Whoever gets as far as a simulation or its guard fails the test."""
    def reached(*a, **k):
        raise AssertionError('it came as far as the simulation')
    monkeypatch.setattr(run, 'guard', reached)
    monkeypatch.setattr(run, 'fresh', reached)
    monkeypatch.setattr(check, 'program', lambda *a: [])
    monkeypatch.setattr(closed, 'OPEN', set())


@pytest.mark.parametrize('stage', ['rehearsal', 'final'])
def test_nothing_long_starts_without_a_go_ahead(stage, tmp_path):
    """The command itself, outer and inner, in a home without a go-ahead file: what may stand on this computer does not count. In both nothing can simulate, whatever the lock does; the inner one has the part's own switches,
    so that it gets as far as the lock and is stopped by nothing else."""
    home = tmp_path / 'home'
    home.mkdir()
    (tmp_path / 'stub.py').write_text("""import sys
from tools.paper1 import check, run
run.fresh = run.guard = lambda *a: sys.exit('it came as far as the simulation')
check.program = lambda *a: []                                              # also while something is not committed
start = run.subprocess.run
run.subprocess.run = lambda args, **k: start([args[0], __file__, *args[args.index('tools.paper1.run') + 1:]], **k) if 'tools.paper1.run' in args else start(args, **k)
sys.exit(run.main())
""")
    order = [run.sys.executable, str(tmp_path / 'stub.py'), '--stage', stage, '--part', 'bib, usual', '--out', str(tmp_path / 'out')]
    outer = dict({k: v for k, v in os.environ.items() if k != 'PAPER1_INSIDE'}, PYTHONPATH=ROOT, HOME=str(home))
    for env in (outer, run.clean('bib, usual', outer)):
        r = subprocess.run(order, cwd=ROOT, env=env, capture_output=True, text=True)
        assert r.returncode == 2 and 'REFUSED: no go-ahead' in r.stdout and not (tmp_path / 'out').exists(), (r.stdout, r.stderr)
    go = home / table.GO_AHEAD.removeprefix('~/')                           # with an approval of this very commit the same commands come as far as the simulation: it was the lock that had stopped them
    go.parent.mkdir(parents=True)
    commit = check.git('rev-parse', 'HEAD')
    go.write_text(json.dumps({stage: dict(codex='\n'.join(run.approval(stage, commit, READ[stage])), naveen=SAYS[stage], commit=commit, table=check.sha(table.__file__), evidence=READ[stage])}))
    for env in (outer, run.clean('bib, usual', outer)):
        r = subprocess.run(order, cwd=ROOT, env=env, capture_output=True, text=True)
        assert r.returncode == 1 and 'it came as far as the simulation' in r.stderr, (r.stdout, r.stderr)


def made(stage):
    return dict(commit=COMMIT, machine='', body='', stage=stage)


def test_a_worker_asks_for_itself(nobody_simulates, monkeypatch, tmp_path):
    """Whoever starts it: a worker simulates a planned person only with the approval of that stage, and opens nobody else."""
    monkeypatch.setattr(table, 'GO_AHEAD', str(tmp_path / 'go.json'))
    job = lambda p: ('bib, usual', 'S', 'script, repaired', '', ('bib', p), made, True, False)      # noqa: E731
    with_stage = lambda p, stage: run.one((*job(p)[:5], made(stage), True, False))      # noqa: E731
    for p, stage in ((876000, 'final'), (446000, 'rehearsal'), (876000, 'rehearsal'), (612000, 'final')):
        with pytest.raises(run.Refused):
            with_stage(p, stage)
    for p in (876000, 620000, 500000, 446000):
        with pytest.raises(run.Refused):
            with_stage(p, 'check')
    assert not closed.OPEN
    go = {s: dict(codex='\n'.join(approval(s)), naveen=SAYS[s], commit=COMMIT, table=check.sha(table.__file__), evidence=READ[s]) for s in SAYS}
    (tmp_path / 'go.json').write_text(json.dumps({'rehearsal': go['rehearsal']}))
    with pytest.raises(run.Refused):
        with_stage(876000, 'final')
    for p, stage in ((446000, 'rehearsal'), (876007, 'final')):
        (tmp_path / 'go.json').write_text(json.dumps(go))
        with pytest.raises(AssertionError, match='as far as the simulation'):
            with_stage(p, stage)
        assert p in closed.OPEN and not closed.OPEN & set(range(876000, 876007))


def test_a_scene_that_asks_for_a_closed_person_stops_the_batch(monkeypatch):
    """The tasks write an error into the row. This one is no miss of a method."""
    from tools.skin_contact import run as skins
    monkeypatch.setattr(check, 'program', lambda *a: [])
    g = check.Guard('bib, usual')
    g.begin = lambda *a: None
    monkeypatch.setattr(run, 'guard', lambda *a: g)
    monkeypatch.setattr(skins, 'one', lambda job: dict(error='Closed: person 876000 is kept for a final test and closed', person=job[-1], good=0, good15=0, peak_n='', raw='{}'))
    assert 'closed' in run.one(('bib, usual', 'S', 'script, repaired', '', ('bib', '', '', 'script, repaired', 612001), dict(commit='', machine='', body=''), True, False))['stop']


def test_every_scene_refuses_the_closed_people(monkeypatch):
    """The three places where a person is drawn from a number. The refusal comes before anything is built."""
    from assistive_mujoco.envs.env import AssistiveMujocoEnv
    from tools.bib_place import scene as bib
    from tools.blanket_cover import scene as bed
    monkeypatch.setattr(closed, 'OPEN', set())
    for p in (500000, 500299, 620000, 620299, 876000, 876123, 876299):
        for draw in (lambda: AssistiveMujocoEnv.reset(object.__new__(AssistiveMujocoEnv), seed=p), lambda: bib.person(p), lambda: bed.person(p)):
            with pytest.raises(closed.Closed):
                draw()
    with monkeypatch.context() as m:                                       # who is opened can be drawn, and nobody else: with a made-up block over people who were used before, never with the plan's own
        m.setattr(closed, 'PEOPLE', ((612003, 612009),))
        m.setattr(closed, 'OPEN', {612005})
        assert bib.person(612005).seed == bed.person(612005).seed == 612005
        for p in (612003, 612004, 612006, 612009):
            with pytest.raises(closed.Closed):
                bib.person(p)
    for p in (499999, 500300, 619999, 620300, 875999, 876300, 612000):
        assert bib.person(p).seed == p
    closed.nobody(range(612000, 612010))
    with pytest.raises(closed.Closed):
        closed.nobody(range(875990, 876001))


def test_a_training_stops_at_a_closed_person_or_body(monkeypatch):
    """Found by Codex: with real sizes a training gives twelve people one body, and the body's number was never asked; and a refusal was taken for a person without a starting posture, so the training went on to the next one."""
    from tools.compare import rl, rl_off, sizes, sleeve
    for person, body in ((876003, None), (500302, 500296), (612000, 876001), (500296, 612000)):
        with pytest.raises(closed.Closed):
            sleeve.start('Jaco', 'nominal', person, body_of=body)
    monkeypatch.setattr(sizes, 'chosen', lambda: sizes.REAL)
    with pytest.raises(closed.Closed):
        sizes.scene('Jaco', 'nominal', 620000)
    monkeypatch.setattr(rl, 'real', lambda: True)
    env = object.__new__(rl.SleeveOn)
    env.__dict__.update(robot='Jaco', first=470000, number=30, n=1302, cond=None, env=None, way=None, forget=lambda: None)      # person 500302 with the body of 500296
    with pytest.raises(closed.Closed, match='500296'):
        env.reset()
    assert env.n == 1303
    monkeypatch.setattr(rl_off, 'real', lambda: True)
    off = object.__new__(rl_off.SleeveOff)
    off.__dict__.update(robot=rl_off.ROBOTS[0], kept=None)
    with pytest.raises(closed.Closed, match='876005'):
        off.make(876005)


def test_every_drawing_of_a_person_passes_the_lock():
    """A new place that draws a person from a number must ask as well. ``upstream_gym_env.py`` runs the old program in PyBullet, which draws other people from the same numbers."""
    found = {}
    for top in ('assistive_mujoco', 'tools'):
        for folder, _, names in os.walk(os.path.join(ROOT, top)):
            for name in names:
                if name.endswith('.py') and name != 'upstream_gym_env.py':
                    with open(os.path.join(folder, name), encoding='utf-8') as f:
                        text = f.read()
                    for k in re.findall(r'default_rng\(\[32[0-9], seed\]\)|super\(\).reset\(seed=seed\)', text):
                        found[os.path.relpath(os.path.join(folder, name), ROOT), k] = re.search(r'ask\(seed\)[^\n]*\n\s+(rng = np.random.)?' + re.escape(k), text) is not None
    assert found == {('assistive_mujoco/envs/env.py', 'super().reset(seed=seed)'): True, ('tools/bib_place/scene.py', 'default_rng([323, seed])'): True, ('tools/blanket_cover/scene.py', 'default_rng([321, seed])'): True}


@pytest.mark.parametrize('command', [['tools.compare.run', '--final'], ['tools.compare.run'], ['tools.paper1.run', '--stage', 'check', '--part', 'bib, usual', '--out', 'x']])
@pytest.mark.parametrize('people', ['876000-876001', '620000-620001', '500299-500300'])
def test_no_command_runs_a_closed_person(command, people, tmp_path):
    more = ['--part', 'bib, usual', '--plan', 'tools/compare/final_plan.json', '--out', str(tmp_path / 'x.csv')] if 'compare' in command[0] else []
    r = subprocess.run([run.sys.executable, '-m', *command, *more, '--people', people], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT, HOME=str(tmp_path)), capture_output=True, text=True)
    assert r.returncode and not list(tmp_path.glob('*.csv')), (r.stdout, r.stderr)


def test_the_runs_of_the_plan():
    n = {}
    for part in table.PARTS:
        task = table.split(part)[0]
        n[task] = n.get(task, 0) + len(run.planned(part, run.methods_for(part), range(300)))
    assert n == {'sleeve off': 4800, 'bib': 1200}


def test_every_switch_that_the_code_reads_is_in_the_table():
    """A new switch that nobody wrote down could change the paper's scene from the shell."""
    seen = set()
    for top in ('assistive_mujoco', 'tools'):
        for folder, _, names in os.walk(os.path.join(ROOT, top)):
            for name in names:
                if name.endswith('.py') and 'paper1' not in os.path.relpath(folder, ROOT):
                    with open(os.path.join(folder, name), encoding='utf-8') as f:
                        seen.update(re.findall(r"['\"](ASSISTIVE_[A-Z_]+)['\"]", f.read()))
    seen -= {k for k in seen if k.startswith('ASSISTIVE_UPSTREAM')}         # where the old program lies, for comparisons with it
    assert seen
    for part in table.PARTS:
        assert not seen - set(table.switches(part)), part


def test_the_shell_does_not_count():
    env = run.clean('sleeve off, usual', {'ASSISTIVE_FRICTION': 'old', 'ASSISTIVE_NEW': '1', 'FRICTION': 'cone=0', 'HOME': '/h'})
    assert env['ASSISTIVE_FRICTION'] == 'true' and env['HOME'] == '/h' and not {'ASSISTIVE_NEW', 'FRICTION'} & set(env)
    assert not check.environment('sleeve off, usual', env)
    assert [x[0] for x in check.environment('sleeve off, usual', dict(env, ASSISTIVE_NEW='1'))] == ['switch ASSISTIVE_NEW']


def test_every_network_of_the_plan_has_a_checksum_and_a_changed_file_is_seen(tmp_path):
    names = {check.network(m) for part in table.PARTS for m in run.methods_for(part)} - {''}
    assert names == set(table.FILES) and len(names) == 6
    f = tmp_path / 'net.npz'
    f.write_bytes(b'one')
    known = {str(f): check.sha(str(f))}
    assert not check.networks(['rl=%s|slow=0.03' % f], known)
    f.write_bytes(b'two')
    assert check.networks(['rl=%s|slow=0.03' % f], known)
    f.unlink()
    assert check.networks(['rl=%s|slow=0.03' % f], known)[0][2] == 'missing'


def row(method, start='a', error='', person='1', left_out=''):
    return dict(method=method, cond='', person=person, part='bib, usual', start_sum=start, model_sum='m' if start else '', error=error, start=left_out, impairment='')


def test_counting_and_starts():
    jobs = {(m, '', p): None for m in 'xyz' for p in '12'}
    rows = [row('x'), row('y', error='RuntimeError: stuck'), row('x', person='2')]
    numbers, missing = run.count(rows, jobs)
    assert numbers == (6, 2, 1, 3) and missing == [('y', '', '2'), ('z', '', '1'), ('z', '', '2')]
    assert not run.other_starts(rows)
    assert run.other_starts([*rows, row('z', start='b')])
    assert run.other_starts([row('x', left_out='no room to the chair'), row('y')])               # left out for one method and not for another
    assert not run.other_starts([row('x', left_out='no room to the chair'), row('y', left_out='no room to the chair')])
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


def test_what_waits_for_a_repair_goes_through_a_check_only(monkeypatch):
    items = [('grip: force at 1 mm, N', 3.75, 2.76, False), ('grip: points', 5, 3, False), ('step, s', 1, 1, True)]
    assert check.judge(items, False) == ([items[0], items[1]], [])
    assert table.WAITS == {} and check.judge(items, True) == ([items[0], items[1]], [])      # the grip is repaired and has its number: a wrong force stops a check too
    monkeypatch.setattr(table, 'WAITS', {'grip: force': 'made up'})
    assert check.judge(items, True) == ([items[1]], [items[0]])


def test_the_methods_are_the_ones_of_the_plan():
    """The same strings as in the final test (commit c6e5a36d); the policies without the force are the same networks, and the controller that gives way has card 463's numbers."""
    of = {part: {k: list(run.methods_for(part, k)) for k in table.METHODS[table.split(part)]} for part in table.PARTS}
    assert of['bib, usual'] == of['bib, real'] == dict(S=['script, repaired'], C=['follows'])
    for body, script, name in (('usual', 'script|slow=0.03', 'sleeve_off_ppo'), ('real', 'script, thick bodies|slow=0.03|ends=(4.0,0.5,1)|soft=10', 'sleeve_off_repaired_body_ppo')):
        P = ['rl=tools/compare/policies/%s%d.npz|slow=0.03' % (name, k) for k in range(3)]
        assert of['sleeve off, ' + body] == dict(S=[script], P=P, M=[m + '@no force' for m in P], Y=['gives way, both skins|slow=0.03'])
        jobs = run.planned('sleeve off, ' + body, run.methods_for('sleeve off, ' + body), [612000])
        assert len(jobs) == 8 and [jobs[m + '@no force', '', '612000'] == jobs[m, '', '612000'] for m in P] == [True] * 3      # the simulation is asked for the same run; the runner masks
        assert [check.network(m) for m in of['sleeve off, ' + body]['M']] == [check.network(m) for m in P]
    from tools.classic.numbers import numbers
    from tools.compare.others import split
    from tools.sleeve_off.run import way_of
    way = way_of(split('sleeve off', of['sleeve off, real']['S'][0])[2])
    assert way['ends'] == (4.0, 0.5, 1) and way['soft'] == 10 and way['slow'] == 0.03 and way['wrong'] == 0.02 and way['heel'] and way['grips'] == 0.05
    simple, change, text = split('sleeve off', table.YIELDS)
    assert (simple, text) == ('gives way', '') and {k: numbers('sleeve off', simple, change)[k] for k in table.YIELDING} == table.YIELDING


def test_the_four_questions_are_the_plan_s():
    assert [q[1:] for q in table.QUESTIONS] == [('bib, real', 'C', 'S', 'good'), ('sleeve off, usual', 'P', 'S', 'good_30'), ('sleeve off, usual', 'P', 'M', 'good'), ('sleeve off, usual', 'S', 'Y', 'good')]
    assert table.DEADLINE == 300 and table.CREDIBLE == 20 and table.LIMITS == (10.0, 15.0) and (876000, 876299) in table.LOCKED


def test_what_naveen_decided_on_28_december_is_on():
    assert table.HEALTHY is table.IDEAL_HAND is table.RING_OVER_THE_SHOULDER is True and table.OPEN == ()
    for p in table.PARTS:
        assert (table.switches(p)['ASSISTIVE_ARM'], table.healthy(p)) == (('healthy=1', True) if p.startswith('sleeve') else ('', False))
        assert table.switches(p)['ASSISTIVE_RINGS'] == ('end' if p.startswith('sleeve off') else None)


@pytest.mark.parametrize('kind', ['none', 'limits', 'weakness', 'tremor'])
def test_nobody_with_an_impairment_runs_in_a_sleeve_task(monkeypatch, kind):
    from types import SimpleNamespace
    monkeypatch.setattr(check, 'impairment', lambda _: (kind, 0.5))
    for part in (p for p in table.PARTS if p.startswith('sleeve')):
        assert (check.judge(check.person_items(part, 611001, SimpleNamespace(impairment='none')), True)[0] == []) == (kind == 'none')
        assert check.judge(check.person_items(part, 611001, SimpleNamespace(impairment='tremor')), True)[0]


def test_only_the_ideal_hand_dresses():
    g = check.Guard('sleeve off, usual')
    assert check.judge(g.dresser_items(), True)[0]
    g.dressed = True
    assert not check.judge(g.dresser_items(), True)[0] and not check.Guard('bib, usual').dresser_items()


def gives_way(monkeypatch, v=None, method='gives way', slow=None, reach=None, skips=False, cut=None, moves=False, turned=False, away=False, misses=False, other=False, program=None):
    """What the guard says to a run of the controller that gives way: the real ``pull_off`` on a made-up arm and a hand that is where it should be. ``cut``: the program of the checks that stops, after so many steps; ``moves``: the
    person's forearm turns while the hand comes near; ``turned``: the controller goes by another direction than the person has; ``away``: the sleeve is 20 cm further when the hand closes; ``misses``, ``other``: the hand takes nothing, or
    three other points, although it is near. ``program``: one of second.py, which hangs itself around the whole removal."""
    from types import SimpleNamespace

    import numpy as np

    from tools.classic import hands, sleeves
    g = check.Guard('sleeve off, usual')
    g.letter, g.items, g.later = 'Y', [], []
    points = np.zeros((24, 3))
    points[16:] = [(0.05 * np.sin(k * np.pi / 4), 0.5, 1 + 0.05 * np.cos(k * np.pi / 4)) for k in range(8)]      # the cuff; its highest point is number 16
    for name in ('pull_off', 'Arm', 'ArmHand', 'pull_on_hand', 'Lines'):
        monkeypatch.setattr(sleeves, name, getattr(sleeves, name))           # put back after the test, whatever the guard hangs in
    monkeypatch.setattr(sleeves.Lines, 'action', sleeves.Lines.action)
    monkeypatch.setattr(hands, 'damped', lambda u, act, J, slow: act)
    monkeypatch.setattr(sleeves, 'Arm', lambda u, person, fixed: SimpleNamespace(now=lambda: (np.array([0, 0, 1.0]), np.array([0, 0.3, 1.0]), np.array([0, 0.6, 1.0]) + turned * np.array([0.3, 0, 0]), np.array([0, 0.7, 1.0])), wrong=None))
    monkeypatch.setattr(sleeves, 'pull_on_hand', lambda *a: np.zeros(3))

    class Hand:
        def __init__(self, u, room=None, wrong=None, slow_=None):
            self.slow, self.x = slow_ if slow is None else slow, np.zeros(3)

        def at(self):
            return self.x.copy()

        def toward(self, goal):
            self.x = np.array(goal, float)
            return hands.damped(None, np.zeros(7), None, self.slow) if not skips else np.zeros(7)
    monkeypatch.setattr(sleeves, 'ArmHand', Hand)
    if reach:
        Lines = sleeves.Lines
        monkeypatch.setattr(sleeves, 'Lines', lambda hand, speed, soft: Lines(hand, reach if speed == 0.12 else speed, soft))
        sleeves.Lines.action = Lines.action

    def hold(some, gripper):                                                # as Guard.hold, without a compiled model
        g.grips += not misses
        g.items += g.fingers(sleeve, [k + 1 for k in some] if other else some, gripper) if not misses else []
    sleeve = SimpleNamespace(points=lambda edge, up: (0, 16), positions=lambda: points, N_AROUND=8, grab_eq=list(range(24)), release=lambda: None, hold=hold)
    body = {1: np.array([0, 0.3, 1.0]), 2: np.array([0, 0.6, 1.0])}
    u = g.u = SimpleNamespace(sleeve=sleeve, sim=SimpleNamespace(data=SimpleNamespace(xpos=body)), elbow_id=1, wrist_id=2, robot_base_frame=lambda: (np.array([1.0, 0, 0]),))
    g.person, done = 612000, []

    def go(action):
        done.append(action)
        if len(done) == 10:
            body[2] = body[2] + moves * np.array([0.2, 0, 0])
            points[:, 1] -= 0.2 * away
        if len(done) == cut:
            raise check.Cut
    if not reach:
        g.watch_the_one_that_gives_way()
    else:                                                                   # the guard looks into the class itself, whatever stands in its place
        real = sleeves.Lines
        sleeves.Lines = Lines
        g.watch_the_one_that_gives_way()
        sleeves.Lines = real
    from tools.sleeve_off import run as off
    monkeypatch.setattr(off, 'undress', lambda u, t, go: sleeves.pull_off(u, t, go, 612000, dict(table.YIELDING, **(v or {})), method))
    monkeypatch.setattr(off, 'episode', lambda: off.undress(u, SimpleNamespace(), go))
    if program:
        for name in ('install', 'row'):
            monkeypatch.setattr(beside.Beside, name, getattr(beside.Beside, name))      # put back after the test
        program('Y')
    try:
        g.came_to = off.episode(), len(done)
        assert not cut
    except check.Cut:
        assert len(done) == cut
    bad = check.judge(g.items, False)[0]
    if bad:
        raise check.Mismatch(check.said(bad))
    return g


def test_the_controller_that_gives_way_is_watched_in_what_it_does(monkeypatch):
    with monkeypatch.context() as m:
        g = gives_way(m)
        names = [x[0] for x in g.items]
        assert all(x[3] for x in g.items) and names == [*check.OF_ITS_FINGERS, *check.GAVE] and names[-1].startswith('gives way: orders of the pull')
        assert len(g.gives['ways']) == 2 and [w['steps'] == w['slowed'] > 10 for w in g.gives['ways']] == [True, True]
        assert sum(w['steps'] for w in g.gives['ways']) > table.DEADLINE


def test_a_person_who_moves_or_a_cuff_that_is_out_of_reach_is_no_fault_of_the_controller(monkeypatch):
    """It looks at the forearm once, before it comes near (found by Codex: the guard took the direction at the grip). And it closes its fingers on nothing when nothing is within 5 cm."""
    with monkeypatch.context() as m:
        assert gives_way(m, moves=True).grips == 1
    with monkeypatch.context() as m:
        g = gives_way(m, away=True)
        assert g.grips == 0 and [x[0] for x in g.items] == [*check.GAVE] and g.gives['near'][0] > 0.05 and g.gives['near'][1] is False


def test_the_program_that_stops_leaves_the_guards_record_of_the_controller_that_gives_way(monkeypatch):
    """Found by Codex: the stop at step 300 jumped over the guard's record, so the runner refused the row. The stop has a check of its own: exactly 300 steps, every order through the slow-down rule."""
    with monkeypatch.context() as m:
        g = gives_way(m, cut=table.DEADLINE)
        assert [x[0] for x in g.items] == [*check.OF_ITS_FINGERS, *check.GAVE] and sum(w['steps'] for w in g.gives['ways']) == table.DEADLINE
    for more in (dict(cut=299), dict(cut=301), dict(cut=20), dict(cut=300, skips=True), dict(cut=300, slow=0.05), dict(cut=300, v=dict(speed=0.02)), dict(cut=300, misses=True)):
        with monkeypatch.context() as m, pytest.raises(check.Mismatch):
            gives_way(m, **more)
    from tools.paper1 import second
    with monkeypatch.context() as m:
        g = gives_way(m, program=second.stops)                              # the program of the checks itself: the removal ends there, and nothing of it is an error
        assert g.came_to == (0.0, table.DEADLINE) and [x[0] for x in g.items] == [*check.OF_ITS_FINGERS, *check.GAVE]
    with monkeypatch.context() as m:
        assert gives_way(m, program=second.no_note).came_to[1] > table.DEADLINE


@pytest.mark.parametrize('new', [dict(v=dict(speed=0.02)), dict(v=dict(stiff=61.0)), dict(v=dict(slow=0.1)), dict(v=dict(dead=0.0)), dict(v=dict(damper=0.02)), dict(v=dict(steps=300.0)), dict(v=dict(high=0.5)), dict(v=dict(over=0.1)), dict(method='follows'), dict(slow=0.05), dict(slow=0.0),
                                 dict(reach=0.25), dict(skips=True), dict(turned=True), dict(misses=True), dict(other=True)])
def test_another_controller_than_the_plans_stops_the_batch(monkeypatch, new):
    """Its numbers, the reach's speed, and a slow-down rule with another number or one that no order goes through."""
    with monkeypatch.context() as m, pytest.raises(check.Mismatch, match='gives way'):
        gives_way(m, **new)


@pytest.mark.parametrize('points, lift, good', [((7, 0, 1), 0.0, (True, True)), ((0, 1, 2), 0.0, (False, True)), ((6, 0, 2), 0.0, (False, True)), ((0,), 0.0, (False, True)), ((7, 0, 1), 0.049, (True, True)), ((7, 0, 1), 0.051, (True, False))])
def test_its_fingers_take_the_nearest_point_of_the_cuff_and_only_within_5_cm(monkeypatch, points, lift, good):
    from types import SimpleNamespace

    import numpy as np

    from tools.classic import sleeves
    monkeypatch.setattr(sleeves, 'error_of', lambda person: np.zeros(3))
    n, angle = 8, 2 * np.pi * np.arange(8) / 8
    P = np.concatenate([np.stack([0.05 * np.cos(angle), np.full(n, 0.1 * k), 0.05 * np.sin(angle)], axis=1) for k in range(3)])
    g = check.Guard('sleeve off, usual')
    g.person, g.u = 612000, SimpleNamespace(elbow_id=0, wrist_id=1, sim=SimpleNamespace(data=SimpleNamespace(xpos=np.array([[0, 0, 0.0], [0, 0.3, 0]]))))
    g.gives = dict(along=g.forearm())
    hand = P[16] + [lift, 0, 0] + [0, 0, 0.07] + np.array([0, 0.04, 0])      # 7 cm above and 4 cm further along than the first point of the cuff
    assert tuple(x[3] for x in g.fingers(SimpleNamespace(positions=lambda: P, N_AROUND=n), [16 + k for k in points], hand)) == good


@pytest.mark.parametrize('stage', ['rehearsal', 'final'])
def test_shares_are_whole_people_and_together_everybody(stage):
    people = run.people_for(stage, None)
    for n in (1, 2, 3, 5, 7):
        some = [run.share_of(people, '%d/%d' % (k, n)) for k in range(1, n + 1)]
        assert [p for x in some for p in x] == list(people) and max(map(len, some)) - min(map(len, some)) <= 1
    for wrong in ('0/5', '6/5', '2', '1/9999', '-1/5'):
        with pytest.raises(run.Refused):
            run.share_of(people, wrong)


def test_the_share_reaches_the_process_that_runs_the_part(monkeypatch):
    from types import SimpleNamespace
    seen = []
    monkeypatch.delenv('PAPER1_INSIDE', raising=False)
    monkeypatch.setattr(run.subprocess, 'run', lambda args, **k: seen.append(args) or SimpleNamespace(returncode=0))
    monkeypatch.setattr(run.sys, 'argv', ['run', '--stage', 'final', '--part', 'bib, usual', '--share', '2/5', '--out', 'x'])
    assert run.main() == 0 and seen[0][seen[0].index('--share') + 1] == '2/5'


def test_shares_are_joined_or_refused():
    import copy

    from tools.paper1 import join
    part, people = 'sleeve off, usual', range(446030, 446036)
    jobs = run.planned(part, run.methods_for(part), people)

    def file(k, machine):
        mine = run.share_of(people, '%d/2' % k)
        note = dict({x: 'same' for x in run.SAME}, commit='c', machine=machine, people='%d-%d' % (mine[0], mine[-1]), share='%d/2' % k)
        return 'file%d' % k, [note], [dict(method=m, cond=place, person=p, part=part, start_sum='a' + p + place, model_sum='m', start='', impairment='', error='', commit='c', machine=machine) for m, place, p in jobs if int(p) in mine]
    good = [file(1, 'x'), file(2, 'y')]
    assert [run.key_of(r) for r in join.joined(good, jobs)] == list(jobs) == [run.key_of(r) for r in join.joined(good[::-1], jobs)]

    def spoilt(change):
        some = copy.deepcopy(good)
        change(some)
        return some
    other = [(lambda s: s[1][2].pop(), 'missing'), (lambda s: s.pop(), 'missing'), (lambda s: s.append(s[0]), 'twice'), (lambda s: s[1][2].append(s[1][2][0]), 'twice'), (lambda s: s[1][1].clear(), 'no note'),
             (lambda s: s[1][2][0].update(commit='d'), 'another commit'), (lambda s: s[0][2].append(s[1][2].pop()), 'machine'), (lambda s: s[1][2][0].update(start_sum='b'), 'starts'),
             *((lambda s, k=k: s[1][1][0].update({k: 'other'}), 'another ' + k) for k in ('commit', 'table', 'mujoco', 'numpy', 'methods', 'files', 'switches', 'stage', 'starts'))]
    for change, said in other:
        with pytest.raises(run.Refused, match=said):
            join.joined(spoilt(change), jobs)


OWN, THIRD = ('b' * 40, check.sha(table.__file__)), ('c' * 40, check.sha(table.__file__))


PEOPLE = range(446030, 446042)


def final_runs(folder, part='sleeve off, usual', stage='final'):
    """Made-up final runs of 12 people in three shares, in their folders, and their allocation. Share 2/3 had stopped: 446034 and 446036 were finished, 446035 was under way and 446037 had not begun; both are made again, as shares of their own."""
    shares = [('1/3', table.BEGUN, PEOPLE[:4], PEOPLE[:4]), ('2/3', table.BEGUN, PEOPLE[4:8], (446034, 446036)), ('3/3', table.BEGUN, PEOPLE[8:], PEOPLE[8:]), ('6/12', OWN, [446035], [446035]), ('8/12', OWN, [446037], [446037])]
    if part.startswith('bib'):
        shares = [(s, v, x, x) for s, v, x, _ in shares[:3]]
    out = {}
    for share, (commit, table_sum), theirs, counted in shares:
        note = dict({x: 'same' for x in run.SAME}, part=part, stage=stage, commit=commit, table=table_sum, machine='m' + share[0] * (share[0] in '13'), people='%d-%d' % (theirs[0], theirs[-1]), share=share)
        rows = [dict(method=m, cond=place, person=p, part=part, letter=run.methods_for(part)[m], start_sum='a' + p + place, model_sum='m', start='', impairment='', error='', commit=commit, machine=note['machine']) for m, place, p in run.planned(part, run.methods_for(part), theirs)]
        if share == '2/3' and not part.startswith('bib'):
            rows = [r for r in rows if r['person'] in ('446034', '446036')] + [r for r in rows if r['person'] == '446035'][:3]
        out[share] = dict(folder=str(folder / share.replace('/', 'of')), part=part, share=share, commit=commit, table=table_sum, people=list(counted), notes=[note], rows=rows)
    return out


def lay_down(folder, shares, stage='final'):
    """The runner's files, and the allocation."""
    import csv
    for x in shares.values():
        os.makedirs(x['folder'])
        path = os.path.join(x['folder'], run.file_of(stage, x['part'], share=x.get('file_share', x['share'])))
        items = [recorded(dict({k: '' for k in run.fields()}, **r)) for r in x['rows']]
        with open(path, 'w', newline='') as f:
            w = csv.DictWriter(f, run.fields(), extrasaction='ignore')
            w.writeheader()
            w.writerows(items)
        with open(path + '.txt', 'w') as f:
            json.dump(x['notes'], f)
        with open(path[:-4] + '_read.jsonl', 'w') as f:
            f.writelines(json.dumps(dict(method=r['method'], person=int(r['person']), cond=r['cond'], items=[[i[0], 1, x['share'], 1.0] for i in r['_items']])) + '\n' for r in items)
    (folder / 'allocation.json').write_text(json.dumps(dict(folders=[{k: v for k, v in x.items() if k not in ('notes', 'rows', 'file_share')} for x in shares.values() if not x.get('unknown')])))


@pytest.fixture
def join_it(tmp_path, monkeypatch, capsys):
    """Joins what a change has left of the made-up runs: (exit code, what it said, where)."""
    from tools.paper1 import join
    monkeypatch.setattr(run, 'people_for', lambda *a: PEOPLE)
    monkeypatch.setattr(check, 'git', lambda *a: OWN[0])

    def ask(change=lambda shares: None, part='sleeve off, usual', stage='final', by_folders=False):
        shares = final_runs(tmp_path, part, stage)
        change(shares)
        lay_down(tmp_path, shares, stage)
        where = [x['folder'] for x in shares.values()] if by_folders else ['--allocation', str(tmp_path / 'allocation.json')]
        monkeypatch.setattr('sys.argv', ['join', '--stage', stage, '--part', part, '--out', str(tmp_path / 'all'), *where])
        code = join.main()
        assert (tmp_path / 'all').exists() == (code == 0)
        return code, capsys.readouterr().out, tmp_path / 'all' / run.file_of(stage, part)
    return ask


def test_this_program_has_a_go_ahead_of_its_own():
    assert table.GO_AHEAD.endswith('/go-ahead-limit.json')                  # the programs of table.BEGUN read go-ahead.json again for every run


def test_which_versions_count():
    assert OWN[1] != table.BEGUN[1] and len(table.BEGUN[0]) == 40
    for part in table.PARTS:
        assert run.versions('final', part, OWN[0]) == ([table.BEGUN, OWN] if part.startswith('sleeve off') else [table.BEGUN])
        assert run.versions('rehearsal', part, OWN[0]) == run.versions('check', part, OWN[0]) == [OWN]


@pytest.mark.parametrize('new_first', [False, True])
def test_the_final_runs_are_joined_person_by_person_as_the_allocation_says(join_it, new_first):
    from tools.compare import plan

    def order(shares):
        for k in reversed(list(shares)) if new_first else ():
            shares[k] = shares.pop(k)
    code, said, path = join_it(order)
    assert code == 0, said
    rows, notes = plan.rows_of(path), json.load(open(str(path) + '.txt'))
    assert [run.key_of(r) for r in rows] == list(run.planned('sleeve off, usual', run.methods_for('sleeve off, usual'), PEOPLE))
    assert {r['person']: r['commit'] for r in rows} == {str(p): (OWN if p in (446035, 446037) else table.BEGUN)[0] for p in PEOPLE}
    assert sorted(p for n in notes for p in n['counts']) == list(PEOPLE)
    records = [json.loads(x) for x in open(str(path)[:-4] + '_read.jsonl')]
    assert [(x['method'], str(x['person'])) for x in records] == [(r['method'], r['person']) for r in rows]
    assert {(x['person'], x['items'][0][2]) for x in records} == {*((p, '1/3') for p in PEOPLE[:4]), (446034, '2/3'), (446035, '6/12'), (446036, '2/3'), (446037, '8/12'), *((p, '3/3') for p in PEOPLE[8:])}      # of a run that lies there twice the record of the copy that counts


def fragments(s):
    """One share in two folders, each with its own version; no row is missing or twice, and the allocation names both."""
    s['more'] = dict(s['3/3'], folder=s['3/3']['folder'] + '_b', commit=OWN[0], table=OWN[1], people=[], notes=[dict(s['3/3']['notes'][0], commit=OWN[0], table=OWN[1])], rows=[dict(r, commit=OWN[0]) for r in s['3/3']['rows'][5:]])
    del s['3/3']['rows'][5:]


def two_files(s):
    """The two halves of a share, by the same version and machine, in one folder."""
    half = s['1/3']['rows'][20:]
    del s['1/3']['rows'][20:]
    s['more'] = dict(s['1/3'], folder=s['1/3']['folder'] + '/x', rows=half)


def smaller_shares(s):
    """Two smaller shares of two versions lie where the planned one should be."""
    whole = s['1/3']
    for k, version in ((1, table.BEGUN), (2, OWN)):
        mine = [str(p) for p in run.share_of(PEOPLE, '%d/6' % k)]
        note = dict(whole['notes'][0], commit=version[0], table=version[1], share='%d/6' % k, people=mine[0] + '-' + mine[-1])
        s['small%d' % k] = dict(whole, folder=whole['folder'] + ('_b' if k > 1 else ''), file_share='%d/6' % k, unknown=True, notes=[note], rows=[dict(r, commit=version[0]) for r in whole['rows'] if r['person'] in mine])
    del s['1/3']


def one_row(s, share='1/3', **new):
    s[share]['rows'][0].update(new)


@pytest.mark.parametrize('change, said', [
    (fragments, 'rows missing'), (lambda s: s['2/3'].update(people=[446034, 446035, 446036]), 'for everybody, once'), (lambda s: s['8/12'].update(people=[]), 'for everybody, once'), (lambda s: s.pop('8/12'), 'for everybody, once'),
    (lambda s: (s['6/12'].update(people=[]), s['2/3'].update(people=[446034, 446035, 446036])), 'rows missing'),
    (lambda s: (s['6/12'].update(people=[446037]), s['8/12'].update(people=[446035])), 'other people than can count'), (lambda s: s['1/3'].update(commit=THIRD[0], table=THIRD[1]), 'another version'), (lambda s: s['1/3'].update(table=OWN[1]), 'another version'),
    (lambda s: s['1/3'].update(commit=OWN[0], table=OWN[1]), 'made with another commit, table'), (lambda s: s['6/12'].update(commit=table.BEGUN[0], table=table.BEGUN[1]), 'made with another commit, table'),
    (lambda s: s['6/12']['notes'][0].update(commit=THIRD[0]), 'made with another commit'), (lambda s: s['6/12']['notes'][0].update(numpy='other'), 'another numpy'), (lambda s: s['6/12']['notes'].append(dict(s['6/12']['notes'][0], commit=table.BEGUN[0], table=table.BEGUN[1])), 'made with another commit, table'),
    (lambda s: s['1/3']['notes'].append(dict(s['1/3']['notes'][0], machine='other')), 'more than one machine'), (lambda s: s['1/3']['notes'][0].update(share='1/4'), 'another share'),
    (lambda s: one_row(s, commit=OWN[0]), 'another commit or machine than its note'), (lambda s: one_row(s, machine='other'), 'another commit or machine than its note'), (lambda s: one_row(s, '2/3', commit=OWN[0]), 'another commit or machine than its note'), (lambda s: one_row(s, person='446039'), 'not planned there'),
    (lambda s: s['2/3']['rows'].pop(0), '1 rows missing'), (lambda s: s['6/12']['rows'].pop(0), '1 rows missing'), (lambda s: s['1/3'].update(file_share='1/4'), 'its own share alone'), (lambda s: one_row(s, '6/12', start_sum='other'), 'starts that differ')])
def test_anything_else_than_the_allocation_is_refused(join_it, change, said):
    code, text, _ = join_it(change)
    assert code == 3 and said in text, text


def test_two_parts_of_a_share_or_smaller_ones_do_not_pass_for_it(join_it, tmp_path):
    """Found by Codex: no row is missing or twice, and nothing but the folder shows it."""
    shares = final_runs(tmp_path)
    smaller_shares(shares)
    allocation = [{k: v for k, v in x.items() if k not in ('notes', 'rows')} for x in final_runs(tmp_path).values()]
    lay_down(tmp_path, shares)
    (tmp_path / 'allocation.json').write_text(json.dumps(dict(folders=allocation)))
    from tools.paper1 import join
    with pytest.raises(run.Refused, match='its own share alone'):
        join.allotted(str(tmp_path / 'allocation.json'), 'sleeve off, usual', OWN[0])
    import shutil
    shutil.move(shares['small2']['folder'], tmp_path / 'aside')
    os.rename(os.path.join(shares['small1']['folder'], run.file_of('final', 'sleeve off, usual', share='1/6')), os.path.join(shares['small1']['folder'], run.file_of('final', 'sleeve off, usual', share='1/3')))
    assert join.allotted(str(tmp_path / 'allocation.json'), 'sleeve off, usual', OWN[0])      # alone it is taken; its rows are then missing
    shutil.copy(tmp_path / 'aside' / run.file_of('final', 'sleeve off, usual', share='2/6'), shares['small1']['folder'])
    with pytest.raises(run.Refused, match='its own share alone'):
        join.allotted(str(tmp_path / 'allocation.json'), 'sleeve off, usual', OWN[0])


def test_no_bib_of_two_versions_is_joined(join_it):
    code, text, _ = join_it(part='bib, real')
    assert code == 0, text


def test_a_bib_of_the_repaired_program_is_refused(join_it):
    code, text, _ = join_it(lambda s: (s['1/3'].update(commit=OWN[0], table=OWN[1]), s['1/3']['notes'][0].update(commit=OWN[0], table=OWN[1]), [r.update(commit=OWN[0]) for r in s['1/3']['rows']]), part='bib, real')
    assert code == 3 and 'another version' in text


@pytest.mark.parametrize('stage, by_folders', [('final', True), ('rehearsal', False)])
def test_only_the_final_runs_go_by_an_allocation(join_it, stage, by_folders):
    code, text, _ = join_it(stage=stage, by_folders=by_folders)
    assert code == 3 and 'by their allocation' in text


def test_the_rehearsal_has_one_version(join_it):
    code, text, _ = join_it(stage='rehearsal', by_folders=True)
    assert code == 3 and 'made with another commit, table' in text


def test_the_hold_has_the_force_of_mesh_1_for_its_width_and_place():
    assert set(table.HOLD['top']) == set(table.HOLD['cuff']) == set(table.WIDTHS)
    assert (table.HOLD['top'][1.0], table.HOLD['cuff'][1.0]) == (pytest.approx(2.763, abs=1e-3), pytest.approx(1.884, abs=1e-3))      # joined/hold.csv, the numbers that Codex decided on


@pytest.mark.parametrize('letter, end, n, far, good', [
    ('S', 'cuff', 1, 0.08, True), ('S', 'top', 1, 0.08, False), ('S', 'top', 3, 0.12, True), ('S', 'top', 3, 0.1201, False), ('S', 'cuff', 3, 0.14, True), ('S', 'cuff', 1, 0.16, True), ('S', 'cuff', 1, 0.1601, False), ('S', 'cuff', 3, 0.1377, True), ('S', 'cuff', 3, 0.16, True), ('S', 'cuff', 3, 0.1601, False), ('C', 'cuff', 3, 0.16, True), ('C', 'cuff', 3, 0.1601, False), ('Y', 'cuff', 3, 0.16, True), ('Y', 'cuff', 3, 0.1601, False), ('C', 'cuff', 3, 0.08, True), ('C', 'cuff', 1, 0.08, False), ('C', 'top', 3, 0.08, False),
    ('P', 'top', 3, 0.085, True), ('P', 'top', 3, 0.0851, False), ('M', 'top', 3, 0.085, True), ('M', 'top', 3, 0.0851, False), ('M', 'cuff', 3, 0.09, False), ('Y', 'cuff', 3, 0.08, True), ('Y', 'top', 3, 0.08, False), ('Y', 'cuff', 1, 0.08, False), ('P', 'cuff', 3, 0.09, False), ('P', 'cuff', 1, 0.05, False), ('B', 'cuff', 1, 0.2, True), ('D', 'top', 3, 0.1, True), ('D', 'cuff', 3, 0.23, False), ('B', 'cuff', 2, 0.1, False)])
def test_what_each_method_can_take(letter, end, n, far, good):
    assert all(x[3] for x in check.reach_items(letter, end, n, far)) == good


@pytest.mark.parametrize('letter', 'SCY')
def test_the_fingers_reach_as_far_as_the_forearm_lets_them(letter):
    """The hand is 7 cm above and 4 cm along the forearm from the place between its fingers, and these close on what is within 5 cm of it. Every slope of the forearm is allowed, and nothing that no slope gives."""
    import numpy as np
    far = [np.linalg.norm([0.04 * np.cos(a), 0.07 + 0.04 * np.sin(a)]) + 0.05 for a in np.radians(range(-90, 91))]
    assert all(check.reach_items(letter, 'cuff', 3, x)[1][3] for x in far) and table.REACH[letter]['far'] == pytest.approx(max(far))
    assert far[90] == pytest.approx(0.1306, abs=1e-4)                       # a level forearm: what f3530c6c allowed for all of them


@pytest.mark.parametrize('end, slope, more, good', [('cuff', 0, 0.05, True), ('cuff', 75, 0.0286, True), ('cuff', 75, 0.05, True), ('cuff', 90, 0.05, True), ('cuff', 90, 0.0505, False), ('top', 0, 0.05, True), ('top', 0, 0.0505, False)])
def test_the_guard_itself_lets_the_script_take_what_it_can_reach(monkeypatch, end, slope, more, good):
    """The real ``Guard.hold``, asked about a made-up sleeve on a forearm that rises by ``slope`` degrees: the hand is where the script puts it, and the middle point lies ``more`` below the place between its fingers. 131 mm, where the first
    commit of the final runs stopped, lies between: nobody who was used before is known to come there, so this is where that distance is tried."""
    from types import SimpleNamespace

    import numpy as np
    n, up = 12, np.radians(slope)
    points, hand = np.zeros((3 * n, 3)), np.array([0, 0.04 * np.cos(up) * (end == 'cuff'), 0.07 + 0.04 * np.sin(up) * (end == 'cuff')])
    held = [1, 0, n - 1] if end == 'top' else [2 * n + 1, 2 * n, 3 * n - 1]
    points[held[1]] = -more * hand / np.linalg.norm(hand)
    monkeypatch.setattr(check, 'grip_items', lambda *a: [('grip: points', 9, 9, True), ('grip: mass', 1, 1, True), ('grip: force', 1, 1, True), ('grip: weakest', 1, 1, True)])
    monkeypatch.setattr(check, 'fits', lambda *a: 1.0)
    body = SimpleNamespace(body=lambda name: SimpleNamespace(id=0))
    sleeve = SimpleNamespace(N_AROUND=n, positions=lambda: points, n=lambda x: x, sim=SimpleNamespace(model=body, data=None))
    g = check.Guard('sleeve off, usual')
    g.letter, far = 'S', np.linalg.norm(points[held[1]] - hand)
    if good:
        g.hold(sleeve, held, hand)
        assert g.how == ['%s, 3 of 9 points, 1 N, %.0f mm' % (end, 1000 * far)] and [x[3] for x in g.items if 'how far' in x[0]] == [True]
        assert slope < 75 or far > 0.137                                    # it was refused before; 0.1377 m is what stopped the share
    else:
        with pytest.raises(check.Mismatch, match='how far from the hand'):
            g.hold(sleeve, held, hand)


@pytest.mark.parametrize('apart, held', [(0.0, True), (0.03, True), (0.04999, True), (0.0501, False)])
@pytest.mark.parametrize('side', [(0, 0, 1), (1, 0, 0), (0.6, -0.48, 0.64)])
def test_the_script_takes_the_cuff_from_the_side_from_12_cm_at_most(side, apart, held):
    """The guard allows 16 cm at the cuff and cannot tell a grip from the side from the other one. The sleeve's own ``within`` and ``hold`` do it, as ``round_the_elbow`` calls them: 7 cm beside the hand, fingers of 5 cm. (``push_down`` is the
    same from above.)"""
    import inspect
    from types import SimpleNamespace

    import numpy as np

    from tools.compare import others
    from tools.sleeve_off import grip, run as off
    above, reach = inspect.signature(off.undress).parameters['above'].default, off.way_of(others.OFF)['grips']
    assert (above, reach) == (0.07, 0.05) and inspect.getsource(off.round_the_elbow).count('u.sleeve.within(points, ee() - above * side, grips)') == 1
    n, side, hand = 12, np.array(side, float), np.array([0.3, -0.2, 0.9])
    P = np.full((3 * n, 3), 5.0)
    P[2 * n + 4] = hand - (above + apart) * side                            # straight beyond the place between the fingers: the farthest it can take
    sleeve = grip.TwoGripSleeve.__new__(grip.TwoGripSleeve)
    sleeve.N_AROUND, sleeve.vertices, sleeve.held, sleeve.hand2, sleeve.grab_eq, sleeve.from_hand = n, P, [0], 0, {k: k for k in range(3 * n)}, None
    sleeve.positions, sleeve._weigh = lambda: P, lambda *a: None
    sleeve.sim = SimpleNamespace(data=SimpleNamespace(mocap_pos=np.zeros((1, 3)), eq_active=np.zeros(3 * n, bool)), model=SimpleNamespace(eq_data=np.ones((3 * n, 11))))
    sleeve.hold(sleeve.within([2 * n + 3, 2 * n + 4, 2 * n + 5], hand - above * side, reach), hand)
    assert sleeve.sim.data.eq_active.sum() == 3 * held and (sleeve.from_hand is not None) == held
    assert not held or np.linalg.norm(sleeve.from_hand) == pytest.approx(above + apart) and np.linalg.norm(sleeve.from_hand) <= 0.12 + 1e-9


@pytest.mark.parametrize('held, now, end, why', [((0.03, 0.015), (0.03, 0.015, 0.015), (0.03, 0.015), ''), ((0.0299, 0.2), (0.1, 0.1, 0.1), (0.1, 0.1), 'no room to the chair'), ((0.1, 0.1), (0.1, 0.1, 0.0149), (0.1, 0.1), 'no room to the trunk'),
                                                 ((0.1, 0.1), (0.02, 0.01, 0.1), (0.1, 0.1), 'no room to the chair, no room to the trunk')])
def test_a_start_with_too_little_room_runs_with_no_method(monkeypatch, held, now, end, why):
    from types import SimpleNamespace

    from tools.sleeve_off import room
    from tools.tuned_script import run as script
    monkeypatch.setattr(script, 'arm_radius', lambda _: 0.04321)
    u = SimpleNamespace(asked_move=None, gender='female')
    monkeypatch.setattr(room, 'Gaps', lambda _: SimpleNamespace(at=lambda move: end if move else held, now=lambda: now))
    monkeypatch.setattr(check, 'impairment', lambda _: ('limits', 0.5))
    for m, letter in run.methods_for('sleeve off, usual').items():
        g = check.Guard('sleeve off, usual')
        g.start = 'a'
        g.measure(u)
        assert g.why == why and g.ill == 'limits 0.5'
        if not why:
            assert g.enough() is None
            continue
        with pytest.raises(check.LeftOut):
            g.enough()

        def one(job):
            g.enough()
        g.begin = lambda *a: None
        monkeypatch.setattr(run, 'guard', lambda *a: g)
        monkeypatch.setattr(check, 'program', lambda *a: [])
        from tools.compare import run as command
        monkeypatch.setattr(command, 'one', one)
        r = run.one(('sleeve off, usual', letter, m, '', ('sleeve off', 'Jaco', 'bent', m, 611001), dict(commit='', machine='', body=''), True, False))['row']
        assert (r['good_30'], r['good15_30'], r['steps_30']) == (0, 0, '')
        assert (r['good'], r['good15'], r['start'], r['error'], r['arm_mm'], r['gender']) == (0, 0, why, '', 43.2, 'female')


def test_the_early_check_of_a_job(tmp_path):
    """No rows, a run that stands still, an old log, and a row with an error are seen; a run that moves counts, and a file of a share is read. Two methods of one person are two runs."""
    import csv
    import json

    from tools.paper1 import pace
    part, log, p = 'sleeve off, real', tmp_path / 'log', pace.Pace()
    need = lambda n=1, commit=None, now=130.0: pace.early(str(tmp_path), str(log), [(part, n)], commit, now)               # noqa: E731
    assert need()
    p.of, p.steps = 0.00125, 100
    more = lambda method, before, then, now: log.write_text((log.read_text() if log.exists() else '') + p.line(part, 612001, '', method, 0.0, before, then, now) + '\n')      # noqa: E731
    more('S x', 0, 0.0, 60.0)
    assert not need() and need(2) and need(now=60.0 + pace.FRESH + 1)
    more('C|slow=0.03', 0, 0.0, 60.0)
    assert not need(2)
    more('S x', 100, 60.0, 120.0)                                       # it stands still; the other method of this person goes on
    assert not need() and need(2)
    row = dict(part=part, method='C|slow=0.03', cond='bent', person=612001, error='', checked=43, start_sum='a')
    for more, fine in (({}, True), (dict(error='SimulationUnstable'), False), (dict(checked=0), False)):
        with open(tmp_path / 'check_sleeve_off_real_share1of2.csv', 'w', newline='') as f:
            w = csv.DictWriter(f, row)
            w.writeheader()
            w.writerow({**row, **more})
        (tmp_path / 'check_sleeve_off_real_share1of2.csv.txt').write_text(json.dumps([dict(commit='abc', mujoco='4.2.0')]))
        assert bool(need(commit='abc')) != fine and need(2, commit='abc')      # its own old line does not count beside its row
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


@pytest.mark.parametrize('grips, good, never', [(0, (0, 0), 'would have counted'), (1, (1, 1), ''), (2, (1, 1), '')])
def test_a_sleeve_that_the_hand_never_held_is_not_taken_off(monkeypatch, grips, good, never):
    """Codex's second check, 28 December: a valid start, no grip, no ring left and 4 N counted as a success. The same for every method."""
    from tools.compare import run as command
    from tools.firm_contacts import through
    monkeypatch.setattr(check, 'program', lambda *a: [])
    monkeypatch.setattr(through, 'one', lambda job: command.one(job) and dict(through='', left_at_cm=''))
    for part in ('sleeve off, usual', 'sleeve off, real'):
        for m, letter in run.methods_for(part).items():
            g = check.Guard(part)
            g.begin = lambda *a: None
            monkeypatch.setattr(beside.Beside, 'install', lambda s, masked, n=5 * (letter in 'PM'): s.__dict__.update(looks=n, steps=200) or s)
            g.items = [('gives way: orders of the pull that went through the slow-down rule', 1, 1, True)] * (letter == 'Y')
            g.start, g.own_seen, g.grips, g.shared, g.prep = 'a', True, grips, 1, dict(prep_n=9.5, prep_parts='hang=9.50 on=3.00', prep_last_n=3.0, placed=2)
            monkeypatch.setattr(run, 'guard', lambda *a: g)
            monkeypatch.setattr(command, 'one', lambda job: dict(good=1, good15=1, peak_n=4.0, cloth_n=4.0, error='', start='', person=job[-1], crossed=0, raw=json.dumps(dict(off_steps=200, rings_left=0, off_n=4.0))))
            r = run.one((part, letter, m, '', ('sleeve off', 'Jaco', 'bent', m, 612001), dict(commit='', machine='', body=''), True, False))['row']
            assert (r['good_30'], r['good15_30'], r['grips_30'], r['steps_30']) == (*good, grips, 200)
            assert ((r['good'], r['good15']), r['never_held'], r['grips'], r['prep_n'], r['placed']) == (good, never, grips, 9.5, 2), m


def test_who_is_left_out_keeps_what_was_measured(monkeypatch):
    """The press of the preparation and the arm's size stand in the row of a person whom no method runs with."""
    from tools.compare import run as command
    monkeypatch.setattr(check, 'program', lambda *a: [])
    g = check.Guard('sleeve off, usual')
    g.begin = lambda *a: None
    g.person, g.start, g.body_of, g.why = 446030, 'a', dict(gender='male', arm_mm=67.8), 'pressed over 10 N'
    g.prep = dict(prep_n=13.06, prep_parts='hang=2.00 on=13.06', prep_last_n=13.06, placed=2, start_mm='40.0 20.0 20.0', rings_end=9)
    monkeypatch.setattr(run, 'guard', lambda *a: g)
    monkeypatch.setattr(command, 'one', lambda job: g.enough())
    r = run.one(('sleeve off, usual', 'S', 'x', '', ('sleeve off', 'Jaco', 'bent', 'x', 446030), dict(commit='', machine='', body=''), True, False))['row']
    assert (r['good'], r['good15'], r['start'], r['prep_n'], r['prep_parts'], r['arm_mm'], r['gender']) == (0, 0, 'pressed over 10 N', 13.06, 'hang=2.00 on=13.06', 67.8, 'male')
    raw = check.json.loads(r['raw'])
    assert raw['start_mm'] == '40.0 20.0 20.0' and raw['rings_end'] == 9 and not r['never_held']


@pytest.mark.parametrize('stage', ['check', 'rehearsal', 'final'])
def test_a_cloud_machine_brings_all_three_files_back(tmp_path, stage):
    """What the runner wrote, packed into one file of rows and unpacked again, is the same byte for byte. On the way the rows of a rehearsal and of the final runs cannot be read by looking: Grok puts them on a public branch."""
    import csv
    import json

    from tools.paper1 import cloud
    path = tmp_path / run.file_of('check', 'sleeve off, usual')
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, run.fields())
        w.writeheader()
        rows = [dict({x: '' for x in run.fields()}, method='a|b=%d' % k, person=611002, raw=json.dumps({'a': 'x, "y"', 'b': k}), left_at_cm='0.0 -', part='sleeve off, usual', letter='S', start_sum='s', grips=1) for k in range(3)]
        items = [recorded(r).pop('_items') for r in rows]
        items[0][0][1] = 'é, "y"'
        w.writerows(rows)
    note = json.dumps([dict(stage=stage, part='sleeve off, usual', starts=False, share=None, people='611002-611002', table='é')], indent=1)
    (tmp_path / (path.name + '.txt')).write_text(note)
    (tmp_path / (path.name[:-4] + '_read.jsonl')).write_text(''.join(json.dumps(dict(method='a|b=%d' % k, person=611002, cond='', items=items[k])) + '\n' for k in range(3)))
    cloud.pack(str(path), str(tmp_path / 'one.csv'))
    sent = (tmp_path / 'one.csv').read_text()
    assert len(sent.splitlines()) >= 4 and ('a|b=1' in sent and 'peak_n' in sent) == (stage == 'check') and (stage == 'check' or sent.splitlines()[0] == cloud.COVERED and len(sent.splitlines()) == 4)
    out = cloud.unpack(str(tmp_path / 'one.csv'), str(tmp_path / 'back'))
    for end in ('.csv', '.csv.txt', '_read.jsonl'):
        assert open(out[:-4] + end, 'rb').read() == open(str(path)[:-4] + end, 'rb').read(), end
    with pytest.raises(run.Refused):
        cloud.unpack(str(tmp_path / 'one.csv'), str(tmp_path / 'back'))


def begun(folder, n=4):
    """A file of rows as the runner leaves it, with a settings record for every row."""
    import csv
    import json
    out = str(folder / 'x.csv')
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, run.fields())
        w.writeheader()
        rows = [dict({x: '' for x in run.fields()}, method='m', person=k, part='bib, usual', letter='S', start_sum='s', raw='{"a": "b, c"}') for k in range(n)]
        items = [recorded(r).pop('_items') for r in rows]
        w.writerows(rows)
    with open(out[:-4] + '_read.jsonl', 'w') as f:
        f.writelines(json.dumps(dict(method='m', person=k, cond='', items=items[k])) + '\n' for k in range(n))
    return out, out[:-4] + '_read.jsonl'


def cut(path, n):
    with open(path, 'rb+') as f:
        f.truncate(max(0, len(f.read()) - n))


def shorter(path):
    """A record that is whole as a line, without one of its settings or without all."""
    with open(path) as f:
        lines = [json.loads(x) for x in f]
    lines[1]['items'] = lines[1]['items'][:-1] if path.endswith('_read.jsonl') else []
    with open(path, 'w') as f:
        f.writelines(json.dumps(x) + '\n' for x in lines)


def other(path):
    with open(path) as f:
        text = f.read()
    with open(path, 'w') as f:
        f.write(text.replace('"person": 2', '"person": 7'))


def test_a_batch_that_was_cut_off_goes_on_without_losing_or_repeating_a_row(tmp_path):
    out, read = begun(tmp_path)
    assert len(run.recovered(out)) == 4
    whole = open(out, 'rb').read(), open(read, 'rb').read()
    cut(out, 5)                                                             # the power went while the last row was written: its record is there, the row is not
    assert [r['person'] for r in run.recovered(out)] == ['0', '1', '2'] and len(run.records(out, run.recovered(out))) == 3
    assert whole[0].startswith(open(out, 'rb').read()) and whole[1].startswith(open(read, 'rb').read())
    with open(read, 'a') as f:
        f.write('{"method": "m", "per')                                     # ... or while a record was written
    assert len(run.recovered(out)) == 3 and open(read).read().endswith('\n')


@pytest.mark.parametrize('spoil', [lambda out, read: cut(read, 5), lambda out, read: os.remove(read), lambda out, read: open(read, 'a').write('{}\n{}\n'), lambda out, read: open(out, 'a').write(open(out).read().splitlines()[-1] + '\n'),
                                   lambda out, read: other(read), lambda out, read: shorter(read)])
def test_rows_and_records_that_do_not_fit_are_refused_and_left_as_they_are(tmp_path, spoil):
    out, read = begun(tmp_path)
    spoil(out, read)
    before = [open(p, 'rb').read() if os.path.exists(p) else None for p in (out, read)]
    with pytest.raises(run.Refused):
        run.recovered(out)
    assert before == [open(p, 'rb').read() if os.path.exists(p) else None for p in (out, read)]


def test_a_share_counts_as_here_only_when_it_is_whole(tmp_path, monkeypatch):
    import csv
    import json

    from tools.paper1 import cloud
    part, share, folder = 'bib, usual', '2/2', tmp_path / 'share'
    monkeypatch.setattr(run, 'records', lambda path, rows, strict: rows)    # looked at above
    jobs = run.planned(part, run.methods_for(part), [446031])
    name = run.file_of('check', part, share=share)

    def write(rows=lambda x: x, **note):
        folder.mkdir(exist_ok=True)
        with open(folder / name, 'w', newline='') as f:
            w = csv.DictWriter(f, run.fields())
            w.writeheader()
            w.writerows(rows([dict({x: '' for x in run.fields()}, part=part, method=m, person=p, commit='c', machine='one') for m, _, p in jobs]))
        (folder / (name + '.txt')).write_text(json.dumps([dict(dict(stage='check', part=part, share=share, commit='c', table=check.sha(table.__file__), people='446031-446031', machine='one'), **note)]))
        (folder / (name[:-4] + '_read.jsonl')).write_text('')
    ask = lambda: cloud.whole(str(folder), 'check', part, share, 'c', '446030-446031')      # noqa: E731
    with pytest.raises(run.Refused):
        ask()                                                               # not there
    folder.mkdir()
    with pytest.raises(run.Refused):
        ask()                                                               # empty: found by Codex, it counted as here
    write()
    assert ask() == len(jobs)
    for spoilt in (dict(rows=lambda x: x[:-1]), dict(rows=lambda x: x + x[:1]), dict(rows=lambda x: [dict(x[0], commit='d'), *x[1:]]), dict(share='1/2'), dict(commit='d'), dict(table='t'), dict(people='446030-446030')):
        write(**spoilt)
        with pytest.raises(run.Refused):
            ask()
    write()
    (folder / (name[:-4] + '_read.jsonl')).unlink()
    with pytest.raises(run.Refused):
        ask()


@pytest.mark.parametrize('stage', ['final', 'rehearsal', 'check'])
def test_a_share_is_whole_by_this_program_on_one_machine(tmp_path, monkeypatch, stage):
    """Also in the final runs, where the rows of two versions count: what a cloud machine makes now is this program's (found by Codex)."""
    import csv

    from tools.paper1 import cloud
    monkeypatch.setattr(run, 'records', lambda path, rows, strict: rows)
    monkeypatch.setattr(run, 'people_for', lambda *a: range(446030, 446032))
    part = 'sleeve off, usual'

    def ask(notes, row=None, machines='one', here='one'):
        folder = tmp_path / str(len(os.listdir(tmp_path)))
        folder.mkdir()
        name, jobs = run.file_of(stage, part, share='2/2'), run.planned(part, run.methods_for(part), [446031])
        with open(folder / name, 'w', newline='') as f:
            w = csv.DictWriter(f, run.fields())
            w.writeheader()
            w.writerows(dict({x: '' for x in run.fields()}, part=part, method=m, person=p, commit=row or notes[0][0], machine=here) for m, _, p in jobs)
        (folder / (name + '.txt')).write_text(json.dumps([dict(stage=stage, part=part, share='2/2', commit=c, table=t, people='446031-446031', machine=x) for (c, t), x in zip(notes, [machines] * len(notes) if isinstance(machines, str) else machines)]))
        (folder / (name[:-4] + '_read.jsonl')).write_text('')
        return cloud.whole(str(folder), stage, part, '2/2', OWN[0]) == len(jobs)
    assert ask([OWN]) and ask([OWN] * 2)
    for wrong in (dict(notes=[table.BEGUN]), dict(notes=[THIRD]), dict(notes=[OWN, table.BEGUN]), dict(notes=[table.BEGUN, OWN]), dict(notes=[(OWN[0], table.BEGUN[1])]), dict(notes=[OWN], row=table.BEGUN[0]), dict(notes=[OWN] * 2, machines=('one', 'other')), dict(notes=[OWN] * 2, machines=('other', 'one')), dict(notes=[OWN], here='other')):
        with pytest.raises(run.Refused):
            ask(**wrong)


def test_a_cloud_machine_runs_the_plans_people_and_needs_the_go_ahead(tmp_path, monkeypatch):
    from tools.paper1 import cloud
    order = cloud.command('rehearsal', 'bib, usual', '446000-446029', 4, 'x', '2/5')
    assert '--people' not in order and order[order.index('--share') + 1] == '2/5' and '611002' in cloud.command('check', 'bib, usual', '611002', 4, 'x')
    for people in ('446000-446009', '620000-620299', '611002-611002'):
        with pytest.raises(run.Refused):
            cloud.command('rehearsal', 'bib, usual', people, 4, 'x')
    monkeypatch.setattr(table, 'GO_AHEAD', str(tmp_path / 'data' / 'go-ahead.json'))
    cloud.put_go_ahead({})
    assert run.go_ahead() is None
    cloud.put_go_ahead({cloud.SENT: '{"rehearsal": {"naveen": "no"}}'})
    with pytest.raises(run.Refused):
        run.allowed(run.go_ahead(), 'rehearsal', 'c', 't')                 # it is only carried there; the runner decides
    with pytest.raises(run.Refused):
        cloud.put_go_ahead({cloud.SENT: '{}'})


@pytest.mark.parametrize('stage', ['rehearsal', 'final'])
def test_a_log_of_planned_runs_says_nothing_of_what_came_out(stage):
    of = lambda stage, **k: run.said_of(dict(dict(person=1, cond='bent', method='m', error='', good=1, good15=1, peak_n=4.2, start_sum='a'), **k), stage)      # noqa: E731
    assert of(stage) == of(stage, good=0, good15=0, peak_n=33.0, error='RuntimeError: unstable') == '1 bent m: done'
    assert of('check') != of('check', good=0)


def whole_log(monkeypatch, capsys, folder, stage, answer):
    """Everything that the runner prints for a planned share, with made-up runs in place of the simulation. ``answer(make, letter, person)``: the whole row of this run, from ``make(finished, peak force)``, or why it stopped."""
    from types import SimpleNamespace

    from tools.paper1 import analysis
    monkeypatch.setattr(run, 'allowed', lambda *a: None)
    for name in ('environment', 'program', 'rules', 'networks'):
        monkeypatch.setattr(check, name, lambda *a: [])

    def made_up(work, workers):
        for part, letter, method, place, job, note, *_ in work:
            r = answer(lambda good=True, peak=5.0: dict(made_up_row(part, method, letter, place, job[-1], good, peak, job), commit=note['commit'], machine=note['machine']), letter, job[-1])      # noqa: B023
            yield dict(stop=r) if isinstance(r, str) else dict(row={k: r[k] for k in run.fields()}, items=r['_items'])
    monkeypatch.setattr(run, 'fresh', made_up)
    monkeypatch.setattr(run.time, 'strftime', lambda *a: 'now')
    with analysis.switched('sleeve off, usual'):                            # as ``clean`` hands them to the inner command
        code = run.inside(SimpleNamespace(part='sleeve off, usual', stage=stage, methods=None, people=None, share='1/10', starts=False, out=str(folder), workers=1))
    return code, capsys.readouterr().out


@pytest.mark.parametrize('stage', ['rehearsal', 'final'])
def test_the_whole_log_of_planned_runs_says_nothing_of_what_came_out(tmp_path, monkeypatch, capsys, stage):
    """Every line from the first to the last, whether all runs are good, all miss or crash, or the batch stops for a reason that names an outcome."""
    good = lambda make, letter, person: make()                               # noqa: E731

    def bad(make, letter, person):
        """One person has no starting posture, one is left out; the rest fails, and one method crashes each time."""
        r = make(False, 77.7)
        if person % 3 == 0:
            r.update(NO_POSTURE)
        elif person % 3 == 1:
            left_out(r, prep=13)
        elif letter == 'M':
            r.update(CRASH, error='SimulationUnstable: 77.7 N', steps_done=40, force_looks=40, peak_n=77.7)
        return recorded(r)
    first, second_ = whole_log(monkeypatch, capsys, tmp_path / 'a', stage, good), whole_log(monkeypatch, capsys, tmp_path / 'b', stage, bad)
    assert first == second_ and first[0] == 0 and first[1].count(': done') == 8 * (3 if stage == 'rehearsal' else 30)
    told = 'sleeve off, usual, person 7, script: scored good with 77.7 N'
    code, log = whole_log(monkeypatch, capsys, tmp_path / 'c', stage, lambda make, letter, person: told if letter == 'Y' else make())
    assert code == 3 and 'STOPPED: the reason may name an outcome' in log and '77.7' not in log and 'scored' not in log
    import base64
    assert base64.b64decode(log.split('covered: ')[1].split()[0]).decode() == told      # who repairs it can read it


def test_a_batch_whose_starts_differed_does_not_go_on(tmp_path, monkeypatch, capsys):
    """Found by Codex: it stopped, and the same command then went on behind the rows that did not fit."""
    differ = lambda make, letter, person: dict(make(), start_sum='b' if letter == 'P' else 'a')      # noqa: E731
    code, log = whole_log(monkeypatch, capsys, tmp_path / 'a', 'rehearsal', differ)
    assert code == 3 and 'STARTS DIFFER' in log
    with pytest.raises(run.Refused, match='did not begin from the same state'):
        whole_log(monkeypatch, capsys, tmp_path / 'a', 'rehearsal', lambda make, *_: make())


def test_a_run_that_contradicts_itself_stops_the_batch_at_once_and_covered(tmp_path, monkeypatch, capsys):
    """And it is not written down: what stands in the file has passed what the analysis asks of it."""
    code, log = whole_log(monkeypatch, capsys, tmp_path / 'a', 'rehearsal', lambda make, letter, person: dict(make(), peak_n=77.7) if letter == 'Y' else make())
    assert code == 3 and 'the reason may name an outcome' in log and '77.7' not in log
    with open(tmp_path / 'a' / run.file_of('rehearsal', 'sleeve off, usual', share='1/10')) as f:
        assert '77.7' not in f.read()


@pytest.mark.parametrize('key, value', [('commit', 'f' * 40), ('machine', 'two'), ('model_sum', ''), ('start_sum', ''), ('good', '0'), ('checked', '40'), ('grips', '0'), ('steps_30', '')])
def test_a_batch_goes_on_only_from_rows_that_could_stay(tmp_path, monkeypatch, capsys, key, value):
    """Found by Codex: an empty checksum and a row of another machine were taken over when the batch went on."""
    import csv
    good = lambda make, *_: make()                                           # noqa: E731
    assert whole_log(monkeypatch, capsys, tmp_path, 'rehearsal', good)[0] == 0
    assert whole_log(monkeypatch, capsys, tmp_path, 'rehearsal', lambda *_: 'nothing is left to run')[0] == 0
    path = tmp_path / run.file_of('rehearsal', 'sleeve off, usual', share='1/10')
    with open(path) as f:
        rows = list(csv.DictReader(f))
    rows[3][key] = value
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, run.fields())
        w.writeheader()
        w.writerows(rows)
    with pytest.raises(run.Refused, match='cannot stay|whole list|same state'):
        whole_log(monkeypatch, capsys, tmp_path, 'rehearsal', good)


@pytest.mark.parametrize('error, steps', [('InitialPoseError: no posture', 0), ('SimulationUnstable: x', 40)])
@pytest.mark.parametrize('said', ['was not on', ''])
def test_a_run_that_ended_with_an_error_leaves_nobody_out(monkeypatch, error, steps, said):
    """Found by Codex: on US sizes a robot without a starting posture was written down twice, as an error and as a start that is not the plan's. It is a miss; only ``LeftOut`` leaves out."""
    from tools.compare import run as command
    from tools.firm_contacts import through
    monkeypatch.setattr(check, 'program', lambda *a: [])
    monkeypatch.setattr(through, 'one', lambda job: command.one(job) and dict(through='', left_at_cm=''))
    for m, letter in run.methods_for('sleeve off, real').items():
        g = check.Guard('sleeve off, real')
        g.begin = lambda *a: None
        monkeypatch.setattr(beside.Beside, 'install', lambda s, masked, n=steps * (letter in 'PM'): s.__dict__.update(looks=n, steps=steps) or s)
        monkeypatch.setattr(run, 'guard', lambda *a: g)
        monkeypatch.setattr(command, 'one', lambda job: dict(good=0, good15=0, peak_n='', error=error, start=said, person=job[-1], raw='{}'))
        r = run.one(('sleeve off, real', letter, m, '', ('sleeve off', 'Jaco', 'bent', m, 612001), dict(commit='', machine='', body=''), True, False))['row']
        assert (r['start'], r['error'], r['good'], r['good15'], r['good_30'], r['good15_30'], r['steps_done'] or 0) == ('', error, 0, 0, 0, 0, steps)
