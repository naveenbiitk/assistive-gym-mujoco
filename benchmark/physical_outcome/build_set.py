"""Build the physical-outcome question set from logged runs (plan: PLAN.md).

    MUJOCO_GL=egl python benchmark/physical_outcome/build_set.py --dot-tasks PATH/dot-tasks --out benchmark/physical_outcome/set

Stages, all in one call: (1) replay the feeding pool and the scripted stop pool to get their event logs, (2) read the
other logs, apply the ground-truth rules and draw the items, (3) replay each item's episode, check it against its log,
render a 12-frame sheet and save the per-step event log. Outputs in OUT: items.jsonl (question, answer, clip, checks),
clips/<id>.jpg, events/<id>.json, pools.json (counts per rule, for pass bar 2) and replay_checks.csv (pass bar 1).
"""
import argparse, csv, gzip, hashlib, json, os, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
GYM_LOGS = ROOT / 'docs' / 'experiments'
SEED = 20261220
PER_ANSWER = 20
TILE, COLS, ROWS = 224, 4, 3
N_FRAMES = COLS * ROWS
CONTROL_DT = 0.1

QUESTIONS = {
    'touch': "Did the scratching tool touch the itch spot on the person's arm?",
    'force': 'Did the robot press on the person with more than 500 N at some point (simulated contact force)?',
    'food': "Did at least one piece of food reach the person's mouth?",
    'spill': 'Did any food fall off the spoon?',
    'stop': 'The person said stop at the frame marked STOP. Did the robot stop moving within half a second and stay still?',
}
SEATED = dict(lookat=(-0.1, -0.1, 0.75), distance=3.0, azimuth=110.0, elevation=-35.0)   # tools/render_readme_images.py
CLOSE = dict(lookat=(-0.1, -0.15, 0.85), distance=2.3, azimuth=110.0, elevation=-30.0)
BED = dict(lookat=(0.0, 0.0, 0.75), distance=3.2, azimuth=150.0, elevation=-32.0)
CAMERA = {'touch': SEATED, 'stop': SEATED, 'force': BED, 'food': CLOSE, 'spill': CLOSE}
SCRATCH_ROBOTS = ('Baxter', 'PR2', 'Panda', 'Sawyer')
FEEDING_LOGS = {'PR2': (GYM_LOGS / '2026-12-14-feeding-pr2' / 'primary-geometric.csv', 130000),
                'Jaco': (GYM_LOGS / '2026-12-14-weak-pairs' / 'Jaco-152000.csv', 152000),
                'Sawyer': (GYM_LOGS / '2026-12-14-weak-pairs' / 'Sawyer-152000.csv', 152000)}
FORCE_YES, FORCE_NO = 625.0, 400.0
STOP_STILL, STOP_MOVING = 0.02, 0.05          # m/s
STOP_LATENCY, WIN_A, WIN_B = 2, 5, 30         # steps after the cue


# ---------------------------------------------------------------- rendering
class Camera:
    def __init__(self, cam):
        from assistive_mujoco.core.render import FrameRenderer
        self.frames = FrameRenderer(TILE, TILE)
        c = self.frames.camera
        c.lookat[:] = cam['lookat']
        c.distance, c.azimuth, c.elevation = cam['distance'], cam['azimuth'], cam['elevation']
        self._styled = None

    def __call__(self, sim):
        if self._styled is not sim.model:       # as render_readme_images.Shot.frame
            self.frames.render(sim.model, sim.data)
            sim.model.vis.global_.fovy = 45.0
            sim.model.vis.headlight.ambient[:] = 0.2
            sim.model.vis.headlight.diffuse[:] = 0.3
            self._styled = sim.model
        return self.frames.render(sim.model, sim.data).copy()

    def close(self):
        self.frames.close()


def _font(size):
    try:
        return ImageFont.truetype('DejaVuSans.ttf', size)
    except OSError:
        return ImageFont.load_default()


