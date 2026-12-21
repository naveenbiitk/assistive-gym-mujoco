"""Midpoint grasp regression: choose an unobstructed live vertex in the same band."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from stretch_arm_grasp import ArmMidpointGrasp, SEEDS
from stretch_scene_run import CloserParkedStretch


class GuardedDescent(ArmMidpointGrasp):
    def reset(self, env):
        super().reset(env)
        self._selected=False
        self._elbow=env.link_position('right_elbow')[:2]
        self._axis=env.link_position('right_wrist')[:2]-self._elbow
        self._goal_offset=None
        self._hover=False
        self._diagnostic={}

    def _select(self, env, tip):
        cloth=env.vertices()
        t=(cloth[:,:2]-self._elbow)@self._axis/(self._axis@self._axis)
        arm=self._elbow+t[:,None]*self._axis
        dist=np.linalg.norm(cloth[:,:2]-self.initial_grasp_vertex[:2],axis=1)
        order=np.argsort(dist)
        for idx in order:
            if dist[idx]>.10:
                break
            if not .30<=t[idx]<=.75 or cloth[idx,0]>arm[idx,0]+.005:
                continue
            here=cloth[idx]
            for dz in (.031,.023,.015):
                goal=here+[0,0,dz]
                hover=here+[0,0,max(.070,tip[2]-here[2])]
                if min(self.clearance(q) for q in (hover,goal,(hover+goal)/2,(tip+hover)/2))<.008:
                    continue
                self._diagnostic=dict(original_vertex=self.vertex,chosen_vertex=int(idx),along=float(t[idx]),
                                      offset_m=dz,initial_live_gap_m=float(np.linalg.norm(tip-here)))
                self.vertex=int(idx)
                self._goal_offset=dz
                return True
        self._diagnostic=dict(original_vertex=self.vertex,chosen_vertex=None,reason='no_clear_live_midpoint_vertex')
        return False

    def act(self, env):
        if self.index!=1 or self.points is None:
            return super().act(env)
        zero=np.zeros(env.action_robot_len)
        tip=env.tool_tip()
        if not self._selected:
            self._selected=True
            if not self._select(env,tip):
                self.index=len(self.points)
                return zero,False
        self.phase_steps+=1
        if self.phase_steps>65:
            self.index=len(self.points)
            return zero,False
        cloth=env.vertices()
        v=cloth[self.vertex]
        dist=np.linalg.norm(cloth-tip,axis=1)
        clear=env.sim.min_distance(list(env.robot_geoms)+list(env.tool_geoms),env.human_geoms,.05)
        if int(np.argmin(dist))==self.vertex and dist[self.vertex]<=.04 and clear>=.006:
            self.attached=self.ever_grasped=True
            self.grasp_offset=float(dist[self.vertex])
            self.index=2
            self.phase_steps=0
            return zero,True
        if not self._hover and np.linalg.norm(v[:2]-tip[:2]) <= .015:
            self._hover=True
        goal=v+[0,0,self._goal_offset if self._hover else max(.07,tip[2]-v[2])]
        d=goal-tip
        nxt=tip+d*min(1.,.018/max(1e-12,np.linalg.norm(d)))
        if min(self.clearance(goal),self.clearance(nxt)) < .008:
            return zero,False
        return self.ik.command(nxt),False


def run(seed):
    env=CloserParkedStretch()
    try:
        env.reset(seed=seed)
        ctrl=GuardedDescent()
        ctrl.reset(env)
        rows=[]
        abort=None
        for _ in range(260):
            command,on=ctrl.act(env)
            assert np.isfinite(command).all()
            row=env.blanket_step(command,on)
            row['phase']=ctrl.index
            if ctrl.points is not None and ctrl.index==1:
                delta=env.tool_tip()-env.vertices()[ctrl.vertex]
                row['vertical_gap_m']=float(delta[2])
                row['gap_m']=float(np.linalg.norm(delta))
            rows.append(row)
            if row['robot_person_force']>1.:
                abort=f'contact_above_1N_phase_{ctrl.index}'
                break
        tail=rows[-1]
        peak=max(r['robot_person_force'] for r in rows)
        head=max(r['head_covered'] for r in rows)
        res=dict(seed=seed,grasped=any(r['grasp'] for r in rows),released=ctrl.deliberate_release,
                 selection=ctrl._diagnostic,target_exposed=tail['target_exposed'],other_exposed=tail['unintended_exposed'],
                 max_sampled_contact_n=peak,max_head_coverage=head,abort=abort,steps=len(rows))
        res['coverage_gate']=abort is None and len(rows)==260 and res['released'] and tail['target_exposed']>=.8 and tail['unintended_exposed']<=.1 and head==0 and peak<=1.
        with Path(f'stretch-descent-dev/{seed}-guarded.json').open('x') as f:
            json.dump(dict(result=res,trace=rows),f,indent=2,allow_nan=False)
        print(json.dumps(res,allow_nan=False),flush=True)
        return res
    finally:
        env.close()

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(run,SEEDS))
    with Path('stretch-descent-dev/summary.json').open('x') as f:
        json.dump(dict(results=results),f,indent=2,allow_nan=False)
