"""The first paper's experiments, and nothing else (hub card 531). Every setting comes from ``table.py``; what stands in the shell does not count.

    python -m tools.paper1.run --stage check --part "bib, usual" --people 446030-446031 --methods S --workers 2 --out FOLDER
    python -m tools.paper1.run --stage check --part "sleeve off, real" --people 604000-604000 --starts --out FOLDER     # only the start of every method: are they the same?
    python -m tools.paper1.run --stage final --share 2/5 --out FOLDER                       # the second fifth of every part's people, with all methods; the other machines take the other fifths
    python -m tools.paper1.join --stage final --out JOINED FOLDER1 FOLDER2 ...              # afterwards
    python -m tools.paper1.run --list                                                      # methods, networks, what is open

``--stage check``: used people, at most ``table.CHECK_MOST`` a part. ``rehearsal`` and ``final``: all planned people and all methods, and only with the go-ahead file (``allowed``); their log says nothing of what came out. The same command goes on where it stopped.
Before every run the compiled model is read back (``check.py``); a value that is not the plan's stops the batch (exit code 3). At the end: planned, finished, failed, missing.
"""
import argparse
import base64
import csv
import json
import multiprocessing as mp
import os
import platform
import re
import shutil
import subprocess
import sys
import time

from tools.compare.plan import NotThePlan
from tools.paper1 import beside, check, pace, table

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OWN = ('part', 'letter', 'crossed', 'crossed_start', 'crossed_old', 'left_at_cm', 'room_mm', 'start_sum', 'model_sum', 'checked', 'waiting', 'pressed_once', 'grips', 'grips_how', 'never_held', 'prep_n', 'prep_parts', 'prep_last_n', 'placed', 'impairment', *beside.COLUMNS, 'commit', 'machine')
KEEP = ('HOME', 'PATH', 'USER', 'LANG', 'LC_ALL', 'TMPDIR', 'LD_LIBRARY_PATH', 'PAPER1_PACE')      # of the shell; nothing in the simulation reads them
FREE = 2                                                                    # GB: with less on the disk the batch stops between two runs
SAME = ('part', 'stage', 'commit', 'machine', 'mujoco', 'numpy', 'table', 'methods', 'people', 'files', 'starts', 'switches', 'share')


class Refused(Exception):
    pass


def need(ok, text):
    if not ok:
        raise Refused(text)


# ---------------------------------------------------------------- who may run what
# What Naveen writes for a stage, nothing before it and nothing after it; capitals, commas and a full stop do not matter.
START = {'rehearsal': ('start the rehearsal', 'yes start the rehearsal'), 'final': ('start the final runs', 'yes start the final runs')}


def approval(stage, commit, evidence):
    """Codex's approval of a stage: these lines are the whole answer. ``evidence``: {'Clearance': the SHA-256 of the document that says nobody has used the people, 'Rehearsal': that of the rehearsal's result; only for the final runs}."""
    return ['VERDICT: APPROVED', table.SENTENCES[stage], 'Commit ' + commit, *('%s %s' % (k, evidence[k]) for k in table.EVIDENCE[stage]), "Signed: Codex (OpenAI), on Naveen's laptop"]


