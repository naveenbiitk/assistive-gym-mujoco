"""Native 4.2.0 two-gripper physical cloth pinch / explicit attach preflight (#485)."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import time

import mujoco
import numpy as np

NX, NY = 15, 17
SPACING = 0.018
CLOTH_MASS = .12
RADIUS = .003
DT = .002
TABLE_TOP = .10
GRIP_X = (-.063, .063)
GRIP_Y = -.022
# Predeclared metrics; the settings profiles are development-only knobs.
GATES = dict(contact_n=.1, consecutive_steps=20, lift_m=.10, hold_tail_s=.50,
             slip_m=.025, drop_m=.08, release_force_n=.05,
             max_force_n=15., max_penetration_m=.003, max_pad_table_n=.50)
# Changes of geometry or controls must be logged as new development profile.
PROFILES = {
    "v0": dict(overhang=.040, pad_y=.019, pad_x=.028, base_z=.090,
               open_low=-.040, open_high=.060, closed_low=-.007, closed_high=.007,
               pad_z=.007, jaw_kp=500., jaw_damp=8., jaw_limit=12., pad_mu=1.2,
               selfcollide="auto", lift=.32, settle_s=.65, close_s=.7, confirm_s=.25,
               lift_s=1.6, hold_s=1., open_s=.4, release_s=1.8)
}
# Placement design: center and nine symmetric bounded placement errors.
# These exact fixed placements are never used to tune fixture.
PROFILES["v1"] = dict(PROFILES["v0"], travel_y=.15, travel_s=.8, retreat_x=.18, retreat_s=.65, distributed_attach=True)
PROFILES["v2"] = dict(PROFILES["v1"], retreat_x=0., retreat_s=0., tilt_rad=-1.50, tilt_s=.40, tilt_armature=0., tilt_kp=3., tilt_kv=.1, tilt_damping=.02)
PROFILES["v3"] = dict(PROFILES["v2"], tilt_armature=.002, tilt_kp=1., tilt_kv=.05, tilt_damping=.03, tilt_s=.60)

PLACEMENTS = [
    ("E00",0.,0.,0.), ("E01",-.004,.003,0.), ("E02",.004,-.003,0.),
    ("E03",0.,.004,3.), ("E04",0.,-.004,-3.), ("E05",-.005,0.,4.),
    ("E06",.005,0.,-4.), ("E07",-.004,-.003,4.),
    ("E08",.004,.003,-4.), ("E09",.002,-.002,2.)
]
STATE_FIELDS = ("time", "qpos", "qvel", "ctrl", "eq_active")


def xml(profile, dx, dy, yaw, mode):
    p=profile
    rows=[]
    actuators=[]
    for i,x in enumerate(GRIP_X):
        affinity = 3 if mode=="attach" else 7
        rows.append(f'<body name="carriage{i}" pos="{x} {GRIP_Y} {p["base_z"]}">'
                    f'<inertial pos="0 0 0" mass=".22" diaginertia=".0005 .0005 .0005"/>'
                    f'<joint name="lift{i}" type="slide" axis="0 0 1" range="-.01 .50" damping="2"/>'
                    f'<joint name="travel{i}" type="slide" axis="0 1 0" range="-.02 .25" damping="2"/>'
                    f'<joint name="retreat{i}" type="slide" axis="1 0 0" range="-.25 .25" damping="2"/>')
        for side,base in (("lo",p["open_low"]),("hi",p["open_high"])):
            rows.append(f'<body name="{side}{i}" pos="0 0 {base}">'
                         f'<joint name="jaw_{side}{i}" type="slide" axis="0 0 1" range="-.15 .15" damping="1"/>')
            tilted = side=="lo" and p.get("tilt_s",0)>0
            if tilted:
                rows.append('<inertial pos="0 0 0" mass=".02" diaginertia=".0001 .0001 .0001"/>'
                            f'<body name="tilting_pad{i}"><joint name="tilt{i}" type="hinge" axis="1 0 0" range="-100 2" damping="{p["tilt_damping"]}" armature="{p["tilt_armature"]}"/>')
                actuators.append(f'<position name="servo_tilt{i}" joint="tilt{i}" kp="{p["tilt_kp"]}" kv="{p["tilt_kv"]}" forcelimited="true" forcerange="-2 2" ctrllimited="true" ctrlrange="-1.65 .03"/>')
            rows.append(f'<geom name="pad_{side}{i}" type="box" size="{p["pad_x"]} {p["pad_y"]} {p["pad_z"]}" mass=".035" '
                         f'rgba=".3 .6 .3 1" contype="2" conaffinity="{affinity}" condim="3" friction="{p["pad_mu"]} .005 .0001" '
                         'solref=".008 1" solimp=".9 .95 .001" /></body>')
            if tilted:
                rows.append('</body>')
            actuators.append(f'<position name="servo_{side}{i}" joint="jaw_{side}{i}" kp="{p["jaw_kp"]}" kv="{p["jaw_damp"]}" '
                             f'ctrllimited="true" ctrlrange="-.15 .15" forcelimited="true" forcerange="{-p["jaw_limit"]} {p["jaw_limit"]}"/>')
        rows.append('</body>')
        actuators.append(f'<position name="servo_travel{i}" joint="travel{i}" kp="1200" kv="35" forcelimited="true" forcerange="-100 100" ctrlrange="-.02 .25"/>' )
        actuators.append(f'<position name="servo_retreat{i}" joint="retreat{i}" kp="1200" kv="35" forcelimited="true" forcerange="-100 100" ctrlrange="-.25 .25"/>' )
        actuators.append(f'<position name="servo_lift{i}" joint="lift{i}" kp="1200" kv="35" forcelimited="true" forcerange="-100 100" ctrllimited="true" ctrlrange="-.01 .50"/>')
    cy=(NY-1)*SPACING/2-p["overhang"]
    flexaff=1 if mode=="attach" else 3
    return f"""<mujoco model="cloth_pinch">
      <compiler angle="degree"/>
      <option timestep="{DT}" gravity="0 0 -9.81" solver="Newton" iterations="60" tolerance="1e-9" cone="elliptic" impratio="100"/>
      <size memory="64M"/>
      <worldbody>
        <geom name="table" type="box" pos="0 .20 .05" size=".30 .20 .05" contype="1" conaffinity="6" condim="3" friction=".8 .005 .0001" rgba=".6 .5 .4 1"/>
        <geom name="floor" type="plane" size="1 1 .05" contype="1" conaffinity="6" condim="3"/>
        {"".join(rows)}
        <flexcomp name="sheet" type="grid" count="{NX} {NY} 1" dim="2" radius="{RADIUS}" spacing="{SPACING} {SPACING} {SPACING}"
            pos="{dx} {cy+dy} {TABLE_TOP+RADIUS+.003}" euler="0 0 {yaw}" mass="{CLOTH_MASS}" rgba=".2 .5 .9 1">
          <edge equality="true" damping=".02"/>
          <contact condim="3" selfcollide="{p["selfcollide"]}" contype="4" conaffinity="{flexaff}" friction=".8" solref=".008 1" solimp=".9 .95 .001"/>
        </flexcomp>
      </worldbody>
      <actuator>{"".join(actuators)}</actuator>
    </mujoco>"""


def build(profile, placement, mode):
    _,dx,dy,yaw=placement
    # Compile no-attachment version and use initial geometry to select fixed
    # material vertices, identical for physical and explicit attach modes.
    spec=mujoco.MjSpec.from_string(xml(profile,dx,dy,yaw,mode))
    m0=spec.compile()
    d0=mujoco.MjData(m0);mujoco.mj_forward(m0,d0)
    v=d0.flexvert_xpos.copy()
    group=[]
    for x in GRIP_X:
        dist=np.linalg.norm(v[:,:2]-np.array([x,GRIP_Y]),axis=1)
        # One nearest vertex anchors ideal equality; this plus two nearest
        # material vertices is the preselected grasp neighborhood in both modes.
        group.append(np.argsort(dist,kind="stable")[:3].tolist())
    if mode=="attach":
        for i,indices in enumerate(group):
            for j,vtx in enumerate(indices if profile.get("distributed_attach") else indices[:1]):
                bname=m0.body(int(m0.flex_vertbodyid[vtx])).name
                eq=spec.add_equality(name=f"attach{i}_{j}",type=mujoco.mjtEq.mjEQ_CONNECT,
                                     objtype=mujoco.mjtObj.mjOBJ_BODY,name1=f"carriage{i}",name2=bname,active=False)
                eq.solref=[.012,1.]
                eq.solimp=[.9,.95,.001,.5,2.]
        m=spec.compile()
    else:
        m=m0
    d=mujoco.MjData(m)
    mujoco.mj_forward(m,d)
    return m,d,np.array(group,dtype=int)


def contacts(m,d):
    pad_normal=np.zeros(4)
    pad_resultant=np.zeros(4)
    penetration=np.zeros(4)
    pad_table=np.zeros(4)
    cloth_table=0
    cloth_floor=0
    pad_pad=0.0
    names=["pad_lo0","pad_hi0","pad_lo1","pad_hi1"]
    gmap={int(m.geom(name).id):i for i,name in enumerate(names)}
    table=int(m.geom("table").id)
    floor=int(m.geom("floor").id)
    for i in range(d.ncon):
        c=d.contact[i]
        if c.efc_address<0:
            continue
        gs=[int(x) for x in c.geom]
        flex=max(c.flex)>=0
        f=np.zeros(6)
        mujoco.mj_contactForce(m,d,i,f)
        # Resultant and normal magnitudes per active contact (sum across pad).
        fn=abs(float(f[0]));n=float(np.linalg.norm(f[:3]))
        if flex:
            for g in gs:
                if g in gmap:
                    j=gmap[g]
                    pad_normal[j]+=fn
                    pad_resultant[j]+=n
                    penetration[j]=max(penetration[j],max(0.,-float(c.dist)))
            if table in gs:
                cloth_table+=1
            if floor in gs:
                cloth_floor+=1
        elif table in gs or floor in gs:
            for g in gs:
                if g in gmap:
                    pad_table[gmap[g]]+=n
        elif all(g in gmap for g in gs):
            pad_pad+=n
    return pad_normal,pad_resultant,penetration,pad_table,cloth_table,cloth_floor,pad_pad


def attachment_force(m,d,eqids):
    res=[]
    for e in eqids:
        rows=(d.efc_type[:d.nefc]==int(mujoco.mjtConstraint.mjCNSTR_EQUALITY)) & (d.efc_id[:d.nefc]==e)
        res.append(float(np.linalg.norm(d.efc_force[:d.nefc][rows])))
    return np.array(res or [0.,0.])


def init_ctrl(m,d,p,close_fraction,lift_fraction,release_fraction=0,travel=0.,retreat=0.,tilt=0.):
    grip=close_fraction*(1-release_fraction)
    for i in range(2):
        d.ctrl[m.actuator(f"servo_lift{i}").id]=lift_fraction*p['lift']
        d.ctrl[m.actuator(f"servo_travel{i}").id]=travel*p.get('travel_y',0.)
        d.ctrl[m.actuator(f"servo_retreat{i}").id]=(-1 if i==0 else 1)*retreat*p.get('retreat_x',0.)
        if p.get("tilt_s",0)>0:
            d.ctrl[m.actuator(f"servo_tilt{i}").id]=tilt*p["tilt_rad"]
        d.ctrl[m.actuator(f"servo_lo{i}").id]=grip*(p['closed_low']-p['open_low'])
        d.ctrl[m.actuator(f"servo_hi{i}").id]=grip*(p['closed_high']-p['open_high'])


def smooth(t):
    t=np.clip(t,0.,1.)
    return float(t*t*(3-2*t))


def trial(profile_name,placement,mode,trace=False):
    p=PROFILES[profile_name]
    m,d,groups=build(p,placement,mode)
    gids=[m.geom(name).id for name in ("pad_lo0","pad_hi0","pad_lo1","pad_hi1")]
    bids=[m.body(f"carriage{i}").id for i in range(2)]
    attach_count=3 if p.get("distributed_attach") else 1
    eq_by_grip=[[m.equality(f"attach{i}_{j}").id for j in range(attach_count)] for i in range(2)] if mode=="attach" else [[],[]]
    eqids=[e for group in eq_by_grip for e in group]
    assert m.nflex==1 and not any(d.eq_active[eqids])
    fixed_nactive_eq=int(np.sum(d.eq_active))  # edge equality, not grip attachments
    aids=[m.actuator(f"servo_{side}{i}").id for i in range(2) for side in ("lo","hi","lift","travel","retreat")]
    tilt_ids=[m.actuator(f"servo_tilt{i}").id for i in range(2)] if p.get("tilt_s",0)>0 else []
    warn0=np.array([w.number for w in d.warning])
    rows=[]
    count=0
    stage="settle"
    peak=np.zeros(4);peak_normal=np.zeros(4);peak_pen=np.zeros(4);peak_table=np.zeros(4);peak_att=np.zeros(2)
    close_contacts=np.zeros(2,dtype=int)
    close_max=np.zeros(2,dtype=int)
    close_all=0;close_all_max=0
    attached=[]
    def position():
        # native forward position is computed for the current state only for
        # geometric metrics; never overwrite contact metrics before reading.
        return d.flexvert_xpos[groups].mean(axis=1)
    def sample():
        nonlocal count,close_all,close_all_max
        expected=(count+1)*DT
        mujoco.mj_step(m,d)
        count+=1
        n,f,pen,tab,ct,cf,pp=contacts(m,d)
        af=np.array([sum(attachment_force(m,d,ids)) for ids in eq_by_grip])
        if stage in ("close","confirm"):
            bilateral=(n.reshape(2,2)>=GATES["contact_n"]).all(axis=1)
            close_contacts[:]=np.where(bilateral,close_contacts+1,0)
            close_max[:]=np.maximum(close_max,close_contacts)
            close_all=close_all+1 if bilateral.all() else 0
            close_all_max=max(close_all_max,close_all)
        peak[:]=np.maximum(peak,f);peak_normal[:]=np.maximum(peak_normal,n)
        peak_pen[:]=np.maximum(peak_pen,pen);peak_table[:]=np.maximum(peak_table,tab);peak_att[:]=np.maximum(peak_att,af)
        if not np.isfinite(d.qpos).all() or not np.isfinite(d.qvel).all() or abs(d.time-expected)>1e-7 or np.any(np.array([w.number for w in d.warning])>warn0):
            raise RuntimeError("native warning, nonfinite state or unexpected time/reset")
        # mj_step's flexvert_xpos are pre-integration. Native kinematics at
        # the next step will agree with the same physical sample time.
        vec=position()
        row=dict(step=count,time=float(d.time),stage=stage,xyz=vec.copy(),carriage=d.xpos[bids].copy(),pad=d.geom_xpos[gids].copy(),
                 pad_normal=n,pad_resultant=f,penetration=pen,pad_table=tab,cloth_table=ct,cloth_floor=cf,pad_pad_n=pp,attachment=af,
                 cloth_clear_fraction=float((d.flexvert_xpos[:,2]>TABLE_TOP+.010).mean()),
                 table_projection_fraction=float(((abs(d.flexvert_xpos[:,0])<=.30)&(d.flexvert_xpos[:,1]>=0)&(d.flexvert_xpos[:,1]<=.40)).mean()),
                 actuator_force=d.actuator_force[aids].copy(),hinge_torque=d.actuator_force[tilt_ids].copy(),tilt_angle_rad=np.array([d.qpos[m.jnt_qposadr[m.joint(f"tilt{i}").id]] for i in range(2)]) if tilt_ids else np.zeros(2),active_equalities=int(np.sum(d.eq_active)))
        rows.append(row)
    def run_stage(name,duration,close,lift,releasing=False,travel=0.,retreat=0.,tilt=0.):
        nonlocal stage
        stage=name;N=int(round(duration/DT))
        for k in range(N):
            frac=smooth((k+1)/N)
            c=frac if close=="ramp" else close
            l=frac if lift=="ramp" else lift
            init_ctrl(m,d,p,c,l,frac if releasing else 0.,frac if travel=="ramp" else travel,frac if retreat=="ramp" else retreat,frac if tilt=="ramp" else tilt)
            sample()
    error=""
    t0=time.perf_counter()
    try:
        run_stage("settle",p["settle_s"],0.,0.)
        init=np.array(rows[-1]["xyz"])
        run_stage("close",p["close_s"],"ramp",0.)
        run_stage("confirm",p["confirm_s"],1.,0.)
        close_ref=rows[-1]["xyz"]-rows[-1]["carriage"]
        if mode=="attach":
            # Explicit privileged ideal attachment; no flex-pad contacts.
            # Recompute geometry for precise no-snap current world anchors.
            mujoco.mj_forward(m,d)
            for i,ids in enumerate(eq_by_grip):
                for j,e in enumerate(ids):
                    b=bids[i];v=int(groups[i,j]);point=d.flexvert_xpos[v].copy()
                    anchor=d.xmat[b].reshape(3,3).T@(point-d.xpos[b])
                    m.eq_data[e,:3]=anchor
                    m.eq_data[e,3:6]=0.
                    attached.append(dict(grip=i,target_vertex=v,world_point=point.tolist(),anchor_local=anchor.tolist(),
                                         distance_to_closed_jaw_midpoint_m=float(np.linalg.norm(point-d.geom_xpos[gids[2*i:2*i+2]].mean(axis=0)))))
                    d.eq_active[e]=True
        run_stage("lift",p["lift_s"],1.,"ramp")
        if p.get("travel_s"):
            run_stage("carry",p["travel_s"],1.,1.,travel="ramp")
        run_stage("hold",p["hold_s"],1.,1.,travel=1.)
        if mode=="attach":
            d.eq_active[eqids]=False
        run_stage("open",p["open_s"],1.,1.,True,travel=1.)
        if p.get("tilt_s"):
            run_stage("tilt_release",p["tilt_s"],0.,1.,travel=1.,tilt="ramp")
        if p.get("retreat_s"):
            run_stage("retreat",p["retreat_s"],0.,1.,travel=1.,retreat="ramp",tilt=1.)
        run_stage("release",p["release_s"],0.,1.,travel=1.,retreat=1.,tilt=1.)
    except RuntimeError as e:
        error=str(e)
    result=dict(profile=profile_name,placement=placement[0],dx=placement[1],dy=placement[2],yaw=placement[3],mode=mode,
                steps=count,runtime_s=time.perf_counter()-t0,warning_increments=(np.array([w.number for w in d.warning])-warn0).tolist(),
                numerical_valid=not bool(error),error=error,target_indices=groups.tolist(),grip_attached_vertices=attached,
                peak_pad_normal_n=peak_normal.tolist(),peak_pad_resultant_n=peak.tolist(),peak_penetration_m=peak_pen.tolist(),
                peak_pad_table_floor_n=peak_table.tolist(),peak_attachment_n=peak_att.tolist(),
                close_max_bilateral_steps=close_max.tolist(),close_max_both_grippers_steps=int(close_all_max),
                initial_active_cloth_edge_equalities=fixed_nactive_eq,peak_active_equalities=max((r["active_equalities"] for r in rows),default=0))
    stage_summary=[]
    for phase in list(dict.fromkeys(r["stage"] for r in rows)):
        phase_rows=[r for r in rows if r["stage"]==phase]
        stage_summary.append(dict(stage=phase,steps=len(phase_rows),start_time_s=phase_rows[0]["time"],end_time_s=phase_rows[-1]["time"],
                           peak_pad_normal_n=np.max([r["pad_normal"] for r in phase_rows],axis=0).tolist(),
                           peak_pad_resultant_n=np.max([r["pad_resultant"] for r in phase_rows],axis=0).tolist(),
                           peak_pad_penetration_m=np.max([r["penetration"] for r in phase_rows],axis=0).tolist(),
                           peak_pad_pad_force_n=max(r["pad_pad_n"] for r in phase_rows),
                           cloth_table_contact_steps=sum(r["cloth_table"]>0 for r in phase_rows),
                           cloth_floor_contact_steps=sum(r["cloth_floor"]>0 for r in phase_rows),
                           peak_attachment_n=np.max([r["attachment"] for r in phase_rows],axis=0).tolist(),
                           both_grippers_bilateral_steps=int(sum((r["pad_normal"]>=GATES["contact_n"]).all() for r in phase_rows)),
                           target_height_start_m=phase_rows[0]["xyz"][:,2].tolist(),target_height_end_m=phase_rows[-1]["xyz"][:,2].tolist()))
    result["stage_summary"]=stage_summary
    if error:
        result.update(passed=False,fail_reasons=["numerical_integrity"])
    else:
        tail=int(GATES["hold_tail_s"]/DT)
        hold=[r for r in rows if r["stage"]=="hold"][-tail:]
        release=[r for r in rows if r["stage"]=="release"][-tail:]
        hold_xyz=np.array([r["xyz"] for r in hold])
        hold_frame=hold_xyz-np.array([r["carriage"] for r in hold])
        lift=(hold_xyz[:,:,2]-init[:,2]).min(axis=0)
        slip=np.linalg.norm(hold_frame-close_ref[None,:,:],axis=2).max(axis=0)
        released=np.array([r["xyz"] for r in release])
        drop=(hold_xyz[:,:,2].mean(axis=0)-released[:,:,2]).min(axis=0)
        final_force=max(max(r["pad_resultant"].max(),r["attachment"].max()) for r in release)
        release_contacts=sum(r["cloth_table"]>0 for r in release)
        hold_clear_min=min(r["cloth_clear_fraction"] for r in hold)
        hold_table_steps=sum(r["cloth_table"]>0 for r in hold)
        release_active_attachment=bool(np.any(d.eq_active[eqids])) if mode=="attach" else False
        # Direct pad contacts in physical mode and ideal equality loads in control.
        check={
            "contact":close_all_max>=GATES["consecutive_steps"] if mode=="pinch" else len(attached)==2*attach_count,
            "lift":bool((lift>=GATES["lift_m"]).all()),
            "hold_slip":bool((slip<=GATES["slip_m"]).all()),
            "release_drop":bool((drop>=GATES["drop_m"]).all()),
            "release_no_grasp_force":bool(final_force<=GATES["release_force_n"] and not release_active_attachment),
            "release_table":release_contacts>0,
            "pad_force":bool((peak<=GATES["max_force_n"]).all()),
            "penetration":bool((peak_pen<=GATES["max_penetration_m"]).all()),
            "pad_table_floor_force":bool((peak_table<=GATES["max_pad_table_n"]).all()),
            "attachment_force":bool((peak_att<=GATES["max_force_n"]).all()),
            "no_physical_grip_equality":mode=="attach" or (max(r["active_equalities"] for r in rows)==fixed_nactive_eq and m.neq==fixed_nactive_eq)}
        result.update(checks=check,passed=all(check.values()),fail_reasons=[k for k,v in check.items() if not v],
                      hold_lift_min_m=lift.tolist(),hold_slip_max_m=slip.tolist(),release_drop_min_m=drop.tolist(),
                      release_force_max_n=float(final_force),release_table_steps=int(release_contacts),
                      hold_clear_fraction_min=float(hold_clear_min),hold_table_steps=int(hold_table_steps),
                      final_pad_center_vertical_separation_m=[float(rows[-1]["pad"][2*i+1,2]-rows[-1]["pad"][2*i,2]) for i in range(2)],
                      final_tilt_angle_rad=rows[-1]["tilt_angle_rad"].tolist(),
                      final_table_projection_fraction=float(rows[-1]["table_projection_fraction"]),
                      release_floor_steps=sum(r["cloth_floor"]>0 for r in release),
                      close_pad_gap_m=[float(r["pad"][2*i+1,2]-r["pad"][2*i,2]-2*p["pad_z"]) for i in range(2) for r in [next(x for x in reversed(rows) if x["stage"]=="confirm")]],
                      lift_carriage_displacement_m=(hold[-1]["carriage"][:,2]-next(x for x in reversed(rows) if x["stage"]=="confirm")["carriage"][:,2]).tolist(),
                      actuator_peak_abs_n=np.max(np.abs([r["actuator_force"] for r in rows]),axis=0).tolist(),
                      hinge_peak_torque_nm=np.max(np.abs([r["hinge_torque"] for r in rows]),axis=0).tolist() if tilt_ids else [],
                      hold_bilateral_contact_steps=[int(sum((r["pad_normal"][2*i:2*i+2]>=GATES["contact_n"]).all() for r in hold)) for i in range(2)],
                      close_final_both_grippers_steps=int(close_all),
                      hold_release_carriage_z_delta_m=(rows[-1]["carriage"][:,2]-hold[-1]["carriage"][:,2]).tolist(),
                      minimum_target_height_settle_m=init[:,2].tolist(),
                      closure_xyz=next(x for x in reversed(rows) if x["stage"]=="confirm")["xyz"].tolist(),
                      final_target_xyz=rows[-1]["xyz"].tolist())
    if trace:
        result["trace"]=[{k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in r.items()} for r in rows]
    return result


def verify_freeze(profile):
    frozen=json.loads((Path(__file__).parent/"FROZEN.json").read_text())
    actual=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if actual!=frozen["fixture_sha256"] or profile!=frozen["profile"] or list(map(list,PLACEMENTS))!=frozen["placements"] or PROFILES[profile]!=frozen["profile_values"] or GATES!=frozen["gates"]:
        raise RuntimeError("evaluation manifest does not match source, profile, placements or gates")


def main():
    q=argparse.ArgumentParser(description=__doc__)
    q.add_argument("--profile",default="v3",choices=[x for x in PROFILES if x!="v0"])
    q.add_argument("--mode",choices=["pinch","attach","both"],default="both")
    q.add_argument("--scope",choices=["dev","evaluation"],default="dev")
    q.add_argument("--attempt",type=str,default="DEV0")
    q.add_argument("--out",type=Path,required=True)
    q.add_argument("--trace",action="store_true")
    a=q.parse_args()
    if a.out.exists():
        raise FileExistsError(f"refusing to overwrite existing run: {a.out}")
    if mujoco.__version__!="4.2.0":
        raise RuntimeError("pinned MuJoCo 4.2.0 required")
    if a.scope=="evaluation":
        verify_freeze(a.profile)
        if a.mode!="both":
            raise RuntimeError("frozen evaluation requires both modes")
    out=[];cases=[(a.attempt,0.,0.,0.)] if a.scope=="dev" else PLACEMENTS
    modes=["pinch","attach"] if a.mode=="both" else [a.mode]
    for placement in cases:
        for mode in modes:
            try:
                r=trial(a.profile,placement,mode,trace=a.trace)
            except Exception as e:
                r=dict(profile=a.profile,placement=placement[0],dx=placement[1],dy=placement[2],yaw=placement[3],mode=mode,
                       numerical_valid=False,error=repr(e),passed=False,fail_reasons=["setup_or_execution_error"],stage_attempted="setup_or_execution")
            out.append(r)
            print(json.dumps({k:v for k,v in r.items() if k!="trace"}),flush=True)
            # Write each row immediately so interruption never loses denominator.
            a.out.parent.mkdir(parents=True,exist_ok=True)
            a.out.write_text(json.dumps(dict(scope=a.scope,profile=a.profile,config=PROFILES[a.profile],gates=GATES,mujoco=mujoco.__version__,
                                            numpy=np.__version__,dt_s=DT,code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                            rows=out),indent=2)+"\n")

if __name__=="__main__":
    main()
