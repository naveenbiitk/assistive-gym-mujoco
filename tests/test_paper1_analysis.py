"""The paper's analysis on made-up rows: it finds what was put in, and refuses everything that is not the whole test."""
import csv
import json
import os

import pytest

from tools.paper1 import analysis, check, run, table

STAGE, COMMIT = 'rehearsal', 'a' * 40


def row(part, method, letter, place, person, good, peak, job):
    """One made-up run whose raw measurements say what its verdict says."""
    task = table.split(part)[0]
    raw = dict(cover_min=0.95, target_min=0.95, face_max=0, neck_n=0, head_max=0, head_after=0, robot_person_n=0, robots_n=0, robot_chair_n=0, robot_bed_n=0, cloth_n=peak, rings_left=0, off_n=peak, magnet=2)
    if not good:
        raw.update(cover_min=0.5, target_min=0.5, rings_left=4)
    r = dict.fromkeys(run.fields(), '')
    robot, cond = job[:2] if task == 'sleeve on' else job[1:3] if task == 'sleeve off' else ('', place or 'as it comes')
    r.update(part=part, task=task, method=method, letter=letter, robot=robot, cond=cond, arm_mm=50 if task.startswith('sleeve') else '', prep_n=3 if task == 'sleeve off' else '', person=person, error='', start='', up=0.8 if good else 0.1, peak_n=peak, grips=1 if task == 'sleeve off' else '', crossed=0 if task.startswith('sleeve') else '',
             raw=json.dumps(raw), good=int(good and peak <= 10), good15=int(good and peak <= 15), commit=COMMIT, machine='one')
    return r


def batch(folder, answer, change=lambda part, rows: rows, note=lambda part, n: n):
    """All ten joined files. ``answer(part, letter, person)``: (finished, peak force)."""
    for part in table.PARTS:
        rows = [row(part, m, run.methods_for(part)[m], place, p, *answer(part, run.methods_for(part)[m], int(p)), job) for (m, place, p), job in run.planned(part, run.methods_for(part), run.people_for(STAGE, None)).items()]
        path = os.path.join(folder, run.file_of(STAGE, part))
        with open(path, 'w', newline='') as f:
            w = csv.DictWriter(f, run.fields())
            w.writeheader()
            w.writerows(change(part, rows))
        with open(path + '.txt', 'w') as f:
            nets = [check.network(m) for m in run.methods_for(part) if check.network(m)]
            json.dump([note(part, dict(stage=STAGE, part=part, commit=COMMIT, table=check.sha(table.__file__), mujoco=table.MUJOCO, methods=list(run.methods_for(part)), files={k: table.FILES[k] for k in nets}))], f)
    return str(folder)


def all_good(part, letter, person):
    return True, 5.0


def test_it_finds_what_was_put_in(tmp_path):
    """The simple controller fails for 20 of 30 people in sleeve on, usual; PPO presses 12 N in sleeve off, usual; everything else is good."""
    def answer(part, letter, person):
        if part == 'sleeve on, usual' and letter == 'C':
            return person >= 446020, 5.0
        return True, 12.0 if part == 'sleeve off, usual' and letter == 'P' else 5.0
    rows = analysis.load(STAGE, batch(tmp_path, answer), COMMIT)
    text = analysis.report(STAGE, rows, COMMIT)
    assert '1920 runs' in text and 'the rehearsal' in text
    asked = [x for x in text.splitlines() if x.endswith('** |')]
    assert len(asked) == 7 and '(7 p values together, Holm)' in text
    on, off = (next(x for x in asked if x.startswith('| ' + part) and who in x) for part, who in (('sleeve on, usual', 'follows'), ('sleeve off, usual', 'PPO')))
    assert '+66.7' in on and '20 / 0' in on and '**better**' in on
    assert '-100.0' in off and '0 / 30' in off and '**less gentle, not worse**' in off       # as good as the script at 15 N
    assert sum('**as good as**' in x for x in asked) == 5
    line = next(x for x in text[text.index('### sleeve off, usual'):].splitlines() if x.startswith('| PPO')).split(' | ')
    assert line[1].startswith('0 %') and line[2].startswith('100 % (90 of 90') and line[3].startswith('100 % (90 of 90') and line[4:6] == ['90', '0']      # finished whatever the force, always over 10 N, never over 15 N


def test_a_run_that_the_task_ended_is_no_crash(tmp_path):
    def change(part, rows):
        if part == 'towel, usual':
            rows[0].update(error='RuntimeError: stopped: stuck, cloth 8 N', good=0, good15=0)
            rows[1].update(error='ValueError: something', good=0, good15=0)
        return rows
    text = analysis.report(STAGE, analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT), COMMIT)
    rows = [x.split(' | ') for x in text[text.index('### towel, usual'):].splitlines() if x.startswith('| ')][1:3]
    assert sum(int(x[6]) for x in rows) == 1 and sum(int(x[7]) for x in rows) == 1


def test_machines_that_share_a_part_stand_beside_each_other(tmp_path):
    def change(part, rows):
        for r in rows:
            r['machine'] = 'a, x86_64, ' + ('fast' if part == 'sleeve off, real' and int(r['person']) < 446012 else 'slow')
        return rows
    text = analysis.report(STAGE, analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT), COMMIT)
    assert '12 people on x86_64, fast; 18 people on x86_64, slow' in text and text.count('  - only x86_64') == 2


