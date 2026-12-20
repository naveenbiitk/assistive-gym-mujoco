"""One-scene experimental test of a stricter lift gate before lateral pulling."""
import argparse, json
from pathlib import Path
import numpy as np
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


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    e=TargetedBlanketStretchEnv()
    try:
        e.reset(seed=103)
        policy=RaisedRelease()
        policy.reset(e)
        rows=[]
        print('reachable raised grasp path:',policy.points is not None,flush=True)
        first_attach=None
        release=False
        first_lateral_z=None
        abort=None
        contact=0.
        vertex_motion=0.
        for i in range(260):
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
        result=dict(seed=103,robot='Stretch',steps=len(rows),grasped=any(r['grasp'] for r in rows),
                    released=release,release_height_m=policy.release_height,first_lateral_z_m=first_lateral_z,
                    lift_gate_z_m=policy.lift_gate_height if policy.points is not None else None,
                    max_attached_motion_m=vertex_motion,max_sampled_contact_n=contact,
                    target_exposed=final['target_exposed'],unintended_exposed=final['unintended_exposed'],
                    max_head_coverage=max(r['head_covered'] for r in rows),abort=abort)
        result['coverage_gate']=(abort is None and release and len(rows)==260 and result['target_exposed']>=.80
              and result['unintended_exposed']<=.10 and result['max_head_coverage']==0 and contact<=1.)
        with a.out.open('x') as f:
            json.dump(dict(result=result,trace=rows),f,allow_nan=False,indent=2)
        print(json.dumps(result,allow_nan=False),flush=True)
    finally:
        e.close()

if __name__=='__main__':
    main()
