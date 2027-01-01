"""The runner of the first paper's next experiments: what it refuses, what it counts, and that no switch escapes the table (card 531). Nothing long is simulated."""
import json
import os
import re
import subprocess

import pytest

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


def opens(stage, codex=None, naveen=None, **more):
    go = dict(dict(codex='\n'.join(run.approval(stage, COMMIT)) + '\n' if codex is None else codex, naveen=naveen or SAYS[stage], commit=COMMIT, table='t'), **more)
    try:
        run.allowed({stage: go}, stage, COMMIT, 't')
    except run.Refused:
        return False
    return True


@pytest.mark.parametrize('stage, other', [('rehearsal', 'final'), ('final', 'rehearsal')])
def test_only_codexs_exact_approval_of_this_commit_is_a_go_ahead(stage, other):
    lines = run.approval(stage, COMMIT)
    fine = '\n'.join(lines)
    assert opens(stage) and opens(stage, fine)
    assert lines == ['VERDICT: APPROVED', table.SENTENCES[stage], 'Commit ' + COMMIT, "Signed: Codex (OpenAI), on Naveen's laptop"]
    for k in range(4):                                                     # a line less, a line twice, another line, a word more
        for wrong in (lines[:k] + lines[k + 1:], lines[:k + 1] + lines[k:], lines[:k] + ['Not this.'] + lines[k + 1:], lines[:k] + [lines[k] + ' Or not.'] + lines[k + 1:], lines[:k] + ['> ' + lines[k]] + lines[k + 1:], lines[:k] + ['The lock failed. Do not proceed.'] + lines[k:]):
            assert not opens(stage, '\n'.join(wrong)), wrong
    for wrong in ('', ' ', 5, lines, 'Not approved. The block would have been:\n' + fine, fine + '\nBut wait with it.', fine + '\n' + fine, '\n'.join(lines[::-1]), fine.upper(), '\n'.join(run.approval(other, COMMIT)), '\n'.join(run.approval(stage, 'f' * 40)),
                  fine.replace(COMMIT, COMMIT[:8]), fine.replace('APPROVED', 'NOT APPROVED', 1), fine.replace('Codex (OpenAI)', 'Claude (Anthropic)')):
        assert not opens(stage, wrong), wrong
    assert not opens(stage, commit='f' * 40) and not opens(stage, commit=None) and not opens(stage, table='u') and not opens(stage, table=None)
    for go in (None, {}, [], {stage: fine}, {stage: None}, {other: dict(codex=fine, naveen=SAYS[stage], commit=COMMIT, table='t')}):
        with pytest.raises(run.Refused):
            run.allowed(go, stage, COMMIT, 't')
    for commit, table_sum in ((None, 't'), ('', 't'), ('c', 't'), (COMMIT, None), (COMMIT, '')):       # a machine that cannot say what it runs
        with pytest.raises(run.Refused):
            run.allowed({stage: dict(codex='\n'.join(run.approval(stage, commit or '')), naveen=SAYS[stage], commit=commit, table=table_sum)}, stage, commit, table_sum)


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
    path, answer = str(tmp_path / 'paper1' / 'go-ahead.json'), tmp_path / 'answer.md'
    for text, words in (('Not approved.\n' + '\n'.join(run.approval('rehearsal', COMMIT)), SAYS['rehearsal']), ('\n'.join(run.approval('final', COMMIT)), SAYS['rehearsal']), ('\n'.join(run.approval('rehearsal', COMMIT)), 'Repair the lock')):
        answer.write_text(text)
        with pytest.raises(run.Refused):
            go_ahead.write('rehearsal', str(answer), words, COMMIT, 't', path)
        assert not os.path.exists(path)
    for stage in ('rehearsal', 'final'):
        answer.write_text('\n'.join(run.approval(stage, COMMIT)) + '\n')
        go_ahead.write(stage, str(answer), SAYS[stage], COMMIT, 't', path)
        go = json.load(open(path))
        run.allowed(go, stage, COMMIT, 't')
        assert ('final' in go) == (stage == 'final') and 'rehearsal' in go
    with pytest.raises(run.Refused):
        run.allowed(json.load(open(path)), 'final', 'f' * 40, 't')


