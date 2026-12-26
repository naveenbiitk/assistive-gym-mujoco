"""Independent known-load native MuJoCo cloth coupon and measured CSV ingestion."""
import argparse,csv,gzip,hashlib,json,math
from pathlib import Path
import statistics as stats
import numpy as np
import mujoco

DT=.002
G=9.81
MASS=.020
RADIUS=.003
SETTLE=.75
RAMP=2.0
SLIP=.002
SUSTAIN=10
DESIGN=[(mu,w) for mu in (.2,.5,.8) for w in (.05,.10)]
FIELDS=["trial","time_s","phase","pull_N","normal_upper_N","normal_lower_N",
        "tangent_upper_N","tangent_lower_N","slip_m","gap_m"]


def xml(mu,top_mass):
    return f"""<mujoco model="material_coupon">
    <option timestep="{DT}" gravity="0 0 -{G}" solver="Newton" iterations="60" tolerance="1e-9" cone="elliptic" impratio="100"/>
    <size memory="16M"/>
    <worldbody>
      <geom name="bottom" type="box" pos="0 0 .02" size=".30 .12 .02" priority="1" contype="1" conaffinity="4" condim="3" friction="{mu} .005 .0001" solref=".008 1" solimp=".9 .95 .001"/>
      <body name="top" pos="0 0 .058">
        <joint name="normal_slide" type="slide" axis="0 0 1" damping=".03" range="-.012 .06"/>
        <geom name="upper" type="box" size=".035 .035 .005" mass="{top_mass}" priority="1" contype="1" conaffinity="4" condim="3" friction="{mu} .005 .0001" solref=".008 1" solimp=".9 .95 .001"/>
      </body>
      <flexcomp name="coupon" type="grid" count="7 7 1" spacing=".015 .015 .015" dim="2" radius="{RADIUS}" mass="{MASS}" pos="0 0 .046">
        <edge equality="true" damping=".02"/>
        <contact selfcollide="auto" contype="4" conaffinity="1" condim="3" friction=".8" solref=".008 1" solimp=".9 .95 .001"/>
      </flexcomp>
    </worldbody>
    </mujoco>"""


def read_contacts(m,d):
    upper,lower=int(m.geom("upper").id),int(m.geom("bottom").id)
    normal=np.zeros(2);tangent=np.zeros(2)
    dims=[set(),set()]
    for i in range(d.ncon):
        c=d.contact[i]
        if c.efc_address<0 or max(c.flex)<0:
            continue
        gmax=max(c.geom)
        if gmax not in (upper,lower):
            continue
        j=0 if gmax==upper else 1
        f=np.zeros(6);mujoco.mj_contactForce(m,d,i,f)
        normal[j]+=abs(float(f[0]))
        tangent[j]+=float(np.linalg.norm(f[1:3]))
        dims[j].add(int(c.dim))
    return normal,tangent,dims


