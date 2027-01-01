"""Sleeve on, for every method: the same start, the same senses, the same moves, the same rule (card 389).

A method is an object with ``action()``: one number for each joint of the robot, -1 to 1, ten times a second. All start as the script of cards 382 and 385 starts: the robot's mount
and the posture of its arm belong to the scene and not to the method. What a method may use:
- shoulder, elbow and wrist, all wrong by the same 2 cm in a random direction
- the robot's own joints and hand
- the sleeve: its opening, its middle, how far up the arm it is, judged by the arm that is 2 cm wrong
- the force of the cloth, not that of the robot's own arm on the person
- the shape of the body, in the place where the robot is told the person is, to keep its links away
Good: the whole middle ring at least 60 % up the upper arm at the end, never more than 10 N on the person. In the paper's setup (ASSISTIVE_CLOTH_SKIN='arm, shared') measured along the arm, and the
sleeve never went through it (card 531: tools/dressing_path/ring.py, tools/firm_contacts/crossing.py).
"""
import os

import numpy as np

from tools.tuned_script.run import FIELDS, HAND, WRONG, good, teacher_with

START = 'look=12|fit=0.08|thick=1|keep=1|longer=100'                    # of the scene, for all; keep: thick arms get the turn at the elbow like everybody else (card 411)
OURS = 'hand|thread=0.08|by_length=1|climb=0.04|on=0.1|ring=1|shift=0.15|room=0.08|hold=8|sway=0.03|see=0.05|ease=0.05|' + START
SCRIPTS = {'script': '', 'script, exact arm': '|wrong=0', 'script, no force': '|hold=99|ease=0', 'script, turns at the elbow': '|shift=0|see=0|ease=0', 'script, links free': '|room=0.001',
           'script, no longer pull': '|on=0', 'script, no sway': '|sway=0', 'script, blind to the elbow': '|see=0|ease=0'}      # the script, and what each of its parts is worth


class Nothing:
    def __init__(self, u):
        self.n = u.action_robot_len

    def action(self):
        return np.zeros(self.n, np.float32)


def straight(u, person, hold=None):
    """Classic control: straight lines from the finger tips to the elbow and on to the shoulder. ``hold``: it waits while the cloth presses harder than this (N)."""
    from tools.dressing_path.teacher import PathTeacher
    t = PathTeacher(u, up=0.65, pull=0.9)
    e = np.random.default_rng([341, person]).normal(size=3)
    t.wrong, t.ring, t.hold = WRONG * e / np.linalg.norm(e), True, hold
    return t


def way_with(text):
    """The script's way with some of its numbers changed."""
    base, *more = OURS.split('|')
    v = dict(m.split('=') for m in more)
    v.update(m.split('=') for m in text.split('|') if m)
    return '|'.join([base, *('%s=%s' % k for k in v.items())])


def method(name, u, way, person, robot=''):
    if name in SCRIPTS or name.startswith('script|'):
        return teacher_with(u, HAND, way, person)
    if name == 'nothing':
        return Nothing(u)
    if name.partition('|')[0] == 'follows, tuned for real sizes':       # card 423; numbers behind it change its own
        from tools.real_sizes.numbers import FOLLOWS
        name = '|'.join(['follows', FOLLOWS['sleeve on'], *name.split('|')[1:]])      # its numbers have no 'slow='
    if name.partition('|')[0] == 'follows, both skins':                 # card 432
        from tools.classic.numbers import BOTH_SKINS
        name = '|'.join(['follows', BOTH_SKINS['sleeve on'], *name.split('|')[1:]])
    if name.partition('|')[0] in ('fixed', 'follows', 'gives way'):      # card 390
        from tools.classic.numbers import numbers
        from tools.classic.sleeves import PullOn
        kind, _, change = name.partition('|')
        from tools.compare.others import rule
        return PullOn(u, person, numbers('sleeve on', kind, rule(change)), kind)
    if name == 'ideal':                                                 # a hand in the air that knows the arm exactly: the ceiling, not a method (card 390)
        from tools.classic.sleeves import Ceiling
        return Ceiling(u, teacher_with(u, HAND, way + '|wrong=0', person))
    if name in ('straight', 'straight, waits'):
        return straight(u, person, 8.0 if 'waits' in name else None)
    if name.startswith('net='):
        from tools.compare.learn import Driver
        return Driver(name[4:], u, person, teacher_with(u, HAND, way, person))
    if name.partition('|')[0] == 'way, both skins':                     # card 432: the same way with other numbers, for dry and for moist skin
        from tools.compare.by_way import BOTH
        name = '|'.join(['way', BOTH, *name.split('|')[1:]])
    if name == 'way, by the elbow':                                     # card 467
        from tools.compare.by_way import ByWay
        return ByWay(u, person, '', WRONG, by_elbow=True)
    if name.partition('|')[0] == 'way':                                 # card 434
        from tools.compare.by_way import ByWay
        return ByWay(u, person, name.partition('|')[2], WRONG)
    if name.partition('|')[0] == 'ideal way':                           # the same way with a hand in the air that knows the arm exactly: is there room at all? Not a method (card 432)
        from tools.classic.sleeves import Ceiling
        from tools.compare.by_way import ByWay
        return Ceiling(u, ByWay(u, person, name.partition('|')[2], 0.0))
    if name.startswith(('rl=', 'copy=')):                               # the same network and senses; copy: it learned from the script instead of by trial and error (card 444)
        from tools.compare.rl import Policy
        return Policy(name.partition('=')[2], u, person, way, robot)
    if name.startswith('diffusion='):                                   # the same runs, senses and hand as copy= (card 393)
        from tools.compare.diffusion import Diffusion
        return Diffusion(name.partition('=')[2], u, person, way, robot)
    if name.startswith('foresee='):
        from tools.foresee.method import Foresee                        # card 391
        return Foresee(name[8:], u, way, person)
    if name.startswith('posture='):
        from tools.posture.method import Posture                        # card 413
        return Posture(name[8:], u, way, person)
    if name.startswith('watch='):
        from tools.dressing_path.watch import SleeveOn                  # card 426
        return SleeveOn(u, way, person, {k: float(x) for k, x in (m.split('=') for m in name.split('|')[1:]) if k in ('link', 'hand', 'soft', 'swing')})
    if name.startswith('both='):
        from tools.compare.both import Both                             # card 422
        return Both(name[5:], u, way, person, robot)
    raise ValueError('no such method: ' + name)


