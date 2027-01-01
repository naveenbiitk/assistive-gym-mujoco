"""People with the body sizes of real US adults in the one command: ``--sizes real`` (card 423). Without it everything is as before.

Every person of the comparison keeps their number, height, posture, robot and measuring error; only the thickness of arms, trunk, legs, neck and shoulders changes, each to its own table
(tools/thick_bodies/sizes.py, card 418). The body has the real shape in every task then (ASSISTIVE_BODY=real), also for the sleeves, whose usual body is made of tubes.
"""
import os

import numpy as np

REAL = 'real'
PARTS = ('arms', 'trunk', 'legs', 'neck', 'shoulders')
BODY = {'sleeve on': 'tubes', 'sleeve off': 'tubes', 'bib': 'real', 'blanket': 'real', 'towel': 'real'}      # the usual body of each task


def chosen():
    return os.environ.get('ASSISTIVE_SIZES', 'usual')


def choose(task, name):
    """For this process and the workers it starts."""
    assert name in ('usual', REAL)
    os.environ['ASSISTIVE_SIZES'] = name
    if name == REAL:
        os.environ['ASSISTIVE_BODY'] = 'real'
        os.environ.setdefault('ASSISTIVE_CHEST', 'measured')            # card 453: with 'trunk', the body until 25 December, thick people sit with an arm pressed into their own chest


def body():
    """The body's name in the rows. Rows of real sizes from before card 453 say 'real'; they are of another body."""
    name = os.environ.get('ASSISTIVE_BODY', '') or 'tubes'
    return name + ', measured chest' if chosen() == REAL and os.environ.get('ASSISTIVE_CHEST') == 'measured' else name


def puts_on():
    """Sleeve off, ``--start``: who puts the sleeve on, as tools/thick_bodies/off.py calls it. 'today': our script until 24 December; 'way': the new one (card 446), told the arm exactly, because
    this belongs to the scene. None: the start of card 339, which only has the usual body."""
    return {'today': 'new2', 'way': 'new3'}.get(os.environ.get('ASSISTIVE_START'))


def text(task, person):
    """What a way of the bib, the blanket or the towel gets behind it."""
    if chosen() != REAL:
        return ''
    from tools.thick_bodies.sizes import body
    if task == 'bib':
        from tools.bib_place.scene import person as drawn
    else:
        from tools.blanket_cover.scene import person as drawn
    return '|body=%s' % (body(person, drawn(person).gender),)


def scene(robot, cond, person):
    """The name under which the dressing scene of this person can be asked for: the posture ``cond`` as before, the body from the tables."""
    if chosen() != REAL:
        return cond
    from assistive_mujoco.closed import ask
    ask(person)                                                         # also when only the body is this person's (training: many runs with one body)
    from tools.dressing_path.run import CONDS
    from tools.tuned_script import run as script
    name = '%s, real size %d' % (cond, person)
    if (robot, name) not in script._ENVS:
        CONDS[name] = (name, 'made here only', 1.0, {})                 # no other place can make this scene: it would get the usual body
        script._ENVS.clear()
        script._ENVS[robot, name] = _make('assistive_mujoco/Dressing%s-v0' % robot, CONDS[cond], person)
    return name


def start():
    """What the way of the sleeve's start gets behind it. The gym seats a thick person with the arm inside the trunk (up to 7 cm); in the first second the arm jumps out, up to 18 cm, after the
    robot has taken its place for where the arm was (seen on card 421). With 'settle' the arm comes to rest
    beside the trunk before the robot looks, and the person holds it there."""
    return '|settle=1' if chosen() == REAL else ''


def begin(robot, cond, way, person, x):
    """The scene's start for the sleeves. The sleeve hangs at a fixed place in the air, and a thick arm that comes to rest beside the trunk can reach there: then no posture keeps the gripper
    5 cm away. For such a person it hangs 4, 8 ... or 20 cm further in front, for every method alike."""
    from tools.tuned_script.run import begin as usual
    if chosen() != REAL:
        return usual(robot, cond, way, person, x)
    from assistive_mujoco.envs.agents.robot import InitialPoseError
    from tools.tuned_script.run import env_of
    u = env_of(robot, cond).unwrapped
    for k in range(6):
        u.in_front = 0.04 * k
        try:
            return usual(robot, cond, way + start(), person, x)
        except InitialPoseError:
            if k == 5:
                raise


FOUND = ('ik_success', 'ik_restarts', 'init_pose_samples', 'toc_goals_reached', 'init_human_clearance')


def once_more(env, person):
    """The same person and the same start again, without the search for the robot's place and posture (10 s and more beside a thick person). For training only."""
    import mujoco
    u = env.unwrapped
    q, pos, quat, found = u.placed
    before = u.__dict__.get('init_robot_pose')

    def there(*a, **k):
        m, d, b = u.sim.model, u.sim.data, u.robot.base_id
        d.qpos[u.robot_qadr], m.body_pos[b], m.body_quat[b] = q, pos, quat
        for x, v in zip(FOUND, found):
            setattr(u, x, v)
        mujoco.mj_kinematics(m, d)
    u.init_robot_pose = there
    try:
        env.reset(seed=person)
    finally:
        u.__dict__.pop('init_robot_pose', None)
        if before is not None:
            u.init_robot_pose = before


