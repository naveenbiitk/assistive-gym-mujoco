"""The paper's analysis on made-up rows: it finds what was put in, and refuses everything that is not the whole test."""
import csv
import json
import math
import os

import pytest

from tools.compare import sizes
from tools.paper1 import analysis, beside, check, run, table

STAGE, COMMIT = 'rehearsal', 'a' * 40


def items_of(r):
    """The settings record of a made-up run: the whole list, by what this run did."""
    (task, body), y = table.split(r['part']), r['letter'] == 'Y'
    names = [*check.ITEMS, *check.ITEMS_OF_BODY[body], *check.ITEMS_OF_TASK[task]]
    if task == 'sleeve off' and int(r['grips'] or 0):
        names += [x % r['letter'] + 'cuff' if '%s' in x else x + 'cuff, sleeve 1.0 times the usual)' if x.endswith('(') else x for x in check.OF_A_GRIP] + [*check.OF_ITS_FINGERS] * y
    names += [*check.GAVE] * (y and not r['error'] and not r['start'])
    return [[x, check.reach_said(r, 'cuff'), 0.08, 1.0] if x.startswith('grip: how far') else [x, 1, 1, 1.0] for x in names] if r['start_sum'] else []


def recorded(r):
    r['_items'] = items_of(r)
    r['checked'] = len(r['_items'])
    return r


def row(part, method, letter, place, person, good, peak, job):
    """One made-up run whose raw measurements say what its verdict says."""
    task = table.split(part)[0]
    raw = dict(rings_end=9, up_moved=0.6, rest_s=2, start_mm='100 40 90', prep_n=3, prep_last_n=2, off_cloth_n=peak, off_robot_n=0) if task == 'sleeve off' else dict(up_line=0.8) if task == 'sleeve on' else {}
    raw.update(crossed=0, crossed_start=0, off_steps=120) if task.startswith('sleeve') else None
    raw.update(cover_min=0.95, cover_end=0.95, grip_n=3.5, cloth_rest_n=2, magnet_n=1, target_min=0.95, face_max=0, neck_n=0, head_max=0, head_after=0, robot_person_n=0, robots_n=0, robot_chair_n=0, robot_bed_n=0, cloth_n=peak, rings_left=0, off_n=peak, magnet=2)
    if not good:
        raw.update(cover_min=0.5, target_min=0.5, rings_left=4)
    r = dict.fromkeys(run.fields(), '')
    robot, cond = job[:2] if task == 'sleeve on' else job[1:3] if task == 'sleeve off' else ('', place or 'as it comes')
    raw.update({'bib': dict(posture=cond), 'towel': dict(target=cond), 'sleeve off': dict(arm=cond, robot=robot, person=int(person))}.get(task, {}))
    r.update(body=analysis.body_of(part), sizes=table.split(part)[1], step=table.switches(part)['ASSISTIVE_STEP'], impairment='none' if task.startswith('sleeve') else '', cloth_n=peak, robot_n=0, start_sum='s', model_sum='m', room_mm='100 40' if task.startswith('sleeve') else '')
    r.update(part=part, task=task, method=method, letter=letter, robot=robot, cond=cond, arm_mm=50 if task.startswith('sleeve') else '', prep_n=3 if task == 'sleeve off' else '', prep_last_n=2 if task == 'sleeve off' else '', person=person, error='', start='', up=0.8 if good else 0.1, peak_n=peak, grips=1 if task == 'sleeve off' else '', crossed=0 if task.startswith('sleeve') else '',
             raw=json.dumps(raw), good=int(good and peak <= 10), good15=int(good and peak <= 15), commit=COMMIT, machine='one')
    if task == 'sleeve off':
        r.update(steps_done=120, crossed_start=0, crossed_before=0, grips_how='cuff, 3 of 9 points, 1.884 N, 80 mm', steps_30=120, rings_30=raw['rings_left'], peak_30=peak, grips_30=1, crossed_30=0, good_30=r['good'], good15_30=r['good15'])
        r.update(force_looks=120, force_read=0.0 if letter == 'M' else 2.0, force_there=2.0, force_other=0) if letter in 'PM' else None
    if part.endswith('real'):
        r.update(gender='female', **sizes.about(int(person), 'female'))
        r.update(arm_mm=round(10 * r['arm_cm'] / 2 / math.pi, 1) if task.startswith('sleeve') else '')
    return recorded(r)


def batch(folder, answer, change=lambda part, rows: rows, note=lambda part, n: n, read=lambda part, records: records):
    """All four joined files. ``answer(part, letter, person)``: (finished, peak force)."""
    for part in table.PARTS:
        with analysis.switched(part):
            rows = [row(part, m, run.methods_for(part)[m], place, p, *answer(part, run.methods_for(part)[m], int(p)), job) for (m, place, p), job in run.planned(part, run.methods_for(part), run.people_for(STAGE, None)).items()]
        path = os.path.join(folder, run.file_of(STAGE, part))
        with open(path, 'w', newline='') as f:
            w = csv.DictWriter(f, run.fields(), extrasaction='ignore')
            w.writeheader()
            rows = change(part, rows)
            w.writerows(rows)
        with open(path[:-4] + '_read.jsonl', 'w') as f:
            f.writelines(json.dumps(x) + '\n' for x in read(part, [dict(method=r['method'], person=int(r['person']), cond=r['cond'], items=r['_items']) for r in rows]))
        with open(path + '.txt', 'w') as f:
            nets = [check.network(m) for m in run.methods_for(part) if check.network(m)]
            people = run.people_for(STAGE, None)
            json.dump([note(part, dict(stage=STAGE, part=part, people='%d-%d' % (k, k), share='%d/%d' % (k - people[0] + 1, len(people)), machine=next((r['machine'] for r in rows if r['person'] == str(k)), 'one'), commit=COMMIT, table=check.sha(table.__file__), mujoco=table.MUJOCO, methods=list(run.methods_for(part)), files={k: table.FILES[k] for k in nets}, body=analysis.body_of(part), switches={k: v for k, v in table.switches(part).items() if v is not None})) for k in people], f)
    return str(folder)


