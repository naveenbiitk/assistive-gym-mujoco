"""The sleeve script with its settings found by a search, CMA-ES (card 341).

    python -m tools.tuned_script.run --search --out folder --workers 8          # goes on where it stopped
    python -m tools.tuned_script.run --people 401000-401049 --ways hand,folder/best.txt --out rows.csv --workers 8
    python -m tools.tuned_script.run --summarize rows.csv

Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring (tools/dressing_path/ring.py), and never more than 10 N.
The script is told where the arm's joints are, all wrong by the same 2 cm in a random direction, and sees the sleeve.
"""
import argparse
import csv
import multiprocessing as mp
import os
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

from tools.dressing_path.run import CONDS, ROBOTS, SIX, sign_test                                        # noqa: E402

#           name        low    high   hand-made value (ML up fit)
NUMBERS = (('margin',   0.0,   0.05,  0.02),        # m, further out and back, away from the body
           ('lead',     0.0,   0.08,  0.015),       # m, in front of the finger tips at the start
           ('shift',   -0.06,  0.10,  0.0),         # m, the turn at the elbow later along the arm
           ('higher',  -0.03,  0.06,  0.0),         # m, the turn at the elbow higher
           ('past',     0.05,  0.25,  0.16),        # m, the wide path: this far past a bent elbow
           ('lift',     0.0,   0.12,  0.06),        # m, and this much higher
           ('up',       0.60,  0.80,  0.65),        # stops when the sleeve's middle is this far up the upper arm
           ('pull',     0.5,   1.1,   0.9),         # the path ends this far from the elbow to the shoulder
           ('feedback', 0.0,   0.8,   0.35),        # how strongly it corrects for a sleeve that stays behind
           ('start',    5.0,   70.0,  60.0),        # steps of 0.1 s: leaves the hand's end; straight arm
           ('turn',     70.0,  140.0, 110.0),       # at the elbow
           ('end',      130.0, 195.0, 167.0),       # at the shoulder
           ('start_b',  5.0,   70.0,  35.0),        # the same for a bent or low arm
           ('turn_b',   70.0,  140.0, 105.0),
           ('end_b',    130.0, 195.0, 180.0))
LOW, HIGH, HAND = (np.array([n[k] for n in NUMBERS]) for k in (1, 2, 3))
FIELDS = ('robot', 'cond', 'way', 'person', 'up', 'peak_n', 'steps', 'error', 'cloth_n', 'robot_n', 'moved_mm', 'gender', 'arm_mm', 'size', 'at')     # cloth and robot: the largest force of each; how far the wrist ever got from where it was; (card 358) the arm's largest radius, the sleeve's width times the usual, the step with the largest force
WRONG, FORCE, UP = 0.02, 10.0, 0.6
ROOM = 0.06                                                             # m: the arm's links keep away from the person (card 342); 'hand|room=0' as before
# other bodies (card 329): height and thickness of trunk and limbs, times the usual; the arm as usual
BODIES = {'1.3 times thicker': (1.0, 1.3), '1.6 times thicker': (1.0, 1.6), '1.11 times taller': (1.11, 1.0), '0.89 times as tall': (0.89, 1.0)}
CONDS.update({k: (k, *v, {}) for k, v in BODIES.items()})
CONDS.update({'%g times thicker' % k: ('%g times thicker' % k, 1.0, k, {}) for k in (1.1, 1.2, 1.4, 1.5, 1.8, 2.0)})      # card 358
# other sleeves (card 345), usual body and arm: one property changed at a time, as in card 312
SLEEVES = {'%s sleeve' % k: k for k in ('usual', 'narrow', 'wide', 'long', 'slippery', 'rough', 'stiff', 'heavy')}
_ENVS = {}


