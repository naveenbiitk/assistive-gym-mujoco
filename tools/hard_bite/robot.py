"""The wheelchair-mounted arm of card 374 with this card's bite, spoon and people (card 399)."""
import mujoco
import numpy as np

from tools.feed_faces.bite import Smooth, told
from tools.feed_faces.person import spoon_front
from tools.feed_faces.robot import SpoonArm, env_class, told_before, wrong
from tools.hard_bite.bite import Bite
from tools.hard_bite.people import Biter


class HeldSpoon(Bite):
    """The robot knows where its hand is and, from the holder's sensor, how far the spoon is pulled out of it."""
    arm, yields = None, True

    def spoon_at(self):
        at, R = self.arm.spoon()
        return at - self.arm.stretched() * R[:, 2]

    def pulls(self):
        return self.w.along * self.arm.stretched()


class PullingArm(SpoonArm):
    """The gym's motors are soft: a hand that is held back by 2 N stays 2 to 3 cm behind. So on the way out the arm aims further and
    further ahead until the holder's spring shows the wanted pull, and lets this go as soon as the spoon comes."""
    MOST, STEP = 0.12, 0.015                                  # m, m per action
    EDGE = 0.03                                               # rad from the end of a joint's range
    ahead, came, aside = 0.0, 0.0, 0.0

    def error(self, d, pos, R, W=0.12, near=0.03, turn=0.25):
        if d is self.env.sim.data and self.bite.state == 'out' and self.bite.w.pull:
            self.aside = float(np.clip(self.aside + 0.3 * (pos - self.spoon(d)[0]) @ R[:, 0], -0.04, 0.04))          # and it keeps its hand from being pushed aside
            pos, near = pos + self.ahead * R[:, 2] + self.aside * R[:, 0], near + self.ahead
        return super().error(d, pos, R, W, near, turn)

    def stretched(self):
        """Added after the test (``Way.signed``): only a spoon that is pulled out of the holder counts. Card 374 takes the size of the spring's
        way, so a spoon that is pressed into the holder looks as if the teeth held it, and the arm stayed where it was and pressed."""
        if not self.bite.w.signed:
            return super().stretched()
        m, d = self.env.sim.model, self.env.sim.data
        return max(0.0, -float(d.qpos[m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, 'tool/holder_along')]]))

    def joints(self, e, J):
        """Added after the test (``Way.limits``): a joint that is at the end of its range is left out and the others do its part. Without
        it the arm goes on turning a wrist that cannot turn, goes wrong, and pressed on two of 800 people until the time was up."""
        dq = super().joints(e, J)
        if self.bite.w.limits:
            q, use = self.env.robot_joint_angles(), np.ones(len(dq), bool)
            for _ in range(3):
                ends = use & ~self.free & ((q + dq < self.lower + self.EDGE) & (dq < 0) | (q + dq > self.upper - self.EDGE) & (dq > 0))
                if not ends.any():
                    break
                use &= ~ends
                dq = super().joints(e, J * use) * use
        return dq

    def action(self):
        b, now = self.bite, self.env.sim.data.time
        if b.state == 'out' and b.w.pull:
            came = float((b.spoon_at() - b.line[0]) @ b.line[1][:, 2])
            if came > self.came + 0.004 or now < b.waits_until:
                self.ahead = 0.0
            elif b.pulls() < b.w.pull:
                self.ahead = min(self.ahead + self.STEP, self.MOST)
            else:
                self.ahead = max(self.ahead - self.STEP, 0.0)
            self.came = came
        else:
            self.ahead = 0.0
        return super().action()


def begin(arm, see, kind=None):
    env = arm.env
    arm.__class__ = kind or PullingArm
    arm.bite = getattr(arm, 'SPOON', HeldSpoon)(env.BITE, see, arm.spoon, env.tool_class)
    arm.bite.arm = arm
    arm.bite.yaw = 0 if arm.plan is None else arm.plan[3]
    arm.path = Smooth(*arm.spoon(), env.BITE.gentle)


def with_robot(robot, seed, way, group, spoon='short3n@40/100/400', change=None, on_step=None, knows='told', off=0.0, card=None):
    """``knows``: 'told' the true mouth (wrong by ``off`` mm), or by 'sight'. ``card``: what card 410 changes (tools/keep_clear); None: nothing."""
    from tools.feed_faces.episode import score
    from tools.hard_bite.episode import SECONDS, finish, person
    from tools.hard_bite.measure import Push
    base = card.env_class(robot, spoon) if card else env_class(robot, spoon)

    class Env(base):
        def robot_servo_settings(self):                       # the gym's motors, or as strong as ``way.motor`` says
            rate, force = super().robot_servo_settings()
            return rate, force * way.motor

        @classmethod
        def finalize_task_model(cls, model):
            super().finalize_task_model(model)
            if way.grip:                                      # a check: teeth that hold the spoon better than the gym's 0.25
                for g in range(model.ngeom):
                    if 'mouth_teeth' in model.geom(g).name:
                        model.geom_friction[g, 0] = way.grip
    env = Env()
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
    push = (card.Push if card else Push)(env.sim, env.human_geoms, env.tool_geoms, env.eater, lambda: spoon_front(env), set(env.robot_geoms) - set(env.tool_geoms))
    env.sim.on_substep = push
    arm, start = env.arm, d.time
    begin(arm, eyes[0].see if eyes else told(env.sim, env.face, env.eater, off), card and card.kind)
    if card:
        card.begins(env, arm, push, eyes[0] if eyes else None)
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
    if card:
        card.ends(row)
    if eyes:
        row.update(eyes[0].report(), unsure=int(eyes[0].failed))
        eyes[0].close()
    env.close()
    return finish(row, push)
