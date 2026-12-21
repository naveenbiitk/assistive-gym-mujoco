"""Scripted, pre-aligned two-point sleeve grip/release physics probe.

From the repository root: PYTHONPATH=. python -m tools.dual_stretch.grip_probe

Signed: Dot (OpenAI), cloud
"""
import json

import mujoco
import numpy as np

from assistive_mujoco.core.sim import Simulator
from assistive_mujoco.envs.agents.sleeve import Sleeve
from assistive_mujoco.envs.agents.stretch import ARM_SEGMENTS

from .preflight import build


class TwoPointSleeve(Sleeve):
    # Opposite points of the cuff, not the conventional single armhole anchor.
    HELD = tuple((Sleeve.N_ALONG - 1) * Sleeve.N_AROUND + j for j in (9, 3))

    def add_to_scene(self, spec, colliding_bodies):
        super().add_to_scene(spec, colliding_bodies)
        other_anchor = spec.worldbody.add_body(
            name=self.n("support_anchor"), mocap=True, pos=list(self.REFERENCE))
        spec.equality(self.n(f"hold{self.held[1]}")).name2 = other_anchor.name


def run():
    # Pre-positioned grips in free space in front of the chair. No reach search.
    model, robots = build(TwoPointSleeve, ((.73219612, -1.429416325, .09),
                                           (-.73219612, -1.470583675, .09)))
    sim = Simulator(model, model.opt.timestep, model.opt.gravity.copy(), 1)
    data = sim.data
    sleeve = TwoPointSleeve()
    sleeve.bind(sim)
    sites = [model.site(r.n(r.end_effector_site)).id for r in robots]
    lifts = []
    for robot in robots:
        for name, target in [("joint_lift", .65), *((n, .105) for n in ARM_SEGMENTS)]:
            j = model.joint(robot.n(name))
            actuator = model.actuator(robot.n("servo_" + name)).id
            data.ctrl[actuator] = data.qpos[j.qposadr[0]] = target
            model.actuator_gainprm[actuator, 0] = 240
            model.actuator_biasprm[actuator, 1:3] = (-240, -25)
            model.actuator_forcerange[actuator] = (-12, 12)
            if name == "joint_lift":
                lifts.append(actuator)
    mocaps = [sleeve.anchor_mocap, int(model.body_mocapid[model.body("cloth/support_anchor").id])]
    holds = [model.equality(sleeve.n(f"hold{k}")).id for k in sleeve.held]
    data.eq_active[holds] = False
    mujoco.mj_forward(model, data)
    initial_tools = data.site_xpos[sites].copy()
    # Align the constructed sleeve's midpoint, without snapping either vertex on grasp.
    yaw = np.pi / 3
    c, s = np.cos(yaw), np.sin(yaw)
    rotation = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    rotated = sleeve.vertices @ rotation.T
    points = rotated[list(sleeve.held)]
    translation = initial_tools.mean(axis=0) - points.mean(axis=0)
    data.qpos[sleeve.qadr] = rotated + translation - (sleeve.vertices - sleeve.top + sleeve.REFERENCE)
    # The connect constraint's two local anchor positions are each their body origin.
    model.eq_data[holds, :6] = 0
    data.mocap_pos[mocaps] = initial_tools
    mujoco.mj_forward(model, data)
    gap = np.linalg.norm(sleeve.positions()[list(sleeve.held)] - initial_tools, axis=1)
    if max(gap) > .005:
        raise RuntimeError(f"prealigned grasp too far from cloth: {gap}")
    data.eq_active[holds] = True
    model_geom_body = [model.body(b).name.split("/")[0] for b in model.geom_bodyid]
    peak = {"robot_person": 0., "robot_robot": 0., "cloth_person": 0.}
    wrench = np.zeros(6)
    max_gap = np.zeros(2)
    initial_points = sleeve.positions()[list(sleeve.held)]

    def advance(n, track_hold=False):
        for _ in range(n):
            mujoco.mj_kinematics(model, data)
            data.mocap_pos[mocaps] = data.site_xpos[sites]
            mujoco.mj_step(model, data)
            if not np.isfinite(data.qpos).all():
                raise RuntimeError("nonfinite simulation state")
            for i in range(data.ncon):
                c = data.contact[i]
                if c.efc_address < 0:
                    continue
                names = {model_geom_body[g] for g in c.geom if g >= 0}
                field = ("robot_robot" if names == {"guide", "support"} else
                         "robot_person" if "human" in names and names & {"guide", "support"} else
                         "cloth_person" if "human" in names and sleeve.flex_id in c.flex else None)
                if field:
                    mujoco.mj_contactForce(model, data, i, wrench)
                    peak[field] = max(peak[field], float(np.linalg.norm(wrench[:3])))
                    if peak[field] > 0.:
                        raise RuntimeError(f"unexpected simulated contact {field}: {peak[field]:.4f} N {[model.geom(g).name for g in c.geom if g >= 0]}")
            if track_hold:
                p = sleeve.positions()[list(sleeve.held)]
                current = np.linalg.norm(p - data.site_xpos[sites], axis=1)
                np.maximum(max_gap, np.where(data.eq_active[holds], current, 0.), out=max_gap)
        mujoco.mj_forward(model, data)

    advance(25, track_hold=True)
    data.ctrl[lifts[0]] += .025
    advance(75, track_hold=True)
    held_points = sleeve.positions()[list(sleeve.held)]
    data.eq_active[holds[1]] = False
    advance(15, track_hold=True)
    partly_released = sleeve.positions()[list(sleeve.held)]
    guide_gap = np.linalg.norm(partly_released[0] - data.site_xpos[sites[0]])
    support_site_after_release = data.site_xpos[sites[1]].copy()
    data.eq_active[holds[0]] = False
    advance(20)
    released = sleeve.positions()[list(sleeve.held)]
    return {
        "initial_gap_m": gap.tolist(),
        "max_active_hold_gap_m": max_gap.tolist(),
        "held_vertex_lift_m": (held_points[:, 2] - initial_points[:, 2]).tolist(),
        "guide_gap_after_support_release_m": float(guide_gap),
        "support_gap_after_its_release_m": float(np.linalg.norm(
            partly_released[1] - support_site_after_release)),
        "guide_drop_after_final_release_m": float(partly_released[0, 2] - released[0, 2]),
        "released_grasp_constraints": int(np.count_nonzero(~data.eq_active[holds])),
        "peak_substep_contact_n": peak,
        "threading_tested": False,
    }


if __name__ == "__main__":
    r = run()
    print(json.dumps(r, indent=2))
    assert max(r["max_active_hold_gap_m"]) < .02
    assert r["held_vertex_lift_m"][0] > .01
    assert r["guide_gap_after_support_release_m"] < .02
    assert r["support_gap_after_its_release_m"] > .015
    assert r["guide_drop_after_final_release_m"] > .05
    assert r["released_grasp_constraints"] == 2