def other_sleeve(name, kind):
    import gymnasium as gym
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    from tools.ask_pose.whole import SLEEVES as CHANGES
    from tools.generalization import variants
    base = variants.variant_class(name, 1.0, 1.0, {})
    tag = '%s_%s_sleeve' % (base.__name__, kind)
    cls = type(tag, (base,), dict(sleeve_class=type(tag + '_cloth', (Sleeve,), dict(CHANGES[kind])), __module__=__name__, __qualname__=tag))
    return gym.wrappers.TimeLimit(cls(), max_episode_steps=200)


def sized(env, size, ghost=False):
    """The same scene with a sleeve ``size`` times as wide, from end to end (card 358); the length stays. ``ghost``: the robot's arm and hand touch nothing."""
    import gymnasium as gym
    base = type(env.unwrapped)
    usual, tag = base.sleeve_class, '%s_x%s%s' % (base.__name__, ('%g' % size).replace('.', 'p'), '_ghost' * ghost)
    wide = type(tag + '_cloth', (usual,), dict(BASE_RADIUS=size * usual.BASE_RADIUS, CUFF_RADIUS=size * usual.CUFF_RADIUS))

    def finalize(c, model):
        super(cls, c).finalize_task_model(model)
        for g in range(model.ngeom):
            if ghost and model.body(model.geom_bodyid[g]).name.startswith('robot/'):
                model.geom_contype[g] = model.geom_conaffinity[g] = 0
    cls = type(tag, (base,), dict(sleeve_class=wide, finalize_task_model=classmethod(finalize), __module__=__name__, __qualname__=tag))         # its own class: compiled models are kept per class
    return gym.wrappers.TimeLimit(cls(), max_episode_steps=200)


def arm_radius(u):
    """The largest radius (m) of the dressed arm: hand, forearm, upper arm. A tape measure gives it."""
    m = u.sim.model
    return max(float(m.geom_size[g][0]) for g in u.human_geoms if m.body(m.geom_bodyid[g]).name.split('/')[-1] in LEFT and (m.geom_contype[g] or m.geom_conaffinity[g]))


def env_of(robot, cond, size=1.0, ghost=False):
    from assistive_mujoco.envs.env import _MODEL_CACHE as cache
    from tools.generalization import motion, variants
    if size != 1.0 or ghost:
        if (robot, cond, size, ghost) not in _ENVS:
            usual = env_of(robot, cond)
            for k in [k for k in _ENVS if len(k) == 4]:                  # at most one other sleeve in memory: seven scenes at once filled the Nano
                old = _ENVS.pop(k)
                old.close()
                for m in [m for m in cache if m[1] == type(old.unwrapped).__qualname__]:
                    del cache[m]
            _ENVS[robot, cond, size, ghost] = sized(usual, size, ghost)
        return _ENVS[robot, cond, size, ghost]
    if (robot, cond) not in _ENVS:
        _ENVS.clear()                                                   # one scene in memory per worker, with its other sizes of sleeve
        name = 'assistive_mujoco/Dressing%s-v0' % robot
        _ENVS[robot, cond] = other_sleeve(name, SLEEVES[cond]) if cond in SLEEVES else motion.make(name, 'move-') if CONDS[cond] is None else variants.make(name, *CONDS[cond][1:])
    return _ENVS[robot, cond]


def teacher_of(u, x):
    from tools.dressing_path import teacher
    v = dict(zip([n[0] for n in NUMBERS], map(float, x)))
    teacher.PATHS['wide slow'] = dict(past=v['past'], lift=v['lift'], reach=0.5, steps=(0, v['start_b'], v['turn_b'], v['end_b'], 200))
    t = teacher.PathTeacher(u, ramp=(92.0, 102.0), low=(32.0, 42.0), fit=True, margin=v['margin'], up=v['up'], pull=v['pull'], shift=v['shift'], higher=v['higher'],
                            steps=(0, v['start'], v['turn'], v['end'], 200), lead=v['lead'], feedback=v['feedback'])
    return t


