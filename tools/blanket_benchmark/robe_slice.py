
"""Independent RoBE-inspired endpoint dynamics slice, NumPy + PR73 MuJoCo adapters."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import time

import numpy as np

from blanket_env import BlanketJacoEnv, COVER_TOL
from policies import ScriptedUncover

ACTIONS = (
    ((-.12,-.10),(.30,-.10)),
    ((-.04,-.10),(.24,-.10)),
    ((-.20,-.10),(.36,-.10)),
    ((-.12,-.18),(.30,-.18)),
    ((-.12,-.02),(.30,-.02)),
    ((-.08,-.14),(.32,.02)),
)
TRAIN=(100,101,102,103)
VALID=(404,405,406)
STEPS=120


def array_digest(*parts):
    h=hashlib.sha256()
    for p in parts: h.update(np.asarray(p).tobytes())
    return h.hexdigest()


def snapshot(seed):
    e=BlanketJacoEnv()
    try:
        e.reset(seed=seed)
        return (e.vertices().copy(),e.body_points().copy(),e.initially_covered.copy(),
                e.point_is_target.copy(),e.tris.copy(),e.link_position('right_elbow').copy())
    finally: e.close()


def episode(job):
    seed, idx = job
    st=time.monotonic()
    env=BlanketJacoEnv()
    try:
        env.reset(seed=seed)
        initial=(env.vertices().copy(),env.body_points().copy(),env.initially_covered.copy(),
                 env.point_is_target.copy(),env.tris.copy(), env.link_position('right_elbow').copy())
        g,r=ACTIONS[idx]
        p=ScriptedUncover(grasp_offset=g,release_offset=r)
        p.reset(env)
        force=0.
        for _ in range(STEPS):
            action, on=p.act(env, False)
            if not np.isfinite(action).all():raise ValueError("invalid action")
            env.set_grasp(on)
            env.take_step(action)
            force=max(force,env.robot_person_force())
        end=env.vertices().copy()
        target,other=env.exposure()
        if not all(np.isfinite(v).all() for v in (initial[0],initial[1],end,np.array([target,other,force]))):raise ValueError('nonfinite')
        print(f"SAVED seed={seed} action={idx} target={target:.3f} other={other:.3f} seconds={time.monotonic()-st:.2f}",flush=True)
        return seed,idx,initial,end,target,other,force
    finally: env.close()


def mean_neighbors(v, triangles):
    edges=np.unique(np.sort(np.concatenate((triangles[:,[0,1]],triangles[:,[1,2]],triangles[:,[0,2]])),axis=1),axis=0)
    i,j=np.concatenate((edges,edges[:,::-1])).T
    counts=np.bincount(i,minlength=len(v))
    if np.any(counts==0):raise ValueError('isolated vertex')
    mu=np.zeros_like(v)
    np.add.at(mu,i,v[j]-v[i])
    return mu/counts[:,None]


def features(scene,idx):
    v,p,_,_,tri,origin=scene
    g,r=np.array(ACTIONS[idx])+origin[:2]
    delta=r-g
    vg=(v[:,:2]-g)
    vr=(v[:,:2]-r)
    sums=mean_neighbors(v,tri)
    dv=np.linalg.norm(v[:,None,:2]-p[None,:,:2],axis=2)
    closest=np.argmin(dv,axis=1)
    body_gap=v[:,2]-p[closest,2]
    terms=[np.ones(len(v)),(v-origin),sums,dv[np.arange(len(v)),closest],body_gap,vg,vr,
           np.tile(np.r_[delta, g-origin[:2],r-origin[:2]],(len(v),1))]
    for width in (.08,.18,.34,.58):
        for disp in (vg,vr):
            weight=np.exp(-np.sum(disp**2,axis=1)/(2*width**2))
            terms.extend([weight,weight[:,None]*disp,weight[:,None]*delta,weight[:,None]*sums,
                         weight*body_gap])
    return np.column_stack(terms)


def predicted_exposure(vertices,scene):
    _,points,initial,target,tris,_=scene
    aa,bb,cc=np.moveaxis(vertices[tris],1,0)
    x=points[:,None,:2]-aa[None,:,:2]
    u=bb[:,:2]-aa[:,:2]; v=cc[:,:2]-aa[:,:2]
    denominator=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    with np.errstate(divide='ignore',invalid='ignore'):
        b=(x[...,0]*v[:,1]-x[...,1]*v[:,0])/denominator
        c=(u[:,0]*x[...,1]-u[:,1]*x[...,0])/denominator
        top=aa[:,2]+b*(bb[:,2]-aa[:,2])+c*(cc[:,2]-aa[:,2])
    covered=np.any((abs(denominator)>1e-12)&(b>=0)&(c>=0)&(b+c<=1)&(top>points[:,None,2]-COVER_TOL),axis=1)
    t=initial&target; o=initial&~target
    if not t.any() or not o.any(): raise ValueError("no target or other coverage")
    return float((t&~covered).sum()/t.sum()),float((o&~covered).sum()/o.sum())


def fit(data):
    x=np.concatenate([features(s,i) for _,i,s,_,*rest in data])
    y=np.concatenate([q-s[0] for _,_,s,q,*rest in data])
    mu=x.mean(0); scale=x.std(0); mu[0]=0
    scale[scale<1e-9]=1.
    x=(x-mu)/scale
    c=np.linalg.solve(x.T@x+np.eye(x.shape[1])*8.,x.T@y)
    return c,mu,scale


def predict(scene, action, model):
    c,mu,scale=model
    return scene[0]+((features(scene,action)-mu)/scale)@c


def rms(a,b):
    return float(np.sqrt(np.mean(np.sum((a-b)**2,axis=1))))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',required=True,type=Path)
    ap.add_argument('--workers',type=int,choices=(1,2),default=2)
    a=ap.parse_args()
    a.out.mkdir()
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        jobs=[(s,i) for s in TRAIN for i in range(len(ACTIONS))]
        train=list(pool.map(episode,jobs))
        np.savez_compressed(a.out/'transitions.npz',
            seed=np.array([x[0] for x in train]), action=np.array([x[1] for x in train]),
            initial=np.stack([x[2][0] for x in train]), body=np.stack([x[2][1] for x in train]),
            final=np.stack([x[3] for x in train]))
        model=fit(train);np.savez_compressed(a.out/'model.npz', model=model[0],mean=model[1],scale=model[2])
        scenes=dict(zip(VALID,pool.map(snapshot,VALID)))
        predictions={}
        choices={}
        for s,scene in scenes.items():
            ps=[predicted_exposure(predict(scene,i,model),scene) for i in range(len(ACTIONS))]
            predictions[s]=ps
            choices[s]=max(range(len(ps)),key=lambda i:ps[i][0]-2*ps[i][1])
        jobs=sorted({(s,i) for s in VALID for i in (0,choices[s])})
        physical={(x[0],x[1]):x for x in pool.map(episode,jobs)}
    records=[]
    for s in VALID:
        scene=scenes[s]; choice=choices[s]
        def outcome(i):
            _,_,actual,end,t,o,force=physical[s,i]
            assert array_digest(*actual)==array_digest(*scene)
            return dict(action=i,target=t,unintended=o,utility=t-2*o,
                        sampled_robot_person_peak_n=force,threshold_pass=t>=.8 and o<=.1,
                        rmse_model_m=rms(predict(scene,i,model),end),
                        rmse_static_m=rms(scene[0],end))
        records.append(dict(seed=s,baseline=outcome(0),planner=outcome(choice),candidate_predicted_exposure=predictions[s]))
    gain=float(np.mean([x['planner']['utility']-x['baseline']['utility'] for x in records]))
    err=float(np.mean([x['planner']['rmse_static_m']-x['planner']['rmse_model_m'] for x in records]))
    result=dict(training_transitions=len(train),validation_scene_count=len(records),unique_validation_rollouts=len(physical),
                matched_reset=True,measured_utility_gain=gain,static_minus_model_rmse_m=err,
                comparative_gate=bool(gain>0 and err>0),records=records)
    (a.out/'report.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps(result,allow_nan=False),flush=True)


if __name__=='__main__':main()