def left_out(r, prep=12, why='pressed over 10 N'):
    r.update(start=why, good=0, good15=0, good_30='0', good15_30='0', grips=0, **dict.fromkeys(analysis.EMPTY, ''), prep_n=prep, raw=json.dumps(dict(json.loads(r['raw']), prep_n=prep)))
    recorded(r)


def all_good(part, letter, person):
    return True, 5.0


def told(rows):
    """What the report of the final runs says about the four questions: {N1: its line in the list of sentences}."""
    return {x[2:4]: x for x in analysis.asked({p: analysis.analysis.started(R)[0] for p, R in rows.items()}) if x.startswith('- N') and '**' in x}


def lines_of(text):
    return {x.split(' | ')[0][2:]: x for x in text.splitlines() if x.startswith('| N')}


def note(r, **new):
    """Another state after 300 steps than at the end, with its own verdicts."""
    r.update(new)
    r.update({k: beside.good(r['rings_30'], r['peak_30'], r['grips_30'], r['crossed_30'], most) for k, most in zip(('good_30', 'good15_30'), table.LIMITS)})


def later(r, steps=450, **new):
    """This run went on for so many steps; after 300 it was as ``new`` says."""
    r['raw'] = json.dumps(dict(json.loads(r['raw']), off_steps=steps))
    r['steps_done'] = steps
    note(r, steps_30=300, **new)


def test_it_finds_what_was_put_in(tmp_path):
    """N1: our script fails for 20 of 30 people. N2: our script is good for everybody at its end, but for 20 people only after the 300th step; PPO presses 12 N at 10 N for nobody. N3: PPO without the force presses 12 N for 15 people.
    N4: the controller that gives way never gets the sleeve off."""
    def answer(part, letter, person):
        if part == 'bib, real' and letter == 'S':
            return person >= 446020, 5.0
        if part == 'sleeve off, usual' and letter == 'M':
            return True, 12.0 if person < 446015 else 5.0
        return not (part == 'sleeve off, usual' and letter == 'Y'), 5.0

    def change(part, rows):
        for r in rows:
            if part == 'sleeve off, usual' and r['letter'] == 'S' and int(r['person']) < 446020:
                later(r, rings_30=3)
        return rows
    rows = analysis.load(STAGE, batch(tmp_path, answer, change), COMMIT)
    text = analysis.report(STAGE, rows, COMMIT)
    assert '600 runs' in text and 'the rehearsal' in text
    Q = analysis.questions(rows)
    assert [(round(x['points'], 1), round(y['points'], 1), word) for x, y, _, word in Q.values()] == [(66.7, 66.7, 'better'), (66.7, 66.7, 'better'), (50.0, 0.0, 'gentler, not better'), (100.0, 100.0, 'better')]
    p = {k: x['p'] for k, (x, *_) in Q.items()}
    assert p == pytest.approx(dict(N1=2 / 2 ** 20, N2=2 / 2 ** 20, N3=2 / 2 ** 15, N4=2 / 2 ** 30)) and Q['N4'][2] == pytest.approx(4 * p['N4']) and Q['N3'][2] == p['N3'] and Q['N1'][2] == pytest.approx(3 * p['N1'])
    L = lines_of(text)
    assert set(L) == {'N1', 'N2', 'N3', 'N4'} and '20 / 0' in L['N2'] and 'at step 300' in L['N2'] and 'minus PPO without the force number' in L['N3'] and all('**not shown**' in x for x in L.values())
    assert 'At each method\'s own end: +0.0 [+0.0, +0.0] at 10 N' in told(rows)['N2'] and 'the sentence about the time allowed may not be used' in told(rows)['N2']      # level at the end: the script is not ahead again
    assert not any(w in text for w in ('- N1, **', '**better**', '**worse**', 'simpler path', 'The ranking depends'))      # a rehearsal works it out and says nothing of it
    said = told(rows)
    assert said['N1'].startswith('- N1, **better**') and ': For the bib on US sizes the simpler path is better.' in said['N1'] and 'head and neck' in said['N1'] and said['N3'].startswith('- N3, **gentler, not better**, +50.0 [') and ': We give the interval.' in said['N3']
    assert ': The baseline is still weak' in said['N4'] and 'is good in 0.00 % at 10 N, 0 of 30 (' in said['N4']
    assert '| sleeve off, usual, after 30 s, our script | 10 | 0 | 0 | 0 | 0 | 0 | 20 |' in text and '| sleeve off, usual, our script | 30 | 0 |' in text
    assert '| sleeve off, usual, PPO without the force number | 45 | 0 | 0 | 0 | 45 | 0 | 0 |' in text
    for most in (10, 15):
        assert 'bib, real, our script, %d N: 20 failed of 30; head and neck over 2 N 0, cloth over the limit 0, chest covered less than 90 %% 20' % most in text
    assert 'bib, real, our script, head and neck: median 0.00 N, most 0.00 N, of the 30 runs that reached their end' in text