def teacher_with(u, x, way, person):
    """The script with the numbers ``x``, what the way's text asks for, and this person's measuring error."""
    more = dict((k, float(v)) for k, v in (m.split('=') for m in str(way).split('|')[1:]))
    t = teacher_of(u, [more.get(n[0], v) if n[0] in ('shift', 'higher', 'feedback', 'turn', 'end') else v for n, v in zip(NUMBERS, x)])      # some numbers of the script can stand in the way's text (card 358)
    e = np.random.default_rng([341, person]).normal(size=3)
    t.wrong = more.get('wrong', WRONG) * e / np.linalg.norm(e)
    t.room, t.thread, t.gain = more.get('room', ROOM) or None, more.get('thread'), more.get('gain', 4.0)
    t.by_length = more.get('by_length', 0.0)
    t.slow = more.get('slow') or None                                   # a link comes closer to the person than 8 cm only slowly, and not closer than this (m, card 428)
    t.ring = bool(more.get('ring', 0))                                  # stops by the whole ring (card 382)
    t.sway, t.period, t.drop = more.get('sway', 0.0), more.get('period', 10), more.get('drop', 0.0)      # the hand sways, and goes lower, on the upper arm (card 382)
    t.see, t.ease = more.get('see', 0.0), more.get('ease', 0.0)         # turns sooner when the elbow has bent, and when the cloth holds it back (card 385)
    t.jitter, t.noise = more.get('jitter', 0.0), np.random.default_rng([385, person])      # the arm it is told shakes (card 385)
    if more.get('mean'):                                                # and is evened out over about so many seconds
        t.smooth = more['mean']
    t.on, t.hold = more.get('on', 0.0), more.get('hold')                # goes on pulling while the sleeve is not up; stands still above this many N (card 382)
    if more.get('hand'):                                                # it knows how thick this person's hand is, not only a usual one's (card 358)
        t.size = next(float(u.sim.model.geom_size[g][0]) for g in u.human_geoms if u.sim.model.body(u.sim.model.geom_bodyid[g]).name.endswith('left_hand'))
    if 'wrist' in more:                                                 # the hand's place is measured apart from the rest, wrong by this much (m) in another direction
        e = np.random.default_rng([343, person]).normal(size=3)
        t.wrong = np.array([t.wrong, t.wrong, more['wrist'] * e / np.linalg.norm(e)])
    return t


SIZES = (1.0, 1.15, 1.3, 1.45)                                          # widths of sleeve, times the usual, that there are to choose from
USUAL, THICK = 0.043, 0.05                                               # m: the radius of a usual man's upper arm; from here on an arm counts as thick
LEFT = ('left_upperarm', 'left_forearm', 'left_hand', 'left_shoulder', 'left_elbow', 'left_wrist')
ARMS = ('healthy', 'weak', 'limits', 'tremor')


def other_arm(u, person, more):
    """The same person with another arm (card 347): 'healthy=1'; 'weak=0.25' holds its pose with a quarter of the strength; 'limits=0.5' has half the range in every joint;
    'tremor=1' has the usual tremor (every joint up to 10 degrees either way, drawn per person), 'tremor=2' twice that."""
    n, wide = u.human_tremor_spec()
    kind = 'tremor' if 'tremor' in more else 'weakness' if 'weak' in more else 'limits' if 'limits' in more else 'none'
    return dict(human_draws=dict(impairment=kind, strength=more.get('weak', 1.0), limit_scale=more.get('limits', 1.0),
                                 tremors=more.get('tremor', 0.0) * np.random.default_rng([347, person]).uniform(-wide, wide, size=n)))


def own_arm(u, person):
    """What ASSISTIVE_ARM asks of the person (``other_arm``), for the start of sleeve off on the usual body; None: as the person was drawn. Sleeve on has it in tools/compare/sleeve.py; sleeve off on real sizes always has 'healthy=1'."""
    asked = os.environ.get('ASSISTIVE_ARM')
    return other_arm(u, person, dict((k, float(v)) for k, v in [asked.split('=')])) if asked else None


