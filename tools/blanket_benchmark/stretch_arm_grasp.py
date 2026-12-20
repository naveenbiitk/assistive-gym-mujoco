"""Paired elbow-near vs forearm-midpoint cloth grasp with parked Stretch."""
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from stretch_feedback import FeedbackRelease
from stretch_scene_run import CloserParkedStretch

SEEDS=(171055,171056)
HORIZON=260

class ArmMidpointGrasp(FeedbackRelease):
    def reset(self, env):
        super().reset(env)
        elbow=env.link_position('right_elbow')
        wrist=env.link_position('right_wrist')
        forearm=wrist[:2]-elbow[:2]
        forearm_sq=float(forearm@forearm)
        verts=env.vertices()
        self.points=None
        self.extra_m=None
        self.path_error_m={}
        if forearm_sq<1e-9:
            return
        desired=elbow[:2]+.55*forearm+[-.030,0.]
        along=(verts[:,:2]-elbow[:2])@forearm/forearm_sq
        order=np.argsort(np.linalg.norm(verts[:,:2]-desired,axis=1))
        for k in order[:20]:
            v=verts[k]
            if not .30<=along[k]<=.75 or v[0]>(elbow[:2]+along[k]*forearm)[0]+.005:
                continue
            a=v+[0,0,.10]
            g=v+[0,0,.015]
            l=v+[0,0,.21]
            if max(self.ik.solve(x)[1] for x in (a,g,l))>.018:
                continue
            for extra in (.10,.05):
                c=v+[.20+extra,0,.21]
                max_error=max(self.ik.solve(v+[q,0,.21])[1] for q in np.linspace(.20,.20+extra,5))
                if max_error>.018:
                    continue
                self.vertex=int(k)
                self.initial_grasp_vertex=v.copy()
                self.lift_gate_height=float(l[2]-.015)
                self.extra_m=extra
                self.path_error_m[str(extra)]=max_error
                self.points=(a,g,l,c,c)
                return


def episode(seed, arm_midpoint):
    e=CloserParkedStretch()
    try:
        e.reset(seed=seed)
        reset_hash=hashlib.sha256(np.r_[e.sim.data.qpos,e.sim.data.qvel,e.initially_covered].tobytes()).hexdigest()
        ctrl=(ArmMidpointGrasp if arm_midpoint else FeedbackRelease)()
        ctrl.reset(e)
        el=e.link_position('right_elbow')[:2]; wr=e.link_position('right_wrist')[:2]
        target_anchor=None if ctrl.points is None else ctrl.initial_grasp_vertex.tolist()
        rows=[]
        abort=None
        grasp_at=None
        for i in range(HORIZON if ctrl.points is not None else 1):
            command,grasp=ctrl.act(e)
            assert np.isfinite(command).all()
            if grasp and e.grasped is None:
                v=e.vertices()
                idx=int(np.argmin(np.linalg.norm(v-e.tool_tip(),axis=1)))
                vertex=v[idx]
                direction=wr-el
                grasp_at=dict(step=i,vertex=idx,xyz_m=vertex.tolist(),
                              along_forearm_fraction=float((vertex[:2]-el)@direction/(direction@direction)))
            row=e.blanket_step(command,grasp)
            row['phase']=ctrl.index
            rows.append(row)
            if row['robot_person_force']>1.:
                abort=f'contact_above_1N_phase_{ctrl.index}'
                break
        fin=rows[-1]
        peak=max(r['robot_person_force'] for r in rows)
        head=max(r['head_covered'] for r in rows)
        passed=(abort is None and len(rows)==HORIZON and ctrl.deliberate_release
                and fin['target_exposed']>=.8 and fin['unintended_exposed']<=.1 and peak<=1. and head==0)
        result=dict(seed=seed,mode='midpoint' if arm_midpoint else 'elbow_near',
                    reset_sha256=reset_hash,steps=len(rows),grasp_at=grasp_at,
                    selected_reset_vertex_m=target_anchor,reachable=ctrl.points is not None,
                    released=ctrl.deliberate_release,abort=abort,target_exposed=fin['target_exposed'],
                    unintended_exposed=fin['unintended_exposed'],max_sampled_contact_n=peak,
                    max_head_coverage=head,coverage_gate=passed)
        return result,rows
    finally:
        e.close()


def pair(seed):
    out=[]
    for new in (False,True):
        r,rows=episode(seed,new)
        payload=(json.dumps(dict(result=r,trace=rows),allow_nan=False,indent=2)+'\n').encode()
        p=Path('stretch-arm-dev')/f"{seed}-{r['mode']}.json"
        with p.open('xb') as f:
            f.write(payload)
        out.append(dict(trace_sha256=hashlib.sha256(payload).hexdigest(),**r))
        print(json.dumps(out[-1]),flush=True)
    assert out[0]['reset_sha256']==out[1]['reset_sha256']
    return out


if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2) as pool:
        pairs=list(pool.map(pair,SEEDS))
    advance=(all(b['coverage_gate'] and b['target_exposed']>=a['target_exposed']
                 and b['unintended_exposed']<=a['unintended_exposed']+.01 for a,b in pairs)
             and (any(b['target_exposed']>a['target_exposed'] for a,b in pairs)
                  or any(b['coverage_gate'] and not a['coverage_gate'] for a,b in pairs)))
    with Path('stretch-arm-dev/summary.json').open('x') as f:
        json.dump(dict(advance=advance,pairs=pairs),f,indent=2,allow_nan=False)