def finer(step):
    """Another physics step (s) for this process, before any scene is built; a control step stays 0.1 s."""
    if not step:
        return
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.bib_place import scene as bib
    from tools.blanket_cover import scene as bed
    DressingEnv.TIME_STEP, DressingEnv.N_SUBSTEPS = float(step), round(0.1 / float(step))
    for s in (bib, bed):
        s.DT, s.SUBSTEPS = float(step), round(0.1 / float(step))


def about(person, gender):
    """What a row says about the body: how thick the person is (percentile), upper arm and waist (cm round)."""
    if chosen() != REAL or not gender:
        return {}
    from tools.thick_bodies.sizes import ARM, body, percentile, waist
    b = body(person, gender)
    return dict(percentile=round(percentile(person)), arm_cm=round(b[0] * ARM[gender], 1), waist_cm=round(waist(b[1], gender), 1))


def fits(row):
    """Is the arm of this run as thick as the row says? With real sizes the arm in the simulation is measured against the tables (1 %), so that nobody runs the usual body under the name 'real'."""
    if chosen() != REAL or not row.get('arm_mm') or not row.get('arm_cm'):
        return True
    return abs(2 * np.pi * float(row['arm_mm']) / 10 / float(row['arm_cm']) - 1) < 0.01


def arm_of(person):
    """The radius (m) of this person's arm from the tables."""
    from tools.thick_arms.real_sizes import OURS, gender
    from tools.thick_bodies.sizes import body
    return body(person, gender(person))[0] * OURS[gender(person)] / 200 / np.pi


def fitting(person):
    """How many times as wide as the usual one this person's sleeve is: 1 unless ASSISTIVE_ROOM asks for a sleeve that fits (card 522)."""
    from tools.sleeve_off.room import wanted, width
    return width(arm_of(person), 0.075) if wanted('sleeve') else 1.0


def _make(env_id, cond, person):
    import gymnasium as gym
    from assistive_mujoco.envs.env import _MODEL_CACHE as cache
    from assistive_mujoco.envs.human_creation import BodySize
    from tools.generalization import motion, variants
    from tools.thick_bodies.sizes import body

    class Sized(variants.VariantHuman):
        def _size(self, gender):
            only = os.environ.get('ASSISTIVE_PARTS')                    # a check: only these parts of the sleeve's person are as thick as the tables say, e.g. 'arms'
            self.size = BodySize(shape='real', height_scale=height, **{k: v for k, v in zip(PARTS, body(person, gender)) if not only or k in only.split(',')})

        def add_to_scene(self, spec, gender):
            self._size(gender)
            super().add_to_scene(spec, gender)

        def bind(self, sim, gender):
            self._size(gender)
            super().bind(sim, gender)
    base, delta, height = variants.base_class(env_id), {} if cond is None else cond[3], 1.0 if cond is None else cond[1]

    def make_human(cls, *a, **k):
        h = base.make_human.__func__(cls, *a, **k)
        return Sized(h.live_joints, h.pose, BodySize(), delta)
    def init_robot_pose(self, pos, quat, goals, *a, **k):
        more = np.array([0.0, -getattr(self, 'in_front', 0.0), 0.0])
        out = base.init_robot_pose(self, pos + more, quat, [(goals[0][0] + more, goals[0][1]), *goals[1:]], *a, **k)
        d, m, b = self.sim.data, self.sim.model, self.robot.base_id
        self.placed = d.qpos[self.robot_qadr].copy(), m.body_pos[b].copy(), m.body_quat[b].copy(), [getattr(self, x) for x in FOUND]      # for ``once_more``
        return out
    name = '%s_real_%d_%s' % (base.__name__, person, 'moves' if cond is None else cond[0].replace('+', 'P').replace('-', 'M').replace(' ', '_'))
    for m in [m for m in cache if '_real_' in str(m[1])]:               # one person's model in memory
        del cache[m]
    more, k = {}, fitting(person)
    if k != 1.0:                                                        # card 522: a sleeve that fits
        name, usual = '%s_sleeve_%d' % (name, round(100 * k)), base.sleeve_class
        more['sleeve_class'] = type(name + '_cloth', (usual,), dict(BASE_RADIUS=k * usual.BASE_RADIUS, CUFF_RADIUS=k * usual.CUFF_RADIUS))
    cls = type(name, (base,), dict(make_human=classmethod(make_human), init_robot_pose=init_robot_pose, __qualname__=name, __module__=__name__, **more))
    if cond is not None:
        return gym.wrappers.TimeLimit(cls(), max_episode_steps=200)
    usual = motion.base_class                                           # the elbow that bends during the pull
    motion.base_class = lambda _: cls
    try:
        motion._CLASSES.pop((name, 'move-'), None)
        return gym.wrappers.TimeLimit(motion.motion_class(name, 'move-')(), max_episode_steps=200)
    finally:
        motion.base_class = usual
        motion._CLASSES.pop((name, 'move-'), None)
