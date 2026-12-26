"""Repeatable native Sleeve + source-derived arm fixture, for card #477.

Run from repository root with PYTHONPATH=. ASSISTIVE_FRICTION=true.
Only derived scalar metrics are written; no source trace, mesh or participant metadata is exported.
"""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import time

import mujoco
import numpy as np

from assistive_mujoco.core.contact import cloth_friction
from assistive_mujoco.core.sim import Simulator
from assistive_mujoco.envs.agents.sleeve import Sleeve

PIN = '3047ed591a3409e0ac478b267a91abe9dcb58682'
DT = 0.01
G = 9.81
VARIANTS = {
    'baseline': {},
    'friction_low': {'FRICTION': 0.20},
    'friction_high': {'FRICTION': 0.65},
    'edge_soft': {'EDGE_SOLIMP': (0.90, 0.95, 0.001, 0.5, 2.0)},
    'edge_stiff': {'EDGE_SOLIMP': (0.99, 0.995, 0.001, 0.5, 2.0)},
    'light': {'AREA_DENSITY': 0.75 * Sleeve.AREA_DENSITY},
    'heavy': {'AREA_DENSITY': 1.5 * Sleeve.AREA_DENSITY},
    'narrow': {'BASE_RADIUS': 0.85 * Sleeve.BASE_RADIUS, 'CUFF_RADIUS': 0.85 * Sleeve.CUFF_RADIUS},
    'wide': {'BASE_RADIUS': 1.15 * Sleeve.BASE_RADIUS, 'CUFF_RADIUS': 1.15 * Sleeve.CUFF_RADIUS},
}
FIELDS = ('variant', 'trace', 'sha256', 'n_samples', 'travel_m', 'real_pull_peak_n', 'pull_peak_n',
          'real_vertical_peak_n', 'vertical_peak_n', 'pull_rmse_n', 'vertical_rmse_n', 'skin_peak_n',
          'weight_n', 'tare_z_n', 'tare_y_n', 'warnings', 'runtime_s', 'error')


def load_trace(path):
    a = np.loadtxt(path)
    if a.ndim != 2 or a.shape[1] != 5 or not np.isfinite(a).all():
        raise ValueError(f'bad trace format {path}')
    a[:, 0] -= a[0, 0]
    a[:, 1] -= a[0, 1]
    if np.any(np.diff(a[:,0]) <= 0):
        raise ValueError('non-increasing time')
    return a


def fixture(variant, arm=True):
    """Build the actual Gym Sleeve class with isolated variant overrides."""
    sleeve = type('ProbeSleeve', (Sleeve,), VARIANTS[variant])()
    spec = mujoco.MjSpec()
    spec.option.timestep = DT
    spec.option.gravity = [0, 0, -G]
    # Explicitly choose Gym-default solver, preserving true-friction switch below.
    spec.option.solver = mujoco.mjtSolver.mjSOL_NEWTON
    spec.option.iterations = 100
    # Source config: fist x=-.05, elbow x=-.36; shoulder at same x and z=-.32;
    # map to pull +y with upper arm along +x. Shift world above z=0 for convenience.
    z = 1.0
    if arm:
        b = spec.worldbody.add_body(name='fixture_arm')
        for name, p, r in [('fist', (0,.05,z), .05), ('elbow', (0,.36,z),.05), ('shoulder',(.32,.36,z),.075)]:
            b.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_SPHERE, pos=p, size=[r,0,0], contype=1, conaffinity=1)
        for name, ends, r in [('forearm',(0,.05,z,0,.36,z),.04325), ('upperarm',(0,.36,z,.32,.36,z),.0625)]:
            b.add_geom(name=name,type=mujoco.mjtGeom.mjGEOM_CAPSULE,fromto=ends,size=[r,0,0],contype=1,conaffinity=1)
    sleeve.add_to_scene(spec, ['fixture_arm'] if arm else [])
    model = spec.compile()
    cloth_friction(model)
    sim = Simulator(model, DT, (0,0,-G), 1)
    sleeve.bind(sim)
    # Source nominal upper gripper jaw x=.17, y=.2, arm height .1115.
    anchor = np.array([0.,-.17,z + .2 - (-.13+.0365+.205)])
    # `place` interprets its argument as EE; remove Gym's internally applied HOLD_OFFSET.
    sleeve.place(anchor - np.array(sleeve.HOLD_OFFSET))
    mujoco.mj_forward(model, sim.data)
    holds = [model.equality(sleeve.n('hold%d' % i)).id for i in sleeve.held]
    geoms = [i for i in range(model.ngeom) if model.geom_bodyid[i] == model.body('fixture_arm').id] if arm else []
    return sleeve,sim,holds,anchor,geoms