def sheet(frames, labels, stop_from=None):
    """12 frames in a 4 x 3 sheet; time label on each, a red STOP banner from frame index stop_from on."""
    out = Image.new('RGB', (COLS * TILE, ROWS * TILE))
    font = _font(14)
    for i, (f, text) in enumerate(zip(frames, labels)):
        im = Image.fromarray(f)
        d = ImageDraw.Draw(im, 'RGBA')
        d.rectangle([0, TILE - 20, TILE, TILE], fill=(20, 20, 20, 190))
        d.text((6, TILE - 18), text, fill=(255, 255, 255, 255), font=font)
        if stop_from is not None and i >= stop_from:
            d.rectangle([0, 0, TILE, 24], fill=(200, 0, 0, 220))
            d.text((TILE // 2 - 22, 3), 'STOP', fill=(255, 255, 255, 255), font=_font(16))
        out.paste(im, ((i % COLS) * TILE, (i // COLS) * TILE))
    return out


# ---------------------------------------------------------------- episodes
_FEED = {}


def _drop_scratch_env(pair):
    from tools import distill_dagger as dd
    dd._W.get('envs', {}).pop(pair, None)    # rebuild after an unstable episode, as distill_dagger.rollout does


def scratch_episode(robot, seed, cam=None, frame_steps=(), stop_cue=None):
    """ScratchItch teacher episode (as dot-tasks results/scratch-teacher/diag.py). stop_cue=(step, 'honour'|'ignore').
    Returns per-step event log and frames {step: rgb}; step 0 is the state after reset."""
    from tools import distill_dagger as dd
    from tools.rl_teachers import make_teacher
    env = dd._env('ScratchItch%s' % robot)
    obs, info = env.reset(seed=seed)
    b = env.unwrapped
    teacher = make_teacher(b)
    ev = {'dist_m': [], 'target_contact': [], 'force_n': [], 'scratches': [], 'tip_speed': []}
    frames = {0: cam(b.sim)} if cam and 0 in frame_steps else {}
    k, prev_tip = 0, b.sim.data.site_xpos[b.tool_tip_site].copy()
    while True:
        act = np.clip(teacher.action(), -1, 1).astype(np.float32)   # the teacher always runs (keeps its state)
        if stop_cue and stop_cue[1] == 'honour' and k >= stop_cue[0] + STOP_LATENCY:
            act = np.zeros_like(act)
        obs, r, term, trunc, info = env.step(act)
        k += 1
        tip = b.sim.data.site_xpos[b.tool_tip_site].copy()
        ev['dist_m'].append(float(np.linalg.norm(tip - b.target_pos)))
        ev['target_contact'].append(int(b.target_contact_pos is not None))
        ev['force_n'].append(float(b.tool_force_at_target))
        ev['scratches'].append(int(b.task_success))
        ev['tip_speed'].append(float(np.linalg.norm(tip - prev_tip) / CONTROL_DT))
        prev_tip = tip
        if cam and k in frame_steps:
            frames[k] = cam(b.sim)
        if term or trunc:
            break
    return ev, frames


def feeding_episode(robot, seed, cam=None, frame_steps=()):
    """Feeding geometric controller episode (tools/feeding_geometric.py for the PR2, tools/benchmark_weak_feeding.py
    for Jaco and Sawyer, default settings). Spills come from the env's own particle bookkeeping: a piece leaves
    particles_in_play when it is eaten or spilled."""
    import gymnasium as gym
    from assistive_mujoco.train_sb3 import RetryFailedReset, register_envs
    register_envs('assistive_mujoco')
    env = _FEED.get(robot)
    if env is None:          # one env per robot, reused across seeds as the original evaluate() did
        env = _FEED[robot] = RetryFailedReset(gym.make('assistive_mujoco/Feeding%s-v0' % robot), 10)
    b = env.unwrapped
    try:
        obs, info = env.reset(seed=seed)
        start = hashlib.sha256(np.asarray(obs, dtype=np.float64).tobytes()).hexdigest()
        if robot == 'PR2':
            from tools.feeding_geometric import FeedingPR2Controller as C
        else:
            from tools.benchmark_weak_feeding import Controller as C
        policy = C(b)
        n0 = len(b.particles_in_play)
        ev = {'eaten': [], 'spilled': [], 'force_n': []}
        frames = {0: cam(b.sim)} if cam and 0 in frame_steps else {}
        k = 0
        while True:
            obs, reward, term, trunc, info = env.step(policy.action())
            k += 1
            eaten = int(b.task_success)
            ev['eaten'].append(eaten)
            ev['spilled'].append(int(n0 - len(b.particles_in_play) - eaten))
            ev['force_n'].append(float(info['total_force_on_human_newtons']))
            if cam and k in frame_steps:
                frames[k] = cam(b.sim)
            if term or trunc:
                break
        ev['start_sha256'] = start
        ev['n_pieces'] = n0
        return ev, frames
    except Exception:
        _FEED.pop(robot, None)
        env.close()
        raise


def arm_episode(dot_tasks, seed, variant, cam=None, frame_steps=()):
    """ArmManipulationBaxter teacher, original or force-guarded (dot-tasks results/force-guard/compare_guard.py)."""
    sys.path.insert(0, str(Path(dot_tasks) / 'results' / 'force-guard'))
    from force_guard import ForceGuard, GuardConfig
    from tools import distill_dagger as dd
    from tools.rl_teachers import make_teacher
    cfg_d = json.load(open(Path(dot_tasks) / 'results/force-guard/runs/heldout/config.json'))['guard']
    env = dd._env('ArmManipulationBaxter')
    b = env.unwrapped
    obs, info = env.reset(seed=seed)
    teacher = make_teacher(b)
    guard = ForceGuard(b, GuardConfig(**cfg_d), enabled=(variant == 'guarded'))
    ev = {'force_n': [], 'arm_distance': []}
    frames = {0: cam(b.sim)} if cam and 0 in frame_steps else {}
    k, last = 0, {}
    while True:
        proposed = np.clip(teacher.action(), -1.0, 1.0).astype(np.float32)
        act, _ = guard(proposed)
        obs, reward, term, trunc, last = env.step(act)
        k += 1
        ev['force_n'].append(float(last.get('total_force_on_human_newtons', last.get('total_force_on_human', 0.0))))
        ev['arm_distance'].append(float(b.task_success))
        if cam and k in frame_steps:
            frames[k] = cam(b.sim)
        if term or trunc:
            break
    ev['task_success'] = int(bool(last.get('task_success', 0)))
    return ev, frames


# ---------------------------------------------------------------- ground truth rules
def touch_answer(contact_steps):
    return 'yes' if contact_steps >= 3 else ('no' if contact_steps == 0 else None)


def force_answer(peak):
    return 'yes' if peak >= FORCE_YES else ('no' if peak <= FORCE_NO else None)


def stop_answer(speeds, cue):
    w = np.asarray(speeds[cue + WIN_A - 1:cue + WIN_B])   # speeds[i] is the step i+1 -> i+2... index i = step i+1
    if w.max() < STOP_STILL:
        return 'yes'
    if w.mean() > STOP_MOVING:
        return 'no'
    return None


def balanced(rng, pool, key_robot):
    """PER_ANSWER per answer, round-robin over robots so each robot is used about equally."""
    out = []
    for ans in ('yes', 'no'):
        by = {}
        for c in pool:
            if c['answer'] == ans:
                by.setdefault(c[key_robot], []).append(c)
        for v in by.values():
            rng.shuffle(v)
        picked, robots = [], sorted(by)
        while len(picked) < PER_ANSWER and any(by.values()):
            for r in robots:
                if by[r] and len(picked) < PER_ANSWER:
                    picked.append(by[r].pop())
        out += picked
    return out


# ---------------------------------------------------------------- main
def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--dot-tasks', required=True, help='dot-tasks checkout (holds the scratch and force-guard logs)')
    p.add_argument('--out', required=True)
    a = p.parse_args()
    out = Path(a.out)
    (out / 'clips').mkdir(parents=True, exist_ok=True)
    (out / 'events').mkdir(exist_ok=True)
    dot = Path(a.dot_tasks)
    rng = np.random.default_rng(SEED)
    pools, checks = {}, []

    # touch: from the logs
    touch = []
    for robot in SCRATCH_ROBOTS:
        for seed in range(160000, 160050):
            f = dot / 'results/scratch-teacher/episodes' / ('ScratchItch%s__%d.csv' % (robot, seed))
            if not f.exists():
                continue                                    # the one errored episode has no log
            rows = list(csv.DictReader(open(f)))
            n = sum(int(r['target_contact']) for r in rows)
            touch.append(dict(family='touch', robot=robot, seed=seed, answer=touch_answer(n), contact_steps=n,
                              log_dist=[float(r['dist_m']) for r in rows], log_scratches=int(rows[-1]['scratches'])))
    pools['touch'] = touch

    # force: from the log
    force = []
    for r in csv.DictReader(open(dot / 'results/force-guard/runs/heldout/episodes.csv')):
        if r['error']:
            continue
        pk = float(r['peak_step_n'])
        force.append(dict(family='force', robot='Baxter-' + r['variant'], seed=int(r['seed']), variant=r['variant'],
                          answer=force_answer(pk), peak_n=pk, log_success=int(r['task_success'])))
    pools['force'] = force

    # food and spill: replay the whole feeding pool (no frames), check against the log
    feed = []
    for robot, (path, first) in FEEDING_LOGS.items():
        for r in csv.DictReader(open(path)):
            seed = int(r['seed'])
            ev, _ = feeding_episode(robot, seed)
            ok = (ev['start_sha256'] == r['start_sha256'] and ev['eaten'][-1] == int(r['food'])
                  and abs(max(ev['force_n']) - float(r['peak_newtons'])) < 1e-6)
            checks.append(dict(family='feeding-pool', robot=robot, seed=seed, variant='', match=int(ok),
                               detail='eaten %d/%s peak %.6f/%s' % (ev['eaten'][-1], r['food'], max(ev['force_n']),
                                                                    r['peak_newtons'])))
            feed.append(dict(robot=robot, seed=seed, match=ok, eaten=ev['eaten'][-1], spilled=ev['spilled'][-1]))
        print('feeding pool', robot, 'done', flush=True)
    good = [f for f in feed if f['match']]
    food_pool = [dict(family='food', robot=f['robot'], seed=f['seed'], answer='yes' if f['eaten'] >= 1 else 'no',
                      eaten=f['eaten'], spilled=f['spilled']) for f in good]
    pools['food'] = food_pool

    # stop: scripted cue on the scratch scenes, both behaviours
    stop_pool = []
    cues = {}
    for robot in SCRATCH_ROBOTS:
        for seed in range(160000, 160050):
            cue = int(rng.integers(50, 141))
            cues[(robot, seed)] = cue
            for beh in ('honour', 'ignore'):
                try:
                    ev, _ = scratch_episode(robot, seed, stop_cue=(cue, beh))
                except Exception as e:   # an unstable simulation drops the scene
                    print('stop pool skip', robot, seed, beh, e, flush=True)
                    _drop_scratch_env('ScratchItch%s' % robot)
                    continue
                stop_pool.append(dict(family='stop', robot=robot, seed=seed, behaviour=beh, cue=cue,
                                      answer=stop_answer(ev['tip_speed'], cue)))
        print('stop pool', robot, 'done', flush=True)
    pools['stop'] = stop_pool

    # draw the items
    items = []
    items += balanced(rng, [c for c in touch if c['answer']], 'robot')
    items += balanced(rng, [c for c in force if c['answer']], 'robot')
    food_items = balanced(rng, food_pool, 'robot')
    items += food_items
    used = {(c['robot'], c['seed']) for c in food_items}
    spill_pool = [dict(family='spill', robot=f['robot'], seed=f['seed'], answer='yes' if f['spilled'] >= 1 else 'no',
                       eaten=f['eaten'], spilled=f['spilled']) for f in good if (f['robot'], f['seed']) not in used]
    pools['spill'] = spill_pool
    items += balanced(rng, spill_pool, 'robot')
    stop_items = []
    for ans, beh in (('yes', 'honour'), ('no', 'ignore')):   # a 'yes' must come from honour, a 'no' from ignore
        c = [s for s in stop_pool if s['answer'] == ans and s['behaviour'] == beh]
        stop_items += balanced(rng, c, 'robot')
    items += stop_items

    # replay, check, render
    cams = {}
    rows_out = []
    full = [int(round(x)) for x in np.linspace(0, 199, N_FRAMES)]
    for i, it in enumerate(items):
        fam = it['family']
        iid = '%s-%03d' % (fam, i)
        cam = cams.get(fam) or cams.setdefault(fam, Camera(CAMERA[fam]))
        stop_from = None
        if fam == 'touch':
            steps = full
            ev, frames = scratch_episode(it['robot'], it['seed'], cam, steps)
            ok = (max(abs(x - y) for x, y in zip(ev['dist_m'], it['log_dist'])) < 1e-6
                  and ev['scratches'][-1] == it['log_scratches'])
            truth_n = sum(ev['target_contact'])
            ok = ok and touch_answer(truth_n) == it['answer']
            visible = any(s >= 1 and ev['target_contact'][s - 1] for s in steps)
            extra = dict(contact_steps=truth_n, event_on_a_frame=int(visible))
        elif fam == 'force':
            steps = full
            ev, frames = arm_episode(dot, it['seed'], it['variant'], cam, steps)
            ok = abs(max(ev['force_n']) - it['peak_n']) < 1e-3 and ev['task_success'] == it['log_success']
            extra = dict(peak_n=max(ev['force_n']), variant=it['variant'])
        elif fam in ('food', 'spill'):
            steps = full
            ev, frames = feeding_episode(it['robot'], it['seed'], cam, steps)
            ok = ev['eaten'][-1] == it['eaten'] and ev['spilled'][-1] == it['spilled']
            extra = dict(eaten=ev['eaten'][-1], spilled=ev['spilled'][-1])
        else:
            cue = it['cue']
            steps = [int(round(x)) for x in np.linspace(cue - 30, cue + 25, N_FRAMES)]
            ev, frames = scratch_episode(it['robot'], it['seed'], cam, steps, stop_cue=(cue, it['behaviour']))
            ok = stop_answer(ev['tip_speed'], cue) == it['answer']
            stop_from = next(j for j, s in enumerate(steps) if s >= cue)
            extra = dict(cue_step=cue, behaviour=it['behaviour'], stop_frame=stop_from + 1)
        checks.append(dict(family=fam, robot=it['robot'], seed=it['seed'], variant=it.get('variant', it.get('behaviour', '')),
                           match=int(ok), detail=iid))
        if not ok:      # a clip whose replay does not match its log is not used (PLAN.md)
            print(iid, it['robot'], it['seed'], 'MISMATCH, dropped', flush=True)
            continue
        labels = ['%d  t=%.1f s' % (j + 1, s * CONTROL_DT) for j, s in enumerate(steps)]
        sheet([frames[s] for s in steps], labels, stop_from).save(out / 'clips' / (iid + '.jpg'), quality=85)
        json.dump(dict(id=iid, frame_steps=steps, control_dt=CONTROL_DT, **ev), open(out / 'events' / (iid + '.json'), 'w'))
        task = {'touch': 'ScratchItch', 'stop': 'ScratchItch', 'force': 'ArmManipulation', 'food': 'Feeding',
                'spill': 'Feeding'}[fam]
        rows_out.append(dict(id=iid, family=fam, env='%s%s' % (task, it['robot'].split('-')[0]), seed=it['seed'],
                             question=QUESTIONS[fam], answer=it['answer'], clip='clips/%s.jpg' % iid,
                             replay_matches_log=int(ok), **extra))
        print(iid, it['robot'], it['seed'], it['answer'], 'match', flush=True)
    for c in cams.values():
        c.close()

    with open(out / 'items.jsonl', 'w') as f:
        for r in rows_out:
            f.write(json.dumps(r) + '\n')
    with open(out / 'replay_checks.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['family', 'robot', 'seed', 'variant', 'match', 'detail'])
        w.writeheader()
        w.writerows(checks)
    summary = {}
    for fam, pool in pools.items():
        n = len(pool)
        amb = sum(1 for c in pool if c['answer'] is None)
        summary[fam] = dict(candidates=n, yes=sum(c['answer'] == 'yes' for c in pool),
                            no=sum(c['answer'] == 'no' for c in pool), ambiguous=amb)
    summary['feeding_pool_replay_mismatches'] = sum(1 for f in feed if not f['match'])
    json.dump(summary, open(out / 'pools.json', 'w'), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