def other_mount(u, more):
    """The base of a robot on the wheelchair moved from its usual place: 'out' to the person's left, 'front' away from the person, 'down' towards the floor (m).
    'ahead': the place where the sleeve hangs before the start, this much further in front of the person's hand (m, card 358).
    'climb': where all attempts for a starting posture are rejected, the sleeve hangs this much (m) higher and the robot tries again, up to five times (card 368).
    The checks stay the same. The other postures of 'look' are searched this way as well, so a person who has a start without it can get another one."""
    if u.robot.placement != 'wheelchair':
        return
    move, usual = np.array([more.get('out', 0.0), -more.get('front', 0.0), -more.get('down', 0.0)]), type(u)._simulator

    def moved(*a, **kw):                                                # at every reset, in the model the scene takes for this person
        sim = usual(u, *a, **kw)
        base = next(b for b in range(sim.model.nbody) if sim.model.body(b).name.startswith('robot/'))         # the first one is its base
        sim.model.body_pos[base] = np.add(type(u).robot_base_pose(u.robot)[0], move)
        return sim
    u._simulator = moved
    ahead = np.array([0.0, -more.get('ahead', 0.0), 0.0])
    step = more.get('climb', 0.0)

    def search(place, quat):
        for k in range(6 if step else 1):
            out = type(u)._initial_pose(u, place + ahead + np.array([0.0, 0.0, k * step]), quat)
            if out[1] is not None:
                break
        u.climbed = k * step
        return out
    u._initial_pose = search


class Seen(Exception):
    pass


def see_person(env, person, options=None):
    """The reset up to where the person sits there; the robot is not placed."""
    def stop(*a, **kw):
        raise Seen
    env.unwrapped.init_robot_pose = stop
    try:
        env.reset(seed=person, options=options)
    except Seen:
        pass
    finally:
        env.unwrapped.__dict__.pop('init_robot_pose', None)


def free_arm(u, on):
    """'rest=1' (card 370): a thick upper arm starts inside the thick chest, and in the second before the pull the contact pushes it out. With this the shoulder is opened
    before the robot is placed, by quarter degrees and only until arm and chest no longer touch; the person then holds that posture. Nothing changes for who has room."""
    u.human.__dict__.pop('setup_joints', None)
    if not on:
        return
    import mujoco
    seat = u.human.setup_joints

    def seated(*a, **kw):
        seat(*a, **kw)
        m, d, h = u.sim.model, u.sim.data, u.human
        part = lambda name: [g for g in u.human.geoms if m.body(m.geom_bodyid[g]).name.split('/')[-1] == name]        # noqa: E731
        chest, arm, k = part('chest'), part('left_upperarm'), [m.joint(j).name.split('/')[-1] for j in h.joint_ids].index('j_left_pecs_y')
        h.opened = 0.0
        while h.opened < 30:
            u.sim.kinematics()
            if min(mujoco.mj_geomDistance(m, d, int(x), int(y), 0.05, None) for x in chest for y in arm) >= 0:
                break
            h.opened += 0.25
            h.target_angles[k] -= np.radians(0.25)
            d.qpos[h.qadr[k]] = h.target_angles[k]
        d.ctrl[h.actuators] = h.target_angles
    u.human.setup_joints = seated


