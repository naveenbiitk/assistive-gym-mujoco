"""Stretch extension of the experimental MuJoCo blanket scene."""
import numpy as np
import mujoco
from assistive_mujoco.envs.agents.stretch import Stretch, ARM_SEGMENTS
from targeted_blanket import TargetedBlanketJacoEnv


class TargetedBlanketStretchEnv(TargetedBlanketJacoEnv):
    """Reuse the blanket/head/target measurements but instantiate Stretch."""
    robot_class = Stretch

    def init_robot_pose(self, target_ee_pos, target_ee_quat, goals, n_start=1, right_side=True):
        super().init_robot_pose(target_ee_pos, target_ee_quat, goals, n_start, right_side)
        if self.target != 'right_forearm':
            raise ValueError("this Stretch bedside stance is validated only for the near/right forearm")
        elbow = self.link_position('right_elbow')
        base=np.array([-1.06, elbow[1], .09])
        self.robot.set_base_pos_orient(base, np.array([2**-.5,0.,0.,2**-.5]))
        if self._initial_pose_clearance(None) is None:
            raise ValueError("Stretch bedside staging fails initial model clearance")
        self.init_human_clearance=self.sim.min_distance(self.robot_geoms+self.tool_geoms,self.human_geoms,1.)


class FixedBaseToolIK:
    """Position IK for the actual blanket tool site, respecting coupled telescoping joints."""
    def __init__(self, env):
        self.env = env
        self.m = env.sim.model
        self.d = mujoco.MjData(self.m)
        robot = env.robot
        names = ((robot.lift_joint,), tuple(ARM_SEGMENTS), ('joint_wrist_yaw',))
        ids = [[self.m.joint(robot.n(name)).id for name in group] for group in names]
        self.qadr = [self.m.jnt_qposadr[g] for g in ids]
        self.dadr = [self.m.jnt_dofadr[g] for g in ids]
        self.lo = np.array([max(self.m.jnt_range[j,0] for j in g) for g in ids])
        self.hi = np.array([min(self.m.jnt_range[j,1] for j in g) for g in ids])
        self.site = env.tool_tip_site

    def solve(self, target, iterations=100):
        self.d.qpos[:] = self.env.sim.data.qpos
        q0 = np.array([self.d.qpos[x[0]] for x in self.qadr])
        q = q0.copy()
        jac = np.zeros((3,self.m.nv))
        def set_pose():
            for g,x in zip(self.qadr,q):
                self.d.qpos[g] = x
            mujoco.mj_kinematics(self.m,self.d)
            mujoco.mj_comPos(self.m,self.d)
        for _ in range(iterations):
            set_pose()
            err = target - self.d.site_xpos[self.site]
            if np.linalg.norm(err) < .001:
                break
            mujoco.mj_jacSite(self.m,self.d,jac,None,self.site)
            J = np.column_stack([jac[:,ids].sum(axis=1) for ids in self.dadr])
            dq = J.T @ np.linalg.solve(J @ J.T + .002**2*np.eye(3),err)
            n = np.linalg.norm(dq,np.inf)
            if n > .04:
                dq *= .04/n
            new = np.clip(q+dq,self.lo,self.hi)
            if np.linalg.norm(new-q) < 1e-7:
                break
            q = new
        set_pose()
        return q-q0, float(np.linalg.norm(target-self.d.site_xpos[self.site]))

    def command(self, target):
        delta, _ = self.solve(np.asarray(target),iterations=25)
        env=self.env
        scale=env.ACTION_SCALE*env.ACTION_REPEAT*np.asarray(env.action_scale(),dtype=float)
        return np.clip(2.*np.r_[0.,0.,delta]/scale,-1.,1.)


class StretchPull:
    """A parked-base, proximity-gated grasp/pull; no mobile base planner."""
    def reset(self, env):
        self.ik=FixedBaseToolIK(env)
        el=env.link_position('right_elbow')
        vertices=env.vertices()
        order=np.argsort(np.linalg.norm(vertices-el,axis=1))
        self.points=None
        self.index=0
        self.phase_steps=0
        self.attached=False
        self.ever_grasped=False
        for i in order[:20]:
            tip=vertices[i].copy()
            if tip[0]>el[0]:
                continue
            a=tip+[0,0,.10]
            g=tip+[0,0,.015]
            b=tip+[.20,0,.10]
            r=tip+[.20,0,.055]
            if max(self.ik.solve(x)[1] for x in (a,g,b,r)) <= .018:
                self.points=(a,g,a,b,r)
                self.vertex=int(i)
                break

    def act(self, env):
        zero=np.zeros(env.action_robot_len)
        if self.points is None or self.index>=len(self.points):
            return zero,False
        self.phase_steps+=1
        if self.phase_steps>65:
            self.index=len(self.points)
            return zero,False
        goal=self.points[self.index]
        tip=env.tool_tip()
        if self.index==1:
            delta=env.vertices()[self.vertex]-tip
            if np.linalg.norm(delta)<=.04 and np.linalg.norm(goal-tip)<=.032:
                self.attached=self.ever_grasped=True
                self.index+=1
                self.phase_steps=0
                return zero,True
        elif np.linalg.norm(goal-tip)<.030:
            self.index+=1
            self.phase_steps=0
            if self.index==len(self.points):
                self.attached=False
            return zero,self.attached
        delta=goal-tip
        return self.ik.command(tip+delta*min(1., .035/max(1e-12,np.linalg.norm(delta)))),self.attached


def main():
    import argparse, json
    from pathlib import Path
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--seed',type=int,default=103)
    args=ap.parse_args()
    e=TargetedBlanketStretchEnv()
    try:
        _,info=e.reset(seed=args.seed)
        policy=StretchPull()
        policy.reset(e)
        print('reachable candidate:',policy.points is not None,flush=True)
        rows=[]
        anchor=None
        vertex=None
        move=0.
        for index in range(260):
            a, g=policy.act(e)
            if not np.isfinite(a).all():
                raise ValueError("nonfinite action")
            if g and anchor is None:
                v=e.vertices()
                vertex=int(np.argmin(np.linalg.norm(v-e.tool_tip(),axis=1)))
                anchor=v[vertex].copy()
            row=e.blanket_step(a,g)
            if anchor is not None and row['grasp']:
                move=max(move,float(np.linalg.norm(e.vertices()[vertex]-anchor)))
            row['phase'] = policy.index; rows.append(row)
        final=rows[-1]
        assert len(rows)==260
        result=dict(seed=args.seed,robot='Stretch',reachable_candidate=policy.points is not None,
                    actually_grasped=any(r['grasp'] for r in rows),max_attached_vertex_motion_m=move,
                    target_exposed=final['target_exposed'],unintended_exposed=final['unintended_exposed'],
                    max_head_coverage=max(r['head_covered'] for r in rows),
                    max_sampled_robot_person_force_n=max(r['robot_person_force'] for r in rows))
        result['pull_demonstrated']=result['actually_grasped'] and move>=.05
        result['coverage_gate']=bool(result['pull_demonstrated'] and result['target_exposed']>=.8 and
              result['unintended_exposed']<=.1 and result['max_head_coverage']==0 and result['max_sampled_robot_person_force_n']<=1.)
        with args.out.open('x') as f:
            json.dump(dict(result=result,trace=rows),f,allow_nan=False,indent=2)
        print(json.dumps(result,allow_nan=False),flush=True)
    finally:
        e.close()


if __name__=='__main__':
    main()
