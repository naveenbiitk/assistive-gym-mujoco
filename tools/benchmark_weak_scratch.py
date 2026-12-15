"""Scratch benchmark with arm-local tangent strokes and bounded Jacobian feedback."""
import argparse,csv,hashlib
import gymnasium as gym
import mujoco,numpy as np
import assistive_mujoco
from assistive_mujoco.train_sb3 import RetryFailedReset

def unit(x):
    return x/max(np.linalg.norm(x),1e-12)
def cap(x, n):
    return x*min(1,n/max(np.linalg.norm(x),1e-12))

class ScratchController:
    def __init__(self,task,a):
        self.e,self.a=task,a
        nv=task.sim.model.nv
        self.jp,self.jr=np.zeros((3,nv)),np.zeros((3,nv))
        self.offset=.052 if getattr(a,"standoff",False) else .027
        self.phase=0
        self.ready=False
    def action(self):
        e,a=self.e,self.a
        m,d=e.sim.model,e.sim.data
        frame=d.xmat[e.limb].reshape(3,3)
        normal=unit(frame@np.array([*e.target_on_arm[:2],0.]))
        tangent=frame[:,2]
        across=np.cross(tangent,normal)
        pos=d.site_xpos[e.tool_tip_site]
        rel=pos-e.target_pos
        t=e.iteration
        if getattr(a, "standoff", False):
            ready = np.linalg.norm(rel-.052*normal)<.028 or t>=a.approach
        else:
            ready = np.linalg.norm(rel-.024*normal)<.035 or t>=a.approach
        if ready:
            self.ready=True
        if self.ready:
            f=e.tool_force_at_target
            if a.adapt:
                sense=getattr(a,"standoff",False)
                adjust=.0017*np.clip(f-a.force,-1,6)
                if sense and f<.1:
                    # MuJoCo's signed tool-to-limb geom distance is used just
                    # during contact acquisition, not for scoring.
                    limb_geoms=[g for g in e.human_geoms if m.geom_bodyid[g]==e.limb]
                    gap=min((mujoco.mj_geomDistance(m,d,g,h,.10,None)
                             for g in e.tool_target_geoms for h in limb_geoms),default=.10)
                    adjust=-np.clip(.10*max(gap,0),.001,.005)
                self.offset=np.clip(self.offset+adjust,a.press,.052 if sense else .033)
            else:
                self.offset=max(a.press,self.offset-.0024)
            if f>.1 or self.phase>0 or (t>a.approach+20):
                self.phase+=1
        phase=2*np.pi*self.phase/a.period
        goal=e.target_pos+self.offset*normal
        if a.event and self.phase:
            # The contact sensor supplies last counted contact; move toward the opposite
            # endpoint. Until the first count, center so contact acquisition is not delayed.
            prev=e.prev_target_contact_pos-e.target_pos
            if e.task_success:
                direction=-(np.dot(prev,tangent)*tangent+np.dot(prev,across)*across)
                if np.linalg.norm(direction)<.004:
                    direction=tangent if (e.task_success%2) else -tangent
                goal+=a.amp*unit(direction)
        elif a.circle:
            goal+=a.amp*(np.sin(phase)*tangent+np.cos(phase)*across)*min(self.phase/8,1)
        else:
            goal+=a.amp*np.sin(phase)*tangent
        rot=d.site_xmat[e.tool_tip_site].reshape(3,3)
        ang=np.cross(rot[:,0],-normal)
        mujoco.mj_jacSite(m,d,self.jp,self.jr,e.tool_tip_site)
        jp,jr=self.jp[:,e.robot_dofadr],self.jr[:,e.robot_dofadr]
        j=np.vstack([jp,a.rot*jr])
        err=np.r_[cap(a.k*(goal-pos),.14),a.rot*cap(ang,.5)]
        dq=j.T@np.linalg.solve(j@j.T+.002*np.eye(6),err)
        if a.joint:
            q=e.robot_joint_angles(); lo=e.robot_lower; hi=e.robot_upper
            span=np.clip(hi-lo,.01,7.)
            center=np.clip((lo+hi)/2-q,-1,1)
            for _ in range(3):
                inv=j.T@np.linalg.solve(j@j.T+.002*np.eye(6),np.eye(6))
                dq=inv@err + (np.eye(j.shape[1])-inv@j) @ np.clip(.16*center/span,-.04,.04)
                blocked=( (q-lo<.08)&(dq<0) ) | ( (hi-q<.08)&(dq>0) )
                if not np.any(blocked & np.any(j!=0,axis=0)): break
                j[:,blocked]=0
            dq=np.clip(dq,lo+.001-q,hi-.001-q)
        scale=e.ACTION_SCALE*e.ACTION_REPEAT*e.action_scale()
        return np.clip(dq/scale,-1,1)
def evaluate(a):
    env=RetryFailedReset(gym.make('assistive_mujoco/ScratchItch'+a.robot+'-v0'),10)
    rows=[]
    for seed in range(a.seed,a.seed+a.count):
        obs,info=env.reset(seed=seed); h=hashlib.sha256(obs.tobytes()).hexdigest()
        e=env.unwrapped; policy=ScratchController(e,a)
        rewards=[]; forces=[]; near=0; mind=1e6
        while True:
            obs,r,term,trunc,i=env.step(policy.action())
            rewards.append(r); forces.append(i['total_force_on_human'])
            near+=int(e.target_contact_pos is not None)
            mind=min(mind,np.linalg.norm(e.target_pos-e.sim.data.site_xpos[e.tool_tip_site]))
            if term or trunc: break
        rows.append((seed,i['task_success'],e.task_success,np.sum(rewards),np.max(forces),np.mean(forces),near,mind,h))
    with open(a.out,'x') as f:
        w=csv.writer(f); w.writerow(('seed','success','scratches','return','peak_n','mean_n','contact_steps','min_distance','start_sha'));w.writerows(rows)
    print(a.robot,a.count,sum(x[1] for x in rows),np.mean([x[2] for x in rows]),np.mean([x[4] for x in rows]))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--robot',required=True);p.add_argument('--seed',type=int,default=149000);p.add_argument('--count',type=int,default=10);p.add_argument('--out',required=True)
    p.add_argument('--press',type=float,default=-.024);p.add_argument('--force',type=float,default=3.5);p.add_argument('--approach',type=int,default=40);p.add_argument('--rot',type=float,default=.15);p.add_argument('--k',type=float,default=3.0);p.add_argument('--period',type=int,default=15);p.add_argument('--amp',type=float,default=.023);p.add_argument('--circle',action='store_true');p.add_argument('--standoff',action='store_true');p.add_argument('--event',action='store_true');p.add_argument('--joint',action='store_true');p.add_argument('--adapt',action='store_true');evaluate(p.parse_args())