def test_the_ranking_depends_on_the_time_only_if_it_turns_round(tmp_path):
    def answer(part, letter, person):
        return not (part == 'sleeve off, usual' and letter == 'P' and person >= 446015), 5.0

    def change(part, rows):
        for r in rows:
            if part == 'sleeve off, usual' and r['letter'] == 'S':
                later(r, rings_30=3)
        return rows
    said = told(analysis.load(STAGE, batch(tmp_path, answer, change), COMMIT))['N2']
    assert said.startswith('- N2, **better**, +50.0') and ': The ranking depends on the time allowed.' in said


def test_a_crash_after_the_300th_step_does_not_change_what_was_noted(tmp_path):
    def change(part, rows):
        if part == 'sleeve off, usual':
            r = next(r for r in rows if r['letter'] == 'S')
            later(r)
            r.update(error='RuntimeError: unstable', good=0, good15=0, raw='{}')
        return rows
    rows = analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT)
    r = next(r for r in rows['sleeve off, usual'] if r['error'])
    assert (r['good_30'], analysis.why(r, 'good_30'), analysis.why(r)) == ('1', 'good', 'error')


def test_a_run_that_the_task_ended_is_no_crash(tmp_path):
    def change(part, rows):
        if part == 'bib, usual':
            rows[0].update(error='RuntimeError: stopped: stuck, cloth 8 N', good=0, good15=0)
            rows[1].update(error='ValueError: something', good=0, good15=0)
        return rows
    text = analysis.report(STAGE, analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT), COMMIT)
    rows = [x.split(' | ') for x in text[text.index('### bib, usual'):].splitlines() if x.startswith('| ')][1:3]
    assert sum(int(x[6]) for x in rows) == 1 and sum(int(x[7]) for x in rows) == 1


def test_machines_that_share_a_part_stand_beside_each_other(tmp_path):
    def change(part, rows):
        for r in rows:
            r['machine'] = 'a, x86_64, ' + ('fast' if part == 'sleeve off, real' and int(r['person']) < 446012 else 'slow')
        return rows
    text = analysis.report(STAGE, analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT), COMMIT)
    assert '12 people on x86_64, fast; 18 people on x86_64, slow' in text and text.count('  - only x86_64') == 2


def test_a_machine_whose_people_were_all_left_out_is_named_and_a_part_without_anybody_is_refused(tmp_path):
    """Found by Codex: it divided by zero. A cloud share can be two people."""
    def change(part, rows):
        for r in rows if part == 'sleeve off, real' else ():
            r['machine'] = 'a, x86_64, ' + ('small' if int(r['person']) < 446002 else 'slow')
            left_out(r) if int(r['person']) < 446002 else None
        return rows
    for name in 'ab':
        (tmp_path / name).mkdir()
    text = analysis.report(STAGE, analysis.load(STAGE, batch(tmp_path / 'a', all_good, change), COMMIT), COMMIT)
    assert '2 people on x86_64, small' in text and '  - only x86_64, small: all of these people were left out' in text and '  - only x86_64, slow, 10 N' in text

    def nobody(part, rows):
        for r in rows if part == 'sleeve off, real' else ():
            left_out(r)
        return rows
    rows = analysis.load(STAGE, batch(tmp_path / 'b', all_good, nobody), COMMIT)
    with pytest.raises(run.Refused, match='nobody could take part'):
        analysis.report(STAGE, rows, COMMIT)


def test_what_a_bib_pressed_until_an_error_stands_beside_the_median(tmp_path):
    """Found by Codex: it was measured and then not told."""
    def change(part, rows):
        if part == 'bib, real':
            r, other = [r for r in rows if r['letter'] == 'S'][:2]
            r.update(error='FloatingPointError: nonfinite', good=0, good15=0, peak_n=5.0, raw=json.dumps(dict(posture=r['cond'], neck_n=7.5, cloth_n=5.0, robot_person_n=0)))
            other.update(error='RuntimeError: x', good=0, good15=0, peak_n='', cloth_n='', robot_n='', raw='{}')
        return rows
    text = analysis.report(STAGE, analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT), COMMIT)
    assert 'bib, real, our script, head and neck: median 0.00 N, most 0.00 N, of the 28 runs that reached their end. Measured until an error, not in the median: 1 runs, most 7.50 N. Magnet shut' in text
    assert 'bib, usual, our script, head and neck: median 0.00 N, most 0.00 N, of the 30 runs that reached their end. Magnet shut' in text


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
    (lambda part, rows: rows[1:] if part == 'bib, real' else rows, '1 rows missing'),
    (lambda part, rows: rows + rows[:1] if part == 'bib, usual' else rows, 'twice'),
    (lambda part, rows: [dict(r, person='620000') if i == 0 else r for i, r in enumerate(rows)], 'not planned'),
    (lambda part, rows: [dict(r, good=0) if i == 0 else r for i, r in enumerate(rows)], 'does not come out again'),
    (lambda part, rows: [dict(r, crossed=1) if i == 0 and part == 'sleeve off, real' else r for i, r in enumerate(rows)], 'does not agree with itself'),
    (lambda part, rows: [dict(r, grips=0) if i == 0 and part == 'sleeve off, real' else r for i, r in enumerate(rows)], 'does not agree with itself|not the whole list'),
    (lambda part, rows: [dict(r, error='stopped: stuck') if i == 0 else r for i, r in enumerate(rows)], 'does not come out again'),
    (lambda part, rows: [dict(r, commit='b' * 40) if i == 0 else r for i, r in enumerate(rows)], 'another commit'),
    (lambda part, rows: [dict(r, letter='C') if i == 0 and r['letter'] == 'S' else r for i, r in enumerate(rows)], 'says it is'),       # found by Codex: one row of our script under the controller's letter was taken
    (lambda part, rows: [dict(r, robot='PR2 of another') if i == 0 and part == 'sleeve off, real' else r for i, r in enumerate(rows)], 'says it is'),
    (lambda part, rows: [dict(r, part='bib, real') if i == 0 and part == 'bib, usual' else r for i, r in enumerate(rows)], 'says it is|not planned|not the whole list'),
])
def test_rows_that_are_not_the_whole_test_are_refused(tmp_path, change, said):
    with pytest.raises(run.Refused, match=said):
        analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT)