def calibrate_trial(mu,top_mass,trial):
    m=mujoco.MjModel.from_xml_string(xml(mu,top_mass));d=mujoco.MjData(m)
    mujoco.mj_forward(m,d)
    bodies=np.unique(m.flex_vertbodyid)
    assert len(bodies)==49
    rows=[];dims=[set(),set()]
    warn0=np.array([w.number for w in d.warning]);elapsed=0
    ref_total=(MASS+2*top_mass)*G;ref_upper=top_mass*G;ref_lower=(MASS+top_mass)*G

    def step(phase,pull,origin):
        nonlocal elapsed
        d.xfrc_applied[bodies,0]=pull/len(bodies)
        mujoco.mj_step(m,d);elapsed+=1
        if not np.isfinite(d.qpos).all() or abs(d.time-elapsed*DT)>1e-7 or np.any(np.array([w.number for w in d.warning])>warn0):
            raise RuntimeError("native time reset, warning or nonfinite state")
        n,t,dd=read_contacts(m,d)
        for j in range(2):
            dims[j].update(dd[j])
        gap=float(d.geom_xpos[m.geom("upper").id,2]-.005-.04)
        slip=float(d.flexvert_xpos[:,0].mean()-origin)
        row=dict(trial=trial,time_s=float(d.time),phase=phase,pull_N=float(pull),normal_upper_N=float(n[0]),normal_lower_N=float(n[1]),
                 tangent_upper_N=float(t[0]),tangent_lower_N=float(t[1]),slip_m=slip,gap_m=gap)
        rows.append(row)
        return row

    try:
        for _ in range(round(SETTLE/DT)):
            step("settle",0.,0.)
        origin=float(d.flexvert_xpos[:,0].mean())
        settled=rows[-100:]
        n0=[stats.median(r[k] for r in settled) for k in ("normal_upper_N","normal_lower_N")]
        gap0=stats.median(r["gap_m"] for r in settled)
        sustain=0;onset_index=None
        for i in range(round(RAMP/DT)):
            pull=1.5*mu*ref_total*(i+1)/(RAMP/DT)
            row=step("ramp",pull,origin)
            if abs(row["slip_m"])>=SLIP:
                if sustain==0:
                    onset_index=len(rows)-1
                sustain+=1
                if sustain>=SUSTAIN:
                    break
            else:
                sustain=0;onset_index=None
        onset=rows[onset_index] if sustain>=SUSTAIN else None
        estimator=None if onset is None else onset["pull_N"]/(onset["normal_upper_N"]+onset["normal_lower_N"])
        before=[r for r in rows if r["phase"]=="ramp" and (onset is None or r["time_s"]<=onset["time_s"])]
        ratios=[(r["tangent_upper_N"]+r["tangent_lower_N"])/(r["normal_upper_N"]+r["normal_lower_N"]) for r in before if r["normal_upper_N"]+r["normal_lower_N"]>0.01]
        gates=dict(normal_known_weight=bool(abs(n0[0]-ref_upper)<=.1*ref_upper and abs(n0[1]-ref_lower)<=.1*ref_lower),
                   onset_observed=onset is not None,coefficient_recovery=estimator is not None and abs(estimator-mu)<=max(.10,.2*mu),
                   contact_dimensions=all(dd=={3} for dd in dims),gap_positive=0.<gap0<=2*RADIUS+.001,
                   numerical_valid=True)
        summary=dict(trial=trial,mu_set=mu,top_mass_kg=top_mass,known_upper_n=ref_upper,known_lower_n=ref_lower,known_total_n=ref_total,
                     measured_upper_n=n0[0],measured_lower_n=n0[1],measured_gap_m=gap0,measured_thickness_proxy_m=gap0,
                     nominal_diameter_m=2*RADIUS,onset=onset,estimated_mu=estimator,peak_reacted_tangent_over_normal=max(ratios,default=0.),
                     active_contact_dimensions=[sorted(x) for x in dims],n_steps=elapsed,checks=gates,passed=all(gates.values()),fail_reasons=[k for k,v in gates.items() if not v])
    except Exception as e:
        summary=dict(trial=trial,mu_set=mu,top_mass_kg=top_mass,n_steps=elapsed,passed=False,fail_reasons=["setup_or_numerical"],error=repr(e))
    return summary,rows