def start(robot, cond, person, name='script', body_of=None):
    """The scene at its start and the way's text. A change of the script changes what the script does, not how the scene starts.
    ``body_of``: with real sizes, the person whose thickness this one has (training: many runs with one body, because every body is a scene of its own)."""
    from assistive_mujoco.closed import nobody
    from tools.compare import gives_way, sizes
    nobody((person, body_of))                                           # before anything is built
    gives_way.restore()
    arm = os.environ.get('ASSISTIVE_ARM')                               # the same person with another kind of arm, the same for every method, e.g. 'tremor=2' (tuned_script/run.py: other_arm)
    from tools.sleeve_off.room import wanted
    apart = '|apart=1' if wanted('arm') else ''                         # card 522: the arm is held so that the sleeve has room; the usual body too since card 531
    env, way, size = sizes.begin(robot, sizes.scene(robot, cond, person if body_of is None else body_of), OURS + ('|' + arm if arm else '') + apart, person, HAND)
    extra = SCRIPTS.get(name, name[6:] if name.startswith('script|') else '|' + '|'.join(m for m in name.split('|')[1:] if m.split('=')[0] in ('on', 'sway')) if name.startswith('watch=') else '')
    if extra:
        v = dict(m.split('=') for m in way.split('|')[1:])
        v.update(m.split('=') for m in extra.split('|') if m)
        way = '|'.join(['hand', *('%s=%s' % k for k in v.items())])
    if os.environ.get('ASSISTIVE_WRONG'):                               # another measuring error, after the start is made: the start stays the same (card 417)
        way += '|wrong=' + os.environ['ASSISTIVE_WRONG']
    if os.environ.get('ASSISTIVE_GIVES'):                               # shoulder and elbow give way when the cloth pulls (card 451)
        gives_way.let(env.unwrapped, os.environ['ASSISTIVE_GIVES'])
    return env, way, size


def episode(job, watch=None):
    from tools.dressing_path import ring
    from tools.firm_contacts import crossing
    from tools.tuned_script import run as script
    robot, cond, name, person = job
    most, peak, steps, at = np.zeros(2), 0.0, 0, 0
    row, m = dict(robot=robot, cond=cond, method=name, person=person, up=0.0, peak_n=99.0, steps=0, error=''), None
    try:
        env, way, size = start(robot, cond, person, name)
        u, e = env.unwrapped, np.random.default_rng([341, person]).normal(size=3)
        u.told_wrong = float(dict(x.split('=') for x in way.split('|')[1:]).get('wrong', WRONG)) * e / np.linalg.norm(e)      # the rule that keeps the robot's links away takes the person to be there too
        m = method(name, u, way, person, robot)
        while True:
            with ring.as_told(u):                                       # how far up the sleeve is: seen on the arm where the robot takes it to be (card 414)
                act = m.action()
            _, _, term, trunc, info = env.step(np.clip(act, -1, 1))
            steps += 1
            force, *each = info['largest_forces_newtons']
            if force > peak:
                peak, at = force, steps
            most = np.maximum(most, each)
            if hasattr(m, 'felt'):
                m.felt(info)
            if watch:
                watch(u)
            if term or trunc:
                break
        u.sim.forward()                                                 # what is judged is the state in which the run ended, whatever was read last
        up = ring.ring_up(u)[0]
        if crossing.wanted():                                           # the paper's setup: along the arm, on the real one (card 531); ``up_line`` is what the rows had until then
            row['up_line'], up = up, ring.up_the_arm(u)
        row.update(up=float(up), peak_n=float(peak), steps=steps, cloth_n=float(most[0]), robot_n=float(most[1]),      # nothing is rounded here: the verdict goes by these numbers and can be made again from the row (card 531)
                   gender=u.gender, arm_mm=round(1000 * script.arm_radius(u), 1), at=at)
    except Exception as err:                                                                             # noqa: BLE001
        script._ENVS.clear()
        row['error'] = '%s: %s' % (type(err).__name__, str(err)[:90])
    finally:
        if name.startswith('ideal') and m is not None:
            m.hand.restore()
    row['good'], row['good15'] = (int(not row['error'] and good(row['up'], row['peak_n'], most)) for most in (10.0, 15.0))
    return row