@pytest.mark.parametrize('key, value', [('body', 'tubes, thin'), ('switches', {}), ('stage', 'final'), ('commit', 'b' * 40), ('table', 'other'), ('part', 'bib, usual'), ('mujoco', '4.1.0'), ('methods', ['follows']), ('files', {'x': 'y'}), ('share', '2/3'), ('share', ''), ('people', '446000-446029')])
def test_a_note_of_something_else_is_refused(tmp_path, key, value):
    with pytest.raises(run.Refused):
        analysis.load(STAGE, batch(tmp_path, all_good, note=lambda part, n: dict(n, **{key: value}) if part == ('sleeve off, real' if key == 'body' else 'bib, real') else n), COMMIT)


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


def raw_without(part, *names):
    def change(which, rows):
        if which == part:
            rows[0]['raw'] = json.dumps({k: v for k, v in json.loads(rows[0]['raw']).items() if k not in names})
        return rows
    return change


def stopped_bib(**new):
    """A run of the bib that stopped with an error, with what had been measured until then."""
    def change(which, rows):
        if which == 'bib, real':
            rows[0].update(error='RuntimeError: x', good=0, good15=0, peak_n=5.0, raw=json.dumps(dict(dict(posture=rows[0]['cond'], neck_n=1.0, cloth_n=5.0, robot_person_n=0, robot_chair_n=61, robots_n=0), **new)))
        return rows
    return change


def out_of(part, *a, **k):
    def change(which, rows):
        for r in rows if which == part else ():
            if r['person'] == '446000':
                left_out(r, *a, **k)
        return rows
    return change


def of_letter(letter, **new):
    def change(which, rows):
        if which == 'sleeve off, usual':
            next(r for r in rows if r['letter'] == letter).update(new)
        return rows
    return change


def also(*changes):
    def change(which, rows):
        for c in changes:
            rows = c(which, rows)
        return rows
    return change


CRASH = dict(good=0, good15=0, steps_30='', rings_30='', peak_30='', grips_30='', crossed_30='', good_30=0, good15_30=0, raw='{}')
NO_POSTURE = dict(CRASH, error='InitialPoseError: no posture', steps_done='', start_sum='', model_sum='', checked=0, grips=0, grips_how='', room_mm='', peak_n='', cloth_n='', robot_n='', crossed='', crossed_start='', force_looks='', force_read='', force_there='', force_other='')


def after_a_crash(**new):
    """Our script crashed after the 300th step; its note stands, unless ``new`` makes it impossible."""
    def change(which, rows):
        if which == 'sleeve off, usual':
            r = next(r for r in rows if r['letter'] == 'S')
            later(r)
            r.update(dict(error='SimulationUnstable: x', good=0, good15=0, raw='{}'), **new)
            recorded(r)
        return rows
    return change


def no_posture(**new):
    """A robot without a starting posture, for every method of this person."""
    def change(which, rows):
        for r in rows if which == 'sleeve off, usual' else ():
            if r['person'] == '446000':
                r.update(NO_POSTURE, **new)
                recorded(r)
        return rows
    return change


def test_the_made_up_crashes_are_fine_as_they_are(tmp_path):
    """So that what the next test changes is what is refused."""
    for k, change in enumerate((after_a_crash(), no_posture(), out_of('sleeve off, usual'), stopped_bib())):
        (tmp_path / str(k)).mkdir()
        analysis.load(STAGE, batch(tmp_path / str(k), all_good, change), COMMIT)