def estimate_csv(path,threshold=SLIP,sustain=SUSTAIN):
    """Estimate per-trial coefficient from future measured CSV. No simulation fit."""
    opener=gzip.open if str(path).endswith(".gz") else open
    trial_rows={}
    with opener(path,"rt",newline="") as f:
        reader=csv.DictReader(f)
        required={"trial","time_s","phase","pull_N","normal_upper_N","normal_lower_N","slip_m","gap_m"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError("CSV must include "+", ".join(sorted(required)))
        for r in reader:
            z={k:float(r[k]) for k in required-{"trial","phase"}}
            if not all(math.isfinite(x) for x in z.values()):
                raise ValueError("nonfinite CSV data")
            if z["normal_upper_N"]<0 or z["normal_lower_N"]<0:
                raise ValueError("normal forces must be nonnegative magnitudes")
            z["phase"]=r["phase"];trial_rows.setdefault(r["trial"],[]).append(z)
    results=[]
    for trial,seq in trial_rows.items():
        if any(a["time_s"]>=b["time_s"] for a,b in zip(seq,seq[1:])):
            raise ValueError(f"timestamps not increasing in {trial}")
        settled=[r for r in seq if r["phase"]=="settle"]
        ramp=[r for r in seq if r["phase"]=="ramp"]
        if not settled or not ramp:
            results.append(dict(trial=trial,valid=False,error="missing settle/ramp samples"));continue
        start=None;count=0
        for r in ramp:
            if abs(r["slip_m"])>=threshold:
                if count==0:start=r
                count+=1
                if count>=sustain:break
            else:
                count=0;start=None
        if count<sustain or start is None or start["normal_upper_N"]+start["normal_lower_N"]<=0:
            results.append(dict(trial=trial,valid=False,error="no sustained slip or zero normal force"));continue
        results.append(dict(trial=trial,valid=True,onset_time_s=start["time_s"],mu_estimate=abs(start["pull_N"])/(start["normal_upper_N"]+start["normal_lower_N"]),
                            loaded_gap_m=stats.median(r["gap_m"] for r in settled[-100:]),
                            nominal_radius_starting_guess_m=stats.median(r["gap_m"] for r in settled[-100:])*.5,
                            summed_normal_at_onset_n=start["normal_upper_N"]+start["normal_lower_N"]))
    return dict(estimates=results,valid=sum(r["valid"] for r in results),expected=len(results),
                caution="Estimate per physical trial; do not identify measured compressed gap directly with simulator radius. Fit across calibrated loads/hold out a load or textile. No clinical inference.")


def main():
    q=argparse.ArgumentParser(description=__doc__);q.add_argument("--out",type=Path,required=True)
    q.add_argument("--trace",type=Path);q.add_argument("--fit-csv",type=Path)
    q.add_argument("--slip-m",type=float,default=SLIP);q.add_argument("--sustain-samples",type=int,default=SUSTAIN)
    a=q.parse_args()
    if a.out.exists() or (a.trace and a.trace.exists()):raise FileExistsError("refusing to overwrite existing measurements")
    if a.fit_csv:
        if a.slip_m<=0 or a.sustain_samples<1:
            raise ValueError("positive slip threshold/sustain required")
        z=estimate_csv(a.fit_csv,a.slip_m,a.sustain_samples);z["source_kind"]="user_supplied_csv_not_independently_verified"
        a.out.write_text(json.dumps(z,indent=2)+"\n");print(json.dumps(z,indent=2));return
    if mujoco.__version__!="4.2.0" or a.trace is None:
        raise ValueError("MuJoCo 4.2.0 and --trace required for simulated coupon sweep")
    out=[]
    opener=gzip.open if str(a.trace).endswith(".gz") else open
    with opener(a.trace,"wt",newline="") as fs:
        writer=csv.DictWriter(fs,fieldnames=FIELDS);writer.writeheader()
        for i,(mu,top) in enumerate(DESIGN):
            try:s,rows=calibrate_trial(mu,top,f"C{i:02d}")
            except Exception as exc:s,rows=dict(trial=f"C{i:02d}",mu_set=mu,top_mass_kg=top,passed=False,error=repr(exc),fail_reasons=["setup"]),[]
            out.append(s);writer.writerows(rows);fs.flush()
            summary=dict(source_kind="synthetic_native_mujoco_known_weights",expected_trials=len(DESIGN),mujoco=mujoco.__version__,dt_s=DT,
                         code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),plan_sha256=hashlib.sha256(Path(__file__).with_name("CALIBRATION_PLAN.md").read_bytes()).hexdigest(),rows=out)
            a.out.write_text(json.dumps(summary,indent=2)+"\n")
            print(json.dumps(s),flush=True)

if __name__=="__main__":
    main()
