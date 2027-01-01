"""One command for the cloth tasks and every method (card 389).

    python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task "sleeve on" --methods "nothing;straight;script" --people 446000-446059 --workers 8 --out rows.csv
    python -m tools.compare.run --summarize rows.csv

Real sizes of US adults instead of the usual body, for every task and method (card 423, tools/compare/sizes.py): --sizes real
Sleeve off with today's script to put the sleeve on: --start today. A file that exists is gone on with: only the missing runs are made.

Each person once with every method; robots and kinds of arm in turn, so every method meets the same scenes. Good: the task's own rule, with at most 10 N on the person in every task; beside it the
same runs with at most 15 N (``good15``; Naveen, 24 December: the paper shows both).

Started again with the same --out it goes on where it stopped: nobody who has a row runs again. Beside the rows, OUT.csv.txt says which commit, machine, body and friction made them. ``raw`` keeps all the
numbers of a run, so that another limit can be counted later without another run. ``--final`` also asks for the settings of the comparison and for committed code (card 414).
"""
import argparse
import csv
import json
import math
import multiprocessing as mp
import os
import platform
import subprocess
import time
from collections import Counter

os.environ.setdefault('OMP_NUM_THREADS', '1')

from assistive_mujoco import closed                                                                     # noqa: E402
from tools.dressing_path.run import ROBOTS, SIX                                                          # noqa: E402

FIELDS = ('task', 'robot', 'cond', 'method', 'person', 'good', 'good15', 'up', 'peak_n', 'steps', 'error', 'cloth_n', 'robot_n', 'gender', 'arm_mm', 'at', 'start', 'body', 'sizes', 'more', 'step', 'percentile', 'arm_cm', 'waist_cm', 'seconds', 'raw')
LOCKED = frozenset(p for lo, hi in closed.PEOPLE for p in range(lo, hi + 1))                  # nobody runs these, and every scene refuses them by itself (assistive_mujoco/closed.py); 133 of the first block met a gown once (card 359)

DRY = 0.39                             # the sleeve's friction as it always was: dry skin


def skin(task):
    """``--more friction=0.65``: moist skin, for the sleeves (card 432; bib, blanket and towel read it in their way's text). No method is told. A sleeve that comes off went on over dry skin, so that the
    start is the same for both: TwoGripSleeve changes the friction when the robot begins."""
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    from tools.sleeve_off.grip import TwoGripSleeve
    x = float(dict(m.split('=', 1) for m in os.environ.get('ASSISTIVE_MORE', '').split('|') if m).get('friction', DRY))
    TwoGripSleeve.SKIN, Sleeve.FRICTION = (x, DRY) if task == 'sleeve off' else (None, x)


def one(job):
    from tools.compare import others, sizes, sleeve
    from tools.firm_contacts import crossing
    t, watched = time.time(), job[0] not in ('bib', 'blanket', 'towel') and crossing.wanted()
    if watched:                                                         # card 531: every triangle of the sleeve against the arm, the whole run
        crossing.install()
        crossing.clear()
    sizes.finer(os.environ.get('ASSISTIVE_STEP'))
    if job[0] not in ('bib', 'blanket', 'towel'):                       # those three read the largest force at every physics step by themselves; the sleeves read it every 0.1 s until card 389
        from assistive_mujoco.envs.dressing import DressingEnv
        DressingEnv.EVERY_PHYSICS_STEP = True
        skin(job[0])
    if job[0] in others.TASKS:
        r = others.episode(job)
    elif job[2] == others.CAMERA:
        from tools.by_sight.sleeve import episode
        r = dict(episode((*job[:2], 'camera', job[3])), method=job[2])
    else:
        r = sleeve.episode(job)
    if watched:
        r = crossing.judged(r)
        r['raw'] = json.dumps(dict(json.loads(r.get('raw') or '{}'), **{k: r[k] for k in crossing.SEEN if k in r}), default=float)
    r = dict(r, **sizes.about(r['person'], r.get('gender')), seconds=round(time.time() - t))
    if not sizes.fits(r):
        raise RuntimeError('person %s: the arm is %s mm thick, the row would say %s cm round: not the body it is called' % (r['person'], r['arm_mm'], r['arm_cm']))
    return {k: ' '.join(v.split()) if isinstance(v, str) else v for k, v in r.items()}                   # a row is one line


def several(jobs):
    return [one(j) for j in jobs]