@pytest.mark.parametrize('change', [
    first_of('sleeve off, usual', peak_n=55),                               # found by Codex: a good run whose reported force was changed from 1.29 to 55 N stayed good and stood under the excessive forces as well
    first_of('bib, real', peak_n=55, cloth_n=55), first_of('bib, usual', robot_n=3), first_of('sleeve off, real', cloth_n=1), first_of('bib, usual', peak_n=''),
    first_of('sleeve off, real', body='tubes'), first_of('bib, usual', sizes='real'), first_of('bib, real', step='0.005'), first_of('sleeve off, usual', impairment='tremor 0.01'), first_of('sleeve off, usual', more='thin cloth'),
    first_of('bib, usual', cond='upright'), first_of('sleeve off, usual', crossed=2), raw_of('sleeve off, usual', arm='low'), raw_of('sleeve off, usual', robot='another'), raw_of('sleeve off, usual', person=1),
    out_of('bib, usual'), out_of('sleeve off, usual', prep=3), out_of('sleeve off, usual', why='too difficult'),        # somebody left out without the plan's reason
    first_of('sleeve off, real', prep_n=1), first_of('sleeve off, usual', prep_last_n=9), first_of('sleeve off, real', arm_cm=99), first_of('bib, real', waist_cm=10), first_of('bib, real', arm_cm=''),
    also(out_of('sleeve off, real'), first_of('sleeve off, real', prep_n=1)), also(out_of('sleeve off, real'), first_of('sleeve off, real', arm_cm=30)),      # found by Codex: the numbers of somebody who was left out
    raw_of('sleeve off, real', rings_end=8), raw_of('sleeve off, real', prep_n=11), first_of('sleeve off, usual', room_mm='100 10'),                      # not left out, although the plan says so
    # the note of the 300th step: another verdict than its own numbers, another state than that of a run that ended before, none at all, one for somebody who was left out
    first_of('sleeve off, usual', good_30=0), first_of('sleeve off, usual', good15_30=0), first_of('sleeve off, real', rings_30=2, good_30=0, good15_30=0), first_of('sleeve off, usual', peak_30=1.0), first_of('sleeve off, usual', steps_30=''),
    first_of('sleeve off, usual', steps_30=300), raw_of('sleeve off, usual', off_steps=400), also(out_of('sleeve off, usual'), first_of('sleeve off, usual', good_30='1')),
    # what a policy read: nobody looked, a force where there should be none, another one than there was
    of_letter('M', force_read=2.0), of_letter('M', force_looks=''), of_letter('P', force_other=3), of_letter('P', force_read=9.0), of_letter('S', force_looks=5),
    # found by Codex on 31 December: numbers that no run can have, and columns that say different things
    *(first_of('sleeve off, usual', **{k: v}) for k, v in (('rings_30', 10), ('rings_30', -1), ('grips_30', 0.5), ('grips_30', 'nan'), ('crossed_30', -1), ('crossed_30', 0.5), ('peak_30', 'nan'), ('peak_30', -1), ('steps_30', 0), ('steps_done', 121), ('steps_done', ''), ('steps_done', 450),
                                                           ('crossed_start', 1), ('grips_how', ''), ('grips_how', 'a; b'), ('never_held', 'yes'), ('start_sum', ''), ('model_sum', ''), ('checked', 0), ('room_mm', ''))),
    of_letter('P', force_looks=0), of_letter('P', force_looks=121), of_letter('P', force_read='nan'), of_letter('P', force_there='inf'), of_letter('P', force_read=''), of_letter('S', force_there=3.0),
    of_letter('P', error='SimulationUnstable: x', good=0, good15=0, steps_done=40, steps_30='', rings_30='', peak_30='', grips_30='', crossed_30='', good_30=0, good15_30=0, force_looks=40, force_other=1),      # what it read before a crash counts too
    of_letter('S', error='SimulationUnstable: x', good=0, good15=0, steps_done=300, steps_30='', rings_30='', peak_30='', grips_30='', crossed_30='', good_30=0, good15_30=0),      # it was past step 300, so there must be a note
    *(also(out_of('sleeve off, usual'), first_of('sleeve off, usual', **{k: v})) for k, v in (('steps_done', 12), ('grips_30', 1), ('peak_n', 3.0), ('up', 0.5), ('force_looks', 3), ('never_held', 'yes'), ('grips_how', 'a'), ('room_mm', ''))),
    out_of('sleeve off, usual', why='pressed over 10 N, no room to the trunk'),
    # found by Codex on 31 December, second reading: a crash whose note has counted more than the run, a run without a start that has a note, numbers of somebody who was left out, passages, half-measured rooms
    *(after_a_crash(**new) for new in (dict(grips=0, grips_how=''), dict(crossed_30=1), dict(crossed=''), dict(steps_done=301, steps_30=299))),
    *(no_posture(**new) for new in (dict(steps_done=300, steps_30=300, rings_30=0, peak_30=1, grips_30=1, crossed_30=0, good_30=1, good15_30=1), dict(steps_30=12), dict(force_read=0.0), dict(grips=1), dict(grips_how='a'))),
    *(also(out_of('sleeve off, usual'), first_of('sleeve off, usual', **{k: v})) for k, v in (('force_read', '0.0'), ('force_read', 2.0), ('force_there', 2.0), ('force_other', 1), ('peak_30', 0.0), ('grips', 2), ('crossed', 0), ('crossed_start', 1), ('crossed_before', -1), ('crossed_before', ''))),
    *(first_of('sleeve off, usual', **{k: v}) for k, v in (('crossed_before', -1), ('crossed_before', 0.5), ('crossed_before', ''), ('crossed_start', -1), ('crossed_start', ''), ('crossed', ''), ('room_mm', '100'), ('room_mm', '100 nan'), ('room_mm', '100 40 30'), ('room_mm', 'inf 40'))),
    # found by Codex on 1 January: a force between the robots that is no number, and a magnet in a state that there is not, in a good run
    *(raw_of('bib, usual', **{k: v}) for k in ('robots_n', 'robot_chair_n', 'neck_n', 'grip_n', 'cloth_rest_n', 'magnet_n') for v in (math.nan, math.inf, -0.1, '0')),
    *(raw_of('bib, real', **{k: v}) for k, v in (('magnet', 3), ('magnet', 1.5), ('magnet', -1), ('magnet', math.nan), ('cover_min', 1.01), ('cover_min', math.nan), ('cover_end', -0.1), ('face_max', -0.1), ('face_max', math.nan))),
    *(raw_without('bib, usual', k) for k in ('robots_n', 'robot_chair_n', 'neck_n', 'magnet', 'magnet_n', 'cover_min', 'cover_end')),
    *(stopped_bib(**{k: v}) for k, v in (('robots_n', math.nan), ('robot_chair_n', -1), ('neck_n', math.inf), ('magnet', 3))),
    raw_of('sleeve off, usual', crossed_start=1), raw_of('sleeve off, usual', start_mm='100 40'), raw_of('sleeve off, usual', start_mm='100 nan 90'), raw_of('sleeve off, usual', start_mm=''),
])
def test_a_row_that_does_not_agree_with_itself_is_refused(tmp_path, change):
    with pytest.raises(run.Refused, match='does not agree with itself|same state|not the whole list'):
        analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT)


