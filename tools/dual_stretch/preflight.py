"""Headless scene preflight, not a dressing rollout. Run from the repo root.

Signed: Dot (OpenAI), cloud
"""
import json

import mujoco
import numpy as np

from assistive_mujoco.core import contact, scene
from assistive_mujoco.core.transforms import quat_from_euler
from assistive_mujoco.envs.agents.furniture import Wheelchair
from assistive_mujoco.envs.agents.sleeve import Sleeve
from assistive_mujoco.envs.agents.stretch import Stretch
from assistive_mujoco.envs.dressing import DressingEnv
from assistive_mujoco.envs.human_creation import PREFIX as HUMAN_PREFIX


def build(sleeve_class=Sleeve, base_positions=((0.8, -0.45, 0.09), (-0.55, -0.87, 0.09))):
    spec = scene.new_world(DressingEnv.TIME_STEP, (0, 0, DressingEnv.GRAVITY),
                           name="dual_stretch_sleeve_preflight")
    scene.add_floor(spec)
    Wheelchair.add_to_scene(spec, arm_mount=False)
    DressingEnv.make_human().add_to_scene(spec, "male")
    # Different collision bits permit cross-robot contact, but not same-robot contact.
    robots = (Stretch(prefix="guide/", mobile=False, gravcomp=True),
              Stretch(prefix="support/", mobile=False, gravcomp=True))
    for robot, pos, yaw, own, other in zip(
        robots, base_positions,
        (-np.pi / 2, np.pi / 2), (2, 8), (8, 2),
    ):
        robot.add_to_scene(spec, "dressing", pos, quat_from_euler([0, 0, yaw]))
        for geom in spec.geoms:
            if geom.parent.name.startswith(robot.prefix) and geom.contype:
                geom.contype = own
                geom.conaffinity = 1 | other
    colliders = [b.name for b in spec.bodies if b.name.startswith((HUMAN_PREFIX, Wheelchair.prefix))]
    sleeve_class().add_to_scene(spec, colliders)
    model = spec.compile()
    for robot in robots:
        robot.finalize(model)
    contact.apply(model)
    DressingEnv.finalize_task_model(model)
    return model, robots


def run(active=0):
    model, robots = build()
    data = mujoco.MjData(model)
    sites = [model.site(r.n(r.end_effector_site)).id for r in robots]
    lifts = [model.actuator(r.n("servo_joint_lift")).id for r in robots]
    for r, actuator in zip(robots, lifts):
        joint = model.joint(r.n("joint_lift"))
        addr = model.jnt_qposadr[joint.id]
        data.qpos[addr] = np.clip(.65, *joint.range)
        data.ctrl[actuator] = data.qpos[addr]
        model.actuator_gainprm[actuator, 0] = 250
        model.actuator_biasprm[actuator, 1:3] = (-250, -30)
    assert len(set(sites)) == len(set(lifts)) == 2
    mujoco.mj_forward(model, data)
    before = data.site_xpos[sites].copy()
    command = lifts[active]
    data.ctrl[command] = min(data.ctrl[command] + .08, model.actuator_ctrlrange[command, 1])
    groups = {g: model.geom_bodyid[g] for g in range(model.ngeom)}
    peak = {"robot_robot": 0., "robot_person": 0.}
    wrench = np.zeros(6)
    for _ in range(80):
        mujoco.mj_step(model, data)
        for index in range(data.ncon):
            pair = data.contact[index].geom
            if min(pair) < 0:
                continue
            names = [model.body(groups[g]).name for g in pair]
            roles = {n.split("/")[0] for n in names}
            field = ("robot_robot" if roles == {"guide", "support"} else
                     "robot_person" if any(n.startswith(HUMAN_PREFIX) for n in names)
                     and roles.intersection({"guide", "support"}) else None)
            if field:
                mujoco.mj_contactForce(model, data, index, wrench)
                peak[field] = max(peak[field], float(np.linalg.norm(wrench[:3])))
    motion = np.linalg.norm(data.site_xpos[sites] - before, axis=1)
    return {"commanded_robot": robots[active].prefix.rstrip("/"), "simulation_seconds": round(data.time, 3), "sleeves": int(model.nflex),
            "guide_motion_m": float(motion[0]), "support_motion_m": float(motion[1]),
            "peak_contact_n": peak, "finite": bool(np.isfinite(data.qpos).all()),
            "cloth_threading_tested": False}


if __name__ == "__main__":
    results = [run(active) for active in (0, 1)]
    print(json.dumps(results, indent=2))
    for result, moving, parked in zip(results, ("guide", "support"), ("support", "guide")):
        assert result["finite"] and result["sleeves"] == 1
        assert result[f"{moving}_motion_m"] > .02 and result[f"{parked}_motion_m"] < .005
        assert max(result["peak_contact_n"].values()) == 0.
