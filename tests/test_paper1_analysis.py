"""The paper's analysis on made-up rows: it finds what was put in, and refuses everything that is not the whole test."""
import csv
import json
import math
import os

import pytest

from tools.compare import sizes
from tools.paper1 import analysis, check, run, table

STAGE, COMMIT = 'rehearsal', 'a' * 40


def row(part, method, letter, place, person, good, peak, job):
    """One made-up run whose raw measurements say what its verdict says."""
    task = table.split(part)[0]
    raw = dict(rings_end=9, up_moved=0.6, rest_s=2, start_mm='100 40 90', prep_n=3, prep_last_n=2, off_cloth_n=peak, off_robot_n=0) if task == 'sleeve off' else dict(up_line=0.8) if task == 'sleeve on' else {}
    raw.update(crossed=0) if task.startswith('sleeve') else None
    raw.update(cover_min=0.95, target_min=0.95, face_max=0, neck_n=0, head_max=0, head_after=0, robot_person_n=0, robots_n=0, robot_chair_n=0, robot_bed_n=0, cloth_n=peak, rings_left=0, off_n=peak, magnet=2)
    if not good:
        raw.update(cover_min=0.5, target_min=0.5, rings_left=4)
    r = dict.fromkeys(run.fields(), '')
    robot, cond = job[:2] if task == 'sleeve on' else job[1:3] if task == 'sleeve off' else ('', place or 'as it comes')
    raw.update({'bib': dict(posture=cond), 'towel': dict(target=cond), 'sleeve off': dict(arm=cond, robot=robot, person=int(person))}.get(task, {}))
    r.update(body=analysis.body_of(part), sizes=table.split(part)[1], step=table.switches(part)['ASSISTIVE_STEP'], impairment='none' if task.startswith('sleeve') else '', cloth_n=peak, robot_n=0, checked=1, start_sum='s', room_mm='100 40' if task.startswith('sleeve') else '')
    r.update(part=part, task=task, method=method, letter=letter, robot=robot, cond=cond, arm_mm=50 if task.startswith('sleeve') else '', prep_n=3 if task == 'sleeve off' else '', prep_last_n=2 if task == 'sleeve off' else '', person=person, error='', start='', up=0.8 if good else 0.1, peak_n=peak, grips=1 if task == 'sleeve off' else '', crossed=0 if task.startswith('sleeve') else '',
             raw=json.dumps(raw), good=int(good and peak <= 10), good15=int(good and peak <= 15), commit=COMMIT, machine='one')
    if part.endswith('real'):
        r.update(gender='female', **sizes.about(int(person), 'female'))
        r.update(arm_mm=round(10 * r['arm_cm'] / 2 / math.pi, 1) if task.startswith('sleeve') else '')
    return r


def batch(folder, answer, change=lambda part, rows: rows, note=lambda part, n: n, read=lambda part, records: records):
    """All ten joined files. ``answer(part, letter, person)``: (finished, peak force)."""
    for part in table.PARTS:
        with analysis.switched(part):
            rows = [row(part, m, run.methods_for(part)[m], place, p, *answer(part, run.methods_for(part)[m], int(p)), job) for (m, place, p), job in run.planned(part, run.methods_for(part), run.people_for(STAGE, None)).items()]
        path = os.path.join(folder, run.file_of(STAGE, part))
        with open(path, 'w', newline='') as f:
            w = csv.DictWriter(f, run.fields())
            w.writeheader()
            rows = change(part, rows)
            w.writerows(rows)
        with open(path[:-4] + '_read.jsonl', 'w') as f:
            f.writelines(json.dumps(x) + '\n' for x in read(part, [dict(method=r['method'], person=int(r['person']), cond=r['cond'], items=[['step, s', 1, 1, 1.0]]) for r in rows]))
        with open(path + '.txt', 'w') as f:
            nets = [check.network(m) for m in run.methods_for(part) if check.network(m)]
            json.dump([note(part, dict(stage=STAGE, part=part, commit=COMMIT, table=check.sha(table.__file__), mujoco=table.MUJOCO, methods=list(run.methods_for(part)), files={k: table.FILES[k] for k in nets}, body=analysis.body_of(part), switches={k: v for k, v in table.switches(part).items() if v is not None}))], f)
    return str(folder)


def left_out(r, prep=12, why='pressed over 10 N'):
    r.update(start=why, good=0, good15=0, peak_n='', cloth_n='', robot_n='', up='', grips='', prep_n=prep, raw=json.dumps(dict(json.loads(r['raw']), prep_n=prep)))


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
                left_out(r)
        return rows
    rows = analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT)
    text, arm = analysis.report(STAGE, rows, COMMIT), float(next(r for r in rows['sleeve off, real'] if r['person'] == '446003')['arm_cm'])
    assert '2 of 30: 446003, pressed over 10 N, arm %.1f cm round, 12.0 N while dressing; 446004' % arm in text
    assert '100 % (28 of 28' in next(x for x in text.splitlines() if x.startswith('| sleeve off, real | 100'))


def test_a_start_left_out_for_one_method_only_is_refused(tmp_path):
    def change(part, rows):
        if part == 'sleeve off, real':
            left_out(rows[0])
        return rows
    with pytest.raises(run.Refused, match='not all left out'):
        analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT)