@pytest.mark.parametrize('new, why', [
    (dict(CRASH, error='SimulationUnstable: x', steps_done=299), 'error'),                                           # one method, just before the note
    (NO_POSTURE, 'error')])      # the robot has no starting posture: so for every method
def test_an_error_is_a_miss_and_leaves_nobody_out(tmp_path, new, why):
    """The person stays in the test with every method: a run without a start or with a crash is no success."""
    def change(part, rows):
        for r in rows if part == 'sleeve off, usual' else ():
            if r['person'] == '446000' and (r['letter'] == 'S' or not new['steps_done']):
                r.update(new)
                recorded(r)
        return rows
    rows = analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT)
    r = next(r for r in rows['sleeve off, usual'] if r['error'])
    kept = analysis.analysis.started(rows['sleeve off, usual'])[0]
    assert r in kept and len(kept) == 8 * 30 and analysis.why(r) == analysis.why(r, 'good_30') == why
    assert '97 % (29 of 30' in next(x for x in analysis.report(STAGE, rows, COMMIT).splitlines() if x.startswith('| sleeve off, usual | 97'))


def test_the_arm_is_held_too_near_although_it_is_not_there_yet(tmp_path):
    """Nobody runs when the arm is held too near the trunk, also if the raw place of this moment is far enough; the reason is worked out again from both, unrounded."""
    def change(part, rows):
        for r in rows if part == 'sleeve off, usual' else ():
            if r['person'] == '446000':
                left_out(r, prep=3, why='no room to the trunk')
                r['room_mm'] = '100.0 14.99'
        return rows
    analysis.load(STAGE, batch(tmp_path, all_good, change), COMMIT)


@pytest.mark.parametrize('change, said', [
    (lambda r: r.update(machine='two'), 'another machine'), (lambda r: r.update(checked=3), 'not the whole list')])
def test_a_row_of_another_machine_or_with_another_count_of_settings_is_refused(tmp_path, change, said):
    def spoil(part, rows):
        if part == 'bib, real':
            change(rows[-1])
        return rows
    folder = batch(tmp_path, all_good, spoil, note=lambda part, n: dict(n, machine='one'))
    with pytest.raises(run.Refused, match=said):
        analysis.load(STAGE, folder, COMMIT)


without = lambda *starts: lambda items: [x for x in items if not x[0].startswith(starts)]      # noqa: E731


@pytest.mark.parametrize('everywhere', [False, True])
@pytest.mark.parametrize('part, letter, read', [
    ('bib, real', 'C', lambda items: items[1:]), ('sleeve off, usual', 'Y', without('gives way')), ('sleeve off, usual', 'Y', without(check.GAVE[1])), ('sleeve off, real', 'Y', without(check.OF_ITS_FINGERS[0])), ('bib, usual', 'S', lambda items: [*items, ['another thing', 1, 1, 1.0]]),
    ('bib, usual', 'S', without('solver: tolerance')), ('sleeve off, real', 'P', without('solver: tolerance')), ('sleeve off, usual', 'M', without('grip')), ('sleeve off, usual', 'S', without('grip: how far')), ('sleeve off, usual', 'S', without('sleeve off: the ideal')), ('bib, real', 'S', lambda items: []),
    ('sleeve off, usual', 'P', lambda items: [[x[0].replace('that P takes', 'that M takes'), *x[1:]] for x in items])])
def test_every_run_reads_the_whole_list_of_settings(tmp_path, part, letter, read, everywhere):
    """A list that is shorter or longer, or a controller that nobody has watched, in one run or in all of this method: a check that is left out everywhere is missed too (found by Codex)."""
    def spoil(which, rows):
        for r in [r for r in rows if r['letter'] == letter][:None if everywhere else 1] if which == part else ():
            r['_items'] = read(r['_items'])
            r['checked'] = len(r['_items'])
        return rows
    with pytest.raises(run.Refused, match='not the whole list'):
        analysis.load(STAGE, batch(tmp_path, all_good, spoil), COMMIT)


def test_the_robot_may_press_more_than_the_cloth_of_a_bib(tmp_path):
    analysis.load(STAGE, batch(tmp_path, lambda part, letter, person: (False, 0.5), also(first_of('bib, usual', robot_n=0.9), raw_of('bib, usual', robot_person_n=0.9))), COMMIT)


def test_the_rule_about_the_rings_does_not_stay_in_the_environment(tmp_path, monkeypatch):
    monkeypatch.delenv('ASSISTIVE_RINGS', raising=False)
    analysis.load(STAGE, batch(tmp_path, all_good, raw_of('sleeve off, usual', rings_on=8)), COMMIT)      # a ring over the shoulder's round end counts as on
    assert 'ASSISTIVE_RINGS' not in os.environ


@pytest.mark.parametrize('read', [lambda records: records[:-1], lambda records: records[1:] + records[:1], lambda records: [dict(records[0], items=[]), *records[1:]], lambda records: [dict(records[0], items=[['step, s', 1, 2, False]]), *records[1:]]])
def test_every_row_needs_its_own_settings_record(tmp_path, read):
    with pytest.raises(run.Refused, match='settings record|not the plan'):
        analysis.load(STAGE, batch(tmp_path, all_good, read=lambda part, records: read(records) if part == 'bib, real' else records), COMMIT)


