"""Execute frozen sleeve-off step-one comparison, once per used seed."""
import argparse
import csv
from hashlib import sha256
import json
import multiprocessing as mp
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

os.environ.update(ASSISTIVE_BODY="tubes",ASSISTIVE_SIZES="usual",ASSISTIVE_FRICTION="true",
                  OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1")
for key in ("ASSISTIVE_START","ASSISTIVE_STEP","ASSISTIVE_SCENE","ASSISTIVE_RL_SLOW","ASSISTIVE_PARTS","FRICTION"):
    os.environ.pop(key,None)
os.environ.setdefault("MUJOCO_GL","egl")
os.environ.setdefault("MESA_SHADER_CACHE_DISABLE","true")
import numpy as np
from bridge import Pilot,Cameras,observation,teacher_run,fixed_run,idle_run,replaceattrs,tip

BASE_SHA="877ac6c085e1174367ea6588635ae42ce46c7f6e"
MAIN_SHA="59b84a7477ddfa3a5c22c2255a878f714c4f4add"
PEOPLE=(421004,421006,421007,421008,421009,421010,421011,421012,421013,421014)
METHODS=("native_script","bounded_teacher","fixed_path","no_motion")
WAY="ours|moment=True|side='outer'|around=0.1|grips=0.05|wrong=0.02"


def source_check(base):
    def git(*a):return subprocess.check_output(["git","-C",str(base),*a],text=True).strip()
    if git("rev-parse","HEAD")!=BASE_SHA or git("status","--porcelain","--untracked-files=no"):
        raise ValueError("baseline must be the tracked-clean pinned detached source")
    with (base/"tools/classic/results/practice_sleeve_off_script_ideal.csv").open() as f:
        previous=csv.DictReader(f)
        got=sorted({int(r["person"]) for r in previous if r["method"]=="script" and r["counts"]=="1"})[:10]
    if tuple(got)!=PEOPLE:
        raise ValueError("cohort provenance mismatch")
    if any(500000<=s<=500299 or 620000<=s<=620299 for s in PEOPLE):
        raise ValueError("locked cohort overlap")


def fingerprint(u,t):
    """Hash exact reset state and model arrays mutated by grasps (excludes derived scratch)."""
    from tools.compare.rl_off import CHANGED
    d,m=u.sim.data,u.sim.model
    h=sha256()
    for name in ("qpos","qvel","act","ctrl","eq_active","mocap_pos","mocap_quat","qacc_warmstart","qfrc_applied","xfrc_applied","time"):
        a=np.asarray(getattr(d,name))
        h.update(name.encode()+str(a.shape).encode()+a.dtype.str.encode()+a.tobytes())
    for name in CHANGED:
        a=np.asarray(getattr(m,name))
        h.update(name.encode()+str(a.shape).encode()+a.dtype.str.encode()+a.tobytes())
    for name,val in (("human.before",u.human.before),("human.target_angles",u.human.target_angles),("wrong",u.told_wrong),
                     ("sleeve.from_hand",u.sleeve.from_hand),("teacher.room",t.room),("teacher.gain",t.gain),("teacher.slow",getattr(t,"slow",None))):
        h.update(name.encode()+repr(val.tolist() if isinstance(val,np.ndarray) else val).encode())
    h.update(json.dumps(u.np_random.bit_generator.state,sort_keys=True).encode())
    return h.hexdigest()


class Recorder:
    def __init__(self,u,t):
        self.u,self.t=u,t
        self.max=np.zeros(3)
        self.max_by_phase={}
        self.ring_history=[]
        self.force_history=[]
        self.steps=0

    def go(self,action):
        from tools.sleeve_off import run as off
        step0=float(self.u.sim.data.time)
        a=np.asarray(action,float)
        if not np.isfinite(a).all():raise FloatingPointError("nonfinite motor action")
        _,_,_,_,info=self.u.step(np.clip(a,-1,1))
        if abs(float(self.u.sim.data.time-step0)-self.u.control_dt)>1e-6 or not np.isfinite(self.u.sim.data.qpos).all():
            raise FloatingPointError("physics time/reset or nonfinite qpos")
        force=np.asarray(info["largest_forces_newtons"],float)
        if not np.isfinite(force).all():raise FloatingPointError("nonfinite substep force")
        self.max=np.maximum(self.max,force)
        self.steps+=1
        phase=str(self.t.phase)
        self.max_by_phase[phase]=max(self.max_by_phase.get(phase,0.),float(force[0]))
        self.ring_history.append(int(off.rings(self.u)))
        self.force_history.append(force.tolist())

    def endpoint(self):
        from tools.sleeve_off import run as off
        return dict(rings_left=int(off.rings(self.u)),off_n=float(self.max[0]),off_cloth_n=float(self.max[1]),off_robot_n=float(self.max[2]),
                    least_left=min(self.ring_history,default=int(off.rings(self.u))),off_steps=self.steps,
                    active_grab_constraints=sum(bool(self.u.sim.data.eq_active[k]) for k in self.u.sleeve.grab_eq.values()),
                    shoulder_anchor_constraints=sum(bool(self.u.sim.data.eq_active[k]) for k in self.u.sleeve.top_eq))


class Sample:
    """Actual simulated camera pairs for one scene. Public obs contents excluding raw arrays."""
    def __init__(self,u,folder):
        self.cameras=Cameras(u)
        self.folder=Path(folder)
        self.folder.mkdir(exist_ok=False)
        self.rows=[]
        self.errors=[]
    def __call__(self,pilot):
        try:
            images=self.cameras.take()
            k=pilot.n
            paths=[]
            for i,b in enumerate(images):
                name=f"decision-{k:02d}-view{i}.jpg"
                (self.folder/name).write_bytes(b)
                paths.append(name)
            for force in (False,True):
                o=json.loads(observation(pilot.u,k,pilot.last_action,pilot.hand.held,images,include_force=force))
                camera=o.pop("camera_jpeg_base64")
                assert len(camera)==2
                o["camera_files"]=paths
                o["camera_sha256"]=[sha256(b).hexdigest() for b in images]
                self.rows.append(dict(force_visible=force,observation=o))
        except Exception as x:
            self.errors.append(type(x).__name__+": "+str(x))
    def close(self):
        self.cameras.close()
        (self.folder/"envelopes.json").write_text(json.dumps(dict(observations=self.rows,errors=self.errors),indent=2)+"\n")


def execute(u,t,person,robot,arm,stage,expected,method,samples):
    from tools.sleeve_off import run as off
    t0=time.monotonic()
    r=dict(person=person,robot=robot,arm=arm,method=method,stage=stage.copy(),error="",start_digest=fingerprint(u,t),
           match_start=False,eligible_start=False,good_native10=False,good_native15=False,good_retained10=False,good_retained15=False)
    sample=None
    try:
        r["match_start"]=r["start_digest"]==expected
        r["eligible_start"]=bool(off.was_on(stage))
        if not r["match_start"]:raise RuntimeError("matched start fingerprint differs")
        t.phase="down"
        taking=off.way_of(WAY)
        taking.pop("wrong")
        t.slow=taking.pop("slow",None)
        rec=Recorder(u,t)
        native_grip_events=[]
        if method=="native_script":
            s=u.sleeve
            original_hold=s.hold
            original_let_go=s.let_go
            original_release=s.release
            def hold(points,gripper):
                native_grip_events.append(dict(event="hold",points=[int(v) for v in points],phase=str(t.phase),control_step=rec.steps))
                return original_hold(points,gripper)
            def let_go():
                native_grip_events.append(dict(event="let_go",phase=str(t.phase),control_step=rec.steps))
                return original_let_go()
            def release():
                native_grip_events.append(dict(event="release_shoulder",phase=str(t.phase),control_step=rec.steps))
                return original_release()
            with replaceattrs(s,dict(hold=hold,let_go=let_go,release=release)):
                miss=off.undress(u,t,rec.go,**taking)
            r.update(stop_reason="native_script_return",native_miss=float(miss),native_grip_events=native_grip_events)
            endpoint=rec.endpoint()
            hold_start=len(rec.ring_history)
            if endpoint["active_grab_constraints"]:
                s.let_go()
            t.phase="retention"
            for _ in range(10):
                rec.go(np.zeros(u.action_robot_len,np.float32))
        else:
            if method=="bounded_teacher" and person==PEOPLE[0]:
                try:
                    sample=Sample(u,samples)
                except Exception as x:
                    r["camera_error"]=type(x).__name__+": "+str(x)
            pilot=Pilot(u,t,rec.go,snapshot_camera=sample)
            stop={"bounded_teacher":lambda:teacher_run(pilot,taking),"fixed_path":lambda:fixed_run(pilot),"no_motion":lambda:idle_run(pilot)}[method]()
            endpoint=rec.endpoint()
            hold_start=len(rec.ring_history)
            pilot.hold_after_release()
            r.update(stop_reason=stop,budget_reached=pilot.budget_reached,commands=pilot.trace,active_decisions=pilot.n-1)
        final=rec.endpoint()
        retention=rec.ring_history[hold_start:]
        if len(retention)!=10:
            raise RuntimeError("post-release retention not 10 control ticks")
        r.update(endpoint=endpoint,final=final,retention_rings=retention,phase_peaks_n=rec.max_by_phase,
                 settled_off=bool(endpoint["rings_left"]==0 and not any(retention)),
                 force_history_peak_per_tick_n=rec.force_history,ring_history=rec.ring_history)
        for cap in (10,15):
            r[f"good_native{cap}"]=bool(r["eligible_start"] and endpoint["rings_left"]==0 and endpoint["off_n"]<=cap)
            r[f"good_retained{cap}"]=bool(r["eligible_start"] and r["settled_off"] and final["off_n"]<=cap)
    except Exception as x:
        r["error"]=type(x).__name__+": "+str(x)
        r["traceback"]=traceback.format_exc(limit=7)
    finally:
        if sample is not None:
            sample.close()
            r["camera_errors"]=sample.errors
    r["wall_s"]=round(time.monotonic()-t0,3)
    return r


def one(job):
    person,samples=job
    import mujoco
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.dressing_path.run import ROBOTS
    from tools.compare.others import ARMS,OFF
    from tools.compare.rl_off import Kept
    from tools.sleeve_off import run as off
    if person not in PEOPLE or mujoco.__version__!="4.2.0" or OFF+"|wrong=0.02"!=WAY:
        raise RuntimeError("unexpected frozen settings")
    DressingEnv.EVERY_PHYSICS_STEP=True
    robot,arm=ROBOTS[person%5],ARMS[person//5%4]
    stage={}
    t0=time.monotonic()
    try:
        u=off.scene(robot,"nominal")
        u.told_wrong=None
        if getattr(u.sleeve,"top_eq",None):u.sleeve.hold_again()
        t=off.ready(u,arm,person,stage)
        z=np.random.default_rng([341,person]).normal(size=3)
        u.told_wrong=.02*z/np.linalg.norm(z)
        m=u.sim.model
        physics=dict(engine=mujoco.__version__,body=u.human.size.shape,cone=int(m.opt.cone),impratio=float(m.opt.impratio),
                     sleeve_friction=float(u.sleeve.FRICTION),physics_dt=float(u.sim.timestep),control_dt=float(u.control_dt),
                     full_substep_forces=bool(DressingEnv.EVERY_PHYSICS_STEP))
        expected_physics=dict(engine="4.2.0",body="tubes",cone=1,impratio=100.,sleeve_friction=.39,physics_dt=.01,control_dt=.1,full_substep_forces=True)
        if physics!=expected_physics:
            raise RuntimeError(f"wrong physics: {physics!r}")
        stage.update(physics=physics,start_rings_left=int(off.rings(u)),start_grab_active=sum(bool(u.sim.data.eq_active[k]) for k in u.sleeve.grab_eq.values()),
             start_shoulder_active=sum(bool(u.sim.data.eq_active[k]) for k in u.sleeve.top_eq),setup_wall_s=round(time.monotonic()-t0,3))
        saved=Kept(u,t)
        expected=fingerprint(u,t)
    except Exception as x:
        return [dict(person=person,robot=robot,arm=arm,method=m,error="setup: "+type(x).__name__+": "+str(x),traceback=traceback.format_exc(limit=7),
             stage=stage,match_start=False,eligible_start=False,good_native10=False,good_native15=False,good_retained10=False,good_retained15=False) for m in METHODS]
    out=[]
    for method in METHODS:
        saved.back()
        out.append(execute(u,t,person,robot,arm,stage,expected,method,samples))
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--samples",required=True,type=Path)
    p.add_argument("--workers",type=int,default=3)
    a=p.parse_args()
    base,out,samples=a.baseline.resolve(),a.out.resolve(),a.samples.resolve()
    source_check(base)
    if out.exists() or samples.exists() or not 1<=a.workers<=4:p.error("new output/sample paths and worker count 1–4 required")
    sys.path.insert(0,str(base));os.chdir(base)
    import assistive_mujoco
    from tools.sleeve_off import run as off
    if base not in Path(off.__file__).parents or base not in Path(assistive_mujoco.__file__).parents:
        p.error("source import mismatch")
    start=time.monotonic()
    with out.open("x") as f, mp.get_context("spawn").Pool(a.workers,maxtasksperchild=1) as pool:
        for rr in pool.imap_unordered(one,[(s,str(samples)) for s in PEOPLE]):
            for r in rr:
                f.write(json.dumps(r,allow_nan=False)+"\n");f.flush()
                print(r["person"],r["method"],"native",r["good_native10"],"retained",r["good_retained10"],
                      "peak",r.get("final",{}).get("off_n"),"rings",r.get("final",{}).get("rings_left"),
                      "stop",r.get("stop_reason"),"error",r["error"],flush=True)
    print("elapsed_wall_s",time.monotonic()-start,flush=True)


if __name__=="__main__":main()
