"""Instrument unchanged midpoint runs; record why attachment predicate stays false."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from stretch_arm_grasp import ArmMidpointGrasp, SEEDS
from stretch_scene_run import CloserParkedStretch

def probe(seed):
    original=json.loads(Path(f'stretch-arm-dev/{seed}-midpoint.json').read_bytes())
    env=CloserParkedStretch()
    try:
        env.reset(seed=seed)
        ctrl=ArmMidpointGrasp()
        ctrl.reset(env)
        notes=[]
        for i,prior in enumerate(original['trace']):
            snap=None
            if ctrl.index==1:
                tip=env.tool_tip()
                cloth=env.vertices()
                ds=np.linalg.norm(cloth-tip,axis=1)
                v=cloth[ctrl.vertex]
                if i%5==0 or ds[ctrl.vertex]<=.045:
                    tests=[]
                    for dz in (.031,.023,.015):
                        goal=v+[0.,0.,dz]
                        diff=goal-tip
                        nxt=tip+diff*min(1.,.025/max(1e-12,np.linalg.norm(diff)))
                        vals=[ctrl.clearance(goal),ctrl.clearance(nxt)]
                        tests.append(dict(offset_m=dz,clearances_m=[float(g) if np.isfinite(g) else None for g in vals]))
                else:
                    tests=None
                snap=dict(step=i,vertex=ctrl.vertex,nearest=int(ds.argmin()),tip_m=tip.tolist(),
                          cloth_m=v.tolist(),nearest_gap_m=float(ds.min()),gap_m=float(ds[ctrl.vertex]),
                          vertical_gap_m=float(tip[2]-v[2]),candidate_clearance=tests,
                          person_clearance_m=float(env.sim.min_distance(list(env.robot_geoms)+list(env.tool_geoms),env.human_geoms,.05)))
            cmd,on=ctrl.act(env)
            if snap is not None:
                snap['command_norm']=float(np.linalg.norm(cmd))
                notes.append(snap)
            row=env.blanket_step(cmd,on)
            assert row['tip']==prior['tip'] and row['grasp']==prior['grasp'] and ctrl.index==prior['phase'], (seed,i)
        d=dict(seed=seed,verified_original_trajectory=True,measurements=notes)
        with Path(f'stretch-descent-dev/{seed}-probe.json').open('x') as f:
            json.dump(d,f,indent=2,allow_nan=False)
        k=min(notes,key=lambda r:r['gap_m']); print(seed,k,flush=True)
    finally:
        env.close()

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2) as pool:
        list(pool.map(probe,SEEDS))
