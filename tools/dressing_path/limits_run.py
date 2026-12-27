"""Card 487: the slow-down rule (damper.py) with and without the joints' limits, on the same people, for every method alike.

    python -m tools.dressing_path.limits_run jobs "sleeve on" usual 692000-692199 BASE.csv JOBS.json      # what runs: PLAN_LIMITS.md; as long as BASE.csv is not there the rule as it was, then the repair
    python -m tools.dressing_path.limits_run run OUT.csv usual|real 4 JOBS.json      # each job: [task, method, person, skin, version]; goes on where it stopped

version: base (the rule as it was), limits (card 472's repair in every step), needed (only in steps in which the old rule counts on a joint that cannot go so far), needed+chair, needed+done, needed+free, or several together, and needed+shake, the control for them (card 499), sham:K (the old rule, every movement it hands out
shaken by 1e-3 of the largest: what vanishes by itself when anything changes).
Beside what every row has: calls (steps in which the rule had a part of the robot within 8 cm of the person), past (those in which the old rule's answer counts on a joint that cannot go so far), press_* (steps that
began with more than 5 N by the robot itself), and at the hardest of them who pressed whom and how far the robot was told it was.
"""
import csv
import json
import multiprocessing as mp
import os
import sys

FIELDS = ('task', 'sizes', 'body', 'skin', 'step', 'version', 'method', 'person', 'robot', 'cond', 'good', 'good15', 'up', 'peak_n', 'cloth_n', 'robot_n', 'at', 'start', 'arm_cm', 'error', 'seconds',
          'calls', 'past', 'press_steps', 'press_past', 'press_near', 'pair', 'told_cm', 'true_cm', 'trace', 'chair', 'free', 'done')
NOW, SEEN = {}, []
P = 'tools/compare/policies/'
METHODS = {('sleeve on', 'usual'): ('way, by the elbow', 'follows|slow=0.03', *('%s=%ssleeve_on_%s0.npz|slow=0.03' % (k, P, n) for k, n in (('rl', 'ppo'), ('copy', 'copied'), ('diffusion', 'diffusion')))),
           ('sleeve on', 'real'): ('way, by the elbow', 'follows, tuned for real sizes|slow=0.03', 'rl=' + P + 'sleeve_on_repaired_body_ppo0.npz|slow=0.03', 'copy=' + P + 'sleeve_on_real_sizes_copied0.npz|slow=0.03',
                                   'diffusion=' + P + 'sleeve_on_real_sizes_diffusion0.npz|slow=0.03'),
           ('sleeve off', 'usual'): ('script|slow=0.03', 'follows|slow=0.03', 'rl=' + P + 'sleeve_off_ppo0.npz|slow=0.03'),
           ('sleeve off', 'real'): ('script, thick bodies|slow=0.03', 'follows, tuned for real sizes|slow=0.03', 'rl=' + P + 'sleeve_off_real_sizes_ppo0.npz|slow=0.03')}


def watch():
    """Puts a look at every call of the rule, and the version of this run, around it."""
    import mujoco
    import numpy as np

    from tools.dressing_path import damper
    if hasattr(damper, 'as_written'):
        return
    rule, keep = damper.damped, damper.when_done
    damper.as_written = rule

    def switched(chair, free):
        os.environ['ASSISTIVE_CHAIR'], os.environ['ASSISTIVE_FREE'] = 'needed' if chair else '', '0.001' if free else ''

    def when_done(u, act):                                              # counts the steps in which the repair for a method that is done would do something, whether it is on or not
        NOW['quiet'] = True
        switched('+chair' in NOW['version'], '+free' in NOW['version'] or '+done' not in NOW['version'])
        x = keep(u, act)
        NOW['quiet'], NOW['done'] = False, NOW['done'] + int(np.any(x) and not np.any(act))
        return x if '+done' in NOW['version'] else act
    damper.when_done = when_done

    def damped(u, act, J, *a, **k):
        m, d, v = u.sim.model, u.sim.data, NOW['version'].partition('+')[0]
        low, up = damper.can_go(u, damper.SHARE * u.ACTION_REPEAT * u.ACTION_SCALE * u.action_scale())
        if NOW['quiet']:
            return rule(u, act, J, *a, **{**k, 'limits': 'needed'})
        switched(False, False)
        x = rule(u, act, J, *a, **{**k, 'limits': False})
        near = x is not act
        row = [float(getattr(u, 'robot_force_newtons', 0) or 0), int(near), int(near and bool((x > up + 1e-6).any() or (x < low - 1e-6).any())), int(bool(((up < 0.05) | (low > -0.05)).any()))]
        if row[0] > 5:
            g, h = (int(i) for i in max(u.sim.contacts(u.robot_geoms, u.human_geoms), key=lambda c: c[3])[:2])
            wrong, seg = u.__dict__.get('told_wrong'), np.zeros(6)
            wrong, true = np.zeros(3) if wrong is None else wrong, mujoco.mj_geomDistance(m, d, g, h, 0.1, seg)
            d.geom_xpos[h] += wrong
            told = mujoco.mj_geomDistance(m, d, g, h, 0.1, seg)
            d.geom_xpos[h] -= wrong
            row += ['>'.join(m.body(m.geom_bodyid[i]).name.split('/')[-1] for i in (g, h)), round(100 * told, 1), round(100 * true, 1)]
        SEEN.append(row)
        if v == 'needed':                                               # what each repair of card 499 would change in this step, whether it is on or not
            plain, on = rule(u, act, J, *a, **{**k, 'limits': v}), ('+chair' in NOW['version'], '+free' in NOW['version'])
            for name, one_on in (('chair', (True, False)), ('free', (False, True))):
                switched(*one_on)
                NOW[name] += int(not np.array_equal(plain, rule(u, act, J, *a, **{**k, 'limits': v})))
            switched(*on)
            x = rule(u, act, J, *a, **{**k, 'limits': v})
            return x + NOW['rng'].normal(0, 1e-3, len(x)) if '+shake' in NOW['version'] and near else x
        if v == 'limits':
            return rule(u, act, J, *a, **{**k, 'limits': True})
        return x + NOW['rng'].normal(0, 1e-3, len(x)) if v.startswith('sham') and near else x
    damper.damped = damped