def settled_arm(env, person, options=None, apart=False):
    """'settle=1' (card 423, after card 421): opening the shoulder alone does not bring every arm out of a thick trunk. The person sits there alone, the robot 5 m away, until the arm lies still
    beside the trunk, and holds that posture from then on. Only then the robot looks and takes its place.
    ``apart`` ('apart=1', card 522): then the person holds the arm so that the sleeve has room beside the trunk and the wheelchair, also at the end of a movement of their own."""
    import mujoco
    u = env.unwrapped
    u.human.__dict__.pop('setup_joints', None)
    seat, lies = u.human.setup_joints, []

    def seated(*a, **kw):
        seat(*a, **kw)
        if lies:
            u.human.target_angles = lies[-1].copy()
            u.sim.data.qpos[u.human.qadr] = u.sim.data.ctrl[u.human.actuators] = lies[-1]

    def away(*a, **kw):
        u.sim.model.body_pos[u.robot.base_id] = u.sim.model.body_pos[u.robot.base_id] + [5.0, 0, 0]
        u.ik_success, u.ik_restarts, u.init_pose_samples, u.toc_goals_reached, u.init_human_clearance = True, 0, 1, None, 1.0
        mujoco.mj_kinematics(u.sim.model, u.sim.data)
    u.human.setup_joints, u.init_robot_pose = seated, away
    try:
        for _ in range(6):
            env.reset(seed=person, options=options)
            q = u.sim.data.qpos[u.human.qadr].copy()
            still = np.abs(q - u.human.target_angles).max() < 0.02      # rad in a second
            lies.append(q)
            if still:
                break
    finally:
        u.__dict__.pop('init_robot_pose', None)
    u.human.settled = len(lies)
    if apart:
        from tools.sleeve_off.room import free
        h, asked = u.human, getattr(u, 'asked_move', {})
        h.target_angles, row = lies[-1].copy(), {}
        change = free(u, {}, row)
        if change:
            lies.append(lies[-1] + np.radians([change.get(j.replace('j_left_', ''), 0.0) for j in h.live_joints]))
            h.target_angles = lies[-1].copy()
        moves = free(u, asked) if asked else asked
        if moves != asked:
            u.moves_to = moves
        h.apart = dict(row, change=change, moves=moves)                 # for who watches


def for_thickness(u, times=1.0, keep=False):
    """What a thicker arm asks for (card 358), as text for the way: one number, how much its largest radius is over a usual man's 4.3 cm, sets three distances.
    The robot's mount goes out by 4 times this, the sleeve hangs further in front of the hand before the start by 3 times, the turn at the elbow comes later by 1.5 times.
    Arms under 5 cm (31 cm round) are treated as before.
    ``keep`` (card 411): the turn stays where the script has it. The rule was made for a script that turned at the elbow itself; written behind the later turn of card 382 (15 cm)
    it replaced it, and thick arms got the turn 11 to 13 cm earlier than everybody else."""
    more = times * (arm_radius(u) - USUAL) if arm_radius(u) >= THICK else 0.0
    return ('|out=%.4f|ahead=%.4f' % (4 * more, 3 * more) + ('' if keep else '|shift=%.4f' % (1.5 * more))) if more else ''


def room_at_base(u):
    """How far (m) the person's dressed arm is from the robot's base and first link before anything moves."""
    import mujoco
    m, d, seg = u.sim.model, u.sim.data, np.zeros(6)

    def joints(b):
        n = 0
        while b:
            n, b = n + m.body_jntnum[b], m.body_parentid[b]
        return n
    base = [g for g in u.robot_geoms if m.geom_contype[g] and joints(m.geom_bodyid[g]) <= 1]
    arm = [g for g in u.human_geoms if m.body(m.geom_bodyid[g]).name.split('/')[-1] in ('left_hand', 'left_wrist', 'left_forearm', 'left_elbow') and (m.geom_contype[g] or m.geom_conaffinity[g])]
    return min((mujoco.mj_geomDistance(m, d, int(g), int(h), 0.5, seg) for g in base for h in arm), default=0.5)