def test_the_same_wrong_table_or_commit_everywhere_is_refused(tmp_path):
    with pytest.raises(run.Refused, match='another commit or table'):
        analysis.load(STAGE, batch(tmp_path, all_good, note=lambda part, n: dict(n, table='other')), COMMIT)      # found by Codex: files that agree with each other, but not with the plan
    with pytest.raises(run.Refused, match='another commit or table'):
        analysis.load(STAGE, batch(tmp_path, all_good), 'b' * 40)


@pytest.fixture
def final(monkeypatch):
    """Made-up final runs, by the people of the rehearsal."""
    monkeypatch.setitem(globals(), 'STAGE', 'final')
    monkeypatch.setitem(table.BLOCKS, 'final', table.BLOCKS['rehearsal'])


AGAIN = {'446003', '446017'}                                               # a share is one person here: these two were made again with this program


def version(part, person):
    return (COMMIT, check.sha(table.__file__)) if part.startswith('sleeve off') and person in AGAIN else table.BEGUN


def by_two(row=version, note=version):
    """How a batch comes to two versions, by its rows and by its notes."""
    return dict(change=lambda part, rows: [recorded(dict(r, commit=row(part, r['person'])[0])) for r in rows], note=lambda part, n: dict(n, counts=[int(n['people'].split('-')[0])], **dict(zip(('commit', 'table'), note(part, n['people'].split('-')[0])))))


def test_the_final_runs_can_hold_people_of_two_versions(tmp_path, final):
    rows = analysis.load(STAGE, batch(tmp_path, all_good, **by_two()), COMMIT)
    text = analysis.report(STAGE, rows, COMMIT)
    assert '600 runs, people 446000 to 446029, commits `%s` (568 runs) and `%s` (32 runs). In brackets' % (table.BEGUN[0], COMMIT) in text and '**better**' not in text
    assert {r['person'] for p in rows for r in rows[p] if r['commit'] == COMMIT} == AGAIN and {r['commit'] for p in rows if p.startswith('bib') for r in rows[p]} == {table.BEGUN[0]}


@pytest.mark.parametrize('how, said', [
    (by_two(row=lambda part, p: table.BEGUN), 'another machine or commit than its note'), (by_two(note=lambda part, p: table.BEGUN), 'another machine or commit than its note'),
    (by_two(*[lambda part, p: ('b' * 40, check.sha(table.__file__)) if p in AGAIN and part[0] == 's' else table.BEGUN] * 2), 'another commit or table'),
    (by_two(note=lambda part, p: (version(part, p)[0], check.sha(table.__file__))), 'another commit or table'), (by_two(note=lambda part, p: (version(part, p)[0], table.BEGUN[1])), 'another commit or table'),
    (by_two(*[lambda part, p: (COMMIT, check.sha(table.__file__)) if p in AGAIN else table.BEGUN] * 2), 'bib, usual was made with another commit or table'), (dict(), 'bib, usual was made with another commit or table')])
def test_other_mixtures_of_versions_are_refused(tmp_path, final, how, said):
    with pytest.raises(run.Refused, match=said):
        analysis.load(STAGE, batch(tmp_path, all_good, **how), COMMIT)


def test_a_share_of_both_versions_is_refused(tmp_path, final):
    """Begun with one and gone on with the other: the share has a note of each."""
    folder = batch(tmp_path, all_good, **by_two())
    path = os.path.join(folder, run.file_of(STAGE, 'sleeve off, usual') + '.txt')
    with open(path) as f:
        notes = json.load(f)
    with open(path, 'w') as f:
        json.dump([*notes, dict(notes[3], commit=table.BEGUN[0], table=table.BEGUN[1])], f)
    with pytest.raises(run.Refused, match='another machine or commit than its note'):
        analysis.load(STAGE, folder, COMMIT)


@pytest.mark.parametrize('of_the_old, good', [([], True), ([446003], False)])
def test_a_stopped_share_counts_for_those_people_alone_that_join_has_written_down(tmp_path, final, of_the_old, good):
    """The note of the stopped share is there too, and it names somebody who was made again."""
    folder = batch(tmp_path, all_good, **by_two())
    path = os.path.join(folder, run.file_of(STAGE, 'sleeve off, usual') + '.txt')
    with open(path) as f:
        notes = json.load(f)
    notes.append(dict(notes[3], commit=table.BEGUN[0], table=table.BEGUN[1], share='2/10', people='446003-446005', counts=of_the_old))
    with open(path, 'w') as f:
        json.dump(notes, f)
    if good:
        analysis.load(STAGE, folder, COMMIT)
    else:
        with pytest.raises(run.Refused, match='or a person on two'):
            analysis.load(STAGE, folder, COMMIT)


def gripped(end, mm, limit, far):
    """Changes a run to one whose grips were at these ends and distances (whole mm), and whose record is of a grip at ``end[-1]``, with this limit and distance (m)."""
    def change(r):
        r.update(grips=len(mm), grips_30=len(mm), grips_how='; '.join('%s, 3 of 9 points, 2 N, %s mm' % x for x in zip(end, mm)))
        r['_items'] = [[i[0][:-4] + end[-1], *i[1:]] if 'points that' in i[0] else [i[0], limit, far, 1.0] if 'how far' in i[0] else [i[0].replace('(cuff,', '(%s,' % end[-1]), *i[1:]] for i in r['_items']]
    return change