def one(job):
    import numpy as np

    from tools.compare import others, run, sizes
    from tools.dressing_path.run import ROBOTS, SIX
    task, method, p, skin, version = job
    assert p not in run.LOCKED
    os.environ['ASSISTIVE_MORE'] = '|friction=0.65' if skin == 'moist' else ''
    os.environ['ASSISTIVE_START'] = 'way' if task == 'sleeve off' and sizes.chosen() == 'real' else ''
    os.environ['ASSISTIVE_DONE'] = '1'                                  # ``watch`` decides
    watch()
    SEEN.clear()
    NOW.update(chair=0, free=0, done=0, quiet=False)
    NOW.update(version=version, rng=np.random.default_rng([487, p, int(version.partition(':')[2] or 0)]))
    r = run.one((task, ROBOTS[p % 5], others.ARMS[p // 5 % 4], method, p) if task == 'sleeve off' else (ROBOTS[p % 5], SIX[p // 5 % 6], method, p))
    hot = [x for x in SEEN if x[0] > 5]
    r.update(task=task, sizes=sizes.chosen(), body=sizes.body(), skin=skin, step=os.environ['ASSISTIVE_STEP'], version=version, calls=sum(x[1] for x in SEEN), past=sum(x[2] for x in SEEN),
             press_steps=len(hot), press_past=sum(x[2] for x in hot), press_near=sum(x[3] for x in hot), chair=NOW['chair'], free=NOW['free'], done=NOW['done'])
    if hot:
        r['pair'], r['told_cm'], r['true_cm'] = max(hot, key=lambda x: x[0])[4:]
        k = next(k for k, x in enumerate(SEEN) if x[0] > 5)
        r['trace'] = json.dumps([k] + [[round(x[0]), *x[1:4]] for x in SEEN[max(0, k - 6):k + 10]])
    return {k: ' '.join(v.split()) if isinstance(v, str) else v for k, v in r.items()}


def rows(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return list(csv.DictReader(f))


def run(out, size, workers, jobs):
    os.environ.update(ASSISTIVE_FRICTION='true', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', ASSISTIVE_STEP='0.005', ASSISTIVE_SIZES=size, ASSISTIVE_LIMITS='0',
                      **{k: '' for k in ('ASSISTIVE_ARM', 'ASSISTIVE_GIVES', 'ASSISTIVE_WRONG', 'ASSISTIVE_SCENE')})
    os.environ.pop('ASSISTIVE_BODY', None)
    if size == 'real':
        os.environ.update(ASSISTIVE_BODY='real', ASSISTIVE_CHEST='measured')
    have = {(r['task'], r['method'], int(r['person']), r['skin'], r['version']) for r in rows(out)}
    J = [j for j in json.load(open(jobs)) if tuple(j) not in have]
    if size == 'real':                                                  # every person is a scene of their own
        J.sort(key=lambda j: (j[0], j[2]))
    new = not os.path.exists(out)
    with open(out, 'a', newline='') as f, mp.get_context('spawn').Pool(workers, maxtasksperchild=8) as pool:
        w = csv.DictWriter(f, FIELDS, extrasaction='ignore', restval='')
        if new:
            w.writeheader()
        for r in pool.imap_unordered(one, J, chunksize=1 if size == 'usual' else 2):
            w.writerow(r)
            f.flush()


def jobs(task, size, first, last, base, out):
    """Without the rows of ``base``: the rule as it was, on everybody. With them: the repair on everybody for whom the rule ever counted on a joint that cannot go so far, and on every tenth of the others, who must come
    out the same: for them ``needed`` never does anything."""
    if not os.path.exists(base):
        J = [[task, m, p, 'dry', 'base'] for p in range(first, last + 1) for m in METHODS[task, size]]
    else:
        R = [r for r in rows(base) if r['version'] == 'base' and r['task'] == task and first <= int(r['person']) <= last]
        J = [[task, r['method'], int(r['person']), 'dry', 'needed'] for r in R if not r['start'] and (r['error'] or int(r['past']) or int(r['person']) % 10 == 0)]
    json.dump(J, open(out, 'w'))
    print(len(J), 'runs')


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5])
    else:
        jobs(sys.argv[2], sys.argv[3], *map(int, sys.argv[4].split('-')), sys.argv[5], sys.argv[6])
