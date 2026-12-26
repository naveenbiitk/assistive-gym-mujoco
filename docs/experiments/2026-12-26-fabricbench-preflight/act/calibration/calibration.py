"""Offline-only action calibration and rejection interface.

A successful numerical fit or conditional reference screen is not authorization
to dispatch a command. Different kinematic chains need a separate validated
controller/retargeter, not this channel-wise coordinate transform.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
import hashlib,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from adapter import NAMES, GRIPPERS, FPS, CHUNK, ACTION, MODEL_REV, DATA_REV, require

SCHEMA="fabricbench-act-coordinate-calibration-v1"
ANGLE_SCALES={("rad","rad"):1.,("deg","rad"):np.pi/180,
              ("mdeg","rad"):np.pi/180000,("rad","deg"):180/np.pi,
              ("deg","deg"):1.,("mdeg","deg"):0.001}
def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a,dtype="<f8").tobytes()).hexdigest()
def json_hash(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def matrix(x,n=None):
    a=np.asarray(x,dtype=np.float64)
    require(a.ndim==2 and a.shape[1]==14 and (n is None or len(a)==n) and np.isfinite(a).all(),
            "finite matrix of 14 source/target values required")
    return a

@dataclass(frozen=True)
class Channel:
    source: str
    target: str
    source_unit: str
    target_unit: str
    expected_scale: float
    lower: float
    upper: float
    max_velocity: float
    max_acceleration: float
    minimum_source_span: float
    max_holdout_abs_error: float

def validate_channels(channels):
    require(len(channels)==14 and tuple(c.source for c in channels)==NAMES,"exact source channel order required")
    require(len({c.target for c in channels})==14 and all(c.target for c in channels),"target names must be unique")
    for i,c in enumerate(channels):
        require(np.isfinite([c.expected_scale,c.lower,c.upper,c.max_velocity,c.max_acceleration,c.minimum_source_span,c.max_holdout_abs_error]).all(),"finite channel values required")
        require(c.expected_scale!=0 and c.lower<c.upper and c.max_velocity>0 and c.max_acceleration>0
                and c.minimum_source_span>0 and c.max_holdout_abs_error>0,"invalid channel limits")
        if i in GRIPPERS:
            require(c.source_unit=="normalized_open_fraction" and c.target_unit in ("m","normalized_open_fraction"),"explicit gripper unit required")
            require(c.minimum_source_span>=0.8,"gripper calibration must cover >=0.8 open fraction")
            require(abs(c.expected_scale) > 0,"explicit gripper expected scale required")
        else:
            nominal=ANGLE_SCALES.get((c.source_unit,c.target_unit))
            require(nominal is not None and abs(abs(c.expected_scale)-nominal)<nominal*1e-8,
                    "explicit supported angular unit conversion and sign required")

def fit_manifest(channels, source_train,target_train,source_holdout,target_holdout,evidence,train_times,holdout_times):
    """Fit an explicit same-kinematic-chain coordinate map; no auto guessing.

    Arrays must be genuinely synchronized, independently measured and in the
    named channel order. A manifest records supplied evidence, not its truth;
    numerical fixture tests are deliberately tagged synthetic and never ready.
    """
    validate_channels(channels)
    st,tt,sh,th=map(matrix,(source_train,target_train,source_holdout,target_holdout))
    require(st.shape==tt.shape and sh.shape==th.shape and len(st)>=8 and len(sh)>=4,"insufficient matched train/holdout measurements")
    require(not set(map(tuple,st)).intersection(map(tuple,sh)),"overlapping calibration and holdout samples")
    require(np.all((st[:,GRIPPERS]>=0)&(st[:,GRIPPERS]<=1)) and np.all((sh[:,GRIPPERS]>=0)&(sh[:,GRIPPERS]<=1)), "source gripper samples exceed normalized range")
    require(evidence.get("kind") in ("synthetic_fixture","paired_independent_measurements"),"explicit evidence kind")
    required=("source_model_revision","target_model_sha256","kinematic_equivalence_reference","unit_and_zero_reference","measurement_provenance","reviewer")
    require(all(isinstance(evidence.get(k),str) and evidence[k].strip() for k in required),"missing evidence fields")
    require(evidence["source_model_revision"]==MODEL_REV,"wrong ACT source revision")
    require(len(evidence["target_model_sha256"])==64 and all(x in "0123456789abcdef" for x in evidence["target_model_sha256"]),"target hash required")
    times=[np.asarray(train_times,float),np.asarray(holdout_times,float)]
    for t,length in zip(times,(len(st),len(sh))):
        require(t.shape==(length,2) and np.isfinite(t).all() and np.all(np.diff(t,axis=0)>0) and np.max(np.abs(t[:,0]-t[:,1]))<=.5/FPS,"paired timestamps must be monotonic and synchronized within a half action step")
    require(not set(times[0][:,0]).intersection(times[1][:,0]),"calibration and holdout time overlap")
    fits=[];pass_all=True
    for i,c in enumerate(channels):
        x,y=st[:,i],tt[:,i]
        require(np.ptp(x)>=c.minimum_source_span,"inadequate source excitation: "+c.source)
        require(np.all((sh[:,i]>=x.min())&(sh[:,i]<=x.max())),"holdout out of measured calibration span: "+c.source)
        if i in GRIPPERS:
            require(x.min()<=.1 and x.max()>=.9,"missing open/closed gripper calibration endpoints")
        scale,offset=np.linalg.lstsq(np.column_stack([x,np.ones_like(x)]),y,rcond=None)[0]
        aerr=np.abs(sh[:,i]*scale+offset-th[:,i])
        trainerr=np.abs(x*scale+offset-y)
        scale_error=abs(scale-c.expected_scale)/abs(c.expected_scale)
        bounds_ok=bool(np.all((y>=c.lower)&(y<=c.upper)) and np.all((th[:,i]>=c.lower)&(th[:,i]<=c.upper)))
        passed=bool(scale_error<=.02 and float(aerr.max())<=c.max_holdout_abs_error and
                    float(trainerr.max())<=c.max_holdout_abs_error and bounds_ok)
        pass_all &= passed
        fits.append({"scale":float(scale),"offset":float(offset),"scale_relative_error":float(scale_error),
                     "train_max_abs_error":float(trainerr.max()),"holdout_max_abs_error":float(aerr.max()),
                     "calibration_span":[float(x.min()),float(x.max())],"pass":passed})
    m={"schema":SCHEMA,"source_model_revision":MODEL_REV,"source_dataset_revision":DATA_REV,"fps":FPS,
       "source_order":list(NAMES),"target_order":[c.target for c in channels],"channels":[asdict(c) for c in channels],
       "fits":fits,"paired_train_hash":digest(np.column_stack([st,tt])),"paired_holdout_hash":digest(np.column_stack([sh,th])),
       "train_pairs":len(st),"holdout_pairs":len(sh),"paired_train_time_hash":digest(times[0]),"paired_holdout_time_hash":digest(times[1]),
       "max_pair_time_error_s":float(max(np.max(np.abs(t[:,0]-t[:,1])) for t in times)),"numerical_pass":bool(pass_all),"evidence":evidence,
       "ready_for_offline_review":bool(pass_all and evidence["kind"]=="paired_independent_measurements"),
       "execution_authorized":False}
    m["manifest_sha256"]=json_hash(m)
    return m

def source_audit(chunk, initial, train_min,train_max,empirical_max_rate):
    a=matrix(chunk,CHUNK); initial=np.asarray(initial,dtype=float)
    require(initial.shape==(14,) and np.isfinite(initial).all(),"initial measured/source state required")
    lo,hi,vr=(np.asarray(v,dtype=float) for v in (train_min,train_max,empirical_max_rate))
    require(all(v.shape==(14,) and np.isfinite(v).all() for v in (lo,hi,vr))
            and np.all(lo<=hi) and np.all(vr>=0),"invalid empirical envelope")
    gripper_bad=(a[:,GRIPPERS]<0)|(a[:,GRIPPERS]>1)
    out=(a<lo)|(a>hi)
    v=np.abs(np.diff(np.vstack([initial,a]),axis=0))*FPS
    rate_ood=v>vr+1e-9
    row_gripper_bad=gripper_bad.any(axis=1)
    return {"source_gripper_position_violation_coordinates":int(gripper_bad.sum()),
            "source_gripper_position_rejected_steps":int(row_gripper_bad.sum()),
            "source_gripper_position_valid_steps":int((~row_gripper_bad).sum()),
            "gripper_first_invalid_step":int(np.flatnonzero(row_gripper_bad)[0]) if row_gripper_bad.any() else None,
            "training_range_ood_coordinates":int(out.sum()),"training_range_ood_steps":int(out.any(axis=1).sum()),
            "training_rate_ood_coordinates":int(rate_ood.sum()),"training_rate_ood_steps":int(rate_ood.any(axis=1).sum()),
            "max_native_joint_rate":float(v[:,[i for i in range(14) if i not in GRIPPERS]].max()),
            "data_envelope_is_hard_limit":False,"source_chunk_sha256":digest(a),"execution_authorized":False}

def reference_screen(chunk,initial,scale,lower,upper,max_velocity,max_acceleration):
    """Conditional known-reference position/rate screen, without claiming mapping.

    First acceleration needs initial measured velocity; reference path only
    screens accelerations between consecutive proposed step target velocities.
    """
    a=matrix(chunk,CHUNK); initial=np.asarray(initial,dtype=float)
    scale,lower,upper,max_velocity,max_acceleration=(np.asarray(x,dtype=float) for x in (scale,lower,upper,max_velocity,max_acceleration))
    require(initial.shape==(14,) and np.isfinite(initial).all() and all(x.shape==(14,) and np.isfinite(x).all() for x in (scale,lower,upper,max_velocity)) and max_acceleration.shape==(14,) and not np.isinf(max_acceleration).any(),"reference shape/finite mismatch")
    require(np.all(lower<upper) and np.all(max_velocity>0) and np.all(max_acceleration[np.isfinite(max_acceleration)]>0),"invalid reference bounds")
    b=a*scale;q0=initial*scale
    position=(b<lower)|(b>upper)
    vel=np.diff(np.vstack([q0,b]),axis=0)*FPS;rate=np.abs(vel)>max_velocity
    acceleration=np.abs(np.diff(vel,axis=0)*FPS)
    accel=acceleration>max_acceleration
    velocity_ratio=float(np.max(np.abs(vel)/max_velocity))
    active_acceleration=np.isfinite(max_acceleration)
    acceleration_ratio=float(np.max(acceleration[:,active_acceleration]/max_acceleration[active_acceleration])) if active_acceleration.any() else 0.
    time_dilation_lower_bound=float(max(1.,velocity_ratio,np.sqrt(acceleration_ratio)))
    flag=position.any(axis=1)|rate.any(axis=1)
    flag[1:]|=accel.any(axis=1)
    return {"position_bad_coordinates":int(position.sum()),"position_bad_steps":int(position.any(axis=1).sum()),
            "velocity_bad_coordinates":int(rate.sum()),"velocity_bad_steps":int(rate.any(axis=1).sum()),
            "acceleration_bad_coordinates":int(accel.sum()),"acceleration_bad_steps":int(accel.any(axis=1).sum()),
            "acceleration_steps_screened":len(accel),"acceleration_channels_screened":int(np.isfinite(max_acceleration).sum()),
            "max_velocity_to_reference_limit_ratio":velocity_ratio,"max_acceleration_to_reference_limit_ratio":acceleration_ratio,
            "uniform_time_dilation_lower_bound_for_screened_rates":time_dilation_lower_bound,
            "nominal_retimed_chunk_s_lower_bound":CHUNK/FPS*time_dilation_lower_bound,
            "retiming_cannot_fix_position_violation":bool(position.any()),
            "combined_conditionally_rejected_steps":int(flag.sum()),
            "combined_conditionally_in_bounds_steps":int((~flag).sum()),
            "first_rejected_step":int(np.flatnonzero(flag)[0]) if flag.any() else None,
            "assumption":"source joint numeric values as radians with identical signs/zero and normalized gripper as specified target opening; mapping unverified",
            "mapping_verified":False,"execution_authorized":False}

def propose(chunk,source_initial,manifest,target_initial=None,target_velocity=None,source_timestamp=None,target_timestamp=None,proposal_timestamp=None):
    a=matrix(chunk,CHUNK)
    result={"source_chunk_sha256":digest(a),"manifest_sha256":None,"execution_authorized":False,
            "ready_for_offline_review":False,"status":"rejected_missing_calibration_manifest"}
    q0=np.asarray(source_initial,dtype=float)
    require(q0.shape==(14,) and np.isfinite(q0).all(),"source initial state required")
    if manifest is None:return result
    m=dict(manifest);h=m.pop("manifest_sha256",None)
    require(h is not None and json_hash(m)==h and m["schema"]==SCHEMA and m["source_model_revision"]==MODEL_REV,
            "manifest hash/schema/revision mismatch")
    result["manifest_sha256"]=h
    if not m["ready_for_offline_review"] or not m["numerical_pass"] or not all(f["pass"] for f in m["fits"]) or m["evidence"]["kind"]!="paired_independent_measurements":
        result["status"]="rejected_unverified_calibration";return result
    if target_initial is None or target_velocity is None:
        result["status"]="rejected_missing_measured_target_state";return result
    if any(t is None for t in (source_timestamp,target_timestamp,proposal_timestamp)):
        result["status"]="rejected_missing_timestamp";return result
    require(np.isfinite([source_timestamp,target_timestamp,proposal_timestamp]).all(),"finite timestamp required")
    if abs(source_timestamp-target_timestamp)>.5/FPS or not 0<=proposal_timestamp-source_timestamp<=1/FPS or not 0<=proposal_timestamp-target_timestamp<=1/FPS:
        result["status"]="rejected_stale_or_unpaired_state";return result
    result["timestamps_s"]=[float(source_timestamp),float(target_timestamp),float(proposal_timestamp)]
    c=[Channel(**r) for r in m["channels"]];validate_channels(c)
    s=np.array([f["scale"] for f in m["fits"]]);off=np.array([f["offset"] for f in m["fits"]])
    target=a*s+off; q=np.asarray(target_initial,float); v0=np.asarray(target_velocity,float)
    require(q.shape==v0.shape==(14,) and np.isfinite(q).all() and np.isfinite(v0).all(),"target initial state/velocity required")
    max_error=np.array([x.max_holdout_abs_error for x in c])
    if np.any(np.abs(q0*s+off-q)>max_error):
        result["status"]="rejected_target_state_inconsistent_with_calibration";return result
    lo=np.array([x.lower for x in c]);hi=np.array([x.upper for x in c])
    vmax=np.array([x.max_velocity for x in c]);amax=np.array([x.max_acceleration for x in c])
    spanlo=np.array([f["calibration_span"][0] for f in m["fits"]]);spanhi=np.array([f["calibration_span"][1] for f in m["fits"]])
    velocity=np.diff(np.vstack([q,target]),axis=0)*FPS
    acceleration=np.diff(np.vstack([v0,velocity]),axis=0)*FPS
    bad=(target<lo)|(target>hi)|(np.abs(velocity)>vmax)|(np.abs(acceleration)>amax)|(a<spanlo)|(a>spanhi)
    bad[:,GRIPPERS]|=(a[:,GRIPPERS]<0)|(a[:,GRIPPERS]>1)
    if np.any((q<lo)|(q>hi)|(np.abs(v0)>vmax)|(q0<spanlo)|(q0>spanhi)):
        result["status"]="rejected_initial_target_limits";return result
    result["rejected_steps"]=int(bad.any(axis=1).sum())
    result["target_chunk_sha256"]=digest(target)
    if bad.any():
        result["status"]="rejected_target_limit_or_extrapolation";return result
    result["status"]="candidate_for_offline_review";result["ready_for_offline_review"]=True
    result["proposal_sha256"]=json_hash(result)
    return result

def approve_offline_review(proposal,expected_proposal_sha256):
    """Explicit digest confirmation only permits an offline review record.

    Not a signature/authentication mechanism and never an actuator API.
    """
    p=dict(proposal);h=p.pop("proposal_sha256",None)
    require(p.get("ready_for_offline_review") is True and p.get("status")=="candidate_for_offline_review"
            and h==expected_proposal_sha256 and json_hash(p)==h,"not a valid approved offline proposal")
    return {"offline_review_confirmed":True,"proposal_sha256":h,"execution_authorized":False}