def reaction(sim, holds, sleeve):
    """Sum the generalized force on all sleeve vertices from grip rows ONLY.

    Vertex joints are slide joints along XYZ; mj_mulJacTVec handles sparse/dense forms.
    Cloth reaction on the gripper is the negative of the applied hold forces.
    """
    m,d = sim.model,sim.data
    is_hold = (d.efc_type == mujoco.mjtConstraint.mjCNSTR_EQUALITY) & np.isin(d.efc_id, holds)
    if np.count_nonzero(is_hold) != 3 * len(holds):
        raise RuntimeError('grip equality row count changed')
    rows=np.zeros(d.nefc)
    rows[is_hold]=d.efc_force[is_hold]
    qf=np.zeros(m.nv)
    mujoco.mj_mulJacTVec(m,d,qf,rows)
    return -qf[sleeve.dofadr].sum(axis=0)


def stable_step(sim):
    d=sim.data
    t=d.time
    mujoco.mj_step(sim.model,d)
    if abs(d.time-t-DT)>1e-9 or not np.isfinite(d.qpos).all() or not np.isfinite(d.qvel).all():
        raise RuntimeError('unstable step or time reset')


def settle(sim, holds, sleeve, seconds=1.5):
    reads=[]
    for _ in range(round(seconds/DT)):
        stable_step(sim)
        reads.append(reaction(sim,holds,sleeve))
    return np.array(reads[-30:]).mean(axis=0)


def weight_test():
    sleeve,sim,holds,_,_=fixture('baseline',False)
    measured=settle(sim,holds,sleeve,3.)
    expected=sim.model.body_mass[sleeve.bodies].sum()*G
    error=abs(measured[2]+expected)/expected
    print(json.dumps(dict(reaction_n=measured.tolist(), expected_weight_n=float(expected), relative_error=float(error), warnings=int(sum(w.number for w in sim.data.warning)))))
    if error>.01:
        raise RuntimeError('weight sanity check failed')


def replay(variant,path,root):
    start=time.perf_counter()
    row=dict(variant=variant,trace=str(path.relative_to(root)),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),error='')
    try:
        a=load_trace(path)
        sleeve,sim,holds,anchor,geoms=fixture(variant)
        d,m=sim.data,sim.model
        tare=settle(sim,holds,sleeve)
        steps=int(np.ceil(a[-1,0]/DT))
        # Reaction from each step is logged at input command time. MuJoCo calculates forces
        # before integrating the step. Replay final frame but do not extrapolate displacement.
        timestamps=np.arange(steps+1)*DT
        shifts=np.interp(timestamps,a[:,0],a[:,1])
        r=np.empty((len(timestamps),3)); skin=np.empty(len(timestamps))
        for i,shift in enumerate(shifts):
            d.mocap_pos[sleeve.anchor_mocap]=anchor+[0,shift,0]
            stable_step(sim)
            r[i]=reaction(sim,holds,sleeve)-tare
            skin[i]=sum(np.linalg.norm(f) for _,_,f,_ in sleeve.contacts(geoms))
        pull=np.abs(r[:,1]); vertical=np.abs(r[:,2]); real_pull=np.abs(a[:,2]); real_vertical=np.abs(a[:,4])
        aligned_pull=np.interp(a[:,0],timestamps,pull); aligned_vertical=np.interp(a[:,0],timestamps,vertical)
        row.update(n_samples=len(a),travel_m=a[-1,1],real_pull_peak_n=max(real_pull),pull_peak_n=max(pull),
                   real_vertical_peak_n=max(real_vertical),vertical_peak_n=max(vertical),
                   pull_rmse_n=np.sqrt(np.mean((aligned_pull-real_pull)**2)),vertical_rmse_n=np.sqrt(np.mean((aligned_vertical-real_vertical)**2)),
                   skin_peak_n=max(skin),weight_n=m.body_mass[sleeve.bodies].sum()*G,tare_z_n=tare[2],tare_y_n=tare[1],
                   warnings=int(sum(w.number for w in d.warning)))
        if row['warnings'] or not np.isfinite(r).all() or not np.isfinite(skin).all():
            row['error']='warning or nonfinite force'
    except Exception as exc:
        row['error']=type(exc).__name__+': '+str(exc)
    row['runtime_s']=time.perf_counter()-start
    return row


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,help='locally acquired physx_simulation/Data directory, not copied to output')
    p.add_argument('--out',type=Path)
    p.add_argument('--variants',default=','.join(VARIANTS))
    p.add_argument('--weight-test',action='store_true')
    args=p.parse_args()
    if mujoco.__version__!='4.2.0' or os.environ.get('ASSISTIVE_FRICTION')!='true':
        raise SystemExit('requires MuJoCo 4.2.0 and ASSISTIVE_FRICTION=true')
    if args.weight_test:
        return weight_test()
    if args.data is None or args.out is None:
        p.error('--data and --out required')
    traces=sorted((args.data/'good').glob('subject*/*.txt'))
    if len(traces)!=13:
        raise SystemExit(f'expected 13 good recordings, got {len(traces)}')
    with args.out.open('x',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=FIELDS,lineterminator='\n');wr.writeheader()
        for variant in args.variants.split(','):
            if variant not in VARIANTS:
                raise SystemExit('unknown variant: '+variant)
            for path in traces:
                row=replay(variant,path,args.data)
                wr.writerow(row); f.flush()
                print(variant,row['trace'],row.get('pull_peak_n'),row['error'],flush=True)

if __name__=='__main__':
    main()
