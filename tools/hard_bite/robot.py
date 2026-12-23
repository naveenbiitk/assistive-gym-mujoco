"""The wheelchair-mounted arm of card 374 with this card's bite, spoon and people (card 399)."""
import numpy as np

from tools.feed_faces.bite import Smooth, told
from tools.feed_faces.person import spoon_front
from tools.feed_faces.robot import SpoonArm, env_class, told_before, wrong
from tools.hard_bite.bite import Bite
from tools.hard_bite.people import Biter


class HeldSpoon(Bite):
    """The robot knows where its hand is and, from the holder's sensor, how far the spoon is pulled out of it."""
    arm = None

    def spoon_at(self):
        at, R = self.arm.spoon()
        return at - self.arm.stretched() * R[:, 2]


def begin(arm, see):
    env = arm.env
    arm.bite = HeldSpoon(env.BITE, see, arm.spoon, env.tool_class)
    arm.bite.arm = arm
    arm.bite.yaw = 0 if arm.plan is None else arm.plan[3]
    arm.path = Smooth(*arm.spoon(), env.BITE.gentle)


def with_robot(robot, seed, way, group, spoon='short3n@40/100/400', change=None, on_step=None, knows='told', off=0.0):
    """``knows``: 'told' the true mouth (wrong by ``off`` mm), or by 'sight'."""
    from tools.feed_faces.episode import score
    from tools.hard_bite.episode import SECONDS, finish, person
    from tools.hard_bite.measure import Push
    env = env_class(robot, spoon)()
    env.WAY, env.BITE, env.EATER = person(seed, group, change), way, Biter
    eyes, off = [], wrong(seed, off)
    if knows == 'sight':
        from tools.feed_faces.sight import Look

        def look(env):
            eyes.append(Look(env, seed))
            face = eyes[0].before()
            if face is not None:
                env.arm.sees(eyes[0].tree, eyes[0].cloud)
            return face
        env.look = look
    else:
        env.look = lambda env: told_before(env, off)
    env.reset(seed=seed)
    d = env.sim.data
    push = Push(env.sim, env.human_geoms, env.tool_geoms, env.eater, set(env.robot_geoms) - set(env.tool_geoms))
    env.sim.on_substep = push
    arm, start = env.arm, d.time
    begin(arm, eyes[0].see if eyes else told(env.sim, env.face, env.eater, off))
    deepest, still = -1.0, np.zeros(env.action_robot_len, dtype=np.float32)
    for _ in range(int(SECONDS / env.control_dt)):
        env.step(still if eyes and eyes[0].failed else arm.action())           # not sure of the face: nothing moves
        s = env.eater.local(spoon_front(env)) - env.face.mouth
        deepest = max(deepest, s[1] if abs(s[0]) < 0.03 and -0.06 < s[2] < 0.03 else -1)
        if on_step:
            on_step(env, arm)
        if arm.bite.state == 'done' and d.time - arm.bite.since > 1.0:
            break
        if eyes and eyes[0].failed and d.time - start > 5:
            break
    row = dict(who=robot, group=group, seed=seed, gender=env.gender, impairment=env.impairment)
    env.sim.kinematics()
    score(row, env.sim, env.eater, env.near, push, env.particles.positions(), arm.spoon()[0], deepest, s[1])
    row.update(ended=arm.bite.state, seconds=round(d.time - start, 1), log=str(sorted(arm.bite.log + env.eater.log)),
               room_mm=None if arm.plan is None else round(1000 * arm.plan[1]), yaw=None if arm.plan is None else arm.plan[3])
    if eyes:
        row.update(eyes[0].report(), unsure=int(eyes[0].failed))
        eyes[0].close()
    env.close()
    return finish(row, push)