def test_who_was_left_out_counts_for_no_method(tmp_path):
    def change(part, rows):
        for r in rows:
            if part == 'sleeve off, real' and r['person'] in ('446003', '446004'):
                r.update(start='pressed over 10 N', good=0, good15=0, raw='', peak_n='', up='', grips='')
        return rows
    text = analysis.report(STAGE, analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT), COMMIT)
    assert '2 of 30: 446003, pressed over 10 N, arm 31.4 cm round, 3.0 N while dressing; 446004' in text
    assert '100 % (28 of 28' in next(x for x in text.splitlines() if x.startswith('| sleeve off, real | 100'))


def test_a_start_left_out_for_one_method_only_is_refused(tmp_path):
    def change(part, rows):
        if part == 'sleeve off, real':
            rows[0].update(start='pressed over 10 N', good=0, good15=0)
        return rows
    with pytest.raises(AssertionError, match='for some methods and not for others'):
        analysis.report(STAGE, analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT), COMMIT)


@pytest.mark.parametrize('change, said', [
    (lambda part, rows: rows[1:] if part == 'towel, real' else rows, '1 rows missing'),
    (lambda part, rows: rows + rows[:1] if part == 'bib, usual' else rows, 'twice'),
    (lambda part, rows: [dict(r, person='620000') if i == 0 else r for i, r in enumerate(rows)], 'not planned'),
    (lambda part, rows: [dict(r, good=0) if i == 0 else r for i, r in enumerate(rows)], 'does not come out again'),
    (lambda part, rows: [dict(r, crossed=1) if i == 0 and part == 'sleeve on, real' else r for i, r in enumerate(rows)], 'does not come out again'),
    (lambda part, rows: [dict(r, grips=0) if i == 0 and part == 'sleeve off, real' else r for i, r in enumerate(rows)], 'does not come out again'),
    (lambda part, rows: [dict(r, error='stopped: stuck') if i == 0 else r for i, r in enumerate(rows)], 'does not come out again'),
    (lambda part, rows: [dict(r, commit='b' * 40) if i == 0 else r for i, r in enumerate(rows)], 'another commit'),
    (lambda part, rows: [dict(r, letter='C') if i == 0 and r['letter'] == 'S' else r for i, r in enumerate(rows)], 'says it is'),       # found by Codex: one row of our script under the controller's letter was taken
    (lambda part, rows: [dict(r, robot='PR2 of another') if i == 0 and part == 'sleeve on, real' else r for i, r in enumerate(rows)], 'says it is'),
    (lambda part, rows: [dict(r, part='bib, real') if i == 0 and part == 'bib, usual' else r for i, r in enumerate(rows)], 'says it is|not planned'),
])
def test_rows_that_are_not_the_whole_test_are_refused(tmp_path, change, said):
    with pytest.raises(run.Refused, match=said):
        analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT)


@pytest.mark.parametrize('key, value', [('stage', 'final'), ('commit', 'b' * 40), ('table', 'other'), ('part', 'bib, usual'), ('mujoco', '4.1.0'), ('methods', ['follows']), ('files', {'x': 'y'})])
def test_a_note_of_something_else_is_refused(tmp_path, key, value):
    with pytest.raises(run.Refused):
        analysis.load(STAGE, batch(tmp_path, all_good, note=lambda part, n: dict(n, **{key: value}) if part == 'towel, real' else n), COMMIT)


def test_the_same_wrong_table_or_commit_everywhere_is_refused(tmp_path):
    with pytest.raises(run.Refused, match='another commit or table'):
        analysis.load(STAGE, batch(tmp_path, all_good, note=lambda part, n: dict(n, table='other')), COMMIT)      # found by Codex: files that agree with each other, but not with the plan
    with pytest.raises(run.Refused, match='another commit or table'):
        analysis.load(STAGE, batch(tmp_path, all_good), 'b' * 40)


def test_a_part_that_is_not_there_is_refused(tmp_path):
    batch(tmp_path, all_good)
    os.rename(tmp_path / 'rehearsal_bib_real.csv', tmp_path / 'x.csv')
    with pytest.raises(run.Refused, match='no joined file'):
        analysis.load(STAGE, str(tmp_path), COMMIT)


def test_the_command_writes_nothing_when_it_refuses(tmp_path, monkeypatch):
    folder = batch(tmp_path, all_good, lambda part, rows: rows[1:])
    monkeypatch.setattr('sys.argv', ['analysis', '--stage', STAGE, '--commit', COMMIT, '--joined', folder, '--out', str(tmp_path / 'r.md')])
    assert analysis.main() == 3 and not (tmp_path / 'r.md').exists()


def test_the_interval_counts_people_not_runs():
    many = [dict(person=p, good=int(p < 15)) for p in range(30) for _ in range(3)]
    once = [dict(person=p, good=int(p < 15)) for p in range(30)]
    good = lambda r: r['good']                                              # noqa: E731
    assert analysis.share(many, good) == pytest.approx(analysis.share(once, good), abs=0.5)
    p, lo, hi = analysis.share([dict(person=p, good=1) for p in range(30)], good)
    assert p == 100 and hi == 100 and 85 < lo < 90                         # 30 of 30 is no proof of 100 %


def test_the_questions_are_the_plan_s_seven():
    parts = analysis.plan_of()['parts']
    asked = [(k, a, b) for k, v in parts.items() for a, b in v['questions']]
    assert len(asked) == 7 and all(k.endswith('usual') for k, _, _ in asked)
    assert [a for _, a, _ in asked].count('PPO, 3 trainings') == 2
    assert sum(len(v['methods']) * 30 * (3 if v['task'] == 'towel' else 1) for v in parts.values()) == 1920
