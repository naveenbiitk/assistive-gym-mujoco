"""Run the plan's four paired lower-leg towel preflights using pinned #403 scene."""
import argparse
import csv
import json
import multiprocessing as mp
import os
from pathlib import Path
import subprocess
import sys
import time

SOURCE_SHA="bf9833666927a14460e495183449c11000d7a835"
MAIN_SHA="59b84a7477ddfa3a5c22c2255a878f714c4f4add"
PEOPLE=tuple(range(441000,441010))
METHODS=("native_script","teacher_bridge","no_motion","fixed_sequence")
WAY="ours|chin=0.06|wrong=0.02|sees=0.01"
os.environ["ASSISTIVE_BODY"]="real"
os.environ["ASSISTIVE_FRICTION"]="true"
os.environ["OMP_NUM_THREADS"]="1"
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ.setdefault("MUJOCO_GL","egl")
os.environ.setdefault("MESA_SHADER_CACHE_DISABLE","true")


def one(job):
    method,seed=job
    import mujoco
    from tools.towel import run as towel
    from action_interface import TeacherBridge,FixedPilot,VisionPilot,no_motion_policy
    assert mujoco.__version__=="4.2.0"
    if seed not in PEOPLE or method not in METHODS:
        raise ValueError("outside frozen preflight")
    pilot={"native_script":lambda:None,
           "teacher_bridge":TeacherBridge,
           "no_motion":lambda:VisionPilot(no_motion_policy,include_force=False),
           "fixed_sequence":FixedPilot}[method]()
    checked={}
    def watch(scene,_phase):
        if not checked:
            m=scene.sim.model
            checked.update(cone=int(m.opt.cone), impratio=float(m.opt.impratio),
                body=scene.human.size.shape, mattress=float(scene.way.mattress))
            if checked!={"cone":1,"impratio":100.0,"body":"real","mattress":1.0}:
                raise RuntimeError("unexpected physics settings: "+repr(checked))
    t=time.perf_counter()
    try:
        row=towel.episode((seed,"lower legs",WAY),watch=watch,pilot=pilot)
    finally:
        if pilot:
            pilot.close()
    invalid=getattr(pilot,"invalid",None)
    row.update(method=method,elapsed_wall_s=round(time.perf_counter()-t,4),
               pilot_ticks=getattr(pilot,"n",None),decision_calls=getattr(pilot,"decisions",None),
               forced_release=getattr(pilot,"forced_release",False),invalid_action=invalid or "",
               physics=checked,first_observation=getattr(pilot,"first_obs",None))
    for cap in (10,15):
        try:
            row["good_"+str(cap)]=bool(not invalid and towel.good(row,force=cap))
        except (ValueError,TypeError,KeyError):
            row["good_"+str(cap)]=False
    return row


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--workers",type=int,default=2)
    a=p.parse_args()
    baseline=a.baseline.resolve()
    out=a.out.resolve()
    if subprocess.check_output(["git","-C",str(baseline),"rev-parse","HEAD"],text=True).strip()!=SOURCE_SHA:
        p.error("baseline checkout must be pinned to "+SOURCE_SHA)
    if subprocess.check_output(["git","-C",str(baseline),"status","--porcelain","--untracked-files=no"],text=True).strip():
        p.error("baseline checkout has tracked edits")
    if not 1<=a.workers<=4:
        p.error("workers must be 1–4")
    sys.path.insert(0,str(baseline))
    os.chdir(baseline)
    import assistive_mujoco
    import tools.towel.run
    if baseline not in Path(tools.towel.run.__file__).parents or baseline not in Path(assistive_mujoco.__file__).parents:
        p.error("baseline import mismatch")
    # The checked-out source must precede any installed editable gym.
    jobs=[(m,s) for s in PEOPLE for m in METHODS]
    rows=[]
    start=time.perf_counter()
    with out.open("x") as f, mp.get_context("spawn").Pool(a.workers,maxtasksperchild=2) as pool:
        for r in pool.imap_unordered(one,jobs):
            rows.append(r)
            f.write(json.dumps(r,allow_nan=False)+"\n")
            f.flush()
            print(r["method"],r["person"],r["good_10"],r.get("cloth_n"),r.get("error"),flush=True)
    print("elapsed_wall_s",time.perf_counter()-start)
    for method in METHODS:
        rr=[r for r in rows if r["method"]==method]
        print(method, len(rr), sum(r["good_10"] for r in rr),sum(r["good_15"] for r in rr),
              "peak > 10 N:",sum((r.get("cloth_n") or 0)>10 for r in rr),
              "errors:",sum(bool(r.get("error") or r["invalid_action"]) for r in rr),flush=True)


if __name__=="__main__":
    main()