OLD_ONE, NEW_ONE, FAR = '446005', '446003', 'from too far away'


@pytest.mark.parametrize('person, letter, how, said', [
    (OLD_ONE, 'S', (('top', 'cuff'), (119, 131), '<= 0.131', 0.1306), ''), (OLD_ONE, 'S', (('top', 'cuff'), (121, 110), '<= 0.131', 0.11), FAR), (OLD_ONE, 'S', (('top', 'cuff'), (120, 110), '<= 0.131', 0.11), 'somebody has to look'),
    (OLD_ONE, 'S', (('top',), (120,), '<= 0.131', 0.12), 'somebody has to look'), (OLD_ONE, 'S', (('top',), (120,), '<= 0.131', 0.1201), FAR), (OLD_ONE, 'S', (('cuff', 'top'), (110, 120), '<= 0.131', 0.1199), ''), (OLD_ONE, 'S', (('top', 'cuff'), ('far', 110), '<= 0.131', 0.11), 'cannot be read'),
    (OLD_ONE, 'S', (('top',), (119,), '<= 0.131', 0.11), 'not of the last one'), (OLD_ONE, 'P', (('top', 'cuff'), (85, 80), '<= 0.085', 0.08), ''), (OLD_ONE, 'P', (('top', 'cuff'), (121, 80), '<= 0.085', 0.08), 'than its version lets pass'),
    (OLD_ONE, 'S', (('cuff',), (131,), '<= 0.131', 0.1307), 'the hand was beyond it'), (OLD_ONE, 'S', (('cuff', 'cuff'), (132, 110), '<= 0.131', 0.11), 'than its version lets pass'), (OLD_ONE, 'Y', (('cuff',), (131,), '<= 0.131', 0.1306), ''),
    (OLD_ONE, 'S', (('cuff',), (110,), '<= 0.160', 0.11), 'its record allows'), (OLD_ONE, 'Y', (('cuff',), (110,), '<= 0.160', 0.11), 'its record allows'), (OLD_ONE, 'P', (('cuff',), (80,), '<= 0.131', 0.08), 'its record allows'),
    (NEW_ONE, 'S', (('top', 'cuff'), (110, 160), '<= 0.160', 0.16), ''), (NEW_ONE, 'S', (('top',), (120,), '<= 0.120', 0.12), ''), (NEW_ONE, 'S', (('top', 'cuff'), (121, 110), '<= 0.160', 0.11), 'than its version lets pass'), (NEW_ONE, 'S', (('cuff',), (110,), '<= 0.131', 0.11), 'its record allows'), (NEW_ONE, 'S', (('cuff',), (110,), '<= 0.120', 0.11), 'its record allows'),
    (NEW_ONE, 'S', (('top',), (110,), '<= 0.160', 0.11), 'its record allows'), (NEW_ONE, 'S', (('cuff',), (161,), '<= 0.160', 0.161), 'the hand was beyond it'), (NEW_ONE, 'Y', (('cuff',), (110,), '<= 0.131', 0.11), 'its record allows'), (NEW_ONE, 'M', (('cuff',), (80,), '<= 0.160', 0.08), 'its record allows')])
def test_every_run_names_the_limit_of_its_own_version_and_keeps_it(tmp_path, final, person, letter, how, said):
    """Whether or not the run exists twice, and although its record says that the check was passed. The first version's grips at the shoulder end, where its limit was too large, are looked at once more."""
    two = by_two()

    def change(part, rows):
        rows = two['change'](part, rows)
        for r in rows if part == 'sleeve off, usual' else ():
            if (r['person'], r['letter']) == (person, letter):
                gripped(*how)(r)
        return rows
    folder = batch(tmp_path, all_good, change, note=two['note'])
    if said:
        with pytest.raises(run.Refused, match=said):
            analysis.load(STAGE, folder, COMMIT)
    else:
        analysis.load(STAGE, folder, COMMIT)


def test_two_versions_are_refused_in_a_rehearsal(tmp_path):
    with pytest.raises(run.Refused, match='another commit or table'):
        analysis.load(STAGE, batch(tmp_path, all_good, **by_two(*[lambda part, p: table.BEGUN if p in AGAIN and part[0] == 's' else (COMMIT, check.sha(table.__file__))] * 2)), COMMIT)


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


def test_the_sentences_of_the_plan():
    s = analysis.sentence
    assert set(analysis.SAYS) == {q[0] for q in table.QUESTIONS}
    assert s('N2', 'worse', full=-20).startswith('The script\'s lead holds') and s('N2', 'better', full=-20).startswith('The ranking depends') and 'may not' in s('N2', 'better', full=3) and 'may not' in s('N2', 'better', full=0.0)
    for name in ('N2', 'N4'):
        with pytest.raises(ValueError):
            s(name, 'better')
    assert s('N4', 'better', has=20) != s('N4', 'better', has=19.9) and s('N4', 'worse', has=50) == 'A simple controller that gives way is better.'
    assert s('N1', 'worse').startswith('The script is better') and s('N3', 'worse').startswith('These frozen networks scored higher')
    for name, other in (('N1', 'We say it is open.'), ('N2', 'The first test\'s verdict holds for unequal times only.'), ('N3', 'We give the interval.')):
        for word in ('not shown', 'as good as', 'under 5 points, not claimed', 'gentler, not better', 'less gentle, not worse'):
            assert s(name, word, full=-20, has=50) == other