def allowed(go, stage, commit, table_sum):
    """Is this the go-ahead for this stage? ``go``: what stands in the file (None: no file), as {stage: {'codex': Codex's whole answer, 'naveen': what Naveen wrote, 'commit': ..., 'table': ..., 'evidence': ...}}; ``go_ahead.py`` writes it.
    Nothing is interpreted: the answer is exactly the lines of ``approval``, Naveen's message is exactly one of the sentences of ``START`` for this stage. One word more or less is no go-ahead. (Codex's checks of 28 December: every
    lock that looked for a yes or a no in free text was opened by some honest sentence, the last one by "Go back and fix the lock".) It is there against mistakes. Who writes a false approval on purpose is not stopped by a program."""
    need(go is not None, 'no go-ahead: %s is not there. It needs Codex\'s written approval and Naveen\'s start' % table.GO_AHEAD)
    g = go.get(stage) if isinstance(go, dict) else None
    need(isinstance(g, dict), 'the go-ahead file says nothing about: ' + stage)
    need(isinstance(commit, str) and re.fullmatch(r'[0-9a-f]{40}', commit) and g.get('commit') == commit, 'the go-ahead is for commit %s, this is %s' % (g.get('commit'), commit))
    need(table_sum and g.get('table') == table_sum, 'the go-ahead is for another table.py')
    codex, naveen, evidence = g.get('codex'), g.get('naveen'), g.get('evidence')
    need(isinstance(evidence, dict) and set(evidence) == set(table.EVIDENCE[stage]) and all(isinstance(x, str) and re.fullmatch(r'[0-9a-f]{64}', x) for x in evidence.values()), 'the go-ahead file does not name what was read for it: ' + ', '.join(table.EVIDENCE[stage]))
    need(isinstance(codex, str) and codex.strip().splitlines() == approval(stage, commit, evidence), 'Codex\'s answer in the go-ahead file is not exactly the approval of this commit for: ' + stage)
    need(isinstance(naveen, str) and ' '.join(re.sub(r'[.,!]', ' ', naveen.lower()).split()) in START[stage], 'Naveen\'s message in the go-ahead file is not exactly "%s": %r' % (START[stage][0], naveen))


def go_ahead():
    path = os.path.expanduser(table.GO_AHEAD)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def people_for(stage, text):
    """The people of a run, or a refusal. The locked ones are only ever the final test's."""
    if stage != 'check':
        need(text is None, 'the plan says who runs, not the command line')
        lo, hi = table.BLOCKS[stage]
        return range(lo, hi + 1)
    need(bool(re.fullmatch(r'\d+(-\d+)?', text or '')), '--people like 446030-446031')
    lo, hi = (int(x) for x in (text.split('-') * 2)[:2])
    need(lo <= hi, 'nobody in ' + text)
    need(not any(lo <= b and a <= hi for a, b in table.LOCKED), 'people %s are locked for the final test' % text)
    a, b = table.BLOCKS['rehearsal']
    need(not (lo <= b and a <= hi), 'people %s are kept for the rehearsal' % text)
    need(any(a <= lo and hi <= b for a, b in table.USED), 'people %s are not in a block for checks: %s' % (text, table.USED))
    need(hi - lo < table.CHECK_MOST, 'a check takes at most %d people a part' % table.CHECK_MOST)
    return range(lo, hi + 1)


def opened(made, person):
    """May this process simulate this person? The worker asks for itself, whoever has started it: a closed or a rehearsal person only with the approval of the stage, and then only this one is opened (assistive_mujoco/closed.py)."""
    from assistive_mujoco import closed
    stage = made.get('stage', 'check')
    if stage == 'check':
        people_for(stage, str(person))
        return
    need(person in people_for(stage, None), 'person %d is not one of the %s' % (person, stage))
    allowed(go_ahead(), stage, made['commit'], check.sha(table.__file__))
    closed.OPEN.add(person)