def made(jobs, workers, few):
    """The rows, group by group. A Pool waits for ever for the runs of a worker that was killed from outside (no memory left); here everything stops then, and the same command goes on."""
    with mp.get_context('spawn').Pool(workers, maxtasksperchild=few) as pool:
        rows, seen, left = pool.imap_unordered(several, jobs), {}, len(jobs)
        while left:
            seen.update((w.pid, w) for w in list(pool._pool))
            ended = {p: w.exitcode for p, w in seen.items() if w.exitcode is not None}
            if any(ended.values()):
                raise RuntimeError('a worker was killed (%s); nothing is lost: the same command goes on' % next(c for c in ended.values() if c))
            for p in ended:                                             # each one kept two files open: after 500 workers a long run stood still (27 December)
                del seen[p]
            try:
                some = rows.next(timeout=1)
            except mp.TimeoutError:
                continue
            left -= 1
            yield some


def jobs_of(task, methods, people):
    if task != 'sleeve on':
        from tools.compare.others import jobs
        return [[j] for j in jobs(task, methods, people)]
    scenes = {}
    for p in people:                                                    # the robot changes with every person, the arm with every five: all 30 pairs come up
        scenes.setdefault((ROBOTS[p % 5], SIX[p // 5 % 6]), []).append(p)
    J = [[(*s, m, p) for p in P for m in methods] for s, P in scenes.items()]
    return [j[i:i + 12] for j in J for i in range(0, len(j), 12)]


def made_by(task, size, final):
    """What made the rows. The final test runs once, so it does not start with another physics, another body or code that is not committed."""
    import mujoco

    from tools.compare.sizes import BODY, body

    def git(*x):
        return subprocess.run(('git', *x), capture_output=True, text=True).stdout.strip()
    old = dict(x.split('=') for x in os.environ.get('FRICTION', '').split(',') if x)                     # tools/friction/friction.py
    true = os.environ.get('ASSISTIVE_FRICTION') == 'true' or (old.get('cone'), old.get('impratio')) == ('1', '100')
    r = dict(time=time.strftime('%Y-%m-%d %H:%M:%S %z'), commit=git('rev-parse', 'HEAD'), changed=git('status', '--porcelain', '--untracked-files=no').splitlines(), machine='%s, %s' % (platform.node(), platform.machine()),
             mujoco=mujoco.__version__, friction='true' if true else 'old', body=body())
    want = 'real, measured chest' if size == 'real' else BODY[task]
    wrong = [x for x in ('MuJoCo is %s, not 4.2.0' % r['mujoco'] if r['mujoco'] != '4.2.0' else '', 'friction is not true: ASSISTIVE_FRICTION=true' if not true else '',
                         'body is %s, not %s' % (r['body'], want) if r['body'] != want else '', 'code is not committed: %s' % r['changed'] if r['changed'] or not r['commit'] else '') if x]
    if final and wrong:
        raise RuntimeError('not for the final test: ' + '; '.join(wrong))
    for x in wrong:
        print('note:', x)
    return dict(r, not_as_the_comparison=wrong)


def key_of(task, method, cond, person):
    return method, cond if task == 'towel' else '', str(person)


def sign(b, w):
    n = b + w
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, w) + 1)) / 2 ** n) if n else 1.0


def summarize(path, against='script'):
    with open(path) as f:
        R = [r for r in csv.DictReader(f)]
    for task in dict.fromkeys(r['task'] for r in R):
        T = [r for r in R if r['task'] == task and not r['start']]      # a sleeve that was not on cannot come off
        key = lambda r: (r['person'], r['cond'] if task == 'towel' else '')                              # noqa: E731
        G = {(r['method'], key(r)): int(r['good']) for r in T}
        names = sorted({r['method'] for r in T}, key=lambda m: -sum(int(r['good']) for r in T if r['method'] == m))
        print('%s, body: %s' % (task, ', '.join({r['body'] for r in T})))
        for m in names:
            S = [r for r in T if r['method'] == m]
            n, P = sum(int(r['good']) for r in S), [key(r) for r in S if (against, key(r)) in G]
            b, w = (sum(G[m, p] > G[against, p] for p in P), sum(G[m, p] < G[against, p] for p in P))
            by = {b: [int(r['good']) for r in S if (r['robot'] or r['cond']) == b] for b in sorted({r['robot'] or r['cond'] for r in S})}
            more = [int(r['good15']) for r in S if r.get('good15')]                                      # rows from before 24 December do not have it
            print('  %-28s good %3.0f %% (%d of %d) | with 15 N %s | over 10 N %d, stopped or no start %d | against %s: better %d, worse %d, p = %.2g | %s' % (
                m, 100 * n / len(S), n, len(S), '%.0f %% (%d of %d)' % (100 * sum(more) / len(more), sum(more), len(more)) if more else '-', sum(float(r['peak_n'] or 0) > 10 and not r['error'] for r in S), sum(bool(r['error']) for r in S), against, b, w, sign(b, w), ', '.join('%s %d/%d' % (k, sum(v), len(v)) for k, v in by.items())))