def begin(robot, cond, way, person, x):
    """The scene as this way starts it: mount, sleeve, posture, time. Returns the environment, the way with what the person's arm added to it, and the size of the sleeve."""
    env, look = env_of(robot, cond), [int(m[5:]) for m in str(way).split('|') if m.startswith('look=')]
    more = dict((k, float(v)) for k, v in (m.split('=') for m in str(way).split('|')[1:]))
    arm, size = other_arm(env.unwrapped, person, more) if any(k in more for k in ARMS) else None, more.get('size', 1.0)
    if 'easy' in more:                                              # the smallest sleeve whose narrow end is this much (m) wider all round than the person's arm (card 358)
        see_person(env, person, arm)
        room = lambda k: k * type(env.unwrapped).sleeve_class.CUFF_RADIUS - arm_radius(env.unwrapped)        # noqa: E731
        size = next((k for k in SIZES if room(k) >= more['easy']), SIZES[-1])
    if size != 1.0 or 'ghost' in more:                              # ghost: the ceiling, only what the hand does with the cloth counts
        env = env_of(robot, cond, size, 'ghost' in more)
    free_arm(env.unwrapped, more.get('rest'))
    if more.get('settle'):
        settled_arm(env, person, arm, bool(more.get('apart')))
    elif more.get('apart'):                                         # the usual body (card 531)
        from tools.sleeve_off.room import held_apart
        held_apart(env, person, arm)
    if 'thick' in more:
        see_person(env, person, arm)
        way = way + for_thickness(env.unwrapped, more['thick'], bool(more.get('keep')))
        more = dict((k, float(v)) for k, v in (m.split('=') for m in way.split('|')[1:]))
    other_mount(env.unwrapped, more)
    if 'fit' in more and env.unwrapped.robot.placement == 'wheelchair':     # the mount fitted to the person (card 353): 5 cm forward if the arm rests closer than this to the base
        env.unwrapped.__dict__.pop('init_robot_pose', None)
        env.reset(seed=person, options=arm)
        if room_at_base(env.unwrapped) < more['fit']:
            other_mount(env.unwrapped, {**more, 'front': more.get('front', 0.0) + 0.05})
    if look:                                                        # the starting posture with the most room along the path, of so many others (card 350)
        from tools.dressing_path.starts import best_start
        best_start(env, person, way, x, look[0], arm)
    elif 'start' in more:                                           # already chosen by the caller
        env.reset(seed=person, options=arm)
    else:
        env.unwrapped.__dict__.pop('init_robot_pose', None)
        env.reset(seed=person, options=arm)
    u = env.unwrapped
    u.EPISODE_STEPS, e = type(u).EPISODE_STEPS + int(more.get('longer', 0)), env      # so many steps of 0.1 s more than the benchmark's 200
    while e is not u:
        if hasattr(e, '_max_episode_steps'):
            e._max_episode_steps = u.EPISODE_STEPS
        e = e.env
    return env, way, size


def episode(job):
    from tools.dressing_path.ring import ring_up
    robot, cond, way, person, x = job
    asked = way
    most, who = np.zeros(2), ('', '', '', '')
    try:
        env, way, size = begin(robot, cond, way, person, x)
        u, peak, steps = env.unwrapped, 0.0, 0
        t, wrist, moved, at = teacher_with(u, x, way, person), u.sim.data.xpos[u.wrist_id].copy(), 0.0, 0
        while True:
            _, _, term, trunc, info = env.step(np.clip(t.action(), -1, 1))
            steps += 1
            if info['total_force_on_human_newtons'] > peak:
                peak, at = info['total_force_on_human_newtons'], steps
            most = np.maximum(most, (info['cloth_force_on_human_newtons'], u.robot_force_newtons))
            moved = max(moved, 1000 * float(np.linalg.norm(u.sim.data.xpos[u.wrist_id] - wrist)))
            if term or trunc:
                break
        return robot, cond, asked, person, round(ring_up(u)[0], 3), round(peak, 2), steps, '', *most.round(2), round(moved, 1), u.gender, round(1000 * arm_radius(u), 1), size, at
    except Exception as err:                                                                             # noqa: BLE001
        _ENVS.clear()
        return robot, cond, asked, person, 0.0, 99.0, 0, '%s: %s' % (type(err).__name__, str(err)[:90]), *most.round(2), '', *who


def batch(jobs):
    return [episode(j) for j in jobs]