def share_of(people, text):
    """The people of a share, '2/5': the second of five runs of neighbours, as equal as they go. Whole people: all methods of a person, and all places of the towel, stay on one machine."""
    if not text:
        return people
    need(bool(re.fullmatch(r'[1-9]\d*/[1-9]\d*', text)), '--share like 2/5')
    k, n = map(int, text.split('/'))
    need(k <= n <= len(people), 'no share %s of %d people' % (text, len(people)))
    return people[len(people) * (k - 1) // n:len(people) * k // n]


def processor():
    try:
        with open('/proc/cpuinfo') as f:
            return next((x.split(':', 1)[1].strip() for x in f if x.startswith('model name')), platform.machine())
    except OSError:
        return platform.machine()


def file_of(stage, part, starts=False, share=''):
    return '%s_%s%s%s.csv' % (stage, part.replace(', ', '_').replace(' ', '_'), '_starts' if starts else '', '_share%s' % share.replace('/', 'of') if share else '')


def methods_for(part, letters=None):
    """{method: letter} in the plan's order."""
    all_ = table.METHODS[table.split(part)]
    need(set(letters or all_) <= set(all_), '%s has only the methods %s' % (part, ' '.join(all_)))
    return {m: k for k, some in all_.items() if not letters or k in letters for m in some}


def versions(stage, part, commit):
    """The pairs (commit, SHA-256 of table.py) whose rows count for this part: this program's own. In the final runs also ``table.BEGUN``, with which they began: whole people of sleeve off who were not finished when
    a share stopped at its wrong limit are made again with this program. Nothing of that limit is in the bib, it is never made again: there the rows of ``table.BEGUN`` alone count."""
    own = commit, check.sha(table.__file__)
    return [own] if stage != 'final' else [table.BEGUN, own] if part.startswith('sleeve off') else [table.BEGUN]


# ---------------------------------------------------------------- the runs
def planned(part, methods, people):
    """{(method, place, person): job for tools/compare}, a person's methods one after the other."""
    task, _ = table.split(part)
    from tools.compare.others import ARMS
    from tools.dressing_path.run import ROBOTS, SIX
    out = {}
    for p in people:
        for place in table.PLACES.get(task, ('',)):
            for m in methods:
                real = os.path.expanduser(m.removesuffix(table.MASK).replace('=~', '=' + os.path.expanduser('~')))
                out[m, place, str(p)] = (ROBOTS[p % 5], SIX[p // 5 % 6], real, p) if task == 'sleeve on' else (task, ROBOTS[p % 5] if task == 'sleeve off' else '', ARMS[p // 5 % 4] if task == 'sleeve off' else place, real, p)
    return out


def key_of(r):
    return r['method'], r['cond'] if r['part'].startswith('towel') else '', str(r['person'])


def match(rows, lines, name, strict=True):
    """Is there one settings record a row, in the same order, of the same run, and is it the whole list of what has to be read (check.listed)? ``strict``: and every look has found the plan's value."""
    need(len(lines) == len(rows), '%s: %d rows, %d settings records' % (name, len(rows), len(lines)))
    for r, line in zip(rows, lines):
        try:
            x = json.loads(line)
            same = (x['method'], str(x['person']), x['cond']) == (r['method'], str(r['person']), r['cond'])
            lacks = check.listed(r, x['items'])
            fine = not strict or all(i[3] == 1 for i in x['items'])                # a number where numpy said true
        except (ValueError, KeyError, IndexError, TypeError):
            same, fine, lacks = False, False, ''
        need(same, '%s: the settings record beside person %s, %s is not of this run' % (name, r['person'], r['method']))
        need(not lacks, '%s: the settings record of person %s, %s is not the whole list: %s' % (name, r['person'], r['method'], lacks))
        need(fine, '%s: person %s, %s has a setting that is not the plan\'s' % (name, r['person'], r['method']))
    return lines


def records(path, rows, strict=True):
    """The settings records of a file of rows, looked at."""
    path = path[:-4] + '_read.jsonl'
    need(os.path.exists(path), path + ' is not there')
    with open(path) as f:
        text = f.read()
    need(not text or text.endswith('\n'), path + ' has a line that was cut off')
    return match(rows, text.splitlines(), path, strict)


def recovered(out, strict=True):
    """The rows of a file that was begun before. A run's settings record is written first, then its row, both forced to the disk. So a power cut or a full disk can leave a last line that is cut off, or a last record without its row:
    that rest is taken away, and that one run is made again. Anything else that does not fit together is refused, and the files stay as they are."""
    from tools.compare import plan
    files, whole = (out, out[:-4] + '_read.jsonl'), []
    need(os.path.exists(files[1]), files[1] + ' is not there')
    for path in files:
        with open(path, 'rb') as f:
            text = f.read()
        whole.append(text[:text.rfind(b'\n') + 1])
    rows, lines = plan.rows_of(out), whole[1].splitlines(keepends=True)
    if len(lines) == len(rows) + 1:
        lines = lines[:-1]
    match(rows, [x.decode(errors='replace') for x in lines], out, strict)
    for path, size in zip(files, (len(whole[0]), sum(map(len, lines)))):
        with open(path, 'rb+') as f:
            f.truncate(size)
            os.fsync(f.fileno())
    return rows


def text_of(row):
    """A row as it is read back from the file."""
    return {k: '' if v is None else ' '.join(v.splitlines()) if isinstance(v, str) else str(v) for k, v in row.items()}      # one run, one line


def doubtful(row, items, made):
    """Why this row cannot stay, or '': it is of another commit or machine, its list of settings is not whole, or it contradicts itself or the plan (analysis.py). Asked of every run when it is written and again when a batch goes on, so that a
    fault stops the batch and is not found after the last run. ``row``: as ``text_of``."""
    from tools.paper1 import analysis
    if (row['commit'], row['machine']) != (made['commit'], made['machine']):
        return 'made with %s on %s' % (row['commit'], row['machine'])
    try:
        return check.listed(row, items) or '; '.join(analysis.against_itself(row['part'], row))
    except (KeyError, ValueError, TypeError, IndexError) as x:
        return 'a number that is needed is missing or is none: %r' % x


def keep(f):
    """On the disk, not only on its way there."""
    f.flush()
    os.fsync(f.fileno())


def fields():
    from tools.compare.run import FIELDS
    return (*FIELDS, *OWN)


_GUARD = None


def guard(part, allow_waiting, only_start, then=None):
    """The simulation with every repair, and the check in front of the methods. Once in a process; the order counts: tools/skin_contact/run.py brings another finer mesh along, which leaves the hand's bar out."""
    global _GUARD
    if _GUARD is None:
        wrong = check.environment(part) + check.rules(table.split(part)[0])
        if wrong:
            raise check.Mismatch(check.said(wrong))
        if part.startswith('sleeve'):
            from tools.fair import through_arm                              # noqa: F401  (contact, mesh, bar, crossing count)
        else:
            from tools.skin_contact import run as skins                     # noqa: F401
        from tools.sleeve_mesh import air
        air.install()
        _GUARD = check.Guard(part, allow_waiting, only_start, then).install()
    return _GUARD


def one(work):
    """One run, in a process of its own: nothing is left over from the run before. {'row': ...} or {'stop': why}."""
    part, letter, method, place, job, made, allow_waiting, only_start = work
    task, body = table.split(part)
    try:
        wrong = check.program(made['commit']) + check.networks([method])
        if wrong:
            raise check.Mismatch(check.said(wrong))
        opened(made, job[-1])
        g = guard(part, allow_waiting, only_start)
        pace.watch(part, job[-1], place, method)
        g.begin(job, place, letter)
        extra, masked, notes = {}, method.endswith(table.MASK), None
        if task == 'sleeve off':
            notes = beside.Beside(lambda: g.grips).install(masked)
        if task.startswith('sleeve'):
            from tools.compare import run as command
            from tools.firm_contacts import through
            inner, whole = command.one, {}

            def keep(j):
                whole.update(inner(j))
                return dict(whole)
            command.one, os.environ['TASK'] = keep, task                    # TASK: for the crossing count only
            try:
                from tools.fair.changes import changed
                with changed(task, ['no force'] * masked):
                    seen = through.one(job)
            finally:
                command.one = inner
                del os.environ['TASK']
            r, extra = whole, dict(crossed=whole.get('crossed', ''), crossed_start=whole.get('crossed_start', ''), crossed_old=seen['through'], left_at_cm=seen['left_at_cm'])
        else:
            from tools.skin_contact import run as skins
            r = skins.one(job)
    except (check.Enough, check.LeftOut) as x:                               # LeftOut: the start is not the plan's; it goes by the start alone, so no method runs with this person
        r = dict(robot=job[0] if task == 'sleeve on' else job[1], cond=job[1] if task == 'sleeve on' else job[2] if task == 'sleeve off' else place, person=job[-1], good=0, good15=0, error='', start=str(x) or g.why, **g.about())
    except check.Mismatch as x:
        return dict(stop='%s, person %s, %s%s: %s' % (part, job[-1], method, ', ' + place if place else '', x))
    if str(r.get('error')).startswith(('Closed', 'NoForce')):                  # the scene was asked for somebody else than this run's person, or read a force that is no number: a fault of the program, no miss
        return dict(stop='%s, person %s, %s: %s' % (part, job[-1], method, r['error']))
    if r.get('error') and r.get('start'):                                     # a robot without a starting posture, or a crash while the sleeve goes on: a miss of this method, never somebody who was left out. Only ``LeftOut`` leaves out
        r = dict(r, start='', good=0, good15=0)
    if not g.start and not r.get('error'):
        return dict(stop='%s, person %s, %s: the run went past the check without being read' % (part, job[-1], method))
    if g.why and not r.get('start') and not r.get('error'):
        return dict(stop='%s, person %s, %s: the method ran although the start has: %s' % (part, job[-1], method, g.why))
    if g.start and not only_start and not r.get('error') and float(r.get('cloth_n') or 0) > 0 and not g.shared:
        return dict(stop='%s, person %s, %s: the cloth pressed, but its points\' stiffness was never shared out' % (part, job[-1], method))
    if task == 'sleeve off' and letter in 'CY' and not only_start and not r.get('error') and not r.get('start') and not g.own_seen:
        return dict(stop='%s, person %s, %s: the controller\'s own 2 cm were never read' % (part, job[-1], method))
    if letter == 'Y' and not only_start and not r.get('error') and not r.get('start') and not any(x[0].startswith('gives way: orders of the pull') for x in g.items):
        return dict(stop='%s, person %s, %s: nobody saw what the controller that gives way did' % (part, job[-1], method))
    never = ''
    if task == 'sleeve off' and not only_start and not r.get('error') and not r.get('start') and not g.grips:      # the garment lets go of the sleeve also when the fingers close on nothing: what the hand never held it did not take off
        never = 'would have counted' if int(r['good15']) else 'yes'
        r = dict(r, good=0, good15=0)
    if not only_start:
        good = [int(r[k]) for k in ('good', 'good15')]
        if any(ok and float(r['peak_n']) > most + 0.005 for ok, most in zip(good, table.LIMITS)) or good[0] > good[1]:
            return dict(stop='%s, person %s, %s: scored good with %s N' % (part, job[-1], method, r['peak_n']))
    if notes and not only_start:
        more, odd = notes.row(dict(r, **extra))
        if letter in 'PM' and not r.get('start') and (not notes.looks and not r.get('error') or notes.other) or letter not in 'PM' and notes.looks:      # what it read before a crash counts too
            odd = 'the network looked %d times, %d times it did not read %s' % (notes.looks, notes.other, '0' if masked else 'the force there was')
        if odd:
            return dict(stop='%s, person %s, %s: %s' % (part, job[-1], method, odd))
        r = dict(r, **more)
    r = dict(r, **extra, task=task, method=method, sizes=body, body=made['body'], step=table.switches(part)['ASSISTIVE_STEP'], more='', part=part, letter=letter, room_mm=g.room, start_sum=g.start, model_sum=g.model, checked=len(g.items),
             waiting='; '.join(sorted({x[0] for x in g.later})), pressed_once=g.shared, grips=g.grips, grips_how='; '.join(g.how), never_held=never, **g.prepared(), impairment=g.ill, commit=made['commit'], machine=made['machine'])
    return dict(row={k: r.get(k, '') for k in fields()}, items=[list(x) for x in g.items])


def other_starts(rows):
    """The people for whom two methods did not begin from the same state, or one began and another did not."""
    starts = {}
    for r in rows:
        if r['start_sum'] or 'InitialPose' in r['error']:                    # a method that crashed before the start says nothing here; it is a failed row
            starts.setdefault((str(r['person']), r['cond'] if r['part'].startswith('towel') else ''), {}).setdefault((r['start_sum'], r['model_sum'], r['start'], r['impairment']), []).append(r['method'])
    return {k: v for k, v in starts.items() if len(v) > 1}


def count(rows, jobs):
    """(planned, finished, failed, missing) and the missing ones. Failed: a row with an error; it counts as a miss and is not run again."""
    have = {key_of(r): r for r in rows}
    missing = [k for k in jobs if k not in have]
    failed = sum(bool(r['error']) for r in rows)
    return (len(jobs), len(rows) - failed, failed, len(missing)), missing


def covered(text):
    """A text that may name an outcome, for the log of a rehearsal or of the final runs: nobody reads it by looking, and who has to repair something can (base64 -d)."""
    return 'the reason may name an outcome, so it is covered: ' + base64.b64encode(text.encode()).decode()


def said_of(row, stage, starts=False):
    """A finished run's line in the log. In a rehearsal and in the final runs it says that the run is done and nothing of what came out: nobody is to see a result before all are there."""
    said = 'done' if stage != 'check' else (row['error'] or 'read, start %s' % row['start_sum']) if starts else 'good at 10 N %s, 15 N %s, %s N %s' % (row['good'], row['good15'], row['peak_n'], row['error'])
    return '%s %s %s: %s' % (row['person'], row['cond'], row['method'], said)


def inside(a):
    """One part, in a process whose environment is the table's."""
    import mujoco
    import numpy

    from tools.compare import plan
    from tools.compare.sizes import body as body_name
    part, stage = a.part, a.stage
    wrong = check.environment(part) + check.program() + check.rules(table.split(part)[0])
    methods = methods_for(part, a.methods.split(',') if a.methods else None)
    wrong += check.networks(methods)
    need(not wrong, 'nothing was run: ' + check.said(wrong))
    commit, table_sum = check.git('rev-parse', 'HEAD'), check.sha(table.__file__)
    people = share_of(people_for(stage, a.people), a.share)
    if stage != 'check':
        need(not a.methods and not a.starts, 'the plan says which methods run, not the command line')
        need(not table.WAITS, 'repairs that are not merged yet: %s' % table.WAITS)
        need(not table.OPEN, 'the plan leaves open: ' + ' | '.join(table.OPEN))
        allowed(go_ahead(), stage, commit, table_sum)
    jobs = planned(part, methods, people)
    made = dict(part=part, stage=stage, commit=commit, machine='%s, %s, %s' % (platform.node(), platform.machine(), processor()), mujoco=mujoco.__version__, numpy=numpy.__version__, table=table_sum, methods=list(methods), people='%d-%d' % (people[0], people[-1]), share=a.share or '',
                files={f: table.FILES[f] for f in filter(None, map(check.network, methods))}, starts=a.starts, switches={k: v for k, v in table.switches(part).items() if v is not None}, body=body_name(), time=time.strftime('%Y-%m-%d %H:%M:%S %z'))
    os.makedirs(a.out, exist_ok=True)
    out = os.path.join(a.out, file_of(stage, part, a.starts, a.share))
    lock, note, rows = plan.alone(out), out + '.txt', []                     # noqa: F841  (held until the end)
    before = json.load(open(note)) if os.path.exists(note) else []
    if os.path.exists(out):
        other = [k for b in before for k in SAME if b.get(k) != made[k]]
        need(before and not other, 'the rows in %s were made with another %s' % (out, ', '.join(sorted(set(other))) or 'program: they have no note'))
        rows = recovered(out, stage != 'check')
        plan.check([key_of(r) for r in rows], jobs, False)
        for r, line in zip(rows, records(out, rows, stage != 'check')):
            wrong = '' if a.starts else doubtful(r, json.loads(line)['items'], made)
            need(not wrong, 'the row of person %s, %s in %s cannot stay: %s' % (r['person'], r['method'], out, wrong if stage == 'check' else covered(wrong)))
        need(not other_starts(rows), 'the rows in %s are of people whose methods did not begin from the same state; nothing goes on from there: %s' % (out, ' '.join(' '.join(k) for k in other_starts(rows))))
    plan.write_note(note, [*before, dict(made, rows_before=len(rows))])
    have, stop = {key_of(r) for r in rows}, ''
    work = [(part, methods[k[0]], k[0], k[1], j, made, stage == 'check', a.starts) for k, j in jobs.items() if k not in have]
    with open(out, 'a', newline='') as f, open(out[:-4] + '_read.jsonl', 'a') as g:
        w = csv.DictWriter(f, fields())
        if not f.tell():
            w.writeheader()
            keep(f)
        for r in fresh(work, a.workers):
            stop = r.get('stop', '') or ('less than %.0f GB free on the disk' % FREE if shutil.disk_usage(a.out).free < FREE * 1e9 else '')
            if stop:
                break
            row = text_of(r['row'])
            wrong = '' if a.starts else doubtful(row, r['items'], made)
            if wrong:
                stop = 'the row of person %s, %s contradicts itself or the plan: %s' % (row['person'], row['method'], wrong)
                break
            g.write(json.dumps(dict(method=row['method'], person=r['row']['person'], cond=row['cond'], items=r['items']), default=float) + '\n')
            keep(g)                                                         # the record first: see ``recovered``
            w.writerow(row)
            keep(f)
            rows.append(row)
            print('%s  %d of %d  %s' % (time.strftime('%H:%M:%S'), len(rows), len(jobs), said_of(r['row'], stage, a.starts)), flush=True)
            odd = other_starts(rows)
            if odd:
                k, v = next(iter(odd.items()))
                stop = 'person %s did not begin from the same state with every method: %s' % (' '.join(k), v)
                break
    (n, done, failed, gone), missing = count(rows, jobs)
    print('%s: planned %d, finished %d, failed %d, missing %d' % (part, n, done, failed, gone) if stage == 'check' else '%s: planned %d, done %d, missing %d' % (part, n, done + failed, gone))
    print('STARTS DIFFER' if other_starts(rows) else 'starts: all the same for every method' + (', %d people or places' % len({(r['person'], r['cond']) for r in rows if r['start_sum']}) if stage == 'check' else ''))
    late = sorted({x for r in rows for x in r['waiting'].split('; ') if x})
    if late:
        print('NOT THE PLAN\'S YET, waiting for a repair: ' + '; '.join(late))
    if part.startswith('sleeve') and stage == 'check':                       # a robot without a starting posture is a miss: in a rehearsal and in the final runs nothing is said of single people
        off, all_ = {r['person']: r['start'] for r in rows if r['start']}, {r['person'] for r in rows}
        print('left out for every method, the start is not the plan\'s: %d of %d people%s' % (len(off), len(all_), ''.join('\n  %s: %s' % x for x in sorted(off.items()))))
        kinds = {r['person']: r['impairment'].split(' ')[0] for r in rows if r['impairment']}
        print('impairments: ' + ', '.join('%s %d' % (k, list(kinds.values()).count(k)) for k in sorted(set(kinds.values()))))
    if stop:
        print('STOPPED: ' + (stop if stage == 'check' or stop.startswith(('less than', 'a run was killed')) else covered(stop)))
        return 3
    if missing:
        print('MISSING, first: %s. The same command goes on' % (missing[0],))
        return 4
    return 0


def _send(pipe, w):
    try:
        pipe.send(one(w))
    except BaseException as x:                                             # noqa: BLE001
        pipe.send(dict(stop='%s: %s' % (type(x).__name__, x)))
    pipe.close()


def fresh(work, workers, call=_send):
    """The results of ``one``, every run in a process of its own. A process that is killed from outside ends the batch instead of keeping it waiting.
    (Not concurrent.futures: with one run a process its pool stood still, seen on 28 December.)"""
    from multiprocessing.connection import wait
    ctx, left, busy = mp.get_context('spawn'), list(reversed(work)), {}
    try:
        while left or busy:
            while left and len(busy) < workers:
                mine, its = ctx.Pipe(False)
                p = ctx.Process(target=call, args=(its, left.pop()), daemon=True)
                p.start()
                its.close()
                busy[mine] = p
            for pipe in wait(list(busy)):
                p = busy.pop(pipe)
                try:
                    r = pipe.recv()
                except EOFError:
                    r = dict(stop='a run was killed from outside; nothing is lost, the same command goes on')
                p.join()
                yield r
    finally:                                                                # after a stop nobody needs the runs that are under way
        for p in busy.values():
            p.terminate()


def clean(part, environ=None):
    """The environment of a part: the table's switches and nothing of the shell that a simulation could read."""
    environ = os.environ if environ is None else environ
    env = {k: environ[k] for k in KEEP if k in environ}
    env.update({k: v for k, v in table.switches(part).items() if v is not None})
    return dict(env, PYTHONPATH=ROOT, OMP_NUM_THREADS='1', PYTHONNOUSERSITE='1', PYTHONHASHSEED='0', PAPER1_INSIDE='1')


def show():
    print(table.PLAN)
    for part in table.PARTS:
        print('\n' + part)
        for m, k in methods_for(part).items():
            wrong = check.networks([m])
            print('  %s  %s%s' % (k, m, '' if not wrong else '   <-- ' + check.said(wrong)))
    print('\nwaiting for a repair: %s\nopen:' % (table.WAITS or 'nothing'))
    for x in table.OPEN:
        print('  - ' + x)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--stage', choices=('check', *table.BLOCKS), default='check')
    a.add_argument('--part', action='append', help='one of: %s. More than once: one after the other. Left out: all four' % '; '.join(table.PARTS))
    a.add_argument('--people', help='only for a check')
    a.add_argument('--methods', help='only for a check: letters, e.g. S,C')
    a.add_argument('--starts', action='store_true', help='only for a check: every method up to its first order')
    a.add_argument('--workers', type=int, default=1)
    a.add_argument('--out', help='a folder')
    a.add_argument('--share', help='only this part of the people, with all methods: 2/5 is the second of five. Every share needs the go-ahead')
    a.add_argument('--list', action='store_true')
    a = a.parse_args()
    if a.list:
        return show()
    try:
        need(a.out, '--out FOLDER')
        parts = a.part or list(table.PARTS)
        for p in parts:
            table.split(p)
        if os.environ.get('PAPER1_INSIDE') and len(parts) == 1:
            a.part = parts[0]
            return inside(a)
        share_of(people_for(a.stage, a.people), a.share)                    # before anything starts
        for p in parts:
            args = [sys.executable, '-W', 'ignore', '-m', 'tools.paper1.run', '--stage', a.stage, '--part', p, '--workers', str(a.workers), '--out', os.path.abspath(a.out)]
            args += [x for k in ('people', 'methods', 'share') if getattr(a, k) for x in ('--' + k, getattr(a, k))] + ['--starts'] * a.starts
            code = subprocess.run(args, env=clean(p), cwd=ROOT).returncode
            if code:
                return code                                                 # a value that is wrong stops everything after it too
        return 0
    except (Refused, NotThePlan) as x:
        print('REFUSED: %s' % x)
        return 2


if __name__ == '__main__':
    from tools.paper1 import run                                            # the workers find ``one`` by this module's name
    sys.exit(run.main())