def main():
    p = a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--task', default='sleeve on')
    a.add_argument('--methods', default='nothing;straight;script')
    a.add_argument('--people')
    a.add_argument('--final', action='store_true', help='as the plan says it, with committed code; its people are closed since the final test of December 2026')
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--sizes', default='usual', choices=('usual', 'real'), help='real: every part of the body as thick as US adults have it')
    a.add_argument('--start', default='', choices=('', 'today', 'way'), help='sleeve off: who puts the sleeve on')
    a.add_argument('--scene', default='', choices=('', 'final'), help='bib, blanket, towel: the scene as cards 415 and 424 left it, for every method (others.FINAL)')
    a.add_argument('--more', default='', help="bib, blanket, towel: put behind the text of every way, e.g. 'density=0.2'; 'friction=0.65' is moist skin, for every task (card 432); sleeve on: 'wrong=0.04', every method is told the arm this far off (m), from the same start; or 'arm=tremor=2', 'arm=weak=0.25', 'arm=limits=0.5', 'arm=healthy=1', the same people with another arm ('arm=limits=0.5|friction=0.65': with moist skin, too); 'arm=gives=held', 'arm=gives=weak', 'arm=gives=relaxed': a healthy arm that gives way when the cloth pulls (gives_way.py)")
    a.add_argument('--step', default='', help='the physics step in seconds, in place of 0.01 (bib 0.005); a check, not for comparisons')
    a.add_argument('--conds', default='', help='towel: only these parts of the body; sleeve on: only these kinds of person')
    a.add_argument('--out')
    a.add_argument('--summarize')
    a.add_argument('--plan', help='the file that says what runs (plan.py); needs --part')
    a.add_argument('--part')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    from tools.compare import plan, sizes
    fixed = {}
    plan.need(a.plan or not a.final, 'the final test runs only from its plan: --plan FILE --part NAME')
    if a.plan:                                                          # nothing of the runs comes from the command line but the people of a practice
        said = [x for x in ('task', 'methods', 'sizes', 'step', 'more', 'start', 'scene', 'conds') if getattr(a, x) != p.get_default(x)]
        plan.need(not said and not (a.final and a.people), 'the plan says this, not the command line: ' + ', '.join(said or ['people']))
        fixed = plan.read(a.plan, a.part, a.final)
        a.task, a.sizes, a.step, a.more, a.start, a.scene, a.methods = *(fixed[k] for k in ('task', 'sizes', 'step', 'more', 'start', 'scene')), ';'.join(fixed['methods'])
        a.people = fixed['people'] if a.final else a.people
        os.environ['ASSISTIVE_BODY'] = sizes.BODY[a.task]
    lo, hi = map(int, a.people.split('-'))
    people = range(lo, hi + 1)
    plan.need(not any(lo <= x <= hi for x in LOCKED), 'these people are locked for the final test')      # with --final too: that test has run (31 December 2026), and the next one belongs to tools/paper1/run.py
    sizes.choose(a.task, a.sizes)
    plan.need(a.task != 'sleeve off' or a.sizes == 'usual' or a.start, 'sleeve off on real sizes needs --start today or way: the other start only has the usual body')
    os.environ['ASSISTIVE_SCENE'] = a.scene
    os.environ['ASSISTIVE_START'], os.environ['ASSISTIVE_MORE'], os.environ['ASSISTIVE_STEP'] = a.start, '|' + a.more if a.more else '', a.step
    methods = a.methods.split(';')
    arm = a.task == 'sleeve on' and a.more.startswith('arm=') and a.more[4:].partition('=')[0] in ('healthy', 'weak', 'limits', 'tremor', 'gives') and a.more.partition('|')[2].partition('=')[0] in ('', 'friction')
    assert a.task != 'sleeve off' or not a.more or a.more.startswith('friction='), 'sleeve off: only friction='
    assert a.task != 'sleeve on' or not a.more or arm or a.more.startswith('friction=') or a.more.startswith('wrong=') and not any(m.startswith(('follows', 'fixed', 'gives way')) for m in methods), 'sleeve on: only arm=, friction=, and wrong= but not for the simple controllers'
    os.environ['ASSISTIVE_WRONG'], os.environ['ASSISTIVE_ARM'] = a.more[6:] if a.task == 'sleeve on' and a.more.startswith('wrong=') else '', a.more[4:].partition('|')[0] if arm else ''
    os.environ['ASSISTIVE_GIVES'] = ''
    if arm and a.more[4:].startswith('gives='):
        from tools.compare.gives_way import KINDS
        kind = a.more[10:].partition('|')[0]
        assert kind in KINDS, a.more
        os.environ['ASSISTIVE_GIVES'], os.environ['ASSISTIVE_ARM'] = kind, 'healthy=1'
    J = [[j for j in some if not a.conds or j[1 if a.task == 'sleeve on' else 2] in a.conds.split(';')] for some in jobs_of(a.task, methods, people)]
    plan.need(any(J), 'nothing to run: nobody of these people has %r' % a.conds) if a.conds else None
    n = 2 if a.task == 'sleeve on' else 3                               # where a job names its method; the towel's condition stands before it
    key = lambda j: key_of(a.task, j[n], j[2] if a.task != 'sleeve on' else '', j[-1])                    # noqa: E731
    of_row = lambda r: key_of(r['task'], r['method'], r['cond'], r['person'])                             # noqa: E731
    expected = {key(j): (j[1], j[2]) if a.task != 'sleeve on' else j[:2] for some in J for j in some}
    by = dict(made_by(a.task, a.sizes, a.final), task=a.task, sizes=a.sizes, step=a.step, more=a.more, start=a.start, scene=a.scene, methods=a.methods, people=a.people, plan=fixed.get('plan', ''), files=fixed.get('files', {}))
    note, have, lock = a.out + '.txt', set(), plan.alone(a.out)          # noqa: F841  held until the end
    if fixed:
        have = plan.may_go_on(a.out, by, expected, of_row)
    if os.path.exists(a.out):
        if not fixed:
            R = plan.rows_of(a.out)
            assert all((r['task'], r['sizes'], r['more'], r['step']) == (a.task, a.sizes, a.more, a.step) for r in R), 'the rows in this file are of something else'
            have = {of_row(r) for r in R}
        with open(a.out, 'rb+') as f:                                   # a line that was cut off when it stopped is not a row
            f.truncate(f.read().rfind(b'\n') + 1)
        with open(a.out) as f:
            assert tuple(csv.DictReader(f).fieldnames or FIELDS) == FIELDS, '%s has other columns: another file, please' % a.out
    before = json.load(open(note)) if os.path.exists(note) else []
    plan.write_note(note, [*before, dict(by, rows_before=len(have))])
    J = [[j for j in some if key(j) not in have] for some in J]
    if a.sizes == 'real' and a.task.startswith('sleeve'):               # every person is a scene of their own: all methods of a person together
        G = {}
        for j in (j for some in J for j in some):
            G.setdefault(j[-1], []).append(j)
        J = list(G.values())
    with open(a.out, 'a', newline='') as f:
        w = csv.DictWriter(f, FIELDS, restval='')
        if not f.tell():
            w.writeheader()
        for some in made([j for j in J if j], a.workers, 20 if a.sizes == 'usual' else 6):
            w.writerows(dict({k: v for k, v in r.items() if k in FIELDS}, task=a.task, body=sizes.body(), sizes=a.sizes, more=a.more, step=a.step) for r in some)
            f.flush()
    if fixed:
        plan.whole(plan.rows_of(a.out), by, expected, of_row)
        print('complete: %d planned runs, each once' % len(expected))
        R = plan.rows_of(a.out)
        for m in methods:                                               # a wrong name or a crash would only look like a bad method
            e = Counter(r['error'].split(':')[0] for r in R if r['method'] == m and r['error'] and 'InitialPose' not in r['error'])
            if e:
                print('LOOK AT THIS: %s stopped with an error %s' % (m, dict(e)))
    summarize(a.out)


if __name__ == '__main__':
    main()
