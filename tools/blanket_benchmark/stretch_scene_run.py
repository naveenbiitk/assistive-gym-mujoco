"""One-scene experimental test of a stricter lift gate before lateral pulling."""
import argparse, json
from pathlib import Path
import numpy as np
import mujoco
from stretch_blanket import StretchPull, TargetedBlanketStretchEnv

class LiftThenPull(StretchPull):
    def reset(self, env):
        super().reset(env)
        if self.points is None:
            return
        approach, grasp, lift, carry, release = self.points
        lift = lift + [0,0,.11]
        carry = carry + [0,0,.11]
        if max(self.ik.solve(lift)[1],self.ik.solve(carry)[1])>.018:
            self.points=None
        else:
            self.points=(approach,grasp,lift,carry,release)
        self.lift_gate_height=float(lift[2]-.015)

    def act(self, env):
        if self.points is not None and self.index==2:
            if not self.attached or env.grasped is None:
                self.index=len(self.points)
                self.attached=False
                return np.zeros(env.action_robot_len), False
            tip=env.tool_tip()
            if tip[2]<self.lift_gate_height:
                self.phase_steps+=1
                if self.phase_steps>65:
                    self.index=len(self.points)
                    self.attached=False
                    return np.zeros(env.action_robot_len), False
                target=tip.copy()
                target[2]=min(self.points[2][2],tip[2]+.035)
                return self.ik.command(target), True
        return super().act(env)

class RaisedRelease(LiftThenPull):
    """Same final carry, with no descent before intended release."""
    def reset(self, env):
        super().reset(env)
        self.deliberate_release=False
        self.release_height=None

    def act(self, env):
        if self.points is not None and self.index==4 and self.attached and env.grasped is not None:
            self.attached=False
            self.deliberate_release=True
            self.release_height=float(env.tool_tip()[2])
            self.index=len(self.points)
            return np.zeros(env.action_robot_len),False
        return super().act(env)


class FartherRelease(RaisedRelease):
    def reset(self,env):
        super().reset(env)
        self.extra_m=None
        self.path_error_m={}
        if self.points is None:
            return
        a,g,lift,carry,unused_release=self.points
        for extra in (.10,.05):
            errors=[self.ik.solve(carry+[q,0,0])[1] for q in np.linspace(0,extra,5)]
            self.path_error_m[str(extra)]=max(errors)
            if max(errors)<=.018:
                self.extra_m=extra
                aim=carry+[extra,0.,0.]
                self.points=(a,g,lift,aim,unused_release)
                break
        if self.extra_m is None:
            self.points=None


class CloserParkedStretch(TargetedBlanketStretchEnv):
    def init_robot_pose(self, target_ee_pos, target_ee_quat, goals, n_start=1, right_side=True):
        super().init_robot_pose(target_ee_pos,target_ee_quat,goals,n_start,right_side)
        base,quat=self.robot_base_frame()
        self.robot.set_base_pos_orient(base+np.array([.12,0.,0.]),quat)
        if self._initial_pose_clearance(None) is None:
            raise ValueError("closer stance failed initial human clearance")
        m=self.sim.model
        floor=mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_GEOM,'floor')
        furniture=[g for g in self.furniture_geoms if g != floor]
        if furniture and self.sim.min_distance(self.robot_geoms+self.tool_geoms,furniture,.06)<.02:
            raise ValueError("closer stance failed initial furniture clearance")
        self.init_human_clearance=self.sim.min_distance(self.robot_geoms+self.tool_geoms,self.human_geoms,1.)


def main(policy_class=FartherRelease):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument("--seed",type=int,required=True)
    a=p.parse_args()
    e=CloserParkedStretch()
    try:
        e.reset(seed=a.seed)
        policy=policy_class()
        policy.reset(e)
        rows=[]
        print('reachable extra carry:',policy.extra_m,policy.path_error_m,flush=True)
        first_attach=None
        release=False
        first_lateral_z=None
        abort=None
        contact=0.
        vertex_motion=0.
        for i in range(260 if policy.extra_m is not None else 1):
            command,on=policy.act(e)
            assert np.isfinite(command).all()
            if on and first_attach is None:
                v=e.vertices()
                k=int(np.argmin(np.linalg.norm(v-e.tool_tip(),axis=1)))
                first_attach=(k,v[k].copy())
            if policy.index==3 and first_lateral_z is None:
                first_lateral_z=float(e.tool_tip()[2])
                assert first_lateral_z+1e-6>=policy.lift_gate_height
            row=e.blanket_step(command,on)
            row['phase']=policy.index
            rows.append(row)
            contact=max(contact,row['robot_person_force'])
            if first_attach is not None and row['grasp']:
                vertex_motion=max(vertex_motion,float(np.linalg.norm(e.vertices()[first_attach[0]]-first_attach[1])))
            if first_attach is not None and not row['grasp']:
                release=policy.deliberate_release
            if row['robot_person_force']>1:
                abort=f'contact_above_1N_phase_{policy.index}'
                break
        final=rows[-1]
        result=dict(seed=a.seed,robot='Stretch',parking_shift_toward_bed_m=.12,extra_carry_m=policy.extra_m,reach_errors_m=policy.path_error_m,steps=len(rows),grasped=any(r['grasp'] for r in rows),
                    released=release,release_height_m=policy.release_height,first_lateral_z_m=first_lateral_z,
                    lift_gate_z_m=policy.lift_gate_height if policy.points is not None else None,
                    max_attached_motion_m=vertex_motion,max_sampled_contact_n=contact,
                    target_exposed=final['target_exposed'],unintended_exposed=final['unintended_exposed'],
                    max_head_coverage=max(r['head_covered'] for r in rows),abort=abort)
        if policy_class is not FartherRelease:
            result['controller'] = policy_class.__name__
            result['grasp_offset_m'] = policy.grasp_offset
            result['release_reason'] = policy.release_reason or (
                'reached_carry_waypoint' if release else None)
        result['coverage_gate']=(abort is None and release and len(rows)==260 and result['target_exposed']>=.80
              and result['unintended_exposed']<=.10 and result['max_head_coverage']==0 and contact<=1.)
        with a.out.open('x') as f:
            json.dump(dict(result=result,trace=rows),f,allow_nan=False,indent=2)
        print(json.dumps(result,allow_nan=False),flush=True)
    finally:
        e.close()

if __name__=='__main__':
    main()