def in_batches(jobs, size=14):
    """The runs of one robot and condition together, in pieces that take about half a minute."""
    G = {}
    for j in jobs:
        G.setdefault((j[0], j[1], *[m for m in str(j[2]).split('|') if m.split('=')[0] in ('size', 'ghost')]), []).append(j)       # the same sleeve
    return [g[i:i + size] for g in G.values() for i in range(0, len(g), size)]


def good(up, n, force=FORCE):
    return up >= UP and n <= force


def score(up, n):
    """What the search raises: 1 for a good run; else up to 0.6 for a sleeve that is part of the way up, less for force over the limit."""
    return 1.0 if good(up, n) else 0.6 * min(up / UP, 1) - 0.4 * min(max(n - FORCE, 0) / 20, 1)


def search(folder, workers, rounds=30, candidates=16, scenes=48, sigma=0.2):
    import pickle

    from assistive_mujoco.handover.cmaes import CMAES
    os.makedirs(folder, exist_ok=True)
    state, log = os.path.join(folder, 'state.pkl'), os.path.join(folder, 'rounds.csv')
    if os.path.exists(state):
        with open(state, 'rb') as f:
            es, done = pickle.load(f)
    else:
        es, done = CMAES((HAND - LOW) / (HIGH - LOW), sigma, np.random.default_rng(341), candidates), 0
        with open(log, 'w') as f:
            f.write('round,seconds,hand_good,mean_score,best_score,mean_good,best_good,sigma,%s\n' % ','.join(n[0] for n in NUMBERS))
    with mp.get_context('spawn').Pool(workers, maxtasksperchild=20) as pool:
        for r in range(done, rounds):
            t = time.time()
            x, inside = es.ask()
            S = [(ROBOTS[(r + k) % 5], SIX[k % 6], 400000 + r * scenes + k) for k in range(scenes)]       # new people each round, the same for all candidates; the hand-made script runs along
            cand = [LOW + (HIGH - LOW) * p for p in inside] + [HAND]
            jobs = [(b, c, i, p, tuple(v)) for i, v in enumerate(cand) for b, c, p in S]
            got = {i: [] for i in range(len(cand))}
            for some in pool.imap_unordered(batch, in_batches(jobs)):
                for o in some:
                    got[o[2]].append((o[4], o[5]))
            sc = np.array([np.mean([score(*g) for g in got[i]]) for i in range(len(cand))])
            gd = np.array([np.mean([good(*g) for g in got[i]]) for i in range(len(cand))])
            es.tell(x, 1 - sc[:-1])
            m = LOW + (HIGH - LOW) * np.clip(es.mean, 0, 1)
            with open(log, 'a') as f:
                f.write(','.join(['%d' % r, '%.0f' % (time.time() - t)] + ['%.4g' % v for v in (gd[-1], sc[:-1].mean(), sc[:-1].max(), gd[:-1].mean(), gd[:-1].max(), es.sigma, *m)]) + '\n')
            np.savetxt(os.path.join(folder, 'best.txt'), m)
            with open(state + '.new', 'wb') as f:
                pickle.dump((es, r + 1), f)
            os.replace(state + '.new', state)
            print('%s round %d: good %.0f %% of the runs (best %.0f), hand-made %.0f %%, score %.3f, hand-made %.3f, sigma %.3f, %.0f s' % (
                time.strftime('%H:%M:%S'), r, 100 * gd[:-1].mean(), 100 * gd[:-1].max(), 100 * gd[-1], sc[:-1].mean(), sc[-1], es.sigma, time.time() - t), flush=True)


