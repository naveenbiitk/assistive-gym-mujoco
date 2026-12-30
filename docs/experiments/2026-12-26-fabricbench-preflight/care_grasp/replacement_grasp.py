"""Contact-only finite-jaw preflight on native two-Stretch lower-leg towel."""
import argparse
import contextlib
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

os.environ.update(ASSISTIVE_BODY="real",ASSISTIVE_FRICTION="true",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1")
os.environ.setdefault("MUJOCO_GL","egl")
os.environ.setdefault("MESA_SHADER_CACHE_DISABLE","true")
import mujoco
import numpy as np

SOURCE_SHA="bf9833666927a14460e495183449c11000d7a835"
MONITOR_SHA="3a26f0938181642ff71316c2fa35b751925186eab7c2c2d0576bde0a6f27ab3e"
SEED=441000
WAY="ours|chin=0.06|wrong=0.02|sees=0.01"
HALF=np.array([.035,.045,.006])
OPEN=.022
CLOSED=.013
STROKE=OPEN-CLOSED
GATES=dict(pen_m=.003,pad_n=15.,slip_m=.025,tool_person_n=1.,tool_bed_n=.5,
           robot_bed_n=5.,inter_robot_n=1.,nonpad_cloth_n=15.,combined_n=15.)


class GateStop(Exception):
    pass


def source_check(base,mon):
    git=lambda *a:subprocess.check_output(["git","-C",str(base),*a],text=True).strip()
    if git("rev-parse","HEAD")!=SOURCE_SHA or git("status","--porcelain","--untracked-files=no"):
        raise ValueError("use pinned tracked-clean source")
    if hashlib.sha256((mon/"grip_monitor.py").read_bytes()).hexdigest()!=MONITOR_SHA:
        raise ValueError("wrong GripMonitor source")
    if mujoco.__version__!="4.2.0":raise ValueError("need MuJoCo 4.2.0")


def stage_plan(c):
    """Freeze actual wrist-local mounting frame from known baseline setup only."""
    m,d=c.sim.model,c.sim.data
    out=[]
    for i,(r,k) in enumerate(zip(c.robots,c.corners)):
        name=r.n(r.end_effector_body)
        b=m.body(name).id
        rot=d.xmat[b].reshape(3,3).copy()
        world=d.flexvert_xpos[k].copy()
        tangent=d.flexvert_xpos[k]-d.flexvert_xpos[k-1]
        tangent/=np.linalg.norm(tangent)
        x=np.array([1.,0.,0.]);x-=tangent*float(x@tangent);x/=np.linalg.norm(x)
        normal=np.cross(x,tangent)
        body_basis=rot.T@np.column_stack([x,tangent,normal])
        q=np.zeros(4);mujoco.mju_mat2Quat(q,body_basis.ravel())
        center=rot.T@(world-.015*tangent-d.xpos[b])
        out.append(dict(i=i,body=name,vertex=int(k),center=center.tolist(),normal=body_basis[:,2].tolist(),quat=q.tolist(),
                        target_world_m=world.tolist(),extension_m=float(np.linalg.norm(center)),pad_half_m=HALF.tolist()))
    return out


def add_jaws(spec,plan):
    """Native collision geometry and finite position actuators, never a flex attachment."""
    # Remove all original stock finger contact and render geometry; preserve native
    # joint names/controller compatibility and residual conservative inertial masses.
    for b in list(spec.bodies):
        if b.name.startswith(("robot/","robot2/")) and "link_gripper_finger" in b.name:
            for g in list(b.geoms):spec.delete(g)
    # Physical variant also enables cloth contact with colliding stock robot shapes.
    for b in spec.bodies:
        if b.name.startswith(("robot/","robot2/")):
            for g in b.geoms:
                if g.contype or g.conaffinity:
                    g.contype|=4
    for p in plan:
        i=p["i"];parent=spec.body(p["body"]);center=np.array(p["center"]);n=np.array(p["normal"])
        own,other=(2,8) if i==0 else (8,2)
        rot=np.zeros(9);mujoco.mju_quat2Mat(rot,p["quat"]);rot=rot.reshape(3,3)
        tangent=rot[:,1]
        # The stock housing origin expressed in the unchanged tool frame.
        root=rot[:,0]*0+np.array([-.205478,0,.138154])
        rail=center+.075*tangent
        mount_end=rail+.065*n
        for tag,start,end,radius,mass in (("rail",rail-.047*n,rail+.052*n,.006,.022),
                                         ("brace",root,mount_end,.009,.060),
                                         ("joint",mount_end,rail+.05*n,.009,.008)):
            parent.add_geom(name=f"care_{tag}{i}",type=mujoco.mjtGeom.mjGEOM_CAPSULE,
                            fromto=[*start,*end],size=[radius,0,0],contype=4|own|16,
                            conaffinity=1|other, mass=mass,rgba=[.45,.47,.5,1])
        for side,sign in (("lo",-1),("hi",1)):
            body=parent.add_body(name=f"care_body{i}_{side}",pos=center+sign*OPEN*n,quat=p["quat"])
            joint=body.add_joint(name=f"care_slide{i}_{side}",type=mujoco.mjtJoint.mjJNT_SLIDE,
                                 axis=[0,0,1],range=[-.04,.04],limited=True,damping=1.,armature=.002)
            body.add_geom(name=f"care_pad{i}_{side}",type=mujoco.mjtGeom.mjGEOM_BOX,size=HALF,mass=.035,
                          rgba=[.18,.75,.40,1] if side=="lo" else [.96,.62,.15,1],
                          contype=4|own|16,conaffinity=1|other|16,condim=3,friction=[1.2,.005,.0001])
            # Physical moving finger from pad backside to the linear guide.
            body.add_geom(name=f"care_strut{i}_{side}",type=mujoco.mjtGeom.mjGEOM_CAPSULE,
                          fromto=[0,.043,0,0,.071,0],size=[.005,0,0],mass=.010,
                          rgba=[.5,.5,.54,1],contype=4|own|16,conaffinity=1|other,
                          condim=3,friction=[.7,.005,.0001])
            act=spec.add_actuator(name=f"care_servo{i}_{side}",target=joint.name,trntype=mujoco.mjtTrn.mjTRN_JOINT)
            act.set_to_position(kp=500.,kv=8.)
            act.ctrllimited=mujoco.mjtLimited.mjLIMITED_TRUE;act.ctrlrange=[-.04,.04]
            act.forcelimited=mujoco.mjtLimited.mjLIMITED_TRUE;act.forcerange=[-12.,12.]


@contextlib.contextmanager
def injected_compile(plan):
    original=mujoco.MjSpec.compile
    count=0
    def compile_with_jaws(spec,*a,**k):
        nonlocal count
        if spec.modelname=="blanket_cover" and {"grip0","grip1"}<={e.name for e in spec.equalities}:
            if count:raise RuntimeError("physical jaws compiled twice")
            add_jaws(spec,plan);count+=1
        return original(spec,*a,**k)
    mujoco.MjSpec.compile=compile_with_jaws
    try:
        yield
    finally:
        mujoco.MjSpec.compile=original
    if count!=1:raise RuntimeError(f"expected one jaw injection, got {count}")


class Movie:
    """Render only actual simulation frames; two views, black floor/no cast shadows."""
    def __init__(self,c,path):
        from PIL import Image,ImageDraw,ImageFont
        self.c,self.path=c,Path(path);self.frames=[];self.meta=[]
        self.Image,self.Draw,self.Font=Image,ImageDraw,ImageFont.load_default()
        m=c.sim.model
        m.geom_rgba[m.geom("floor").id]=[.015,.015,.015,1]
        m.light_castshadow[:]=False
        if m.nlight:
            m.light_ambient[:]=.42;m.light_diffuse[:]=.55;m.light_specular[:]=.07
        m.vis.headlight.ambient=[.45,.45,.45];m.vis.headlight.diffuse=[.45,.45,.45];m.vis.headlight.specular=[0,0,0]
        self.renderer=mujoco.Renderer(m,360,480)
        self.main=mujoco.MjvCamera();self.main.lookat[:]=[-.15,-.55,.68];self.main.distance=3.6
        self.main.azimuth=126;self.main.elevation=-26
        self.detail=mujoco.MjvCamera();self.detail.distance=1.1;self.detail.azimuth=84;self.detail.elevation=-32
    def frame(self,phase,label=""):
        d=self.c.sim.data
        self.detail.lookat[:]=np.mean([b.tip() for b in self.c.bases],axis=0)
        out=self.Image.new("RGB",(960,400),"black")
        for i,cam in enumerate((self.main,self.detail)):
            self.renderer.update_scene(d,camera=cam)
            self.renderer.scene.flags[mujoco.mjtRndFlag.mjRND_SHADOW]=0
            img=self.renderer.render().copy()
            out.paste(self.Image.fromarray(img),(480*i,23))
        draw=self.Draw.Draw(out);draw.text((10,5),f"Native Stretch | CONTACT-ONLY pads | {phase} | t={d.time:.2f}s",fill="white",font=self.Font)
        draw.text((490,5),"Actual close view | no hidden grip equality",fill="white",font=self.Font)
        draw.text((10,385),label[:140],fill="white",font=self.Font)
        self.frames.append(out);self.meta.append(dict(t=float(d.time),phase=phase,label=label))
    def save(self):
        self.renderer.close()
        if not self.frames:raise RuntimeError("no simulation frames")
        self.frames[0].save(self.path,save_all=True,append_images=self.frames[1:],duration=100,loop=0,disposal=2)
        self.path.with_suffix(".frames.json").write_text(json.dumps(self.meta,indent=2)+"\n")


def all_geometric_distances(c,pads,stock):
    """Audit pad/stock overlap separately, even if same-robot collisions are filtered."""
    m,d=c.sim.model,c.sim.data
    best=10.;pair=None
    segment=np.zeros(6)
    for pg in pads:
        for rg in stock:
            if np.linalg.norm(d.geom_xpos[pg]-d.geom_xpos[rg])>m.geom_rbound[pg]+m.geom_rbound[rg]+.01:
                continue
            dist=float(mujoco.mj_geomDistance(m,d,int(pg),int(rg),.01,segment))
            if dist<best:best=dist;pair=(m.geom(pg).name,m.geom(rg).name)
    return best,pair


class ContactAudit:
    def __init__(self,c,plan,GripSpec,GripMonitor):
        self.c=c;self.m,self.d=c.sim.model,c.sim.data
        self.pads=[int(self.m.geom(f"care_pad{i}_{side}").id) for i in range(2) for side in ("lo","hi")]
        self.custom=[g for g in range(self.m.ngeom) if self.m.geom(g).name.startswith("care_")]
        self.stock=[g for geoms in c.robot_geoms for g in geoms if g not in self.custom and (self.m.geom_contype[g] or self.m.geom_conaffinity[g])]
        self.mon=[GripMonitor(self.m,GripSpec(tuple(f"care_pad{i}_{side}" for side in ("lo","hi")),"blanket/sheet",p["body"],(p["vertex"],)))
                  for i,p in enumerate(plan)]
        self.act=[int(self.m.actuator(f"care_servo{i}_{side}").id) for i in range(2) for side in ("lo","hi")]
        self.person=set(c.human.geoms);self.bed=set(c.bed_geoms)|{int(self.m.geom("floor").id)}
        self.bed|={g for g in range(self.m.ngeom) if self.m.geom(g).name.startswith("furniture/cloth_bed")}
        self.peak={k:0. for k in ("pad_n","pad_pen_m","pad_person_n","pad_bed_n","nonpad_cloth_n","nonpad_cloth_pen_m",
                                  "combined_n","cloth_n","robot_person_n","robot_bed_n","inter_robot_n","slip_m","actuator_n")}
        self.phase_peak={};self.steps=0;self.stage="initial";self.max_slip=[0.,0.];self.lost=[0,0]
        self.confirmed=False;self.active=False;self.release=False;self.contact_trace=[];self.own_min=10.;self.own_pair=None
        self.gates=[];self.first_breach=None;self.hidden_active_max=0
        self.flex_id=self.mon[0].flex
        assert not any("link_gripper_finger" in self.m.geom(g).name and self.m.geom_contype[g] for g in range(self.m.ngeom))
        assert len(self.custom)==14
        assert all((self.m.geom_contype[g] & 4) for g in self.custom)
    def set_jaw(self,fraction):
        self.d.ctrl[self.act]=[STROKE*fraction,-STROKE*fraction]*2
    def geometric(self):
        m,data=self.m,self.d
        best,pair=10.,None
        segment=np.zeros(6)
        for g in self.custom:
            gn=m.geom(g).name
            robot=int(gn.split("_")[1][-1])
            for h in (self.stock+self.custom+list(self.person|self.bed)):
                hn=m.geom(h).name
                if g==h or (h in self.custom and h<g):continue
                if h in self.custom and int(hn.split("_")[1][-1])==robot:
                    if m.geom_bodyid[g]==m.geom_bodyid[h]:continue
                    # Only designed sliding-contact connections: guide to strut,
                    # intentional pad-to-own-strut (same rigid body, above).
                    if ("rail" in gn and "strut" in hn) or ("strut" in gn and "rail" in hn):continue
                if ("brace" in gn and hn == ("robot/" if robot==0 else "robot2/")+"link_gripper_collision0"):continue
                if m.geom_type[h]!=mujoco.mjtGeom.mjGEOM_PLANE and np.linalg.norm(data.geom_xpos[g]-data.geom_xpos[h])>m.geom_rbound[g]+m.geom_rbound[h]+.01:continue
                dist=float(mujoco.mj_geomDistance(m,data,int(g),int(h),.01,segment))
                if dist<best:best,pair=dist,(gn,hn)
        if best<self.own_min:self.own_min=best;self.own_pair=pair
        return best,pair
    def sample(self):
        c,m,d=self.c,self.m,self.d
        self.steps+=1
        hidden=int(np.sum(d.eq_active[c.grips]))
        self.hidden_active_max=max(self.hidden_active_max,hidden)
        if hidden:raise RuntimeError("hidden native wrist-flex equality became active")
        values=[mon.observe(d) for mon in self.mon]
        pad_person=pad_bed=nonpad=nonpad_pen=0.
        for i in range(d.ncon):
            ct=d.contact[i]
            if ct.efc_address<0:continue
            geoms={int(g) for g in ct.geom if int(g)>=0}
            flex=self.flex_id in ct.flex
            if not (geoms.intersection(self.custom) or flex and geoms.intersection(self.stock)):continue
            f=np.zeros(6);mujoco.mj_contactForce(m,d,i,f)
            n=float(np.linalg.norm(f[:3]))
            if flex and geoms.intersection(set(self.stock)| (set(self.custom)-set(self.pads))):
                nonpad+=n;nonpad_pen=max(nonpad_pen,max(0.,-float(ct.dist)))
            if geoms.intersection(self.custom):
                if geoms.intersection(self.person):pad_person+=n
                if geoms.intersection(self.bed):pad_bed+=n
        f=c.forces
        cloth=float(c.now);robot=float(f.between("both","person"));bed=float(f.between("both","bed"));inter=float(f.between("one","two"))
        pad=max(float(np.max(v["resultant_n"])) for v in values)
        pen=max(float(np.max(v["penetration_m"])) for v in values)
        if self.active:
            for j,v in enumerate(values):
                if v["slip_m"] is not None:self.max_slip[j]=max(self.max_slip[j],v["slip_m"])
                self.lost[j]=self.lost[j]+1 if np.any(v["normal_n"]<.10) else 0
        metrics=dict(pad_n=pad,pad_pen_m=pen,pad_person_n=pad_person,pad_bed_n=pad_bed,nonpad_cloth_n=nonpad,
                     nonpad_cloth_pen_m=nonpad_pen,combined_n=cloth+robot,cloth_n=cloth,robot_person_n=robot,
                     robot_bed_n=bed,inter_robot_n=inter,slip_m=max(self.max_slip),
                     actuator_n=float(np.max(np.abs(d.actuator_force[self.act]))))
        for key,v in metrics.items():
            self.peak[key]=max(self.peak[key],v)
            self.phase_peak.setdefault(self.stage,dict.fromkeys(self.peak,0.))[key]=max(self.phase_peak[self.stage][key],v)
        self.contact_trace.append(dict(step=self.steps,t=float(d.time),stage=self.stage,**metrics,
                                    pad_normal_n=[v["normal_n"].tolist() for v in values],
                                    pad_resultant_n=[v["resultant_n"].tolist() for v in values],
                                    pad_pen_m_by_grip=[v["penetration_m"].tolist() for v in values],
                                    bilateral=[bool(v["bilateral_confirmed"]) for v in values],
                                    grip_local_m=[v["local_target_m"].tolist() for v in values],
                                    slip_m_by_grip=[v["slip_m"] for v in values],hidden_eq=hidden))
        if not np.isfinite(d.qpos).all() or not np.isfinite(d.qvel).all():raise RuntimeError("nonfinite physics")
        if not self.release:
            limits={"pad_n":GATES["pad_n"],"pad_pen_m":GATES["pen_m"],"pad_person_n":GATES["tool_person_n"],
                    "pad_bed_n":GATES["tool_bed_n"],"nonpad_cloth_n":GATES["nonpad_cloth_n"],
                    "nonpad_cloth_pen_m":GATES["pen_m"],"combined_n":GATES["combined_n"],
                    "robot_person_n":GATES["tool_person_n"],"robot_bed_n":GATES["robot_bed_n"],"inter_robot_n":GATES["inter_robot_n"],
                    "slip_m":GATES["slip_m"]}
            bad=[f"{k}={metrics[k]:.5g}>{lim:g}" for k,lim in limits.items() if metrics[k]>lim+1e-9]
            if self.active and any(v>=20 for v in self.lost):bad.append("sustained_bilateral_contact_loss")
            if bad and self.first_breach is None:self.first_breach=dict(stage=self.stage,step=self.steps,t=float(d.time),reasons=bad)
    def check(self):
        own,pair=self.geometric()
        if own < -GATES["pen_m"] and self.first_breach is None:
            self.first_breach=dict(stage=self.stage,step=self.steps,t=float(self.d.time),reasons=[f"pad_stock_overlap_m={-own:.5g}"],pair=pair)
        if self.first_breach and not self.release:raise GateStop("; ".join(self.first_breach["reasons"]))


def make_physical(seed,way,plan,GripSpec,GripMonitor):
    from tools.towel.scene import Lay
    from tools.blanket_cover.scene import Forces
    class PhysicalLay(Lay):
        def _stage(self):
            # The native stage's exact cloth vertex placement, omitting every grip mutation.
            m,d=self.sim.model,self.sim.data
            tips=np.array([b.tip() for b in self.bases]);old=d.flexvert_xpos.copy()
            back=.745;up=float(tips[:,2].mean())-back
            run=math.sqrt(self.way.length**2-up**2);front=float(tips[:,1].mean())
            for i,x in enumerate(np.linspace(tips[0,0]-self.way.inset,tips[1,0]+self.way.inset,self.nx)):
                for j,t in enumerate(np.linspace(0,1,self.ny)):
                    k=i*self.ny+j
                    a=m.jnt_qposadr[m.body_jntadr[int(m.flex_vertbodyid[k])]]
                    d.qpos[a:a+3]+=np.array([x,front-run*(1-t),back+up*t])-old[k]
            assert not any(d.eq_active[self.grips])
            self.sim.forward()
        def _feel(self):
            if self.forces is None:
                self.forces=Forces(self.sim,both=self.robot_geoms[0]+self.robot_geoms[1],one=self.robot_geoms[0],
                                   two=self.robot_geoms[1],person=self.human.geoms,bed=self.bed_geoms)
            f=self.forces;f.read();self.now=f.cloth("person")
            for k,v in dict(cloth=self.now,robot_person=f.between("both","person"),robot_bed=f.between("both","bed"),robots=f.between("one","two")).items():
                self.peak[k]=max(self.peak[k],float(v))
            self.audit.sample()
            self.pull=max(float(np.sum(mon.last["tangent_n"])) for mon in self.audit.mon)
            self.peak["grip"]=max(self.peak["grip"],self.pull)
        def pulls(self):
            return np.array([float(np.sum(mon.last["tangent_n"])) for mon in self.audit.mon])
    with injected_compile(plan):
        c=PhysicalLay(seed,"lower legs",way)
    m=c.sim.model
    for i in range(2):
        for side in ("lo","hi"):
            g=m.geom(f"care_pad{i}_{side}").id
            m.geom_friction[g]=[1.2,.005,.0001]
            m.geom_condim[g]=3
            m.geom_solref[g]=[.02,1.]
    c.audit=ContactAudit(c,plan,GripSpec,GripMonitor)
    c.sim.forward()
    return c


def native_baseline(c):
    from tools.towel.run import good
    combined=[0.]
    original=c.sim.on_substep
    def sample():
        original()
        combined[0]=max(combined[0],float(c.now+c.forces.between("both","person")))
    c.sim.on_substep=sample
    r=c.run()
    result=dict(r,target_min=r["cover_min"],target_end=r["cover_end"],error="",combined_n=combined[0])
    for cap in (10,15):
        result[f"native_good_{cap}"]=bool(good(result,force=cap))
        result[f"combined_good_{cap}"]=bool(good(result,force=cap) and combined[0]<=cap)
    return result


def physical_run(c,movie):
    from tools.blanket_cover.scene import DT,SUBSTEPS,MATTRESS
    from tools.towel.run import good
    w=c.way;a=c.audit
    initial=np.array([b.tip() for b in c.bases])
    goal=initial.copy();seen=[];stages=[];abort=None;completed_transfer=False;release_ran=False
    def step(phase,along=0.,drive=True,close=None):
        a.stage=phase
        if close is not None:a.set_jaw(close)
        for b,g in zip(c.bases,goal):b.command(g,along,drive)
        c.sim.step()
        coverage,head=c.area.look()
        seen.append(dict(phase=phase,t=float(c.sim.data.time),coverage=float(coverage),head=float(head)))
        movie.frame(phase,f"coverage {coverage:.0%} | peak cloth {a.peak['cloth_n']:.2f}N | pad peak {a.peak['pad_n']:.2f}N | penetration {1000*a.peak['pad_pen_m']:.1f}mm")
        a.check()
    movie.frame("initial","Since staging: zero grip equality; open finite pads")
    try:
        a.check()
        for k in range(3):step("closing",0.,False,close=(k+1)/3)
        for _ in range(7):
            step("confirm physical contacts",0.,False,close=1.)
            if all(m.last["bilateral_confirmed"] for m in a.mon):
                for mon in a.mon:mon.latch_reference()
                a.confirmed=True;a.active=True
                break
        if not a.confirmed:raise GateStop("no sustained bilateral pad contacts on both wrists")
        head_y=c.area.head_y+c.off[1]
        highest=lambda y:c.area.highest(y-c.off[1])+c.off[2]
        end=head_y+.25 if w.edge is not None else .29 if w.below_head is None else head_y-w.below_head
        high=1.075 if w.above_body is None else float(np.clip(highest(min(end,head_y))+w.above_body,.95,1.115))
        goal=np.array([b.tip() for b in c.bases]);goal[:,2]=high
        ridge=highest(head_y)>high-.03
        lay=w.lay_ridge if ridge and w.lay_ridge is not None else w.lay
        goal[:,0]+=np.array([-1,1])*(w.ridge if ridge and w.ridge is not None else w.taut)
        if w.centre:goal[:,0]+=float(np.clip(c.area.middle+c.off[0]-goal[:,0].mean(),-.12,.12))
        for _ in range(10):step("lift",drive=False)
        for _ in range(400):
            v=w.speed*(.25 if w.near and c.gap()<=w.edge+w.near else 1.)
            go=np.ones(2,bool) if w.give is None else c.pulls()<=w.give
            goal[go,1]=np.minimum(goal[go,1]+v*DT*SUBSTEPS,end)
            step("carry",v if goal[0,1]<end else 0.)
            if w.edge is not None and c.gap()<=w.edge:
                goal[:,1]=[b.tip()[1] for b in c.bases];break
            if goal[0,1]>=end and min(b.tip()[1] for b in c.bases)>end-.015:break
        if w.back:
            line=min(head_y-w.edge,goal[0,1])
            for _ in range(60):
                goal[:,1]=np.maximum(goal[:,1]-.02,line);step("back")
                if max(b.tip()[1] for b in c.bases)<line+.02:break
        goal[:,2]=.99 if lay is None else MATTRESS+lay;goal[:,0]+=np.array([-1,1])*w.spread
        for i in range(60):
            step("lay down")
            if w.feel is not None and c.pull>w.feel:
                goal[:,2]=np.maximum(goal[:,2],[b.tip()[2] for b in c.bases])
            if i>=14 and max(np.abs(b.tip()-g)[[0,2]].max() for b,g in zip(c.bases,goal))<.015:break
        completed_transfer=True
    except GateStop as e:
        abort=dict(stage=a.stage,t=float(c.sim.data.time),reason=str(e))
    except Exception as e:
        abort=dict(stage=a.stage,t=float(c.sim.data.time),reason=type(e).__name__+": "+str(e),traceback=traceback.format_exc())
    a.active=False;a.release=True
    goal[:]=[b.tip() for b in c.bases]
    retention_start=len(seen)
    settle_error=None
    try:
        for i in range(40 if a.steps>0 else 0):
            if completed_transfer:
                if w.leave=="out" and i<12:goal[:,0]=[b.tip()[0]-b.sign*.05 for b in c.bases]
                else:goal[:,2]=1.075
            step("retreat & retain" if completed_transfer else "ABORT open & settle",0.,False,close=0.)
        release_ran=a.steps>0
    except Exception as e:
        settle_error=traceback.format_exc()
        if abort is None:abort=dict(stage=a.stage,t=float(c.sim.data.time),reason=type(e).__name__+": "+str(e))
    after=seen[retention_start:]
    cover_end=float(c.area.look()[0])
    row=dict(cover_end=cover_end,cover_min=min((s["coverage"] for s in after),default=0.),target_min=min((s["coverage"] for s in after),default=0.),
             target_end=cover_end,head_max=max((s["head"] for s in seen),default=0.),head_after=max((s["head"] for s in after),default=0.),
             cloth_n=a.peak["cloth_n"],combined_n=a.peak["combined_n"],robot_person_n=a.peak["robot_person_n"],robot_bed_n=a.peak["robot_bed_n"],robots_n=a.peak["inter_robot_n"],
             error="",transfer_complete=completed_transfer,abort=abort,confirmed=a.confirmed,release_retention_steps=len(after),
             grip_released=all(mon.last is not None and mon.last["force_released"] for mon in a.mon),
             monitor_max_bilateral_steps=[mon.max_consecutive for mon in a.mon],max_slip_m=a.max_slip,
             max_pad_pen_m_by_grip=[mon.peak_penetration.tolist() for mon in a.mon],peak=a.peak,phase_peak=a.phase_peak,
             own_stock_min_distance_m=a.own_min,own_stock_pair=a.own_pair,first_breach=a.first_breach,
             hidden_eq_active_max=a.hidden_active_max,steps=a.steps,actual_sim_seconds=float(c.sim.data.time),
             release_ran=release_ran,settle_error=settle_error,accepted_samples=len(a.contact_trace))
    for cap in (10,15):
        row[f"native_good_{cap}"]=bool(good(row,force=cap) and len(after)==40)
        strict=completed_transfer and abort is None and a.confirmed and row["grip_released"] and a.hidden_active_max==0 and row["combined_n"]<=cap
        strict=strict and a.peak["pad_pen_m"]<=.003 and a.peak["pad_n"]<=15 and max(a.max_slip)<=.025 and a.own_min>=-.003
        strict=strict and a.peak["pad_person_n"]<=1 and a.peak["pad_bed_n"]<=.5 and a.peak["nonpad_cloth_pen_m"]<=.003 and a.peak["nonpad_cloth_n"]<=15
        row[f"strict_physical_good_{cap}"]=bool(strict and row[f"native_good_{cap}"])
    movie.frame("FINISHED" if completed_transfer else "FAILED: "+(abort["stage"] if abort else "unknown"),
                f"retained {row['cover_min']:.0%} | combined peak {row['combined_n']:.2f}N | max pad penetration {1000*a.peak['pad_pen_m']:.2f}mm" if a.contact_trace else f"no measured force samples | geometric overlap {1000*max(0,-a.own_min):.2f}mm")
    return row,seen,a.contact_trace


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--monitor-dir",type=Path,required=True)
    p.add_argument("--out-dir",type=Path,required=True)
    args=p.parse_args()
    base,mon,out=(x.resolve() for x in (args.baseline,args.monitor_dir,args.out_dir))
    source_check(base,mon)
    if out.exists():p.error("output must be new")
    out.mkdir(parents=True)
    sys.path.insert(0,str(base));sys.path.insert(0,str(mon))
    os.chdir(base)
    from tools.towel.scene import Lay,Way
    from tools.towel.run import way_of
    from grip_monitor import GripSpec,GripMonitor
    import assistive_mujoco,tools.towel.scene
    assert base in Path(assistive_mujoco.__file__).parents and base in Path(tools.towel.scene.__file__).parents
    w=way_of(WAY)
    w["length"]=w.pop("lengths",{}).get("lower legs",w.get("length",Way.length))
    way=Way(**w)
    start=time.monotonic()
    base_case=Lay(SEED,"lower legs",way)
    plan=stage_plan(base_case)
    verts0=base_case.sim.data.flexvert_xpos.copy()
    tips0=np.array([b.tip() for b in base_case.bases])
    human0=base_case.sim.data.geom_xpos[base_case.human.geoms].copy()
    print("frozen wrist-local pad geometry",json.dumps(plan),flush=True)
    b=native_baseline(base_case)
    (out/"baseline.json").write_text(json.dumps(b,indent=2,allow_nan=False)+"\n")
    print("baseline",json.dumps(b),flush=True)
    c=make_physical(SEED,way,plan,GripSpec,GripMonitor)
    m,d=c.sim.model,c.sim.data
    match=dict(initial_cloth_max_m=float(np.max(np.linalg.norm(d.flexvert_xpos-verts0,axis=1))),
               initial_tip_max_m=float(np.max(np.linalg.norm(np.array([b.tip() for b in c.bases])-tips0,axis=1))),
               initial_human_geom_max_m=float(np.max(np.linalg.norm(d.geom_xpos[c.human.geoms]-human0,axis=1))),
               actual_jaw_and_strut_mass_kg=[float(m.body_mass[m.body(f"care_body{i}_{side}").id]) for i in range(2) for side in ("lo","hi")],
               body=c.human.size.shape,cone=int(m.opt.cone),impratio=float(m.opt.impratio),physics_step=float(c.sim.timestep),
               control_dt=float(c.sim.control_dt),wrist_equalities_initial=[bool(d.eq_active[e]) for e in c.grips],
               edge_equalities=int(sum(d.eq_active)),cloth_vertices=int(m.nflexvert))
    print("physical setup match",json.dumps(match),flush=True)
    if max(match[k] for k in ("initial_cloth_max_m","initial_tip_max_m","initial_human_geom_max_m"))>1e-6 or any(match["wrist_equalities_initial"]):
        raise RuntimeError("unexpected staging mismatch or hidden attachment")
    movie=Movie(c,out/"physical.gif")
    r,seen,trace=physical_run(c,movie)
    movie.save()
    result=dict(seed=SEED,way=WAY,source_sha=SOURCE_SHA,monitor_sha=MONITOR_SHA,geometry=plan,stage_match=match,gates=GATES,
                baseline=b,physical=r,coverage_history=seen,wall_seconds=round(time.monotonic()-start,3))
    (out/"results.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    import gzip
    with gzip.GzipFile(filename=str(out/"contact_trace.jsonl.gz"),mode="wb",mtime=0) as f:
        for v in trace:f.write((json.dumps(v,allow_nan=False)+"\n").encode())
    print("physical result",json.dumps(r,allow_nan=False),flush=True)


if __name__=="__main__":main()