@pytest.mark.parametrize('change, said', [
    (lambda part, rows: rows[1:] if part == 'towel, real' else rows, '1 rows missing'),
    (lambda part, rows: rows + rows[:1] if part == 'bib, usual' else rows, 'twice'),
    (lambda part, rows: [dict(r, person='620000') if i == 0 else r for i, r in enumerate(rows)], 'not planned'),
    (lambda part, rows: [dict(r, good=0) if i == 0 else r for i, r in enumerate(rows)], 'does not come out again'),
    (lambda part, rows: [dict(r, crossed=1) if i == 0 and part == 'sleeve on, real' else r for i, r in enumerate(rows)], 'does not agree with itself'),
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


@pytest.mark.parametrize('key, value', [('body', 'tubes, thin'), ('switches', {}), ('stage', 'final'), ('commit', 'b' * 40), ('table', 'other'), ('part', 'bib, usual'), ('mujoco', '4.1.0'), ('methods', ['follows']), ('files', {'x': 'y'})])
def test_a_note_of_something_else_is_refused(tmp_path, key, value):
    with pytest.raises(run.Refused):
        analysis.load(STAGE, batch(tmp_path, all_good, note=lambda part, n: dict(n, **{key: value}) if part == 'towel, real' else n), COMMIT)


def first_of(part, **new):
    def change(which, rows):
        if which == part:
            rows[0].update(new)
        return rows
    return change


def raw_of(part, **new):
    def change(which, rows):
        if which == part:
            rows[0]['raw'] = json.dumps(dict(json.loads(rows[0]['raw']), **new))
        return rows
    return change


def out_of(part, *a, **k):
    def change(which, rows):
        for r in rows if which == part else ():
            if r['person'] == '446000':
                left_out(r, *a, **k)
        return rows
    return change


def also(*changes):
    def change(which, rows):
        for c in changes:
            rows = c(which, rows)
        return rows
    return change


@pytest.mark.parametrize('change', [
    first_of('sleeve off, usual', peak_n=55),                               # found by Codex: a good run whose reported force was changed from 1.29 to 55 N stayed good and stood under the excessive forces as well
    first_of('bib, real', peak_n=55, cloth_n=55), first_of('sleeve on, usual', peak_n=9), first_of('towel, usual', robot_n=3), first_of('sleeve off, real', cloth_n=1), first_of('blanket, usual', peak_n=''),
    first_of('sleeve on, real', body='tubes'), first_of('bib, usual', sizes='real'), first_of('blanket, real', step='0.0025'), first_of('sleeve on, usual', impairment='tremor 0.01'), first_of('sleeve on, usual', more='thin cloth'),
    first_of('bib, usual', cond='upright'), first_of('sleeve on, usual', crossed=2), raw_of('sleeve off, usual', arm='low'), raw_of('sleeve off, usual', robot='another'), raw_of('sleeve off, usual', person=1), raw_of('towel, real', target='elsewhere'),
    out_of('bib, usual'), out_of('towel, real'), out_of('sleeve on, usual', why='pressed over 10 N'), out_of('sleeve off, usual', prep=3), out_of('sleeve off, usual', why='too difficult'),        # somebody left out without the plan's reason
    first_of('sleeve off, real', prep_n=1), first_of('sleeve off, usual', prep_last_n=9), first_of('sleeve off, real', arm_cm=99), first_of('sleeve on, real', arm_mm=20), first_of('blanket, real', waist_cm=10), first_of('towel, real', arm_cm=''),
    also(out_of('sleeve off, real'), first_of('sleeve off, real', prep_n=1)), also(out_of('sleeve off, real'), first_of('sleeve off, real', arm_cm=30)),      # found by Codex: the numbers of somebody who was left out
    raw_of('sleeve off, real', rings_end=8), raw_of('sleeve off, real', prep_n=11), first_of('sleeve on, usual', room_mm='100 10'),                      # not left out, although the plan says so
])
def test_a_row_that_does_not_agree_with_itself_is_refused(tmp_path, change):
    with pytest.raises(run.Refused, match='does not agree with itself|same state'):
        analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT)


def test_the_robot_may_press_more_than_the_cloth_of_a_bib(tmp_path):
    analysis.load(STAGE, batch(tmp_path, lambda part, letter, person: (False, 0.5), also(first_of('bib, usual', robot_n=0.9), raw_of('bib, usual', robot_person_n=0.9))), COMMIT)


def test_the_rule_about_the_rings_does_not_stay_in_the_environment(tmp_path, monkeypatch):
    monkeypatch.delenv('ASSISTIVE_RINGS', raising=False)
    analysis.load(STAGE, batch(tmp_path, all_good, raw_of('sleeve off, usual', rings_on=8)), COMMIT)      # a ring over the shoulder's round end counts as on
    assert 'ASSISTIVE_RINGS' not in os.environ


@pytest.mark.parametrize('read', [lambda records: records[:-1], lambda records: records[1:] + records[:1], lambda records: [dict(records[0], items=[]), *records[1:]], lambda records: [dict(records[0], items=[['step, s', 1, 2, False]]), *records[1:]]])
def test_every_row_needs_its_own_settings_record(tmp_path, read):
    with pytest.raises(run.Refused, match='settings record|not the plan'):
        analysis.load(STAGE, batch(tmp_path, all_good, read=lambda part, records: read(records) if part == 'blanket, real' else records), COMMIT)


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