@pytest.mark.parametrize('stage', ['rehearsal', 'final'])
def test_nothing_long_starts_today(stage, tmp_path):
    r = subprocess.run([run.sys.executable, '-m', 'tools.paper1.run', '--stage', stage, '--part', 'bib, usual', '--out', str(tmp_path)], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True, text=True)
    assert r.returncode == 2 and 'REFUSED' in r.stdout and not list(tmp_path.iterdir())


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


def test_the_hold_has_the_force_of_mesh_1_for_its_width_and_place():
    assert set(table.HOLD['top']) == set(table.HOLD['cuff']) == set(table.WIDTHS)
    assert (table.HOLD['top'][1.0], table.HOLD['cuff'][1.0]) == (pytest.approx(2.763, abs=1e-3), pytest.approx(1.884, abs=1e-3))      # joined/hold.csv, the numbers that Codex decided on


@pytest.mark.parametrize('letter, end, n, far, good', [
    ('S', 'cuff', 1, 0.08, True), ('S', 'top', 1, 0.08, False), ('S', 'cuff', 3, 0.14, False), ('C', 'cuff', 3, 0.08, True), ('C', 'cuff', 1, 0.08, False), ('C', 'top', 3, 0.08, False),
    ('P', 'top', 3, 0.085, True), ('M', 'top', 3, 0.085, True), ('M', 'cuff', 3, 0.09, False), ('Y', 'cuff', 3, 0.08, True), ('Y', 'top', 3, 0.08, False), ('Y', 'cuff', 1, 0.08, False), ('P', 'cuff', 3, 0.09, False), ('P', 'cuff', 1, 0.05, False), ('B', 'cuff', 1, 0.2, True), ('D', 'top', 3, 0.1, True), ('D', 'cuff', 3, 0.23, False), ('B', 'cuff', 2, 0.1, False)])
def test_what_each_method_can_take(letter, end, n, far, good):
    assert all(x[3] for x in check.reach_items(letter, end, n, far)) == good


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
            monkeypatch.setattr(beside.Beside, 'install', lambda s, masked: s.__dict__.update(looks=5) or s)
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


def test_a_cloud_machine_brings_all_three_files_back(tmp_path):
    """What the runner wrote, packed into one file of rows and unpacked again, is the same byte for byte."""
    import csv
    import json

    from tools.paper1 import cloud
    path = tmp_path / run.file_of('check', 'sleeve off, usual')
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, run.fields())
        w.writeheader()
        for k in range(3):
            w.writerow(dict({x: '' for x in run.fields()}, method='a|b=%d' % k, person=611002, raw=json.dumps({'a': 'x, "y"', 'b': k}), left_at_cm='0.0 -', checked=1))
    note = json.dumps([dict(stage='check', part='sleeve off, usual', starts=False, share=None, people='611002-611002', table='é')], indent=1)
    (tmp_path / (path.name + '.txt')).write_text(note)
    (tmp_path / (path.name[:-4] + '_read.jsonl')).write_text(''.join(json.dumps(dict(method='a|b=%d' % k, person=611002, cond='', items=[['x, "y"', 1.5, 1.5, True]])) + '\n' for k in range(3)))
    cloud.pack(str(path), str(tmp_path / 'one.csv'))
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
        for k in range(n):
            w.writerow(dict({x: '' for x in run.fields()}, method='m', person=k, checked=1, part='bib, usual', raw='{"a": "b, c"}'))
    with open(out[:-4] + '_read.jsonl', 'w') as f:
        f.writelines(json.dumps(dict(method='m', person=k, cond='', items=[['x', 1, 1, 1.0]])) + '\n' for k in range(n))
    return out, out[:-4] + '_read.jsonl'


def cut(path, n):
    with open(path, 'rb+') as f:
        f.truncate(max(0, len(f.read()) - n))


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
                                   lambda out, read: other(read)])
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