def summarize(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    ok = lambda r: good(float(r['up']), float(r['peak_n']))                                              # noqa: E731
    G = {}
    for r in rows:
        G.setdefault(r['way'], {})[r['robot'], r['cond'], r['person']] = r
    conds = [c for c in dict.fromkeys((*SIX, *CONDS, *SLEEVES)) if any(r['cond'] == c for r in rows)]
    print('| Way | Good | Not up | Too hard | No start | Middle force N | %s | %s |\n%s' % (' | '.join(conds), ' | '.join(ROBOTS), '|---' * (6 + len(conds) + 5) + '|'))
    for w, g in G.items():
        v = list(g.values())
        ran = [r for r in v if not r['error']]                          # a scene without a start pose is not good, but neither too hard nor not up
        part = lambda k, z: (lambda q: '%.0f %%' % (100 * np.mean([ok(r) for r in q])) if q else '')([r for r in v if r[k] == z])      # noqa: E731
        print('| %s | %.0f %% (%d of %d) | %d | %d | %d | %.1f | %s | %s |' % (w, 100 * np.mean([ok(r) for r in v]), sum(map(ok, v)), len(v), sum(float(r['up']) < UP for r in ran), sum(float(r['peak_n']) > FORCE for r in ran), len(v) - len(ran),
                                                                                 np.median([float(r['peak_n']) for r in ran]), ' | '.join(part('cond', c) for c in conds), ' | '.join(part('robot', b) for b in ROBOTS)))
    ways = list(G)
    for i, a in enumerate(ways):
        for b in ways[i + 1:]:
            K = [k for k in G[a] if k in G[b]]
            x, y = sum(ok(G[b][k]) and not ok(G[a][k]) for k in K), sum(ok(G[a][k]) and not ok(G[b][k]) for k in K)
            print('%s against %s: %d better, %d worse, sign test p = %.2g' % (b, a, x, y, sign_test(x, y)))
    if rows and rows[0].get('moved_mm') is not None:
        for w, g in G.items():
            m = np.array([float(r['moved_mm']) for r in g.values() if r['moved_mm']])
            print('%s: the wrist got %.0f mm away at most in the middle case, over 50 mm in %.0f %% (%d of %d)' % (w, np.median(m), 100 * np.mean(m > 50), (m > 50).sum(), len(m)))
    print('errors:', sum(bool(r['error']) for r in rows))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--search', action='store_true')
    a.add_argument('--rounds', type=int, default=30)
    a.add_argument('--people')
    a.add_argument('--ways', default='hand')
    a.add_argument('--conds', help="instead of the six kinds of arm: 'bodies' for the four other bodies, 'sleeves' for eight kinds of sleeve, or names from these with a / between, such as 'long sleeve' or '1.6 times thicker/nominal'")
    a.add_argument('--robots', help='only these, in turn')
    a.add_argument('--just', help='of these scenes run only the ones with this robot')
    a.add_argument('--each', action='store_true', help='every person once, robots and conditions in turn, instead of all 30 scenes per person')
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--out')
    a.add_argument('--summarize')
    a = a.parse_args()
    if a.summarize:
        return summarize(a.summarize)
    if a.search:
        return search(a.out, a.workers, a.rounds)
    lo, hi = map(int, a.people.split('-'))
    X = {w: tuple(HAND) if w.split('|')[0] == 'hand' else tuple(np.loadtxt(w.split('|')[0])) for w in a.ways.split(',')}      # 'hand|room=0.1': links aside
    people = range(lo, hi + 1)
    conds = {'bodies': tuple(BODIES), 'sleeves': tuple(SLEEVES), None: SIX}.get(a.conds) or tuple(a.conds.split('/'))
    assert all(c in CONDS or c in SLEEVES for c in conds), conds
    only = (a.robots or '').split(',')
    scenes = [(only[p % len(only)], conds[p // len(only) % len(conds)], p) for p in people] if a.each and a.robots else [(ROBOTS[p % 5], conds[p % len(conds)], p) for p in people] if a.each else [(b, c, p) for p in people for b in ROBOTS for c in conds]
    jobs = [(b, c, w, p, x) for b, c, p in scenes for w, x in X.items() if a.just in (None, b)]
    with open(a.out, 'x', newline='') as f, mp.get_context('spawn').Pool(a.workers, maxtasksperchild=20) as pool:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for some in pool.imap_unordered(batch, in_batches(jobs)):
            w.writerows(some)
            f.flush()
    summarize(a.out)


if __name__ == '__main__':
    main()
